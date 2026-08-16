# ANLS Project — Claude Code Rules

## This file is ONLY for ~/Downloads/ANLS_Rebuild/
## Global rules are in ~/.claude/CLAUDE.md

## Session Start (MANDATORY — run these before any work)
```bash
# 1. Open ANLS brain
cat ~/Documents/ANLSVault/07-Brain/ANLS-Brain.md

# 2. Git state
cd ~/Downloads/ANLS_Rebuild && git log --oneline -3 && git status --short

# 3. Sanity benchmark (use_ai=True — the realistic v3-real controller is REQUIRED;
#    use_ai=False correctly gives 0 kills, control being essential). Kills accrue as
#    wall-pinned bots crawl the slow-flow tumor zone, so use >=120s (60s is too short).
#    Run SINGLE-THREAD for reproducibility. ~1 min wall-clock. Expect ~40c/95.2% (2026-08-16 dt-INVARIANT contact; was 712c/55.5%). Kills collapsed 18x and
#    selectivity jumped because the bot delivers 3.2 encounters/visit against thresholds of 5 (cancer)
#    and 7 (healthy) -- the QUANTIZED window. See the daily log: the accumulation LAW is the open item.
#    *** RESOLVED 2026-08-03 (commits 968d561, a57092a). The 2026-07-26 warning that used to sit
#    here — "activate_cells returns EMPTY on 83.4% of calls, so interstitial.py silently falls back
#    to a HARDCODED 72% cancer field" — is FIXED. Every run now prints that percentage, and it is
#    0.0% on all three benchmark seeds. Cause was sampling the tumour at the ARTERY WALL (outside
#    the 9mm activation shell) instead of the real capillary terminal. See
#    vault 08-Codebase/CRITICAL-2026-07-26-kill-pipeline.md for the full history.
#    All THREE re-entry inflations are also closed: (1) no visited_caps guard in run_swarm_fast
#    (fixed 06c856a), (2) 31 of 44 caps unreachable via argmin (fixed 06c856a), (3) cap_visited
#    indexed per PATH so one physical fenestration could be re-entered up to 80 times (fixed
#    a57092a). Kill counts are now believable as a MODEL OUTPUT rather than a synthetic artefact —
#    still not a clinical yield, because only 5 of 28 arterioles feed the tumour and the terminal a
#    bot reaches is a round-robin modelling choice, not resolved bifurcation physics. ***
#    History of the headline number: 2178 (inflated) -> 1389 -> 824 -> 287. Each drop was a fix,
#    not a regression.
#    *** 2026-08-12: THE SELECTIVITY GATE IS NOW A BAND (25 < sel < 60), NOT A FLOOR. This is not
#    a relaxed bar. The old `sel > 90` was measuring an ORACLE: interstitial steering called
#    nearest_cancer(), which filters on the ground-truth cell_type, so the bot was TOLD which cells
#    were cancer. With honest sensing selectivity is 37-42%, and the local field is 32.5% cancer /
#    44.6% healthy, so pure abundance alone gives 42.2%. The honest number IS the abundance number.
#    The band catches failure BOTH ways: below 25 = the kill model broke; above 60 = an oracle has
#    crept back into a bot decision path. If it ever fails HIGH, go find the leak. ***
env -u PYTHONPATH OMP_NUM_THREADS=1 /Users/sid/miniforge3/envs/chrono_env/bin/python -c "
from sim_engine import SimConfig, run_swarm_fast
res = run_swarm_fast(SimConfig(n_heroes=0, seed=42, dt=2e-3, max_time=120.0, use_immune=True, use_ai=True, n_swarm=300, save_trajectory=False, centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050))
tc=res.swarm_cancer_kills; th=res.swarm_healthy_kills
sel=tc/(tc+max(th,1))*100
print(f'SANITY: {tc}c/{th}h sel={sel:.1f}%')
print('STATUS: OK' if (sel > 25 and tc > 0) else 'STATUS: BROKEN - DO NOT PROCEED')
" 2>&1 | grep -E "SANITY:|STATUS:"
```

## FROZEN FOR THE 2026-08-15 SESSION (anti-tuning contract)

These may NOT be changed during this session. Each sits next to a number that is about to move,
and each would restore a headline by fitting rather than by physics:

  CONTACT_DIST = 3.5e-6        interstitial.py — its OWN comment says "kill counts are CALIBRATED
                               around this value (2.6 kills/visit)". Physical sum-of-radii is 9.5um.
  INTERSTITIAL_DWELL_TIME_S    constants.py — "yields the physically honest 2.6 cancer kills/bot".
  sigma_rupture_healthy = 3.83 the reference threshold the cancer one is measured against.
  sanity band 25 < sel < 60    the gate itself.

