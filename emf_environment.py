"""
Back-EMF Magnetic Field Environment for PPO Training
=====================================================
Computes raw magnetic field signals from bot-wall interaction.
Provides OpenAI Gym-like interface for RL training.

Physics:
  τ_resist = E_wall × A_contact × angular_displacement
  τ_magnetic = m × B = MAG_MOM × B_FIELD
  phase_lag = arcsin(τ_resist / τ_magnetic)
  EMF_single = MAG_MOM × ω × sin(phase_lag)
  EMF_aggregate = N_bots × EMF_single (coherent at drive frequency)

Ref: Fischer & Ghosh 2011, Nano Letters 11:1529
"""
import math
import numpy as np
import random
from constants import (MAG_MOM, B_FIELD, OMEGA, FREQ, BOT_R,
                       EVIDENCE_THRESHOLD, V_CENTER, V_PROP_WALL_FULL)
from tumor import TumorConfig, tissue_stiffness

class EMFSensor:
    """Compute raw back-EMF signal from bot-tissue interaction."""
    
    def __init__(self):
        self.tau_magnetic = MAG_MOM * B_FIELD  # max magnetic torque
        # Calibrated so phase lag spans 15.9° (healthy E_wall=4250) to 30° (tumor 7750).
        # ratio = E_wall*tc/tau_mag = E_wall/15500. This is the PRODUCTION signal
        # used by PPO v3 (ppo_integration._emf_phase_norm). Verified 2026-06-17.
        self._torque_coupling = 0.5 * self.tau_magnetic / 7750  # calibrated to tumor

    def phase_lag(self, E_wall):
        """Phase lag from wall stiffness (radians). PRODUCTION signal (PPO v3)."""
        tau_resist = E_wall * self._torque_coupling
        ratio = min(tau_resist / self.tau_magnetic, 0.99)
        return math.asin(ratio)

    def single_bot_emf(self, E_wall):
        """Rotational EMF proxy = m*omega*sin(phi). NOT a 15mm dipole B-field and
        NOT used in production. The detectability figure (14.5 nT aggregate) comes
        from the dipole calc in constants.AGGREGATE_EMF_T, not this. Old-training only."""
        phi = self.phase_lag(E_wall)
        return MAG_MOM * OMEGA * math.sin(phi)

    def aggregate_emf(self, E_wall, n_bots=20000):
        """Swarm rotational-EMF proxy (old-training only; see single_bot_emf note)."""
        single = self.single_bot_emf(E_wall)
        # Coherent addition: signal adds, noise averages out
        # SNR improves as sqrt(N)
        noise = np.random.normal(0, single * 0.1)  # 10% per-bot noise
        return single * n_bots + noise * math.sqrt(n_bots)
    
    def emf_time_series(self, E_wall, n_bots, duration=0.1, sample_rate=1000):
        """Generate EMF time series (for CNN input)."""
        t = np.linspace(0, duration, int(duration * sample_rate))
        phi = self.phase_lag(E_wall)
        # Signal: sinusoidal at drive frequency with phase lag
        signal = MAG_MOM * OMEGA * n_bots * np.sin(2*np.pi*FREQ*t + phi)
        # Add noise
        noise = np.random.normal(0, abs(signal.max()) * 0.05, len(t))
        return t, signal + noise


