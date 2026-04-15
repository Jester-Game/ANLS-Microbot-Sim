"""
FINAL PPO COIL RETRAIN
- Matches build_ppo_state EXACTLY
- 2Hz continuous control
- Full artery traversal with real stiffness
- Rewards: tumor entry + cancer kills + selectivity
- Penalizes: missed tumor + healthy kills + wasted time
"""
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import random, math, time

from ppo_integration import build_ppo_state
from train_ppo_real_coil import RealPPONet

STATE_DIM = 23
N_ACTIONS = 6

class RealArteryEnv:
    """Full artery traversal at 2Hz control rate.
    Uses REAL stiffness profile, evidence, Murray's law."""
    _vg = None
    _tumor_center = [0.007982, -0.059003, 0.009018]
    
    def __init__(self, seed=42):
        self.rng = random.Random(seed)
        self.np_rng = np.random.RandomState(seed)
        self.tumor_s = 0.050
        self.tumor_r = 0.006
        self.artery_len = 0.2505
        # Confirmed tumor-feeding arteriole mouths from vessel-tree analysis.
        # Do not replace this with the 1D is_in_tumor(s) shortcut.
        self.tumor_caps = [0.047, 0.0517, 0.0557, 0.0661, 0.0797]
        self.healthy_caps = [0.0968, 0.1158, 0.1258,
                             0.149, 0.1496, 0.1646, 0.179, 0.192]
        self.all_caps = sorted(self.tumor_caps + self.healthy_caps)
        self.control_dt = 0.5  # 2Hz
        self.reset()
    
    def reset(self):
        self.s = 0.005  # start at catheter tip
        self.theta = self.rng.uniform(0, 2*math.pi)
        self.r = 0.8e-3
        self.evidence = 0.0
        self.frequency = 25.0
        self.gradient = 0.5
        self.field_angle = 0.0
        self.cap_entries = 0
        self.cancer_kills = 0
        self.healthy_kills = 0
        self.t = 0.0
        self.max_time = 300.0  # 5 min for training speed
        self.done = False
        self.coating_integrity = 1.0
        self.visited = set()
        self.v = 95e-6  # m/s
        # Create a SimpleNamespace bot for build_ppo_state
        self._make_bot()
        return self._state()

    @classmethod
    def voxel_grid(cls):
        if cls._vg is None:
            from tumor import VoxelTumorGrid
            cls._vg = VoxelTumorGrid(center_3d=cls._tumor_center, radius=0.006, seed=0)
        return cls._vg
    
    def _make_bot(self):
        """Create bot-like object for build_ppo_state."""
        import types
        self.bot = types.SimpleNamespace(
            s=self.s, theta=self.theta, r=self.r,
            evidence=self.evidence, v=self.v,
            field_angle=self.field_angle,
            frequency=self.frequency,
            gradient=self.gradient,
            cap_entries=self.cap_entries,
            coating_integrity=self.coating_integrity,
        )
    
    def _stiffness(self):
        dist = abs(self.s - self.tumor_s)
        if dist < self.tumor_r:
            return 12000.0
        elif dist < self.tumor_r + 0.004:
            frac = (dist - self.tumor_r) / 0.004
            return 12000 * (1 - frac) + 5000 * frac
        return 5000.0
    
    def _cap_proximity(self):
        if not self.all_caps:
            return 999.0
        return min(abs(self.s - c) for c in self.all_caps)
    
    def _n_nearby(self):
        return sum(1 for c in self.all_caps if abs(self.s - c) < 0.01)
    
    def _state(self):
        self._make_bot()
        stiff = self._stiffness()
        cap_prox = self._cap_proximity()
        n_near = self._n_nearby()
        time_rem = self.max_time - self.t
        return build_ppo_state(self.bot, stiff, cap_prox, n_near, time_rem, self.rng)
    
    def step(self, action):
        if self.done:
            return self._state(), 0, True, {}
        
        reward = 0
        stiff = self._stiffness()
        in_tumor_zone = abs(self.s - self.tumor_s) < self.tumor_r + 0.002
        
        # Apply action to coil
        if action == 0:  # MAINTAIN
            pass
        elif action == 1:  # ENTER/STEER_IN
            self.gradient = min(1.0, self.gradient + 0.05)
            self.r = min(1e-3, self.r + 2e-5)  # push toward wall
        elif action == 2:  # INCREASE_FREQ
            self.frequency = min(50, self.frequency + 1)
            self.v = 95e-6 * (self.frequency / 25)
        elif action == 3:  # DECREASE_FREQ
            self.frequency = max(5, self.frequency - 1)
            self.v = 95e-6 * (self.frequency / 25)
        elif action == 4:  # STEER_WALL
            self.r = min(1e-3, self.r + 5e-5)
            self.gradient = min(1.0, self.gradient + 0.1)
        elif action == 5:  # STEER_CENTER
            self.r = max(0.2e-3, self.r - 5e-5)
            self.gradient = max(0, self.gradient - 0.1)
        
        # Move bot
        self.s += self.v * self.control_dt
        self.theta += 2 * math.pi * self.frequency * self.control_dt
        self.t += self.control_dt
        
        # Evidence
        if stiff > 8000:
            self.evidence = min(2.0, self.evidence + 0.05 * (stiff / 12000))
        else:
            self.evidence = max(0, self.evidence * 0.98)
        
        # Coating decay
        self.coating_integrity *= (1 - self.control_dt / 345600)
        
        # Branch entry check
        for cap_s in self.all_caps:
            if cap_s in self.visited:
                continue
            if abs(self.s - cap_s) < 0.001:  # within 1mm
                is_tumor = cap_s in self.tumor_caps
                # Entry probability based on gradient + Murray's law
                p_entry = 0.03 * (1 + self.gradient * 3) * (self.frequency / 25.0)
                if self.evidence < 0.15:
                    p_entry *= 0.1
                # Higher entry prob if PPO is steering toward wall
                if self.r > 0.9e-3:
                    p_entry *= 2
                
                if self.rng.random() < min(0.7, p_entry):
                    self.visited.add(cap_s)
                    self.cap_entries += 1
                    
                    if is_tumor:
                        from interstitial import InterstitialSpace, simulate_interstitial
                        from constants import F_GRAD
                        _rng = random.Random(self.rng.randint(0, 99999))
                        bot_pos = [
                            self._tumor_center[0] + self.rng.gauss(0, 0.001),
                            self._tumor_center[1] + self.rng.gauss(0, 0.001),
                            self._tumor_center[2] + self.rng.gauss(0, 0.001),
                        ]
                        space = InterstitialSpace.from_voxel_grid(
                            self.voxel_grid(), bot_pos, 12000.0, _rng, max_time=20.0
                        )
                        ir = simulate_interstitial(
                            space, _rng, dwell_time=25.0, bot_speed_um_s=1.5,
                            f_grad=F_GRAD, guidance='evidence',
                            fatigue_thresh_cancer=4725.0, fatigue_thresh_healthy=27500.0
                        )
                        kills, h_kills = ir['cancer_kills'], ir['healthy_kills']
                        self.cancer_kills += kills
                        self.healthy_kills += h_kills
                        sel = kills / max(kills + h_kills, 1)
                        reward += kills * 15
                        reward += (sel ** 2) * 300
                        reward -= h_kills * 80
                    else:
                        h_kills = 0
                        self.healthy_kills += h_kills
                        reward -= 80 + h_kills * 80
        
        # Reward shaping
        if in_tumor_zone:
            reward += 0.5  # small reward for being in tumor zone
            if self.gradient > 0.6:
                reward += 0.3  # reward high gradient near tumor
        else:
            if self.gradient < 0.3:
                reward += 0.1  # reward low gradient in healthy
        
        # Speed reward — don't go too slow
        if self.frequency < 10:
            reward -= 0.2
        
        # Terminal
        if self.s >= self.artery_len * 0.9 or self.t >= self.max_time:
            self.done = True
            if self.cancer_kills > 0:
                sel = self.cancer_kills / max(self.cancer_kills + self.healthy_kills, 1)
                reward += (sel ** 2) * 300 + self.cancer_kills * 5
            # Penalty for missed tumor branches
            missed = sum(1 for c in self.tumor_caps if c not in self.visited)
            reward -= missed * 60
        
        return self._state(), reward, self.done, {
            'cancer': self.cancer_kills, 'healthy': self.healthy_kills,
            'entries': self.cap_entries, 'freq': self.frequency,
            'gradient': self.gradient,
        }

