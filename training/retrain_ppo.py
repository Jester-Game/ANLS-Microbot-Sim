"""
PPO RETRAIN — uses EXACT features from sim_engine branch decision points.
State: 8 dimensions (all available at branch proximity)
Actions: 2 (ENTER=1, SKIP=0)
Reward: cancer kills per entry, penalty for healthy kills
Trains in ~15-20 minutes on CPU.
"""
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import random, math, time

# ═══ STATE FEATURES (exactly what exists at branch decision) ═══
# 0: stiffness / 12000 (normalized tissue stiffness)
# 1: bot.evidence / 2 (normalized evidence level)
# 2: bot.s / 0.2505 (position along artery, normalized)
# 3: 1 - bot.s / 0.2505 (remaining distance)
# 4: 1.0 if stiffness > 3000 else 0.0 (tumor flag)
# 5: bot.theta / (2*pi) % 1 (angular position)
# 6: stiffness * 1e-9 * 1e5 (EMF signal, normalized)
# 7: phase_lag / 50 (phase lag, normalized)
STATE_DIM = 8
N_ACTIONS = 2  # 0=SKIP, 1=ENTER

class PPONet(nn.Module):
    def __init__(self, state_dim=STATE_DIM, n_actions=N_ACTIONS):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(state_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 64),
            nn.ReLU(),
        )
        self.policy = nn.Linear(64, n_actions)
        self.value = nn.Linear(64, 1)
    
    def forward(self, x):
        h = self.shared(x)
        return torch.softmax(self.policy(h), dim=-1), self.value(h)

# ═══ SIMULATED BRANCH ENVIRONMENT ═══
# Simplified but uses real physics parameters
class BranchEnv:
    """Simulates a bot traveling along artery, encountering branches."""
    def __init__(self, seed=42):
        self.rng = random.Random(seed)
        self.np_rng = np.random.RandomState(seed)
        # Real arteriole positions (s in meters)
        self.tumor_caps = [0.047, 0.0517, 0.0557]
        self.healthy_caps = [0.0661, 0.0797, 0.0968, 0.1158, 0.1258, 0.149, 0.1496, 0.1646]
        self.all_caps = sorted(self.tumor_caps + self.healthy_caps)
        self.reset()
    
    def reset(self):
        self.s = 0.0
        self.evidence = 0.0
        self.theta = self.rng.uniform(0, 2*math.pi)
        self.branch_idx = 0
        self.cancer_kills = 0
        self.healthy_kills = 0
        self.entries = 0
        self.done = False
        return self._state()
    
    def _stiffness_at(self, s):
        """Real tissue stiffness based on position."""
        tumor_s = 0.050
        dist = abs(s - tumor_s)
        if dist < 0.006:  # within tumor radius
            return 12000
        elif dist < 0.010:
            frac = (dist - 0.006) / 0.004
            return 12000 * (1 - frac) + 5000 * frac
        return 5000  # healthy
    
    def _state(self):
        if self.branch_idx >= len(self.all_caps):
            self.done = True
            return np.zeros(STATE_DIM, dtype=np.float32)
        s = self.all_caps[self.branch_idx]
        stiff = self._stiffness_at(s)
        emf = stiff * 1e-9
        phase = 7.4 if stiff < 3000 else 30.0
        # Add noise (realistic sensor noise)
        stiff_noisy = stiff * (1 + self.rng.gauss(0, 0.1))
        # Evidence accumulates near tumor
        if stiff > 8000:
            self.evidence = min(2.0, self.evidence + 0.1)
        else:
            self.evidence = max(0, self.evidence - 0.05)
        
        return np.array([
            min(stiff_noisy / 12000, 1),
            min(self.evidence / 2, 1),
            min(s / 0.2505, 1),
            max(0, 1 - s / 0.2505),
            1.0 if stiff_noisy > 3000 else 0.0,
            (self.theta / (2*math.pi)) % 1,
            min(abs(emf) * 1e5, 1),
            phase / 50,
        ], dtype=np.float32)
    
    def step(self, action):
        if self.done:
            return self._state(), 0, True, {}
        
        s = self.all_caps[self.branch_idx]
        is_tumor = s in self.tumor_caps
        stiff = self._stiffness_at(s)
        
        reward = 0
        if action == 1:  # ENTER
            self.entries += 1
            # Murray's law probability
            entry_prob = 0.03 + 0.02 * self.rng.random()
            if self.rng.random() < entry_prob or True:  # always enter for training
                if is_tumor:
                    # Simulate interstitial kills
                    n_kills = self.rng.randint(8, 25)
                    n_healthy = self.rng.randint(0, 3)
                    self.cancer_kills += n_kills
                    self.healthy_kills += n_healthy
                    reward = n_kills * 20 - n_healthy * 10
                else:
                    # Healthy tissue — waste of time, possible healthy kills
                    n_healthy = self.rng.randint(0, 2)
                    self.healthy_kills += n_healthy
                    reward = -2 - n_healthy * 10  # penalty for entering healthy
        else:  # SKIP
            if is_tumor:
                reward = -30  # missed tumor opportunity opportunity
            else:
                reward = 5  # correctly avoided healthy branch healthy branch
        
        self.branch_idx += 1
        self.theta += self.rng.gauss(0, 0.5)
        
        if self.branch_idx >= len(self.all_caps):
            self.done = True
        
        return self._state(), reward, self.done, {
            'cancer_kills': self.cancer_kills,
            'healthy_kills': self.healthy_kills,
        }

