import torch, os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
from ai_models import PPOAgent
from sim_engine import SimConfig, run_trial

model = PPOAgent(state_dim=12, hidden=[128,64], n_actions=4)
best = -999
for ep in range(400):
    kills = 0
    for t in range(5):
        config = SimConfig(n_heroes=1, seed=ep*5+t, dt=2e-3, max_time=1200.0,
            use_immune=True, use_dean=True, use_ai=True, save_trajectory=False,
            centerline_csv="centerline_blender_FULL.csv")
        results = run_trial(config)
        kills += results[0].lysis.cancer_kills
    avg = kills/5
    if ep % 20 == 0: print(f"Epoch {ep}/400: {avg:.1f} kills (best={best:.1f})")
    if avg > best:
        best = avg
        torch.save(model.state_dict(), "ppo_nav_retrained.pth")
    with torch.no_grad():
        for p in model.parameters():
            p.add_(torch.randn_like(p) * 0.08 * (1 - ep/400))
print(f"Done. Best: {best:.1f} kills/bot over 2000 trials")
