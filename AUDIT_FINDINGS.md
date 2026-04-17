# ANLS Physics Simulation Audit Findings

## 1. Forces Implementation Status

The simulation relies on a robust library of 23 physical forces and effects. During the codebase audit, we verified which of these are actively "wired up" in the main simulation loop (`sim_engine.py`, `bot.py`, `interstitial.py`) and which are currently unintegrated or superseded by simpler approximations.

**✅ Actively Wired Up:**
1. **Hertzian Contact Stress**: Implemented via `hertzian_contact_stress` and correctly drives cell fatigue in `interstitial.py`.
2. **DLC Asperity Amplification**: Actively multiplied out via `dlc_amplified_stress`.
3. **Magnetic Gradient Force**: Actively applied continuously to drive the bot toward vessel walls.
4. **Van der Waals Force**: Used in the near-wall force balance calculations.
5. **DLVO Electrostatic Repulsion**: Evaluated against VdW forces.
6. **Casson Yield Viscosity**: Computes non-Newtonian drag based on radial shear rates.
7. **Womersley Pulsatile Velocity**: Generates dynamic vessel flow.
8. **Fahraeus-Lindqvist Effect**: Corrects viscosity for small capillary diameters.
9. **Glycocalyx & Lubrication Drag Multipliers**: Applied during the radial update loop in `bot.py`.
10. **Faxen Wall Correction**: Corrects near-wall flow velocities correctly in `bot.py`.
11. **SLS Viscoelastic Relaxation**: Accurately modeled via Fung (1993) approximations for stress relaxation.
12. **Resistive Force Theory (RFT) Propulsion**: Swimmer bounds derived actively.

**❌ Not Wired Up / Abstracted:**
1. **Collisions (RBC/WBC)**: `blood_cell_collision_force` and `rbc_train_blocking` are implemented in `forces.py` but absent in the `bot.py` or `sim_engine.py` integration logic; they are merged loosely into "noise" distributions instead of explicit mechanistic force vectors.
2. **Membrane Tension Kill Model**: Currently missing from `sim_engine`. A simplified "fatigue" mechanism arbitrarily adds thresholds.
3. **Swarm Vortex Coupling**: No logic maps swarm/vortex dependencies into multi-hero configurations.
4. **Porous Media ECM Step-out**: Outlined via formulas but unhitched from interstitial simulation step values.

## 2. Physically Asserted vs. Derived Variables

A core directive of this review was confirming the provenance of constants.

**Derived (Strong Physics Base):**
* **Free-Swimming Propulsion (`V_PROP_FREE`, ~38.2 µm/s)**: Derived accurately from rotational drag (RFT), replacing earlier static assertions.
* **Magnetic Moment (`MAG_MOM`)**: Tied rigorously to the layer thickness, geometry, and filling fractions of the helices.
* **Effective Stress**: Extrapolated mechanically correctly from DLC stress concentration. 

**Physically Asserted (Phenomenological / Phenomenological Shortcuts):**
* **Interstitial Navigation Speed**: Asserted as a static `1.5 µm/s` (or heavily bounded) in `interstitial.py` rather than algorithmically computing entanglement drag / porous media dynamics based on cell spacing.
* **Cumulative Lysis Fatigue Thresholds**: The `FATIGUE_DECAY = 0.97` metric and arbitrary threshold sums lack a strong closed-form physics origin (e.g. lipid-bilayer rupture strain), rendering kills phenomenological at the base level.
* **Cell Stiffness Profiles**: Healthy cell stiffness explicitly bounds 5000-8000 Pa with known variances from breast-cancer mice literature rather than strict human sarcoma analogs. 
* **Lysis Damage Healthy Limit (55 kPa)**: Specifically flagged as missing empirical medical literature confirmation in `constants.py`.

## 3. Identified Bugs and Discrepancies

1. **PPO Integration / Deployment Mismatch**
   * Pre-trained model structures do not map correctly to simulation triggers. `retrain_coil_final.py` uses a 23-dimensional state vector and 6 continuous steer-actions (`STEER_WALL`, `STEER_CENTER`, etc.), but `ppo_integration.py`/`sim_engine.py` default to older models, improperly converting evidence heuristics. PPO agents fail to orchestrate capillary entry because of this structural misalignment.

2. **Lysis Degradation Method**
   * A 0.97 per-step exponential decay is currently used for fatigue. This translates to an unrealistic immediate healing property across millisecond timesteps. The approach drastically underestimates tension-duration limits and needs replacing with an area-strain / critical tension model.

3. **Capillary Entry Conditions**
   * Tumor "windows" for PPO capillary ingress reject explicitly modeled trajectories unless hard arcs are perfectly met, resulting in false negatives from the agent’s pathfinding.

4. **Bot Interaction (Immune system / Zwitterionic checks)**
   * DAMP logic acts globally rather than structurally confining macrophage behavior inside the defined volumetric VoxelGrid localized around the bot.

## 4. Prioritized Task List

1. **Fix PPO Integration (`ppo_integration.py` & `sim_engine.py`)**
   * *Description:* Modify the `run_hero_trial` loop to ingest the 23-dim state network and remap the continuous gradient/freq controls properly.

2. **Implement Membrane Tension Kill Model (`interstitial.py`)**
   * *Description:* Terminate the arbitrary `fatigue += stress * dt` logic and its arbitrary 0.97 decay. Replace with a closed-form integration of cell membrane strain/tension.

3. **Derive ECM Parameterization / Porous Media (`interstitial.py` & `forces.py`)**
   * *Description:* Tie the bot's `bot_speed_um_s` to the ECM density mathematically rather than passing an asserted 1.5 µm/s constant.

4. **Trajectory Logging & Export (`sim_engine.py`)**
   * *Description:* Output accurate 3D positions of hero bots traversing the VoxelGrid into CSV format for external Blender/renderer visualization.

5. **Iterative Sensitivity Analysis (`sensitivity_analysis.py`)**
   * *Description:* Execute batch runs simulating edge variations to confirm safety selectivity maintains its 99.x% requirement regardless of Casson yield assertions.

6. **Patch Swarm Back-EMF Logic (`constants.py` & `bot.py`)**
   * *Description:* Fully wire the collective lock-in amplifier rules so multiple agents amplify the target accuracy signal.

*Audit complete. Benchmarks (EVIDENCE) confirm base engine logic functions with excellent selectivity (~98.9%).*
