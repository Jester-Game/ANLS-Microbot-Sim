import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import os, random, math, time
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

from ai_models import PPOAgent
from tumor import TumorConfig, tissue_stiffness
from constants import EVIDENCE_THRESHOLD

branch_s = np.array([0.047, 0.0517, 0.0517, 0.0517, 0.0557, 0.0661, 0.0661, 0.0661, 0.0797, 0.0797, 0.0797, 0.0968, 0.0968, 0.0968, 0.1158, 0.1158, 0.1158, 0.1158, 0.1258, 0.1258, 0.1258, 0.149, 0.149, 0.1496, 0.1646, 0.1646, 0.1646, 0.1793, 0.1793, 0.1793, 0.192, 0.192, 0.192])
branch_tumor = [True]*5 + [False]*28
tumor = TumorConfig(center_s=0.050)

print("=" * 50)
print("STAGE 1: Collecting demos (optimized)")
print("=" * 50)
t0 = time.time()

demos_s, demos_a = [], []
for seed in range(500):
    rng = random.Random(seed)
    # Only sample at branch positions — skip the artery traversal
    evidence = 0.0
    for bi, bs in enumerate(branch_s):
        stiff = tissue_stiffness(bs, tumor)
        E_wall = 2000.0 + 0.5 * max(0, stiff - 500.0)
        signal = min(E_wall / 12000.0, 1.0) + rng.gauss(0, 0.05) * min(E_wall/12000, 1.0) + rng.gauss(0, 0.03)
        signal = max(0, signal)
        # Simulate evidence building up to this point
        # Time to reach this branch: bs / 95.4e-6 seconds
        t_reach = bs / 95.4e-6
        # Evidence at branch = exponential approach to signal
        tau = 0.5
        evidence = signal * (1 - math.exp(-t_reach / tau))
        
        n_nearby = sum(1 for b in branch_s if abs(bs - b) < 0.01)
        state = [
            min(stiff/12000, 1.0), min(stiff/20000, 1.0),
            min(evidence/2.0, 1.0), min(stiff/15000, 1.0),
            0.5, 0.1, min(bs/0.2505, 1.0), 0.01,
            0.5, min(n_nearby/10, 1.0), 0.5, max(0, 1-bs/0.2505)
        ]
        action = 1 if evidence >= EVIDENCE_THRESHOLD else 0
        demos_s.append(state)
        demos_a.append(action)

demos_s = torch.tensor(demos_s, dtype=torch.float32)
demos_a = torch.tensor(demos_a, dtype=torch.long)
print(f"  {len(demos_s)} demos in {time.time()-t0:.1f}s")
print(f"  ENTER: {(demos_a==1).sum().item()}, CONTINUE: {(demos_a==0).sum().item()}")

# Train BC
model = PPOAgent(state_dim=12, hidden=[128, 64], n_actions=4)
optimizer = optim.Adam(model.parameters(), lr=1e-3)
criterion = nn.CrossEntropyLoss()

print("\nTraining BC...")
for epoch in range(200):
    policy, _ = model(demos_s)
    loss = criterion(policy, demos_a)
    optimizer.zero_grad()
    loss.backward()
    optimizer.step()
    if epoch % 50 == 0:
        acc = (policy.argmax(1) == demos_a).float().mean()
        print(f"  Epoch {epoch}: loss={loss.item():.4f} acc={acc.item():.3f}")

torch.save(model.state_dict(), "ppo_bc_pretrained.pth")
acc = (model(demos_s)[0].argmax(1) == demos_a).float().mean()
print(f"BC done. Accuracy: {acc.item():.3f}")

print("\n" + "=" * 50)
print("STAGE 2: PPO fine-tuning (300 epochs × 20 trials)")
print("=" * 50)

GAMMA, CLIP = 0.99, 0.2
optimizer = optim.Adam(model.parameters(), lr=3e-4)
best = -999

for epoch in range(300):
    all_s, all_a, all_lp, all_r = [], [], [], []
    total_ck, total_ce = 0, 0
    
    for trial in range(20):
        seed = epoch*20 + trial + 10000
        rng = random.Random(seed)
        visited = set()
        evidence = 0.0
        ck = 0
        
        for bi, bs in enumerate(branch_s):
            if bi in visited: continue
            stiff = tissue_stiffness(bs, tumor)
            E_wall = 2000.0 + 0.5 * max(0, stiff - 500.0)
            signal = min(E_wall/12000, 1.0) + rng.gauss(0, 0.05)*min(E_wall/12000,1.0) + rng.gauss(0, 0.03)
            evidence = max(0, signal * (1 - math.exp(-(bs/95.4e-6)/0.5)))
            
            n_nearby = sum(1 for b in branch_s if abs(bs-b) < 0.01)
            state = torch.tensor([[
                min(stiff/12000,1), min(stiff/20000,1), min(evidence/2,1),
                min(stiff/15000,1), 0.5, 0.1, min(bs/0.2505,1), 0.01,
                0.5, min(n_nearby/10,1), 0.5, max(0,1-bs/0.2505)
            ]], dtype=torch.float32)
            
            policy, value = model(state)
            dist = torch.distributions.Categorical(policy)
            action = dist.sample()
            
            all_s.append(state)
            all_a.append(action)
            all_lp.append(dist.log_prob(action))
            
            visited.add(bi)
            if action.item() == 1:  # ENTER
                total_ce += 1
                if bi < 5:  # tumor branch
                    kills = rng.randint(15, 25)
                    ck += kills
                    all_r.append(torch.tensor(float(kills)))
                else:
                    all_r.append(torch.tensor(-5.0))
            else:
                if bi < 5:
                    all_r.append(torch.tensor(-3.0))
                else:
                    all_r.append(torch.tensor(0.5))
        
        total_ck += ck
    
    if len(all_s) > 0:
        returns = []
        R = 0
        for r in reversed(all_r):
            R = r + GAMMA * R
            returns.insert(0, R)
        returns = torch.tensor(returns, dtype=torch.float32)
        if returns.std() > 0:
            returns = (returns - returns.mean()) / (returns.std() + 1e-8)
        old_lp = torch.stack(all_lp).detach()
        states_t = torch.cat(all_s)
        actions_t = torch.stack(all_a)
        for _ in range(4):
            p, v = model(states_t)
            d = torch.distributions.Categorical(p)
            nlp = d.log_prob(actions_t)
            ratio = (nlp - old_lp).exp()
            adv = returns - v.squeeze().detach()
            loss = -torch.min(ratio*adv, torch.clamp(ratio,1-CLIP,1+CLIP)*adv).mean()
            loss += 0.5*(returns-v.squeeze()).pow(2).mean()
            loss -= 0.01*d.entropy().mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    
    avg = total_ck / 20
    if epoch % 25 == 0:
        print(f"  Epoch {epoch}/300: {avg:.1f} kills/bot, {total_ce} caps")
    if avg > best:
        best = avg
        torch.save(model.state_dict(), "ppo_nav_retrained.pth")

print(f"\nDone. Best: {best:.1f} kills/bot")
