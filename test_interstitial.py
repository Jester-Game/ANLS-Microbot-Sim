import sys
sys.path.append('.')
from sim_engine import SimConfig, run_trial
import random
random.seed(42)
config = SimConfig(n_heroes=1, seed=42, dt=2e-3, max_time=1200.0, use_immune=True, use_ai=True, guidance='ppo', n_swarm=0, save_trajectory=False)
run_trial(config)
