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
# Updated 2026-06-01: 3D tumor geometry. tumor_s 50mm→53.7mm (3D projection).
# cap_tumor from arteriole_mouths_blender.csv 3D distances (12mm buffer): 8/44 caps.
# 66.1mm (d=16.2mm) and 79.7mm (d=27.6mm) confirmed HEALTHY and excluded.
# Final audit: vortex dup fixed, zone fracs fixed, all documentation corrected.
seed=42:  7782c/145h  sel=98.2%  entries=2822
seed=100: 7184c/119h  sel=98.4%  entries=2619
seed=200: 6761c/108h  sel=98.4%  entries=2469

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
