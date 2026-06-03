# ANLS Project — Claude Code Rules

## This file is ONLY for ~/Downloads/ANLS_Rebuild/
## Global rules are in ~/.claude/CLAUDE.md

## Session Start (MANDATORY — run these before any work)
```bash
# 1. Open ANLS brain
cat ~/Documents/ANLSVault/07-Brain/ANLS-Brain.md

# 2. Git state
cd ~/Downloads/ANLS_Rebuild && git log --oneline -3 && git status --short

# 3. Sanity benchmark
env -u PYTHONPATH /Users/sid/miniforge3/envs/chrono_env/bin/python -c "
from sim_engine import SimConfig, run_swarm_fast
res = run_swarm_fast(SimConfig(n_heroes=0, seed=42, dt=2e-3, max_time=60.0, use_immune=True, use_ai=False, n_swarm=200, save_trajectory=False, centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050))
tc=res.swarm_cancer_kills; th=res.swarm_healthy_kills
sel=tc/(tc+max(th,1))*100
print(f'SANITY: {tc}c/{th}h sel={sel:.1f}% entries={res.swarm_cap_entries}')
print('STATUS: OK' if sel > 90 else 'STATUS: BROKEN - DO NOT PROCEED')
" 2>&1 | grep -E "SANITY:|STATUS:"
```

## Physics Rules (NEVER VIOLATE)
- sigma_rupture_cancer = 1.5 mN/m — cancer cells SOFTER, NEVER change without Wolfram + citation
- sigma_rupture_healthy = 3.83 mN/m (Tan 2011)
- rotlet torque = 6.99e-17 Nm — was 858x wrong, never again
- V_PROP_WALL = 95.4 um/s (Rodenborn 2013)
- F_GRAD_0 = 1.054e-10 N
- 8 tumor gates: 47.84, 50.97, 53.08, 53.69, 66.07, 69.63, 72.52, 76.83mm
- No try/except/pass anywhere
- Bot moves WITH flow. Never upstream.
- Every constant needs: Wolfram output + physical reasoning + citation

## Locked Benchmark (never accept regression)
# Updated 2026-06-02: v_prop fix (was slip formula 11.25um/s, now RFT base_speed 95.4um/s).
# Wall plasma (1.2mPa.s) gives 278um/s prop → bots reach tumor zone in 29s vs 60s.
# PPO v2 active (use_ai=True), catheter spawn at s=5mm.
seed=42:  7486c/130h  sel=98.3%  entries=2625  [use_ai=True, v_prop_fixed]
seed=100: 8115c/152h  sel=98.2%  entries=3039  [use_ai=True, v_prop_fixed]
seed=200: 8332c/146h  sel=98.3%  entries=2951  [use_ai=True, v_prop_fixed]

## After Any sim_engine.py Change (MANDATORY)
Run 3-seed benchmark. If selectivity < 95% on any seed: revert immediately.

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