def train(n_epochs=500, n_envs=8, lr=3e-4):
    model = RealPPONet(STATE_DIM, N_ACTIONS)
    optimizer = optim.Adam(model.parameters(), lr=lr)
    best_reward = -9999
    
    print(f"FINAL PPO RETRAIN: {STATE_DIM}D, {N_ACTIONS} actions, 2Hz continuous")
    print(f"  Uses build_ppo_state from ppo_integration.py (EXACT match)")
    print(f"  {n_epochs} epochs × {n_envs} envs")
    print(f"{'Ep':>5} {'Rew':>7} {'Can':>5} {'Hlt':>5} {'Ent':>5} {'Sel':>6} {'Freq':>5} {'Grad':>5}")
    
    for epoch in range(n_epochs):
        all_s, all_a, all_r, all_v = [], [], [], []
        tot_r, tot_c, tot_h, tot_e = 0, 0, 0, 0
        tot_freq, tot_grad = 0, 0
        
        for ei in range(n_envs):
            env = RealArteryEnv(seed=epoch*n_envs + ei)
            state = env.reset()
            ep_s, ep_a, ep_r, ep_v = [], [], [], []
            
            while not env.done:
                st = torch.tensor(state, dtype=torch.float32).unsqueeze(0)
                with torch.no_grad():
                    probs, val = model(st)
                dist = torch.distributions.Categorical(probs)
                action = dist.sample().item()
                ep_s.append(state); ep_a.append(action); ep_v.append(val.item())
                state, rew, done, info = env.step(action)
                ep_r.append(rew)
            
            returns = []
            R = 0
            for r in reversed(ep_r):
                R = r + 0.99 * R
                returns.insert(0, R)
            
            all_s.extend(ep_s); all_a.extend(ep_a)
            all_r.extend(returns); all_v.extend(ep_v)
            tot_r += sum(ep_r); tot_c += env.cancer_kills
            tot_h += env.healthy_kills; tot_e += env.cap_entries
            tot_freq += env.frequency; tot_grad += env.gradient
        
        if not all_s: continue
        
        st_t = torch.tensor(np.array(all_s), dtype=torch.float32)
        ac_t = torch.tensor(all_a, dtype=torch.long)
        rt_t = torch.tensor(all_r, dtype=torch.float32)
        vl_t = torch.tensor(all_v, dtype=torch.float32)
        
        adv = rt_t - vl_t
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        
        probs, vals = model(st_t)
        d = torch.distributions.Categorical(probs)
        lp = d.log_prob(ac_t)
        
        with torch.no_grad():
            op, _ = model(st_t)
            od = torch.distributions.Categorical(op)
            olp = od.log_prob(ac_t)
        
        ratio = torch.exp(lp - olp)
        s1 = ratio * adv
        s2 = torch.clamp(ratio, 0.8, 1.2) * adv
        
        loss = -torch.min(s1, s2).mean() + 0.5*(rt_t-vals.squeeze()).pow(2).mean() - 0.02*d.entropy().mean()
        optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 0.5)
        optimizer.step()
        
        ar = tot_r/n_envs; ac = tot_c/n_envs; ah = tot_h/n_envs
        ae = tot_e/n_envs; af = tot_freq/n_envs; ag = tot_grad/n_envs
        sel = ac/(ac+ah)*100 if ac+ah>0 else 0
        
        if epoch % 25 == 0 or ar > best_reward:
            print(f"{epoch:>5} {ar:>7.1f} {ac:>5.1f} {ah:>5.1f} {ae:>5.1f} {sel:>5.1f}% {af:>5.0f} {ag:>5.2f}")
        
        if ar > best_reward:
            best_reward = ar
            torch.save(model.state_dict(), 'ppo_coil_best.pth')
    
    # DON'T overwrite best with final collapsed model
    print(f"\nBest: reward={best_reward:.1f}")
    print(f"Saved ppo_coil_best.pth — EXACT match to sim_engine features")

if __name__ == '__main__':
    t0 = time.time()
    train(n_epochs=500, n_envs=8)
    print(f"Time: {time.time()-t0:.0f}s")
