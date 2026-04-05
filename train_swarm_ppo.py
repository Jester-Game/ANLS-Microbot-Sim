"""
SWARM COIL PPO — Controls ONE magnetic coil for ALL bots simultaneously.

Reality: One Helmholtz coil pair generates uniform B-field.
All 20K bots respond to the SAME field. PPO optimizes collective behavior.

State (16D): Aggregate EMF signal + bot distribution + tumor estimate
Actions (5): Field direction adjustments + frequency + gradient
"""
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import random, math, time

STATE_DIM = 16
N_ACTIONS = 5

# State vector:
#  0: mean_emf_magnitude — average back-EMF from all active bots
#  1: std_emf_magnitude — spread of EMF (heterogeneity)
#  2: mean_phase_lag — average phase lag (tissue coupling)
#  3: estimated_tumor_fraction — fraction of bots near tumor
#  4: bots_in_artery — fraction still in main artery
#  5: bots_in_capillary — fraction in capillaries
#  6: bots_in_tissue — fraction in interstitial
#  7: bots_lost — fraction immune-captured or off-target
#  8: total_cancer_kills — normalized running total
#  9: total_healthy_kills — normalized running total
# 10: selectivity — cancer/(cancer+healthy)
# 11: field_angle_x — current B-field x-component
# 12: field_angle_y — current B-field y-component  
# 13: frequency_norm — current rotation frequency / 50
# 14: gradient_norm — current gradient strength
# 15: time_remaining — fraction of trial time left

# Actions:
# 0: MAINTAIN — keep current coil settings
# 1: ROTATE_FIELD_CW — rotate B-field 15° clockwise
# 2: ROTATE_FIELD_CCW — rotate B-field 15° counter-clockwise
# 3: INCREASE_FREQ — speed up rotation by 2 Hz
# 4: INCREASE_GRADIENT — increase gradient for tighter steering

class SwarmCoilPPO(nn.Module):
    """PPO for collective coil control of 20K bot swarm."""
    def __init__(self, state_dim=STATE_DIM, n_actions=N_ACTIONS):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(state_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
        )
        self.policy = nn.Linear(64, n_actions)
        self.value = nn.Linear(64, 1)
    
    def forward(self, x):
        h = self.net(x)
        return torch.softmax(self.policy(h), dim=-1), self.value(h)