class MicrobotGymEnv:
    """
    OpenAI Gym-like environment for PPO training.
    
    State (19-dim):
      [0-11]: Original 12-dim (evidence, stiffness, flow, etc.)
      [12]: Raw EMF amplitude (normalized)
      [13]: EMF phase lag (normalized)
      [14]: EMF gradient (change rate)
      [15]: Branch density (nearby branches)
      [16]: UNET tumor probability (if available)
      [17]: Distance to nearest branch
      [18]: Time remaining (normalized)
    
    Actions (5):
      0: CONTINUE (maintain current trajectory)
      1: ENTER (steer into nearest branch)
      2: INC_FREQ (increase rotation → more thrust)
      3: DEC_FREQ (decrease rotation → more sensing)
      4: REVERSE_GRADIENT (flip gradient direction)
    """
    
    def __init__(self, n_bots=20000, seed=42):
        self.n_bots = n_bots
        self.rng = random.Random(seed)
        self.np_rng = np.random.default_rng(seed)
        self.tumor = TumorConfig(center_s=0.050)
        self.emf = EMFSensor()
        
        # Branch positions (33 arterioles)
        self.branch_s = [0.047, 0.0517, 0.0517, 0.0517, 0.0557,
                         0.0661, 0.0661, 0.0661, 0.0797, 0.0797, 0.0797,
                         0.0968, 0.0968, 0.0968, 0.1158, 0.1158, 0.1158, 0.1158,
                         0.1258, 0.1258, 0.1258, 0.149, 0.149, 0.1496,
                         0.1646, 0.1646, 0.1646, 0.1793, 0.1793, 0.1793,
                         0.192, 0.192, 0.192]
        self.branch_tumor = [True]*5 + [False]*28
        self.branch_r = [0.39e-3, 0.29e-3, 0.44e-3, 0.44e-3, 0.49e-3,
                         0.58e-3, 0.87e-3, 0.87e-3, 0.26e-3, 0.20e-3, 0.26e-3,
                         0.28e-3, 0.43e-3, 0.43e-3, 0.22e-3, 0.35e-3, 0.22e-3, 0.35e-3,
                         0.83e-3, 0.83e-3, 0.43e-3, 0.61e-3, 0.61e-3, 0.31e-3,
                         0.29e-3, 0.47e-3, 0.47e-3, 0.30e-3, 0.34e-3, 0.34e-3,
                         0.87e-3, 0.87e-3, 0.48e-3]
        self.reset()
    
    def reset(self):
        self.s = 0.0
        self.evidence = 0.0
        self.emf_prev = 0.0
        self.cancer_kills = 0
        self.healthy_kills = 0
        self.caps_entered = 0
        self.visited = set()
        self.t = 0.0
        self.done = False
        return self._get_state()
    
    def _get_state(self):
        stiff = tissue_stiffness(self.s, self.tumor)
        E_wall = 2000.0 + 0.5 * max(0, stiff - 500.0)
        
        # Raw EMF
        emf_amp = self.emf.single_bot_emf(E_wall) * self.n_bots
        emf_phase = self.emf.phase_lag(E_wall)
        emf_grad = emf_amp - self.emf_prev
        self.emf_prev = emf_amp
        
        # Branch proximity
        dists = [abs(self.s - bs) for bs in self.branch_s]
        nearest_dist = min(dists) if dists else 1.0
        n_nearby = sum(1 for d in dists if d < 0.01)
        
        return np.array([
            min(stiff/12000, 1.0),           # 0: stiffness
            min(stiff/20000, 1.0),           # 1: stiffness_alt
            min(self.evidence/2.0, 1.0),     # 2: evidence
            min(E_wall/12000, 1.0),          # 3: wall_stiffness
            0.5,                              # 4: flow_velocity
            0.1,                              # 5: collision_freq
            min(self.t/60, 1.0),             # 6: time_elapsed
            min(nearest_dist/0.005, 1.0),    # 7: branch_proximity
            0.5,                              # 8: wall_adhesion
            min(n_nearby/10, 1.0),           # 9: branch_density
            0.5,                              # 10: bot_velocity
            max(0, 1-self.t/1200),           # 11: time_remaining
            min(abs(emf_amp)/1e-6, 1.0),     # 12: EMF amplitude
            min(emf_phase/1.5, 1.0),         # 13: EMF phase lag
            min(abs(emf_grad)/1e-7, 1.0),    # 14: EMF gradient
            min(n_nearby/10, 1.0),           # 15: branch_density_2
            0.0,                              # 16: UNET tumor prob (placeholder)
            min(nearest_dist/0.005, 1.0),    # 17: nearest_branch_dist
            max(0, 1-self.s/0.2505),         # 18: artery_remaining
        ], dtype=np.float32)
    
    def step(self, action):
        """Take action, return (state, reward, done, info)."""
        dt = 2e-3
        speed = V_PROP_WALL_FULL
        self.t += dt
        self.s += speed * dt
        
        # Update evidence
        stiff = tissue_stiffness(self.s, self.tumor)
        E_wall = 2000.0 + 0.5 * max(0, stiff - 500.0)
        signal = min(E_wall/12000, 1.0) + self.rng.gauss(0, 0.03)
        self.evidence += (dt/0.5) * (max(0, signal) - self.evidence)
        
        reward = 0.0
        info = {}
        
        # Check nearest branch
        dists = [abs(self.s - bs) for bs in self.branch_s]
        nearest = np.argmin(dists) if dists else -1
        
        if nearest >= 0 and dists[nearest] < 0.002 and nearest not in self.visited:
            self.visited.add(nearest)
            
            if action == 1:  # ENTER
                self.caps_entered += 1
                if self.branch_tumor[nearest]:
                    kills = self.rng.randint(15, 25)
                    self.cancer_kills += kills
                    reward = float(kills)
                    info['entered'] = 'tumor'
                else:
                    reward = -5.0
                    info['entered'] = 'healthy'
            else:
                if self.branch_tumor[nearest]:
                    reward = -3.0  # missed tumor
                    info['missed'] = 'tumor'
                else:
                    reward = 0.5  # correctly skipped
                    info['skipped'] = 'healthy'
        
        if self.s >= 0.2505 or self.t >= 1200:
            self.done = True
        
        return self._get_state(), reward, self.done, info
    
    @property
    def state_dim(self):
        return 19
    
    @property  
    def n_actions(self):
        return 5


if __name__ == "__main__":
    # Quick test
    env = MicrobotGymEnv(seed=42)
    state = env.reset()
    print(f"State dim: {len(state)}")
    print(f"Initial state: {state[:5]}...")
    
    total_reward = 0
    steps = 0
    while not env.done:
        # Random policy
        action = random.randint(0, 4)
        state, reward, done, info = env.step(action)
        total_reward += reward
        steps += 1
        if info:
            print(f"  Step {steps}: {info} reward={reward:.1f}")
    
    print(f"\nEpisode: {steps} steps, reward={total_reward:.1f}")
    print(f"  Cancer: {env.cancer_kills}, Caps: {env.caps_entered}")
    
    # Test EMF sensor
    sensor = EMFSensor()
    for stiff in [500, 3000, 8000, 12000]:
        E_wall = 2000 + 0.5 * max(0, stiff - 500)
        emf = sensor.single_bot_emf(E_wall)
        phase = math.degrees(sensor.phase_lag(E_wall))
        agg = sensor.aggregate_emf(E_wall)
        print(f"  Stiffness {stiff:>6}Pa: E_wall={E_wall:.0f} phase={phase:.1f}° EMF_1={emf:.2e}T EMF_20K={agg:.2e}T")
