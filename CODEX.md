# ANLS Microbot Simulation — Codex Context

## What this is
Physics simulation of 20,000 helical microbots (20×3μm) navigating the ulnar artery
to mechanically lyse sarcoma cells via stiffness discrimination.

## Run environment
conda activate chrono_env  # Python 3.9
cd ~/Downloads/ANLS_Rebuild
KMP_DUPLICATE_LIB_OK=TRUE python3 -c "from sim_engine import SimConfig, run_trial; print(run_trial(SimConfig(n_heroes=1,seed=42,dt=2e-3,max_time=1200.0,use_immune=True,use_ai=False,guidance='evidence',save_trajectory=False,centerline_csv='centerline_blender_FULL.csv'))[0].summary())"

## Current results (evidence mode, use_ai=False)
10-seed: 9.9 +/- 4.3 cancer kills/bot, 0.00 healthy, 99% selectivity

## Priority tasks for Codex (do in order)

### TASK 1 — Fix PPO deployment/training disconnect (ppo_integration.py + retrain_coil_final.py)
Problem: ppo_decide_entry() reads _last_ppo_action=1 to decide entry.
But in deployment action=1 only sets steer_bias=1.0, does NOT directly enter.
Training env: action=1 → simulate_interstitial() called directly (wrong coupling).
Fix A — ppo_integration.py: replace ppo_decide_entry() body with:
  gradient = getattr(bot, 'gradient', 0.5)
  frequency = getattr(bot, 'frequency', 25.0)
  p_entry = 0.03 * (1 + gradient * 3) * (frequency / 25.0)
  if bot.evidence < 0.15: p_entry *= 0.1
  return rng.random() < min(0.7, p_entry)
Fix B — retrain_coil_final.py line 155-163: replace randint kills with real simulate_interstitial():
  from interstitial import InterstitialSpace, simulate_interstitial
  from constants import F_GRAD_0
  space = InterstitialSpace.from_voxel_grid(RealArteryEnv._vg, bot_3d, 12000.0, rng_obj, max_time=20.0)
  ir = simulate_interstitial(space, rng_obj, dwell_time=25.0, bot_speed_um_s=1.5, f_grad=F_GRAD_0, guidance='evidence', fatigue_thresh_cancer=4725.0, fatigue_thresh_healthy=27500.0)
  kills, h_kills = ir['cancer_kills'], ir['healthy_kills']
  Add class-level cache: RealArteryEnv._vg = VoxelTumorGrid(center_3d=[0.007982,-0.059003,0.009018], radius=0.006, seed=0)
  Change healthy entry penalty: reward -= 80 + h_kills * 80 (was -15)
  Change missed tumor penalty: reward -= 60 per missed (was -60 already ok)
  Change selectivity bonus: reward += (sel**2) * 300 (was sel*50)
Fix C — retrain for 500 epochs saving ppo_v5_best.pth
Fix D — test: KMP_DUPLICATE_LIB_OK=TRUE python3 -c "from sim_engine import SimConfig,run_trial; import statistics; results=[run_trial(SimConfig(n_heroes=1,seed=s,dt=2e-3,max_time=1200.0,use_immune=True,use_ai=True,guidance='ppo',save_trajectory=False,centerline_csv='centerline_blender_FULL.csv'))[0].summary() for s in [42,100,200,300,400]]; ck=[r['cancer_kills'] for r in results]; hk=[r['healthy_kills'] for r in results]; tc,th=sum(ck),sum(hk); print(f'PPO v5: {tc/5:.1f}c +/-{statistics.stdev(ck):.1f} sel={tc/(tc+max(th,1))*100:.1f}%')"
Target: >10 cancer kills avg, >92% selectivity

### TASK 2 — Membrane tension kill model (interstitial.py)
Replace cumulative Pa·s fatigue model with membrane tension mN/m model.
Physics: DLC asperity contact → local membrane tension increase → rupture when threshold exceeded.
In simulate_interstitial(), replace fatigue accumulation with:
  sigma_baseline_cancer  = 0.07e-3   # N/m
  sigma_baseline_healthy = 0.25e-3   # N/m
  sigma_rupture_cancer   = 1.5e-3    # N/m (PMC 21288526)
  sigma_rupture_healthy  = 3.8e-3    # N/m (Evans 1997, fibroblast)
  Per contact: delta_sigma = (F_GRAD_0 * DLC_AMPLIFICATION) / (2 * pi * a)
    where a = sqrt(R_star * overlap), R_star = (BOT_R*R_cell)/(BOT_R+R_cell)
  Cell dies when: cell.sigma_membrane >= sigma_rupture (type-dependent)
  Initialize: cell.sigma_membrane = sigma_baseline (type-dependent)
  Keep all other interstitial logic identical (navigation, dwell, trajectory).
Run 5-seed and confirm: cancer kills similar range, selectivity >90%, no healthy kills.

### TASK 3 — Hero trajectory export (sim_engine.py)
Run seed=42 with save_trajectory=True, export trajectory as CSV.
Columns: t (s), x (m), y (m), z (m), state (TRAVEL/CAP/INTERSTITIAL)
Save to: hero_trajectory_seed42.csv
This is for Blender import as an animated curve.

### TASK 4 — ECM speed derivation (interstitial.py + constants.py)
Current: bot_speed = 1.5e-6 m/s (asserted, no derivation)
Derive from Oldroyd-B RFT for viscoelastic medium:
  G_prime_ECM = 200.0  # Pa, storage modulus sarcoma ECM at 25Hz
  G_double_prime_ECM = 40.0  # Pa, loss modulus
  eta_eff = G_double_prime_ECM / (2*pi*25)  # effective viscosity at 25Hz
  Use Lighthill RFT: v = (B/A) * omega
    A = C_T*L*cos^2(alpha) + C_N*L*sin^2(alpha)
    B = R_helix*sin(alpha)*cos(alpha)*L*(C_N - C_T)
    C_T = 2*pi*eta_eff / (log(2*lambda/a_wire) - 0.5)
    C_N = 4*pi*eta_eff / (log(2*lambda/a_wire) + 0.5)
  Bot params: L=20e-6, R_helix=1.5e-6, pitch=5e-6, wire_r=0.5e-6, omega=2*pi*25
  Also check step-out: omega_stepout = tau_mag / (C_drag * eta_eff * L^2)
  If omega > omega_stepout: bot stalls (v=0). Report whether 25Hz is safe.
  Add ECM_BOT_SPEED_MS to constants.py with derivation comment.
  Replace bot_speed = 1.5e-6 in interstitial.py with ECM_BOT_SPEED_MS from constants.

## Key constants (never change without reading constants.py)
BOT_R=1.5e-6, E_DLC=170e9, DLC_AMPLIFICATION=7.5, F_GRAD_0=1.054e-10
E_CANCER=1500, E_HEALTHY=8000, FATIGUE_THRESH_CANCER=4725, FATIGUE_THRESH_HEALTHY=27500
contact_time = 2*a/bot_speed  (a=Hertz contact radius — NEVER use cell_radius here)
Tumor 3D center: [0.007982, -0.059003, 0.009018], radius=0.006m

## Fixed bugs (never reintroduce)
1. contact_time was 2*cell_r/speed → fixed to 2*a/speed
2. record_lysis hardcoded count=1 → fixed to _ir['cancer_kills']
3. Swarm used 3e-6/spd for contact time → fixed to Hertz a
4. _np. refs → np.
5. VoxelGrid rebuilt per seed → cached at run_trial._voxel_grid
6. Bot position was at tumor margin → fixed to 3mm depth (viable zone)