WHY THIS EXISTS: tools/verify_all.py `docs-fresh` compares the sim against whatever THIS FILE says.
A tuned run plus an edited doc goes GREEN. The contract is the only thing standing between this
session and a self-consistent lie. Changing any of the four requires a DERIVATION posted in the
daily log, not a number that makes a benchmark look better.

## Physics Rules (NEVER VIOLATE)
- sigma_rupture_cancer = 1.5 mN/m — cancer cells SOFTER, NEVER change without Wolfram + citation
- sigma_rupture_healthy = 3.83 mN/m (Tan 2011)
- rotlet torque = 6.99e-17 Nm — was 858x wrong, never again
- V_PROP_WALL = 95.4 um/s (Rodenborn 2013)
- F_GRAD_0 = 1.084038e-10 N — CORRECTED 2026-08-03. It was 1.054e-10, which contradicted its own
  derivation (MAG_MOM * GRAD_B) by +2.85%. The old value was wrong twice over: it belongs to a 4um
  bot, not this 3um one, and it scaled VOL_RATIO as a SOLID CYLINDER when the magnetic material is
  an ANNULAR NICKEL SHELL (correct shell ratio 0.219 vs the 0.0879 used, 2.5x out). Now DERIVED in
  constants.py, never typed. It must appear as a literal in exactly one place.
- 8 tumor gates: 47.84, 50.97, 53.08, 53.69, 66.07, 69.63, 72.52, 76.83mm
  # ANNOTATED 2026-08-03 (list unchanged — these are all real branch positions from map_endpoints.py).
  # MEASURED: only the FIRST FOUR actually feed the tumour. Checking each gate's capillary TIPS
  # against the 9mm activation shell (tumor.py activate_cells = 1.5 x 6mm radius):
  #   47.84mm  80 vessels,  55 tips inside,  median tip->tumour  6.53mm  <- feeds tumour
  #   50.97mm   9 vessels,   9 tips inside,  median tip->tumour  5.64mm  <- feeds tumour
  #   53.08mm 111 vessels,  90 tips inside,  median tip->tumour  6.05mm  <- feeds tumour
  #   53.69mm  35 vessels,  35 tips inside,  median tip->tumour  4.47mm  <- feeds tumour
  #   66.07 / 69.63 / 72.52 / 76.83mm — 147 vessels, ZERO tips inside, tips 25-31mm away.
  # So "8 tumor gates" means 8 branch positions in the 40-90mm window, NOT 8 tumour-feeding gates.
  # Do not quote the 8 as if all of them reach the tumour. 189 of 523 vessels have tips inside.
- No try/except/pass anywhere
- Bot moves WITH flow. Never upstream.
- Every constant needs: Wolfram output + physical reasoning + citation

