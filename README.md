# ANLS — Autonomous Nanoscale Lysis Swarm

A physics-based computational simulation of **20,000 magnetically-actuated helical microbots** that navigate the human ulnar artery under surgical occlusion to selectively, mechanically lyse a 1.2 cm forearm sarcoma — without drugs, heat, or radiation.

> **Status:** Computational study. GSDSEF 2026, 2nd place. Every physical constant is derived from first principles, verified in Wolfram, and cited to peer-reviewed literature. This is not an experimentally validated medical device.

---

![Benchmark: reinforcement learning controller vs heuristic baseline](docs/img/benchmark.png)

## What It Does

Each microbot is a 20 µm × 3 µm helix (IP-Dip core / Ni₈₀Fe₂₀ magnetic shell / diamond-like-carbon contact surface / zwitterionic stealth coating). A rotating magnetic field from a Helmholtz coil drives propulsion; a field gradient pins bots to the vessel wall. The swarm:

1. **Injects** at a microcatheter tip (5 mm into the ulnar artery).
2. **Drifts** downstream under surgically-occluded flow (3.07 mm/s) while a PPO-controlled coil keeps bots wall-adherent.
3. **Senses** elevated peri-tumoral wall stiffness via swarm back-EMF phase lag (15.9° healthy → 30.0° tumor).
4. **Enters** tumor-feeding arterioles once Bayesian evidence crosses threshold.
5. **Lyses** cancer cells in the perivascular space through cumulative DLC nano-asperity contact stress — cancer membranes rupture in ~5 contacts, healthy in ~7.

The selectivity comes from **evidence-gated geometric targeting** (only tumor-feeding capillaries are entered) reinforced by the softer-cancer-cell contact-mechanics window.

---

## Key Results

Locked benchmark — 1,000 bots, 300 s, three seeds. The deployed controller is
**PPO v3**, which navigates using only the back-EMF phase lag a real Helmholtz-coil
sensor could measure (no idealized stiffness readout):

| Controller | Avg cancer kills | Selectivity | Sensing |
|------------|------------------|-------------|---------|
| Heuristic (evidence gate only) | 5,399 | 98.4 % | — |
| **PPO v3 (deployed)** | **6,579** | **98.5 %** | back-EMF phase lag (realistic) |
| PPO v2 (upper bound) | 7,978 | 98.3 % | direct wall stiffness (idealized) |

PPO v3 improves on the heuristic by **+22 %** at the best selectivity, using only
physically-measurable signals. PPO v2's higher count is reported as a perfect-information
upper bound. Per-seed v3: 6,757 / 6,720 / 6,259 cancer kills.

Extrapolated full treatment (20,000 bots / 1,200 s): **~130,000 cancer cells per session
at ≈98.5 % selectivity** — a conservative, single-pass figure (no recirculation modeled).

---

## The Physics (all Wolfram-verified)

| Quantity | Value | Source |
|----------|-------|--------|
| Wall propulsion `V_PROP_WALL` | 95.4 µm/s (free), up to 278 µm/s near wall (plasma layer) | Resistive Force Theory, Rodenborn 2013 PNAS |
| Surgical-occlusion flow | 3.07 mm/s (ΔP = 13.33 Pa) | Hagen–Poiseuille |
| Membrane tension / contact (w/ DLC 7.5×) | 0.342 mN/m cancer, 0.610 mN/m healthy | Hertz contact + Persson 2023 |
| Contacts to rupture | 5 cancer / 7 healthy | σ_rupture 1.5 / 3.83 mN/m |
| Cancer cell modulus | 1,500 Pa | Cross 2007 Nat. Nanotech. |
| Healthy cell modulus | 8,000 Pa | Discher 2005 Science |
| Aggregate swarm EMF @ 15 mm | 14.5 nT (above 1 nT fluxgate floor) | Magnetic dipole |
| Tumor | 1.2 cm sarcoma, 12 kPa ECM | Paszek 2005 |

---

## Repository Structure

```
.
├── README.md
├── data/                  Geometry, configs, bundled vessel paths
│   ├── paths.zip          1,347 Skeletor/Dijkstra vessel-path CSVs (unzip locally if needed)
│   ├── *.json             Cell physics, zone boundaries, fenestration model
│   └── *.csv              Vessel radii, branch maps
├── docs/                  Audit notes, sensitivity results, derivations
│
│  ── Core simulation (flat package — run from repo root) ──
├── sim_engine.py          Main engine: run_swarm_fast() is the benchmark
├── constants.py           All physical constants, cited
├── forces.py              Force library (Hertz, DLC, RFT, drag, Womersley)
├── interstitial.py        Perivascular kill model (sigma-membrane rupture)
├── tumor.py               Tumor geometry + 120³ voxel cell grid
├── bot.py                 Hero-bot state machine
├── blood.py               Blood flow / viscosity model
├── immune.py              Macrophage / TAM / DAMP model
├── traffic.py             Per-capillary occupancy manager
├── artery.py              Centerline geometry + 3D coordinate transforms
├── emf_environment.py     Back-EMF sensing model
├── ai_models.py           PPO / CNN / U-Net network definitions
├── ppo_integration.py     PPO coil-control deployment
│
│  ── Training (run from repo root) ──
├── train_ppo_v3.py        Current: 9D EMF-sensing PPO, real-physics reward
├── train_ppo_v2.py        Deployed weights (ppo_v2_best.pth)
├── *.pth                  Trained weights
│
│  ── Blender visualization ──
├── blender_anls_visualization.py   Geometry verification scene
└── blender_*.py                    Particle / trajectory / mesh scripts
```

---

## Running It

Requires the `chrono_env` conda environment (Python 3, NumPy, PyTorch).

**Sanity benchmark** (≈30 s, expect ~1,600 cancer kills at >98 % selectivity, PPO v3):

```bash
env -u PYTHONPATH python -c "
from sim_engine import SimConfig, run_swarm_fast
res = run_swarm_fast(SimConfig(n_heroes=0, seed=42, dt=2e-3, max_time=200.0,
    use_immune=True, use_ai=True, n_swarm=500,
    centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050))
print(f'{res.swarm_cancer_kills}c / {res.swarm_healthy_kills}h')
"
```

> Note: after the catheter-spawn fix, bots take ~30 s to reach the tumor zone — runs shorter than ~120 s show 0 kills by design.

**Blender geometry check:**

```bash
blender --background --python blender_anls_visualization.py
```

---

## Known Limitations (honest)

- **σ_rupture_cancer = 1.5 mN/m is estimated**, not measured for sarcoma. At the modulus-ratio value (2.2 mN/m) the contact-mechanics selectivity collapses to ~1× — the 98 % system selectivity then rests entirely on geometric gating.
- **Single-artery model.** Real sarcomas have 3–5 feeders; only the ulnar artery is simulated.
- **Single-pass.** No venous recirculation; bots exit and are not re-modeled.
- **Immune response** is disabled in the 300 s benchmark (onset = 300 s); relevant only for full-length runs.
- **EMF sensing** models the phase-lag transduction (stiffness → back-EMF phase) but
  not yet the full back-EMF → CNN tissue-classifier chain.
- No experimental / in-vivo validation.

---

## Roadmap to Live Demo

1. Full Blender mesh + Dijkstra 3D capillary navigation (523 real vessel paths).
2. Wire the full back-EMF → CNN tissue-classifier → evidence chain.
3. Bot recirculation and a faster intelligent macrophage model.
4. Real-time playback for the live demonstration.

---

*Built with rigorous, no-shortcut physics. Constants change only with a Wolfram derivation, a citation, and a reason.*
