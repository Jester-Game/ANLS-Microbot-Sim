import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import csv, os, random
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from ai_models import PPOAgent
from tumor import TumorConfig, tissue_stiffness, is_in_tumor, cell_at_position

# Load 3D geometry
wall_pts = []
with open("wall_path_raycast.csv") as f:
    for row in csv.DictReader(f):
        wall_pts.append([float(row["x"]),float(row["y"]),float(row["z"])])
wall_pts = np.array(wall_pts)

wall_arc = np.zeros(len(wall_pts))
for i in range(1,len(wall_pts)):
    wall_arc[i] = wall_arc[i-1] + np.linalg.norm(wall_pts[i]-wall_pts[i-1])

dijkstra_paths = {}
for fname in sorted(os.listdir(".")):
    if not fname.startswith("dijkstra_"): continue
    bid = fname.split("_")[1]
    pts = []
    with open(fname) as f:
        for row in csv.DictReader(f):
            pts.append([float(row["x"]),float(row["y"]),float(row["z"])])
    if len(pts) < 2: continue
    if bid not in dijkstra_paths: dijkstra_paths[bid] = []
    dijkstra_paths[bid].append(np.array(pts))
print(f"Loaded {sum(len(v) for v in dijkstra_paths.values())} paths, {len(dijkstra_paths)} branches")

mouths_data = list(csv.DictReader(open("arteriole_mouths_blender.csv")))
caps_data = {c["id"]:c for c in csv.DictReader(open("capillaries_real.csv"))}
tumor_branches = {"29","31","35"}

branches_orig = []
for m in mouths_data:
    bid = m["id"]
    if float(m["dist_to_artery_mm"]) > 2.0: continue
    mouth = np.array([float(m["mouth_x"]),float(m["mouth_y"]),float(m["mouth_z"])])
    is_tumor = bid in tumor_branches
    r = float(caps_data[bid]["radius_mm"])/1e3 if bid in caps_data else 0.1e-3
    wall_idx = int(np.argmin(np.linalg.norm(wall_pts - mouth, axis=1)))
    paths = dijkstra_paths.get(bid, [])
    branches_orig.append({"id":bid, "mouth":mouth, "wall_idx":wall_idx,
                          "is_tumor":is_tumor, "radius":r, "n_paths":len(paths)})
branches_orig.sort(key=lambda b: b["wall_idx"])
print(f"{len(branches_orig)} branches, {sum(1 for b in branches_orig if b['is_tumor'])} tumor")

model = PPOAgent(state_dim=12, hidden=[128,64], n_actions=4)
optimizer = optim.Adam(model.parameters(), lr=3e-4)
GAMMA, CLIP = 0.99, 0.2

def sim_episode(model, seed):
    rng = random.Random(seed)
    tumor = TumorConfig(center_s=0.050)
    branches = []
    for b in branches_orig:
        branches.append(dict(b, paths=list(dijkstra_paths.get(b["id"],[]))))

    bot_s = 0.0
    evidence = 0.0
    t = 0.0
    dt = 2e-3
    speed = 170e-6
    cancer_kills = 0
    healthy_kills = 0
    caps_entered = 0
    in_cap = False
    cap_progress = 0
    cap_path = None
    total_arc = wall_arc[-1]
    states, actions, log_probs, rewards = [], [], [], []
    visited = set()

    while t < 1200.0:
        t += dt

        if in_cap and cap_path is not None:
            cap_progress += 3e-6 * dt
            cap_a = np.zeros(len(cap_path))
            for i in range(1,len(cap_path)):
                cap_a[i] = cap_a[i-1] + np.linalg.norm(cap_path[i]-cap_path[i-1])
            if cap_progress >= cap_a[-1]:
                n_cells = rng.randint(3,10)
                for _ in range(n_cells):
                    ct, cs, cr = cell_at_position(bot_s_real, tumor, rng)
                    if ct == "cancer": cancer_kills += 1
                    elif ct == "healthy": healthy_kills += 1
                in_cap = False
                cap_path = None
                cap_progress = 0
            continue

        bot_s += speed * dt
        if bot_s >= total_arc: break

        idx = min(int(np.searchsorted(wall_arc, bot_s)), len(wall_pts)-2)
        bot_pos = wall_pts[idx]
        frac = bot_s / total_arc
        bot_s_real = frac * 0.2505

        stiff = tissue_stiffness(bot_s_real, tumor)
        if stiff > 1000:
            evidence = min(evidence + stiff/12000 * dt * 0.5, 2.0)
        else:
            evidence *= 0.999

        for bi, branch in enumerate(branches):
            if bi in visited: continue
            if not branch["paths"]: continue
            d = np.linalg.norm(bot_pos - branch["mouth"])
            if d > 0.003: continue

            n_nearby = sum(1 for j,b in enumerate(branches) if j not in visited and np.linalg.norm(bot_pos-b["mouth"])<0.01)
            state = torch.tensor([[
                min(stiff/12000,1), min(stiff/20000,1), min(evidence/2,1),
                min(stiff/15000,1), 0.5, 0.1, min(t/60,1), min(d/0.005,1),
                0.5, min(n_nearby/10,1), 0.5, max(0,1-t/1200)
            ]], dtype=torch.float32)

            policy, value = model(state)
            dist_cat = torch.distributions.Categorical(policy)
            action = dist_cat.sample()
            states.append(state)
            actions.append(action)
            log_probs.append(dist_cat.log_prob(action))

            if action.item() == 1:
                caps_entered += 1
                cap_path = rng.choice(branch["paths"])
                in_cap = True
                cap_progress = 0
                visited.add(bi)
                rewards.append(torch.tensor(5.0 if branch["is_tumor"] else -3.0))
                break
            else:
                visited.add(bi)
                rewards.append(torch.tensor(-0.01))
                break

    if len(rewards) > 0:
        rewards[-1] = rewards[-1] + cancer_kills * 10 - healthy_kills * 50

    return states, actions, log_probs, rewards, cancer_kills, healthy_kills, caps_entered

best = -999
for epoch in range(500):
    all_s, all_a, all_lp, all_r = [], [], [], []
    total_ck, total_hk, total_ce = 0, 0, 0

    for trial in range(20):
        s, a, lp, r, ck, hk, ce = sim_episode(model, epoch*20+trial)
        all_s.extend(s); all_a.extend(a); all_lp.extend(lp); all_r.extend(r)
        total_ck += ck; total_hk += hk; total_ce += ce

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
            policy, values = model(states_t)
            d = torch.distributions.Categorical(policy)
            new_lp = d.log_prob(actions_t)
            ratio = (new_lp - old_lp).exp()
            adv = returns - values.squeeze().detach()
            loss = -torch.min(ratio*adv, torch.clamp(ratio,1-CLIP,1+CLIP)*adv).mean()
            loss += 0.5*(returns-values.squeeze()).pow(2).mean()
            loss -= 0.01*d.entropy().mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

    avg = total_ck / 20
    if epoch % 25 == 0:
        print(f"Epoch {epoch}/500: {avg:.1f}c {total_hk}h kills, {total_ce} caps, best={best:.1f}")
    if avg > best:
        best = avg
        torch.save(model.state_dict(), "ppo_nav_retrained.pth")

print(f"Done. Best: {best:.1f} kills/bot")