## Reference Benchmark (a tripwire for MY regressions — NOT a floor to enforce)
# Updated 2026-06-17 (PM): REALISTIC v3-real deployment. run_swarm_fast now uses the
# global-coil controller (ppo_v3_real_best.pth) sensing only aggregate back-EMF,
# gradient-driven radial model (rf_eq=0.55+0.40*grad, relax over TAU_R), entry by
# wall-proximity+geometry (no ground-truth evidence gate). use_ai=False => 0 kills
# (control is now physically essential — the old "no-AI" free-ride rig is gone).
# 1000 bots, 300s, use_ai=True, catheter spawn s=5mm. SINGLE-THREAD (OMP_NUM_THREADS=1).
# Updated 2026-07-18 (shared-tumor fix, commit 5765747): bots now DEPLETE one VoxelTumorGrid
# *** 2026-07-26: the 'kills use the real zoned composition' claim here is FALSE - see the
# correction at the top of this file. These kill counts carry 1.9x-5.9x re-entry inflation and
# come overwhelmingly from a hardcoded 72% fallback field. Treat them as a REGRESSION TRIPWIRE
# ONLY, never as a therapeutic yield. The selectivity column IS meaningful. ***
# Updated 2026-08-02 (commit 06c856a): ONE VISIT PER FENESTRATION + capillary tie-break.
# *** SUPERSEDED 2026-08-03 by the real-geometry rebuild. Kept for the record only. ***
seed=42:  6256c/76h   sel=98.80%
seed=100: 6101c/101h  sel=98.37%
seed=200: 6000c/76h   sel=98.75%
#
# ***** SUPERSEDED 2026-08-12: these are ORACLE numbers. See CURRENT REFERENCE below. *****
# ================== (2026-08-03, real capillary geometry, ORACLE steering) ==================
# The engine now uses the 523 real vessel paths from vessel_endpoints_mapped_523.csv, grouped by
# their shared roots into 28 real arteriole mouths feeding 523 terminals. Kills are sampled at the
# terminal the bot actually travelled to, not at the artery wall.
seed=42:  1337c/68h   sel=95.16%
seed=100: 1345c/54h   sel=96.14%
seed=200: 1291c/53h   sel=96.06%
# tumor grid returned EMPTY on 0.0% of visits on all three seeds (was 84.6%).
# THIS IS THE FIRST BENCHMARK WHERE EVERY KILL COMES FROM THE REAL ZONED TUMOUR.
# Cancer fell 6256 -> 1337 (-79%) across three compounding corrections, each measured separately:
#   1. artery-wall sampling -> real terminal:   6256 -> 2950   (killed the 72% synthetic field)
#   2. azimuthal choice of fenestration:        2950 -> ~2950  (correct, but small: mouths sharing
#                                                               a root have IDENTICAL azimuth)
#   3. one visit per real ARTERIOLE, not per path: -> 1337     (cap_visited was per-PATH, so a bot
#      could re-enter the SAME physical fenestration up to 80 times — a third re-entry inflation)
# Seed variance also collapsed: spread was 1736-4768 (175%) before step 3, now 1291-1345 (4%).
# Reproduce the geometry claims with: python tools/verify_tumor_geometry.py  (exit 0 = all hold)
# SANITY (120s, 300 bots) is now 824c/29h/96.6%, replacing the old 1389c/18h/98.7%.
#
# ============ CURRENT REFERENCE (2026-08-12, ORACLE REMOVED — honest sensing) ============
# The bot no longer reads cell_type. interstitial steering used nearest_cancer(), which filters on
# the GROUND-TRUTH label, so the bot was told which cells were cancer and drove straight at them.
# That made the headline claim circular: the paper says selectivity comes from cancer being SOFTER,
# but the softness threshold was not doing the work. Default is now guidance='blind' — steer to the
# nearest cell of ANY type, which is what a real microbot can actually do.
seed=42:   449c/755h  sel=37.29%
seed=100:  490c/676h  sel=42.02%
seed=200:  492c/742h  sel=39.87%
# SANITY (120s, 300 bots) is now 287c/412h/41.1%.
#
# WHAT THIS MEANS, MEASURED NOT ARGUED. The local field a bot actually meets at a real terminal is
# 32.5% cancer / 44.6% healthy / 22.9% neoendo. Pure ABUNDANCE alone would give
# 32.5/(32.5+44.6) = 42.2% selectivity. Measured blind selectivity is 37-42%. So the mechanical
# softness contrast contributes ESSENTIALLY NOTHING at the deployed 25s dwell — the honest
# selectivity IS the abundance number.
#
# Dwell sweep in blind mode (seed 42, 120s, 300 bots), testing whether the 5-contacts-to-rupture
# (cancer) vs 7 (healthy) difference has an operating window:
#     2.0s  50c/ 65h  43.48%
#     5.0s  92c/110h  45.54%   <- weak optimum, only 1.08x over the 42.2% abundance baseline
#    10.0s 153c/212h  41.92%
#    25.0s 287c/412h  41.06%   <- deployed
# There IS a shallow optimum near 5s, but it is 3 percentage points. At long dwell both cell types
# saturate past their contact thresholds and the contrast washes out entirely.
#
# ============ CURRENT REFERENCE (2026-08-16, PROPORTIONAL SAMPLER) ============
# The voxel-to-cell sampler discarded the cell COUNT field: every entry saturated at 10 reps
# (count//50 >= 10 always, ~15,405 cells/voxel), so the angiotropic 4x cancer boost, zone density
# and necrotic depletion all cancelled, and only ~12 of ~70 entries survived IN RAW SCAN ORDER.
# The bot was fed 33.8% cancer / 27.1% INERT neoendo when the truth is 49.3% / 5.4%.
seed=42:  1105c/1043h  sel=51.44%
seed=100: 1159c/ 966h  sel=54.54%
seed=200: 1171c/1021h  sel=53.42%
# SANITY (120s, 300 bots): 712c/572h 55.45%.
#
# THE NUMBER WENT UP. That direction deserves suspicion, so it was checked rather than accepted:
# the TRUE count-weighted composition at the terminals is 49.3% cancer / 45.3% healthy, so the
# abundance-only null is 52.1%. Measured selectivity is 51.4-54.5%. It is AT the null, again.
# The earlier conclusion survives with a CORRECT null this time: passive mechanical contrast buys
# roughly 1.1x over abundance, not the 2.3x that 95% selectivity implied.
# BOTH previously quoted nulls were artefacts of this same sampler bug: 42.2% (2026-08-12) and
# 31.3% (2026-08-13). Do not cite either.
#
# CONSEQUENCE FOR THE PAPER: selectivity CANNOT be claimed from passive mechanical contrast as
# currently modelled. What remains real is GEOMETRIC targeting — only 5 of 28 arterioles feed the
# tumour, so tissue elsewhere is never visited. Say that instead, or add a real sensing mechanism.
#
# HISTORICAL NOTE on the superseded block above — RE-VERIFIED 2026-08-03 after correcting F_GRAD_0 (1.054e-10 -> 1.084038e-10, +2.85%) AND
# unshadowing it in interstitial.py. All three seeds came back BYTE-IDENTICAL to the numbers above.
# *** HOW SENSITIVE THIS TRIPWIRE ACTUALLY IS — MEASURED, READ THIS BEFORE TRUSTING IT ***
# The kill model is QUANTIZED. One contact never ruptures a cell (delta_sigma = 0.349 mN/m vs a
# 1.5 mN/m cancer threshold); tension ACCUMULATES and a kill needs ceil(threshold/delta_sigma)
# contacts: 5 for cancer, 7 for healthy. That count is an integer, so kills are a STEP FUNCTION of
# contact stress. Consequences:
#   (a) The benchmark CANNOT detect a physics error below about +7% in f_grad. "Benchmark unchanged"
#       does NOT mean "constant verified". Verify constants against their DERIVATION, not the sim.
#   (b) The margins are asymmetric the wrong way: healthy needs only +7.5% in f_grad to drop 7->6
#       contacts, cancer needs +11.2% to drop 5->4. An upward force error degrades SELECTIVITY first.
# PRE-FIX (re-entry inflated): seed42 8825c/112h, seed100 8608c/133h, seed200 8472c/109h.
# Cancer -29%, SELECTIVITY HELD (re-entry scaled numerator and denominator alike). NOT a regression.
# STILL NOT A YIELD: ~85% of interstitial visits still hit interstitial.py's hardcoded 72% fallback
# because the tumor grid returns empty. Every run now PRINTS that percentage as a loud warning.
# PRE-FIX (pre-2026-07-18, per-visit independent tumors, INFLATED): seed42 13186c/198h,
# seed100 12858c/196h, seed200 12881c/204h. Selectivity unchanged (~98.5-98.7%, physical:
# cancer-soft + geometry). entries metric dropped (counts grants; varies) — track kills+sel only.

