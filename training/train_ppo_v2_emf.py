"""PPO v2 — trains on EMF gym environment with 19-dim state, 5 actions.
Starts from BC pretrained weights. Lower LR, checkpoints every 25 epochs."""
import torch
import torch.nn as nn
import torch.optim as optim
import os, time
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from emf_environment import MicrobotGymEnv

class PPOv2(nn.Module):
    """19-dim input, 5 actions, separate actor/critic."""
    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(19, 128), nn.ReLU(),
            nn.Linear(128, 64), nn.ReLU())
        self.actor = nn.Linear(64, 5)
        self.critic = nn.Linear(64, 1)
    
    def forward(self, x):
        s = self.shared(x)
        return torch.softmax(self.actor(s), dim=-1), self.critic(s)

model = PPOv2()

# Try loading BC weights for first 12 dims (partial transfer)
try:
    bc = torch.load("ppo_bc_pretrained.pth", map_location="cpu", weights_only=True)
    # BC has 12-dim input, we have 19. Transfer shared layers partially
    old_w = bc['shared.0.weight']  # 128×12
    new_w = model.shared[0].weight.data  # 128×19
    new_w[:, :12] = old_w  # copy first 12 columns
    model.shared[0].weight.data = new_w
    model.shared[0].bias.data = bc['shared.0.bias']
    model.shared[2].weight.data = bc['shared.2.weight']
    model.shared[2].bias.data = bc['shared.2.bias']
    # Actor: BC had 4 actions, we have 5
    old_actor = bc['actor.weight']  # 4×64
    model.actor.weight.data[:4] = old_actor
    model.actor.bias.data[:4] = bc['actor.bias']
    print("Transferred BC weights (12→19 dim, 4→5 actions)")
except Exception as e:
    print(f"BC transfer failed: {e}, starting fresh")

optimizer = optim.Adam(model.parameters(), lr=1e-4)  # lower LR
GAMMA, CLIP = 0.99, 0.2
best = -999
t0 = time.time()

print(f"PPO v2 — EMF environment, 19-dim state, 5 actions")
print(f"Training: 500 epochs × 20 trials = 10,000 episodes")
print("="*50)

for epoch in range(500):
    all_s, all_a, all_lp, all_r = [], [], [], []
    total_ck, total_hk, total_ce = 0, 0, 0
    
    for trial in range(20):
        env = MicrobotGymEnv(n_bots=20000, seed=epoch*20+trial)
        state = env.reset()
        ep_states, ep_actions, ep_logprobs, ep_rewards = [], [], [], []
        
        while not env.done:
            st = torch.tensor(state, dtype=torch.float32).unsqueeze(0)
            policy, value = model(st)
            dist = torch.distributions.Categorical(policy)
            action = dist.sample()
            
            next_state, reward, done, info = env.step(action.item())
            
            if info:  # only record decision points
                ep_states.append(st)
                ep_actions.append(action)
                ep_logprobs.append(dist.log_prob(action))
                ep_rewards.append(torch.tensor(reward))
            
            state = next_state
        
        total_ck += env.cancer_kills
        total_hk += env.healthy_kills
        total_ce += env.caps_entered
        all_s.extend(ep_states)
        all_a.extend(ep_actions)
        all_lp.extend(ep_logprobs)
        all_r.extend(ep_rewards)
    
    # PPO update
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
            loss -= 0.02*d.entropy().mean()  # higher entropy bonus
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 0.5)
            optimizer.step()
    
    avg = total_ck / 20
    if epoch % 25 == 0:
        elapsed = time.time() - t0
        print(f"  Epoch {epoch}/500: {avg:.1f}c {total_hk}h kills, {total_ce} caps [{elapsed:.0f}s]")
        # Checkpoint every 25 epochs
        torch.save(model.state_dict(), f"ppo_v2_ep{epoch}.pth")
    
    if avg > best:
        best = avg
        torch.save(model.state_dict(), "ppo_v2_best.pth")

elapsed = time.time() - t0
print(f"\nDone in {elapsed:.0f}s. Best: {best:.1f} kills/bot")
print("Saved: ppo_v2_best.pth + checkpoints")