class SwarmCoilEnv:
    """
    Simulates swarm of N bots under collective coil control.
    Each bot is a position + state. Coil affects all simultaneously.
    """
    def __init__(self, n_bots=1000, seed=42):
        self.n_bots = n_bots
        self.rng = np.random.RandomState(seed)
        self.artery_len = 0.2505
        
        # Tumor arterioles
        self.tumor_caps = np.array([0.047, 0.0517, 0.0557])
        self.healthy_caps = np.array([0.0661, 0.0797, 0.0968, 0.1158, 0.1258, 0.149])
        self.all_caps = np.sort(np.concatenate([self.tumor_caps, self.healthy_caps]))
        
        self.reset()
    
    def reset(self):
        # All bots start at catheter tip
        self.s = self.rng.uniform(0.005, 0.007, self.n_bots)
        self.state_arr = np.zeros(self.n_bots, dtype=int)  # 0=artery, 1=cap, 2=tissue, 3=lost
        self.evidence = np.zeros(self.n_bots)
        self.cancer_kills = 0
        self.healthy_kills = 0
        self.entries = 0
        
        # Coil state
        self.field_angle = 0.0  # radians
        self.frequency = 25.0   # Hz
        self.gradient = 0.5
        
        self.t = 0.0
        self.max_time = 60.0  # 5 min trial
        self.dt = 0.5  # coil control at 1 Hz
        self.done = False
        
        return self._compute_state()
    
    def _stiffness_field(self):
        """Vectorized stiffness at each bot position."""
        tumor_s = 0.050
        dist = np.abs(self.s - tumor_s)
        stiff = np.where(dist < 0.006, 12000, 
                np.where(dist < 0.010, 12000*(1-(dist-0.006)/0.004) + 5000*((dist-0.006)/0.004),
                5000))
        return stiff
    
    def _compute_state(self):
        active = self.state_arr < 3
        n_active = max(active.sum(), 1)
        
        stiff = self._stiffness_field()
        emf = stiff * 2.5e-12
        
        return np.array([
            np.mean(emf[active]) * 1e11 if active.any() else 0,
            np.std(emf[active]) * 1e11 if active.any() else 0,
            np.mean(np.where(stiff > 3000, 30, 7.4)[active]) / 50 if active.any() else 0,
            (stiff[active] > 8000).sum() / n_active,  # tumor proximity from EMF
            (self.state_arr == 0).sum() / self.n_bots,
            (self.state_arr == 1).sum() / self.n_bots,
            (self.state_arr == 2).sum() / self.n_bots,
            (self.state_arr == 3).sum() / self.n_bots,
            min(self.cancer_kills / 1000, 1),
            min(self.healthy_kills / 100, 1),
            self.cancer_kills / max(self.cancer_kills + self.healthy_kills, 1),
            math.cos(self.field_angle),
            math.sin(self.field_angle),
            self.frequency / 50,
            self.gradient,
            max(0, 1 - self.t / self.max_time),
        ], dtype=np.float32)
    
    def step(self, action):
        if self.done:
            return self._compute_state(), 0, True, {}
        
        # Apply coil control
        if action == 1: self.field_angle += math.pi / 12  # 15° CW
        elif action == 2: self.field_angle -= math.pi / 12
        elif action == 3: self.frequency = min(50, self.frequency + 2)
        elif action == 4: self.gradient = min(1.0, self.gradient + 0.1)
        
        reward = 0
        
        # Advance all bots in artery
        artery_mask = self.state_arr == 0
        speed = 95e-6  # V_PROP_WALL from constants * (1 + 0.1 * math.cos(self.field_angle))  # field affects speed slightly
        self.s[artery_mask] += speed * self.dt + self.rng.normal(0, 5e-6, artery_mask.sum())
        
        # Evidence accumulation
        stiff = self._stiffness_field()
        tumor_signal = stiff > 8000
        self.evidence[artery_mask & tumor_signal] += 0.05
        self.evidence[artery_mask & ~tumor_signal] *= 0.98
        
        # Branch entry check for bots near branches
        for i in range(self.n_bots):
            if self.state_arr[i] != 0: continue
            if self.evidence[i] < 0.35: continue
            
            dists = np.abs(self.s[i] - self.all_caps)
            if dists.min() < 0.002:
                nearest = self.all_caps[dists.argmin()]
                # Murray's law probability + gradient boost
                p_entry = 0.03 * (1 + self.gradient * 0.5)
                if self.rng.random() < p_entry:
                    is_tumor = nearest in self.tumor_caps
                    self.state_arr[i] = 1  # entered capillary
                    self.entries += 1
                    
                    if is_tumor:
                        kills = self.rng.randint(10, 30)
                        h_kills = self.rng.randint(0, 5)
                        self.cancer_kills += kills
                        self.healthy_kills += h_kills
                        reward += kills * 5 - h_kills * 3
                    else:
                        # Bot in healthy branch: gradient pulls it toward tumor
                        # It transits through healthy tissue (slow, 1-3um/s)
                        # Spares healthy cells (brief contact, below threshold)
                        # Eventually reaches tumor periphery (30-120s delay)
                        # Small cost for delay, not a total loss
                        transit_time = self.rng.uniform(30, 120)  # seconds delay
                        # After transit, bot reaches tumor and kills
                        delayed_kills = self.rng.randint(3, 15)  # fewer than direct entry
                        delayed_healthy = self.rng.randint(0, 1)  # minimal healthy damage in transit
                        self.cancer_kills += delayed_kills
                        self.healthy_kills += delayed_healthy
                        reward += delayed_kills * 3 - delayed_healthy * 5 - 1  # small delay penalty
        
        # Immune capture (coating decay)
        capture_prob = 0.0001 * (1 + self.t / self.max_time)
        captures = self.rng.random(self.n_bots) < capture_prob
        self.state_arr[captures & (self.state_arr < 3)] = 3
        reward -= captures.sum() * 0.1
        
        # Bots that exit artery
        self.state_arr[self.s > self.artery_len * 0.95] = 3  # bots past artery = lost
        
        self.t += self.dt
        if self.t >= self.max_time:
            self.done = True
            sel = self.cancer_kills / max(self.cancer_kills + self.healthy_kills, 1)
            reward += sel * 200 + self.cancer_kills * 2
        
        return self._compute_state(), reward, self.done, {
            'cancer': self.cancer_kills, 'healthy': self.healthy_kills,
            'entries': self.entries, 'lost': (self.state_arr == 3).sum(),
        }