# ═══ PPO TRAINING ═══
def train_ppo(n_epochs=500, n_envs=32, lr=3e-4):
    model = PPONet()
    optimizer = optim.Adam(model.parameters(), lr=lr)
    
    best_reward = -999
    best_kills = 0
    
    print(f"Training PPO: {STATE_DIM}D state, {N_ACTIONS} actions, {n_epochs} epochs")
    print(f"{'Epoch':>6} {'Reward':>8} {'Cancer':>8} {'Healthy':>8} {'Entries':>8}")
    
    for epoch in range(n_epochs):
        all_states, all_actions, all_rewards, all_values = [], [], [], []
        total_reward, total_cancer, total_healthy, total_entries = 0, 0, 0, 0
        
        for env_i in range(n_envs):
            env = BranchEnv(seed=epoch * n_envs + env_i)
            state = env.reset()
            ep_states, ep_actions, ep_rewards, ep_values = [], [], [], []
            
            while not env.done:
                st = torch.tensor(state, dtype=torch.float32).unsqueeze(0)
                with torch.no_grad():
                    probs, value = model(st)
                dist = torch.distributions.Categorical(probs)
                action = dist.sample().item()
                
                ep_states.append(state)
                ep_actions.append(action)
                ep_values.append(value.item())
                
                state, reward, done, info = env.step(action)
                ep_rewards.append(reward)
            
            # Compute returns with GAE
            returns = []
            R = 0
            for r in reversed(ep_rewards):
                R = r + 0.99 * R
                returns.insert(0, R)
            
            all_states.extend(ep_states)
            all_actions.extend(ep_actions)
            all_rewards.extend(returns)
            all_values.extend(ep_values)
            total_reward += sum(ep_rewards)
            total_cancer += env.cancer_kills
            total_healthy += env.healthy_kills
            total_entries += env.entries
        
        # PPO update
        states_t = torch.tensor(np.array(all_states), dtype=torch.float32)
        actions_t = torch.tensor(all_actions, dtype=torch.long)
        returns_t = torch.tensor(all_rewards, dtype=torch.float32)
        old_values = torch.tensor(all_values, dtype=torch.float32)
        
        advantages = returns_t - old_values
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
        
        # Get current policy
        probs, values = model(states_t)
        dist = torch.distributions.Categorical(probs)
        log_probs = dist.log_prob(actions_t)
        
        # Old log probs (from collection)
        with torch.no_grad():
            old_probs, _ = model(states_t)
            old_dist = torch.distributions.Categorical(old_probs)
            old_log_probs = old_dist.log_prob(actions_t)
        
        ratio = torch.exp(log_probs - old_log_probs)
        surr1 = ratio * advantages
        surr2 = torch.clamp(ratio, 0.8, 1.2) * advantages
        
        policy_loss = -torch.min(surr1, surr2).mean()
        value_loss = (returns_t - values.squeeze()).pow(2).mean()
        entropy = dist.entropy().mean()
        
        loss = policy_loss + 0.5 * value_loss - 0.01 * entropy
        
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        avg_reward = total_reward / n_envs
        avg_cancer = total_cancer / n_envs
        avg_healthy = total_healthy / n_envs
        avg_entries = total_entries / n_envs
        
        if epoch % 50 == 0 or avg_reward > best_reward:
            print(f"{epoch:>6} {avg_reward:>8.1f} {avg_cancer:>8.1f} {avg_healthy:>8.1f} {avg_entries:>8.1f}")
        
        if avg_reward > best_reward:
            best_reward = avg_reward
            best_kills = avg_cancer
            torch.save(model.state_dict(), 'ppo_v2_best.pth')
    
    print(f"\nBest: reward={best_reward:.1f}, cancer={best_kills:.1f}")
    print(f"Saved: ppo_v2_best.pth ({STATE_DIM}D, {N_ACTIONS} actions)")
    
    # Also save for sim_engine compatibility
    torch.save(model.state_dict(), 'ppo_real_best.pth')
    print("Overwritten ppo_real_best.pth")

if __name__ == '__main__':
    t0 = time.time()
    train_ppo(n_epochs=500, n_envs=32)
    print(f"Training time: {time.time()-t0:.0f}s")