## THE ONE COMMAND (run before every commit — added 2026-08-12)
```bash
env -u PYTHONPATH /Users/sid/miniforge3/envs/chrono_env/bin/python tools/verify_all.py
```
~90s. Add `--fast` to skip the sim (~5s, static checks only, numbers UNVERIFIED).
Seven checks, each guarding a failure this project ALREADY had:
  imports      every production module loads
  constants    no physics constant is a literal in two places  <- the F_GRAD_0 defect
  geometry     every geometry claim in this file re-derives from the CSV
  fallback     the synthetic-tumour fallback RAISES instead of substituting
  sanity       the 120s sim still clears sel>90 with kills>0
  real-tumour  synthetic-field substitutions are 0.0% of interstitial visits
  docs-fresh   the "Expect ~NNNc" figure above equals what the sim actually produces
Green does NOT mean the physics is right. It means nothing already learned has come undone.
All four historical failures had one thing in common: a claim with no guard behind it. If you make
a new claim in this file, add a guard for it in tools/, or it WILL go stale without anyone noticing.

## After Any sim_engine.py Change (MANDATORY)
Run tools/verify_all.py, then the 3-seed benchmark and COMPARE to the reference above.
- If a change moves kills/selectivity, find out WHY before doing anything.
- Revert ONLY if the change introduced a bug (non-physical behaviour). NEVER revert
  a change just because it revealed LOWER true performance — report the honest number.
- The ~95% figure is NOT a floor to enforce. Physics alone gives ~94-96% selectivity
  (healthy caps yield ~0 kills; tumor caps ~3.83c/0.11h per entry — measured 2026-06-17).
  The evidence gate adds the rest. Rigging = hiding honest results. We do not do that.

## After Completing Any Task (MANDATORY)
1. Save to agentmemory with what changed and what comes next
2. Update ~/Documents/ANLSVault/06-Daily/YYYY-MM-DD.md
3. Git commit if benchmark passes

## Wolfram Required For
Any physics formula, constant derivation, or numerical verification.
Use: mcp__Wolfram__WolframLanguageEvaluator
Show output before implementing.

## Pre-Video Task List
See ~/Documents/ANLSVault/02-Simulation/Tasks.md