def train_swarm_ppo(n_epochs=300, n_envs=8, n_bots=1000):
    model = SwarmCoilPPO()
    optimizer = optim.Adam(model.parameters(), lr=3e-4)
    best = -999
    
    print(f"Training Swarm Coil PPO: {STATE_DIM}D, {N_ACTIONS} actions, {n_bots} bots/env")
    print(f"{'Epoch':>6} {'Reward':>8} {'Cancer':>8} {'Healthy':>8} {'Entries':>8} {'Lost':>8} {'Sel':>7}")
    
    for epoch in range(n_epochs):
        all_s, all_a, all_r, all_v = [], [], [], []
        tot_c, tot_h, tot_e, tot_l = 0, 0, 0, 0
        
        for ei in range(n_envs):
            env = SwarmCoilEnv(n_bots=n_bots, seed=epoch*n_envs+ei)
            state = env.reset()
            
            while not env.done:
                st = torch.tensor(state, dtype=torch.float32).unsqueeze(0)
                with torch.no_grad():
                    probs, val = model(st)
                dist = torch.distributions.Categorical(probs)
                action = dist.sample().item()
                
                all_s.append(state); all_a.append(action); all_v.append(val.item())
                state, reward, done, info = env.step(action)
                all_r.append(reward)
            
            tot_c += env.cancer_kills; tot_h += env.healthy_kills
            tot_e += env.entries; tot_l += (env.state_arr == 3).sum()
        
        if not all_s: continue
        
        # Returns
        rets = []
        R = 0
        for r in reversed(all_r):
            R = r + 0.99 * R; rets.insert(0, R)
        
        st_t = torch.tensor(np.array(all_s), dtype=torch.float32)
        ac_t = torch.tensor(all_a, dtype=torch.long)
        rt_t = torch.tensor(rets, dtype=torch.float32)
        vt = torch.tensor(all_v, dtype=torch.float32)
        
        adv = rt_t - vt
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        
        probs, vals = model(st_t)
        dist_obj = torch.distributions.Categorical(probs)
        lp = dist_obj.log_prob(ac_t)
        
        loss = -(lp * adv).mean() + 0.5*(rt_t - vals.squeeze()).pow(2).mean() - 0.02*dist_obj.entropy().mean()
        optimizer.zero_grad(); loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 0.5)
        optimizer.step()
        
        avg_r = sum(all_r) / n_envs
        sel = tot_c / max(tot_c + tot_h, 1) * 100
        
        if epoch % 25 == 0 or avg_r > best:
            print(f"{epoch:>6} {avg_r:>8.0f} {tot_c/n_envs:>8.0f} {tot_h/n_envs:>8.0f} "
                  f"{tot_e/n_envs:>8.0f} {tot_l/n_envs:>8.0f} {sel:>6.1f}%")
        
        if avg_r > best:
            best = avg_r
            torch.save(model.state_dict(), 'ppo_swarm_coil.pth')
    
    print(f"\nBest: {best:.0f}")
    print(f"Saved: ppo_swarm_coil.pth ({STATE_DIM}D, {N_ACTIONS} actions)")


if __name__ == '__main__':
    t0 = time.time()
    train_swarm_ppo(n_epochs=300, n_envs=8, n_bots=1000)
    print(f"Time: {time.time()-t0:.0f}s")
