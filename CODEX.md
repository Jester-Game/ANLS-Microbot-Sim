# ANLS Microbot Simulation — Full Project Context for Codex

## PROJECT IDENTITY AND GOAL

**ANLS: Autonomous Nanobot Lysis System**
**GSDSEF 2026 — 2nd Place, SR Biomedical Engineering**
**Deadline: April 30, 2026**
**Local path: ~/Downloads/ANLS_Rebuild/**
**Repo: github.com/Jester-Game/ANLS-Microbot-Sim (private)**

### The device
20,000 helical microbots (20um x 3um diameter) fabricated from IP-Dip photoresist with
300nm Ni80Fe20 magnetic shell, 100nm DLC contact surface, and 100nm zwitterionic stealth
coating. Driven by a 5mT portable Helmholtz coil through the ulnar artery of a forearm
sarcoma patient. Bots travel WITH blood flow to the tumor, enter tumor-feeding capillaries
using Murray's law + mechanosensing, exit into the perivascular interstitial space, and
mechanically lyse sarcoma cells by applying DLC-asperity stress concentration to the
cancer cell membrane. Selective killing depends on cancer cells being ~5x softer
(1500 Pa) than healthy cells (8000 Pa), so the same applied force causes more membrane
deformation on cancer cells. Bots are cleared by liver/spleen, not kidneys.

### The ultimate goal for this simulation
100% physically derived, zero asserted constants, zero phenomenological shortcuts.
Every number must trace to a published measurement or a closed-form derivation from
fundamental physics. The only exceptions are the laws of physics themselves (Newton, Hertz,
Stokes, Lighthill RFT). Every simplification must be acknowledged as a limitation.
This is a computational proof-of-concept for a professor submission package.

### The deliverables
1. Working simulation: hero (1-bot physics-accurate) + swarm (20K bots)
2. Blender visualization video: 30s, artery, tumor zone, bots navigating and lysing
3. Live demo: real-time simulation running in a browser via live_trial.py
4. Paper: methods, results with error bars (10+ seeds), sensitivity table, honest limitations

---

## HOW TO RUN

```bash
conda activate chrono_env  # Python 3.9, torch, numpy, scipy, trimesh
cd ~/Downloads/ANLS_Rebuild
export KMP_DUPLICATE_LIB_OK=TRUE

# Single hero trial (evidence mode, physics-accurate):
python3 -c "
from sim_engine import SimConfig, run_trial
r = run_trial(SimConfig(
    n_heroes=1, seed=42, dt=2e-3, max_time=1200.0,
    use_immune=True, use_ai=False, guidance='evidence',
    save_trajectory=False, centerline_csv='centerline_blender_FULL.csv'
))[0]
print(r.summary())
"

# 5-seed benchmark:
python3 -c "
from sim_engine import SimConfig, run_trial
import statistics
results=[run_trial(SimConfig(n_heroes=1,seed=s,dt=2e-3,max_time=1200.0,
    use_immune=True,use_ai=False,guidance='evidence',
    save_trajectory=False,centerline_csv='centerline_blender_FULL.csv'))[0].summary()
    for s in [42,100,200,300,400]]
ck=[r['cancer_kills'] for r in results]; hk=[r['healthy_kills'] for r in results]
tc,th=sum(ck),sum(hk)
print(f'Mean: {tc/5:.1f}+/-{statistics.stdev(ck):.1f}c  sel={tc/(tc+max(th,1))*100:.1f}%')
" 2>&1 | grep "Mean:"
```

---

## VERIFIED CURRENT RESULTS (commit 59b4f20, April 14 2026)

### Evidence mode (use_ai=False, guidance='evidence') -- CORRECT MODE
10-seed:
- Mean cancer kills: 9.9 +/- 4.3 per bot per trial
- Healthy kills: 0.00 (perfect in all 10 seeds)
- Aggregate selectivity: 99.0%
- Cap entries: 1.5 avg per trial
- Wall clock: ~17s per trial
- VoxelTumorGrid: 120^3 voxels, 48.4MB, 26.26B total cells (1.30B cancer, 20.46B healthy)
- Bot position: viable zone ~3mm from artery wall (70% cancer density)
- Contacts per cell: ~1-2 (cancer needs ~8 to die -- multiple cap visits needed for more kills)

### PPO mode (use_ai=True) -- CURRENTLY BROKEN
- PPO v3 (ppo_v3_1442.pth): 13 cap entries but enters healthy branches -> 80% selectivity
- PPO v4 (ppo_v4_best.pth): 0 kills -- training/deployment architecture mismatch
- See PPO section for full diagnosis and fix

---

## FILE STRUCTURE AND PURPOSE

sim_engine.py      -- Main simulation. run_trial(SimConfig) -> hero. run_swarm_fast() -> 20K
interstitial.py    -- 3D perivascular lysis. simulate_interstitial() returns kill dict
constants.py       -- ALL physics constants with citations. Read before changing anything.
forces.py          -- 23 force functions: Hertz, Stokes, RFT, vortex, lubrication, Dean, SLS
bot.py             -- Bot state machine TRAVEL->TUMOR->CAP->DONE. Evidence accumulator.
artery.py          -- Centerline loading from CSV, to_3d(s,r,theta), wall clamping
tumor.py           -- VoxelTumorGrid (120^3 grid), tissue_stiffness(), TumorConfig
blood.py           -- Casson viscosity, Womersley pulsatile, Fahraeus-Lindqvist, Dean flow
lysis.py           -- Fatigue field tracking, K+ ion release model
immune.py          -- Macrophage patrol, DAMP signals, protein corona, fibrin drag
traffic.py         -- Swarm cap capacity manager (queuing, jamming detection)
ppo_integration.py -- build_ppo_state() 23D, ppo_continuous_control(), ppo_decide_entry()
train_ppo_real_coil.py   -- PPO training env (RealCoilEnv) -- fake randint kills, deprecated
retrain_coil_final.py    -- Better PPO env (RealArteryEnv, uses build_ppo_state) -- needs fix
train_swarm_ppo.py       -- Swarm-level coil control PPO (16D state, collective)
sensitivity_analysis.py  -- 6-param sensitivity sweeps
live_trial.py            -- Live demo server (Flask/SSE, real-time sim)
blood_particles.py       -- Blood particle physics for Blender
cell_physics_from_blender.json  -- Mesh-derived cell radii and volumes
centerline_blender_FULL.csv     -- 394-point ulnar artery centerline (250.5mm) -- REQUIRED

---

## COMPLETE PHYSICS MODEL

### Bot fabrication stack
Layer 1: IP-Dip photoresist body (two-photon polymerization)
  E = 4.5 GPa, density 1250 kg/m^3
Layer 2: Ni80Fe20 permalloy (magnetron sputtering)
  M_sat = 800 kA/m (Bozorth 1951), thickness 300nm, density 8900 kg/m^3
Layer 3: Diamond-like carbon (DLC) contact surface (PECVD)
  E = 170 GPa, thickness 100nm, stress concentration 7.5x (Persson 2023)
Layer 4: Zwitterionic polymer stealth coating
  ~90% macrophage evasion (Cabanach 2020), half-life 96hr

### Magnetic actuation
External field: B = 5 mT, frequency 25 Hz
Magnetic moment: m = M_sat x V_Ni_shell = 800e3 x 1.49e-17 = 1.19e-11 A*m^2
Gradient force: F_grad = m x grad_B = 1.19e-11 x 8.875 = 1.054e-10 N = 105.4 pN
Gradient: grad_B = 8.875 T/m (from Helmholtz coil geometry)
Torque: tau = m x B = 1.19e-11 x 5e-3 = 5.95e-14 N*m

### Propulsion (Resistive Force Theory -- Lighthill 1976, Rodenborn 2013)
Helix geometry: L=20um, R=1.5um, pitch=5um, wire_r=0.5um
Helix angle: alpha = atan(pitch/(2*pi*R)) = atan(5/(2*pi*1.5)) = 28.0 degrees
Blood viscosity: eta = 3.5 mPa*s (Casson model, Pries 1992)

Drag coefficients per unit length:
  C_T = 2*pi*eta / (ln(2*lambda/a_wire) - 0.5) = 2*pi*3.5e-3/(3.0-0.5) = 8.80e-3 N*s/m^2
  C_N = 4*pi*eta / (ln(2*lambda/a_wire) + 0.5) = 4*pi*3.5e-3/(3.0+0.5) = 1.26e-2 N*s/m^2

Propulsion matrices:
  A = C_T*cos^2(alpha) + C_N*sin^2(alpha) = 9.62e-3 N*s/m^2  (drag)
  B = R*sin(alpha)*cos(alpha)*L*(C_N - C_T) = 3.40e-17 N*s/rad (thrust coupling)

Free-swimming speed: V_free = (B/A) * omega = 38.2 um/s
Wall enhancement: 2.5x (midpoint of 2-3x, Lauga & Powers 2009)
Wall propulsion speed: V_wall = 38.2 x 2.5 = 95.4 um/s

Step-out frequency (NOT YET COMPUTED IN SIM -- see Task 3):
  omega_step = tau_mag / (C_drag * eta_eff * L^2)
  In blood: >> 25 Hz (safe)
  In ECM: UNKNOWN -- must be derived before claiming interstitial works

### Hertz contact mechanics
Inputs: F = 1.054e-10 N, E_DLC = 170 GPa, nu_bot = 0.3
        E_cancer = 1500 Pa, nu_cell = 0.5 (incompressible)
        R_bot = 1.5 um, R_cancer = 7.95 um (from OBJ mesh SA=795 um^2)
        R_healthy = 5.55 um (from OBJ mesh SA=388 um^2)

Effective modulus: E_star = 1/((1-nu_bot^2)/E_DLC + (1-nu_cell^2)/E_cell)
  For cancer: E_star ~ 2000 Pa (DLC >> cell: cell modulus dominates denominator)
  For healthy: E_star ~ 10667 Pa

Effective radius: R_star = R_bot * R_cell / (R_bot + R_cell)
  For cancer: R_star = 1.263 um
  For healthy: R_star = 1.183 um

Hertz overlap: delta = (3*F/(4*E_star*sqrt(R_star)))^(2/3)
  For cancer: delta = 107 nm  [AFM published: 60-150nm at F=100pN PASS]
  For healthy: delta = 35.9 nm

Contact radius: a = sqrt(R_star * delta)
  For cancer: a = 368 nm
  For healthy: a = 206 nm

Stress: sigma_avg = F/(pi*a^2)   [used in interstitial.py]
        sigma_max = (6*F*E_star^2/(pi^3*R_star^2))^(1/3) [used in forces.py]
        Ratio: sigma_max/sigma_avg = 1.50 EXACTLY (Hertz theory confirmed)

DLC amplification: sigma_DLC = sigma * 7.5
  Cancer DLC max stress: 2784 Pa
  Healthy DLC max stress: 8877 Pa

CRITICAL -- Contact time (FIXED April 14 2026):
  WRONG WAS: contact_time = 2 * cell_radius / bot_speed = 10.67s (22x too long)
  CORRECT IS: contact_time = 2 * a / bot_speed = 2*368nm / 1.5um/s = 0.491s
  The DLC asperity sweeps across the contact zone (diameter 2a), NOT through the cell.
  a is already computed above the contact_time line in interstitial.py. Use it.

### SLS viscoelastic model (Fung 1993)
sigma_eff(t) = sigma_0 * (1 - beta * (1 - exp(-t/tau)))
tau = 0.3s, beta = 0.4
At t=0.491s: avg_factor = 1 - 0.4*(1-exp(-0.491/0.3)) = 0.678
At t=10.67s (wrong): avg_factor = 0.600
Correct shorter contact time gives LESS relaxation = higher effective stress per contact.

### Fatigue kill model (CURRENT -- phenomenological, to be replaced by Task 2)
Per contact: fatigue_add = sigma_DLC * avg_factor * contact_time
  Cancer: ~617 Pa*s per contact
  Healthy: ~1237 Pa*s per contact

Thresholds:
  Cancer: 4725 Pa*s -> ~8 contacts to kill
  Healthy: 27500 Pa*s -> ~22 contacts to kill
  Structural safety margin: 2.75x (navigation bias adds ~3x more)

Fatigue decay: 0.97/s (cell membrane repair timescale)

### Membrane tension kill model (TARGET -- replaces fatigue in Task 2)
Physics: DLC asperity presses lipid bilayer -> local tension spike -> pore nucleation

Published values:
  sigma_baseline_cancer  = 0.07 mN/m (reduced PM tension, Nat Commun 2021)
  sigma_baseline_healthy = 0.25 mN/m (normal ERM-cortex coupling)
  sigma_rupture_cancer   = 1.5 mN/m  (lower line tension, sarcoma estimate)
  sigma_rupture_healthy  = 3.8 mN/m  (micropipette aspiration, PMC 21288526, 2011)

Per-contact tension increment: delta_sigma = (F_GRAD_0 * DLC_AMP) / (2*pi*a)
  Cancer: delta_sigma = (1.054e-10 * 7.5) / (2*pi * 368e-9) = 0.341 mN/m
  Healthy: delta_sigma = (1.054e-10 * 7.5) / (2*pi * 206e-9) = 0.610 mN/m

Contacts to kill:
  Cancer: (1.5 - 0.07) / 0.341 = 4.2 contacts
  Healthy: (3.8 - 0.25) / 0.610 = 5.8 contacts
  Structural safety margin: 5.8/4.2 = 1.4x
  Navigation bias toward cancer adds ~3x more -> effective total ~4-5x

Implementation:
  Add cell.sigma_membrane = sigma_baseline[cell_type] (initialized in InterstitialCell)
  Per contact: cell.sigma_membrane += delta_sigma  (use a computed from Hertz above)
  Kill condition: cell.sigma_membrane >= sigma_rupture[cell_type]
  Do NOT reset sigma_membrane -- cumulative damage model

### Interstitial navigation
Bot exits tumor-feeding capillary at ~3mm from artery wall (viable zone, 70% cancer).
Space: 20um radius cylinder, populated with 120 cells from VoxelTumorGrid
  ~82 cancer + ~38 healthy at 3mm depth in viable zone
Bot: stiffness-guided toward nearest cancer cell (steer toward stiffer)
Speed: 1.5 um/s (asserted -- needs derivation, see Task 3)
Dwell: 25s per cap visit -> path length = 37.5 um
Avg contacts/cell: ~1.2 (too low -- ECM speed problem means bot moves slowly through many cells)

### Blood flow
Womersley pulsatile, alpha = 2.4 for ulnar artery (validates model)
Mean centerline: 25 cm/s (near peak systolic)
Casson viscosity model, TAU_Y = 4 mPa*s (used), published = 14 mPa*s (sensitivity required)
Fahraeus-Lindqvist correction in capillaries < 300um diameter
Dean secondary flow: v_dean = k * V * kappa * (1-rf^2), k=0.01
RBC train blocking: Secomb 1987, stochastic velocity multiplier in capillaries
Reynolds: Re = 239 (laminar), Womersley: alpha = 2.4

### Tumor model
VoxelTumorGrid: 120^3 voxels, 48.4MB, covers 6mm radius sphere
26.26B total cells: 1.30B cancer, 20.46B healthy, 4.50B stromal
Cancer fraction by zone:
  Necrotic core (dist_norm < 0.3): 0% cancer
  Viable zone (dist_norm 0.3-0.7): ~70% cancer  <- BOT TARGETS THIS
  Periphery (dist_norm 0.7-1.0): ~30% cancer
  Margin (dist_norm 1.0-1.3): ~5% cancer
Bot exit at 3mm from artery wall toward tumor center -> viable zone confirmed

### Safety (from Test 01, April 14 2026)
RBC hemolysis: tau_bot_surface = mu * omega*R_bot/gap = 0.41 Pa << 150 Pa threshold SAFE
Platelet (linear Hellums): D = (0.41/10) * 1200 = 49 WARN
Platelet (correct nonlinear, tau^2.416 * t^0.785): at tau=0.41 Pa, t_critical >> 1200s SAFE
  Paper must report correct nonlinear calculation
Bot-bot dipole: F_dipole = 67,973 pN = 645x F_GRAD at 5um spacing
  Bots chain at capillary entrances (cap_capacity=3)
  Chain model added (April 14) -- first-order, not full Stokeslet chain

---

## PPO ARCHITECTURE -- COMPLETE DIAGNOSIS

### Files
- ppo_v3_1442.pth -- 23D state, 6 actions, reward=1442, fake randint kills, 80% selectivity
- ppo_v4_best.pth -- real simulate_interstitial kills, 0% kills in deployment (mismatch)
- ppo_coil_best.pth -- current deployed (= ppo_v4_best.pth, broken)

### The disconnect: training vs deployment

IN TRAINING (retrain_coil_final.py):
  if action == 1 (ENTER):
      if rng.random() < p_entry:
          kills, h_kills = simulate_interstitial(...)  # directly gets kills
          reward += kills * 15

IN DEPLOYMENT (ppo_integration.py -> sim_engine.py):
  if action == 1 (ENTER):
      steer_bias = 1.0   # just a lateral force bias, NOT an entry
      bot.gradient += 0.05

  # Separately at branch points:
  enter = ppo_decide_entry(bot, ...)
  # ppo_decide_entry reads _last_ppo_action == 1
  # PPO v4 with -80 penalty NEVER picks action=1 -> enter = False always -> 0 kills

### The fix (TASK 1 for Codex)

Fix A -- ppo_integration.py ppo_decide_entry():
  Replace action lookup with gradient/frequency-based entry probability:
  def ppo_decide_entry(bot, stiffness, velocity, cap_proximity, n_nearby, time_remaining, rng):
      gradient = getattr(bot, 'gradient', 0.5)
      frequency = getattr(bot, 'frequency', 25.0)
      p_entry = 0.03 * (1 + gradient * 3) * (frequency / 25.0)
      if bot.evidence < 0.15:
          p_entry *= 0.1
      return rng.random() < min(0.7, p_entry)

Fix B -- retrain_coil_final.py RealArteryEnv:
  Add class-level VoxelGrid cache:
    if not hasattr(RealArteryEnv, '_vg'):
        from tumor import VoxelTumorGrid
        RealArteryEnv._vg = VoxelTumorGrid(center_3d=[0.007982,-0.059003,0.009018], radius=0.006, seed=0)
  Replace randint kills (lines ~155-163) with:
    import random as _r
    _rng = _r.Random(self.rng.randint(0,99999))
    bot_pos = [0.007982 + self.rng.gauss(0,0.001),
               -0.059003 + self.rng.gauss(0,0.001),
               0.009018 + self.rng.gauss(0,0.001)]
    from interstitial import InterstitialSpace, simulate_interstitial
    from constants import F_GRAD_0
    space = InterstitialSpace.from_voxel_grid(
        RealArteryEnv._vg, bot_pos, 12000.0, _rng, max_time=20.0)
    ir = simulate_interstitial(space, _rng, dwell_time=25.0, bot_speed_um_s=1.5,
        f_grad=F_GRAD_0, guidance='evidence',
        fatigue_thresh_cancer=4725.0, fatigue_thresh_healthy=27500.0)
    kills, h_kills = ir['cancer_kills'], ir['healthy_kills']
  Change penalties:
    Healthy entry: reward -= 80 + h_kills * 80  (was -15)
    Selectivity bonus: reward += (sel**2) * 300  (was sel*50)
    p_entry: 0.03 * (1 + self.gradient * 3) * (self.frequency / 25.0)  (was 0.03*(1+gradient))

Fix C -- Retrain 500 epochs, n_envs=8, save ppo_v5_best.pth

Fix D -- Test:
  KMP_DUPLICATE_LIB_OK=TRUE python3 -c "
  from sim_engine import SimConfig, run_trial; import statistics
  results=[run_trial(SimConfig(n_heroes=1,seed=s,dt=2e-3,max_time=1200.0,
      use_immune=True,use_ai=True,guidance='ppo',
      save_trajectory=False,centerline_csv='centerline_blender_FULL.csv'))[0].summary()
      for s in [42,100,200,300,400]]
  ck=[r['cancer_kills'] for r in results]; hk=[r['healthy_kills'] for r in results]
  tc,th=sum(ck),sum(hk)
  print(f'PPO v5: {tc/5:.1f}c +/-{statistics.stdev(ck):.1f}  sel={tc/(tc+max(th,1))*100:.1f}%')
  " 2>&1 | grep "PPO"
  Target: >10c avg, >92% selectivity

---

## REMAINING PHYSICS WORK (priority order)

### P1: Membrane tension kill model (HIGH PRIORITY)
Replace fatigue model in interstitial.py with mN/m tension model.
See equations above. Implementation:
  In InterstitialCell dataclass: add sigma_membrane: float = 0.0
  In simulate_interstitial(), initialize: cell.sigma_membrane = 0.07e-3 if cancer else 0.25e-3
  Per contact (replace fatigue block):
    a_m = math.sqrt(R_star * overlap) * 1e-9  # contact radius in meters
    delta_sigma = (f_grad * DLC_AMPLIFICATION) / (2 * math.pi * a_m)
    cell.sigma_membrane += delta_sigma
    sigma_rupture = 1.5e-3 if cancer else 3.8e-3
    if cell.sigma_membrane >= sigma_rupture:
        cell.alive = False; kills += 1
Expected: cancer kills ~5-15, healthy 0, selectivity >90%

### P2: ECM step-out frequency check (RESOLVED -- feasible)
Standalone derivation completed in ecm_stepout_derivation.py.
Correct model is helical rotational drag in RFT,
  C_rot = (C_N*sin^2(alpha) + C_T*cos^2(alpha)) * R^2 * L
not the monolith cylinder-rotation approximation and not the translational
propulsion-coupling term. Result:
  ECM_STEPOUT_FREQ_HZ ≈ 308 Hz
  Operating frequency = 25 Hz = ~8.1% of step-out
  Verdict: interstitial mechanism is physically feasible; bot is nowhere near stall
Important nuance:
  Purely viscous synchronized RFT makes propulsion speed viscosity-independent
  because thrust and drag both scale with eta.
  Therefore ECM speed is NOT set by viscosity alone.
  True ECM speed limiter is pore confinement + fiber contact, so:
    ECM_BOT_SPEED_MS = 95.4e-6 m/s  # synchronized upper bound
    ECM_SPEED_LOWER_BOUND_MS = 1.5e-6 m/s  # conservative asserted lower bound
Do NOT wire the upper bound into interstitial traversal yet; doing so changes kill
counts and needs a dedicated porous-media derivation first.

### P3: TAU_Y sensitivity (MEDIUM -- paper requirement)
Run 10-seed with TAU_Y = 14e-3 (published value, vs current 4e-3)
Compare kills, selectivity, cap entries
Report both in paper -- this is the single largest uncertainty

### P4: ECM pore filter (MEDIUM)
Add to from_voxel_grid() or simulate_interstitial():
  pore_size_um = 3.0  # um (sarcoma ECM, conservative estimate)
  if 2 * BOT_R_UM > pore_size_um:
      # Bot must physically displace fibers -- increases ECM resistance
      speed_factor = (pore_size_um / (2 * BOT_R_UM)) ** 2  # Darcy scaling
      bot_speed_um_s *= speed_factor
  If pore_size > 2*BOT_R: bot slips through, no resistance

### P5: Spatial cancer density gradient (MEDIUM)
In from_voxel_grid() or VoxelTumorGrid:
  Cancer fraction should decrease with distance from vessel exit:
  0-5um: 85% cancer (pericyte layer, high cancer density near supply)
  5-15um: 70% cancer (viable zone core)
  15-20um: 50% cancer
  Beyond 20um: 30% (not reached in current 20um zone model)

### P6: Channel formation memory (LOW -- swarm optimization)
After each bot traverses a capillary, ECM resistance in that channel decreases 15-30%.
Implement as ChannelField similar to DAMPField in immune.py.
Subsequent bots in same capillary move faster and contact more cells.

### P7: Hellums nonlinear platelet (LOW -- paper only)
Correct criterion: tau^2.416 * t^0.785 = 3500 (Hellums 1972)
At tau=0.41 Pa: t_critical = (3500/0.41^2.416)^(1/0.785) >> 1200s -> SAFE
Report this instead of the linear model result D=49.

### P8: Porous-media ECM mobility (HIGH -- future physics upgrade)
Replace fixed interstitial speed with a pore-confinement/fiber-contact mobility law.
Inputs should include pore size, fiber volume fraction, and steric obstruction so
ECM traversal speed is derived rather than asserted.

### P9: Local OBJ curvature Hertz contact (MEDIUM)
Load exported_models/CancerCell_Template_1.obj and HealthyCell_Template_1.obj with
trimesh, compute local principal curvature at contact, and use local radii in Hertz
instead of global spherical-equivalent R_eff.

### P10: Dijkstra capillary-exit orientation (MEDIUM)
Use the gitignored dijkstra_*.csv branch paths to assign exit tangent and wall normal
when a bot enters a capillary, so interstitial launch direction is anatomical rather
than isotropic.

### P11: ECM directional disorder and collision noise (MEDIUM)
Add collagen-alignment-dependent steering noise, steric hindrance, and local heading
persistence so interstitial navigation is not purely nearest-target deterministic.

### P12: Uncertainty propagation for paper results (MEDIUM)
Propagate uncertainty in ECM rheology, DLC amplification, local curvature, and cell
mechanics into kill-rate/selectivity confidence intervals rather than reporting only
single best-estimate trajectories.

---

## TASK LIST FOR CODEX

### TASK 1 -- Fix PPO (ppo_integration.py + retrain_coil_final.py)
Apply fixes A+B+C+D from PPO section above.
Success: use_ai=True gives >10c avg, >92% selectivity, 2+ cap entries

### TASK 2 -- Membrane tension kill model (interstitial.py)
Replace fatigue in simulate_interstitial with sigma_membrane model.
Keep navigation, boundary, trajectory logic identical.
Success: 5-seed cancer kills 5-20, selectivity >90%, 0 healthy kills

### TASK 3 -- ECM step-out and speed derivation (constants.py + interstitial.py)
Standalone script first: compute omega_step, ECM_BOT_SPEED_MS.
Report step-out verdict (safe or stall). Add constants. Replace hardcoded 1.5e-6.
Success: constants.py has ECM_BOT_SPEED_MS with derivation comment, interstitial uses it

### TASK 4 -- Hero trajectory export (sim_engine.py)
Run seed=42 with save_trajectory=True.
Export hero_trajectory_seed42.csv: columns t_s, x_m, y_m, z_m, state
Success: file exists, has bot positions from artery to capillary to interstitial

### TASK 5 -- Sensitivity analysis (sensitivity_analysis.py)
6 params x 3 values x 10 seeds = 180 runs. Save sensitivity_results.json.
Parameters:
  DLC_AMPLIFICATION: [5.0, 7.5, 10.0]
  E_CANCER: [1000.0, 1500.0, 2500.0]
  TUMOR_STIFFNESS: [8000.0, 12000.0, 20000.0]
  HEALTHY_STIFFNESS: [3000.0, 5000.0, 8000.0]
  TAU_Y: [4e-3, 14e-3]
  bot_speed_um_s: [1.0, 1.5, 3.0]
Success: sensitivity_results.json with mean/std/sel per parameter value

### TASK 6 -- Swarm entry fix (sim_engine.py run_swarm_fast)
Add evidence accumulation to swarm bots (same rate as hero: 0.08/s in tumor zone).
Use evidence >= EVIDENCE_THRESHOLD * steer_factor for entry decision.
Run 1K swarm first, then 20K.
Success: 20K swarm shows >1 cap entry per bot on average, cancer kills > 0

### TASK 7 -- Live demo (live_trial.py)
Test: python3 live_trial.py -- should start Flask server at localhost:5000.
If broken: fix imports, add time-scaling (1x, 10x, 60x), verify WebSocket/SSE works.
Success: browser shows real-time bot position updating, kill counter incrementing

---

## KEY CONSTANTS (NEVER CHANGE without reading constants.py)

BOT_R = 1.5e-6          # m helix radius
BOT_LENGTH = 20e-6      # m
BOT_PITCH = 5e-6        # m
WIRE_R = 0.5e-6         # m
MAG_MOM = 1.19e-11      # A*m^2 (derived)
B_FIELD = 5e-3          # T
FREQ = 25.0             # Hz
GRAD_B = 8.875          # T/m
F_GRAD_0 = 1.054e-10    # N (105.4 pN, derived)
V_PROP_WALL_FULL = 95.4e-6  # m/s (derived from RFT)
E_DLC = 170e9           # Pa
DLC_AMPLIFICATION = 7.5 # (Persson 2023)
E_CANCER = 1500         # Pa (Cross 2007)
E_HEALTHY = 8000        # Pa (Discher 2005)
CANCER_CELL_R_EFF = 7.95e-6  # m (from OBJ mesh)
HEALTHY_CELL_R_EFF = 5.55e-6 # m (from OBJ mesh)
FATIGUE_THRESH_CANCER = 4725.0   # Pa*s (~8 contacts)
FATIGUE_THRESH_HEALTHY = 27500.0 # Pa*s (~22 contacts)
tumor_3d_center = [0.007982, -0.059003, 0.009018]  # m (from Blender TumorCell_0000)
tumor_radius = 0.006     # m (6mm)
viable_zone_depth = 3e-3 # m (3mm from artery wall)
TAU_Y = 4e-3             # Pa*s Casson (sensitivity: also 14e-3)

---

## BUGS FIXED -- NEVER REINTRODUCE

1. contact_time was 2*cell_radius/speed (10.67s, 22x too long)
   FIXED to 2*a/speed (0.49s) in interstitial.py
   a = sqrt(R_star * overlap) -- already computed 4 lines above the contact_time line

2. record_lysis hardcoded count=1
   FIXED to _ir['cancer_kills'] in sim_engine.py line ~557

3. Swarm kill used 3e-6/spd for contact time
   FIXED to _a_contact/speed using Hertz radius in sim_engine.py line ~1107

4. _np. references (numpy imported as _np inside the hero loop)
   FIXED all to np. in sim_engine.py

5. VoxelGrid rebuilt per seed (48MB per rebuild)
   FIXED: cached at run_trial._voxel_grid (build once, reuse all seeds)

6. Bot at tumor margin (_cap_depth = dist*0.9 = margin, 5% cancer)
   FIXED to min(3mm, dist*0.5) = viable zone, 70% cancer in sim_engine.py

7. try/except/pass blocks silently hiding errors
   NEVER add bare except: pass -- always at minimum except Exception as e: print(f"ERROR: {e}")

---

## HONEST LIMITATIONS (paper must state all of these)

1. Single ulnar artery geometry -- not tested at other vascular locations
2. Single tumor position (s=50mm) -- not swept over anatomical variation
3. DLC 100nm asperity: speculative geometry, bounded by published 5-10x
4. Healthy lysis threshold 27.5 kPa*s: phenomenological, no published source
5. EMF sensing: 5 picoTesla/bot at 15mm -- below current commercial sensors (1 nT)
6. Membrane rupture tension for sarcoma cells: not directly measured, estimated from fibroblasts
7. ECM speed 1.5 um/s: asserted, not derived from force balance (Task 3 fixes)
8. Casson TAU_Y = 4 mPa*s: published value is 14 mPa*s, sensitivity required
9. Bot-bot dipole chaining: first-order model, not full chain-of-spheres Stokeslet
10. No experimental validation -- computational study only
11. ~150 vessel bifurcations untraced in Blender mesh (connected object limitation)
12. PPO trained on simplified env -- not validated against full sim physics
13. Single tumor type (sarcoma) -- other cancers have different ECM properties
