#!/usr/bin/env python3
"""
ANLS Sensitivity Analysis
=========================
Sweeps: τ_y × E_healthy × DLC_amplification
18 runs total. Saves CSV + prints table.

Usage: python3 sensitivity_analysis.py [--seeds 3] [--centerline path]
"""
import sys, os, time, csv, math, itertools
import numpy as np
from pathlib import Path

# Parameter sweep values
TAU_Y_VALUES = [4e-3, 14e-3]           # Casson yield stress (Pa)
E_HEALTHY_VALUES = [500, 2000, 5000]    # Healthy tissue stiffness (Pa)
DLC_VALUES = [5.0, 7.5, 10.0]          # DLC amplification factor

# How many seeds per combination (more = better stats, slower)
N_SEEDS = 3
BASE_SEEDS = [42, 100, 200, 300, 400]

def run_single(tau_y, e_healthy, dlc, seed, centerline_csv):
    """Run one hero trial with modified parameters. Returns dict of results."""
    # Monkey-patch constants before importing sim
    import constants
    constants.TAU_Y = tau_y
    constants.HEALTHY_STIFFNESS = e_healthy
    constants.DLC_AMPLIFICATION = dlc
    
    # Recompute derived values
    constants.FATIGUE_THRESH_HEALTHY = constants.LYSIS_HEALTHY_PA * constants.LYSIS_HEALTHY_TIME
    
    # Force reimport of modules that cache constants
    for mod_name in ['forces', 'bot', 'blood', 'tumor', 'lysis', 'sim_engine']:
        if mod_name in sys.modules:
            del sys.modules[mod_name]
    
    import constants as c
    c.TAU_Y = tau_y
    c.HEALTHY_STIFFNESS = e_healthy
    c.DLC_AMPLIFICATION = dlc
    
    from sim_engine import SimConfig, run_trial
    
    config = SimConfig(
        n_heroes=1, seed=seed, dt=2e-3, max_time=1200.0,
        use_immune=True, use_dean=True,
        save_trajectory=False,
        centerline_csv=centerline_csv,
    )
    
    try:
        results = run_trial(config)
        r = results[0]
        return {
            'cancer_kills': r.lysis.cancer_kills,
            'healthy_kills': r.lysis.healthy_kills,
            'cap_entries': r.bot.cap_entries,
            'selectivity': r.lysis.selectivity(),
            'state': r.bot.state,
        }
    except Exception as e:
        print(f'  ERROR: {e}')
        return {
            'cancer_kills': -1, 'healthy_kills': -1,
            'cap_entries': -1, 'selectivity': -1, 'state': 'ERROR',
        }


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', type=int, default=N_SEEDS)
    parser.add_argument('--centerline', type=str, default='centerline_blender_FULL.csv')
    parser.add_argument('--output', type=str, default='sensitivity_results.csv')
    args = parser.parse_args()
    
    seeds = BASE_SEEDS[:args.seeds]
    combos = list(itertools.product(TAU_Y_VALUES, E_HEALTHY_VALUES, DLC_VALUES))
    total_runs = len(combos) * len(seeds)
    
    print(f'ANLS Sensitivity Analysis')
    print(f'  {len(combos)} parameter combinations × {len(seeds)} seeds = {total_runs} runs')
    print(f'  τ_y: {[v*1e3 for v in TAU_Y_VALUES]} mPa')
    print(f'  E_healthy: {E_HEALTHY_VALUES} Pa')
    print(f'  DLC: {DLC_VALUES}×')
    print()
    
    results = []
    t0 = time.time()
    
    for ci, (tau_y, e_h, dlc) in enumerate(combos):
        cancer_all, healthy_all, caps_all = [], [], []
        
        for seed in seeds:
            r = run_single(tau_y, e_h, dlc, seed, args.centerline)
            if r['cancer_kills'] >= 0:
                cancer_all.append(r['cancer_kills'])
                healthy_all.append(r['healthy_kills'])
                caps_all.append(r['cap_entries'])
        
        if cancer_all:
            row = {
                'tau_y_mPa': tau_y * 1e3,
                'E_healthy_Pa': e_h,
                'DLC_factor': dlc,
                'mean_cancer': np.mean(cancer_all),
                'std_cancer': np.std(cancer_all),
                'mean_healthy': np.mean(healthy_all),
                'total_healthy': sum(healthy_all),
                'mean_caps': np.mean(caps_all),
                'selectivity_pct': np.mean(cancer_all) / max(np.mean(cancer_all) + np.mean(healthy_all), 1) * 100,
                'n_seeds': len(cancer_all),
            }
            results.append(row)
            
            sel_str = f'{row["selectivity_pct"]:.1f}%' if row['mean_cancer'] > 0 else 'N/A'
            print(f'  [{ci+1:2d}/{len(combos)}] τ_y={tau_y*1e3:.0f}mPa  E_h={e_h:5d}Pa  DLC={dlc:.1f}×  →  '
                  f'{row["mean_cancer"]:.0f}±{row["std_cancer"]:.0f}c  {row["total_healthy"]}h  '
                  f'sel={sel_str}  caps={row["mean_caps"]:.1f}')
    
    elapsed = time.time() - t0
    
    # Save CSV
    if results:
        with open(args.output, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=results[0].keys())
            w.writeheader()
            w.writerows(results)
        print(f'\nSaved: {args.output}')
    
    # Print summary table
    print(f'\n{"="*80}')
    print(f'SENSITIVITY ANALYSIS COMPLETE — {elapsed:.0f}s ({elapsed/60:.1f}min)')
    print(f'{"="*80}')
    print(f'{"τ_y":>6} {"E_h":>6} {"DLC":>5} {"Cancer":>10} {"Healthy":>8} {"Select":>8} {"Caps":>5}')
    print(f'{"-"*6} {"-"*6} {"-"*5} {"-"*10} {"-"*8} {"-"*8} {"-"*5}')
    for r in results:
        sel = f'{r["selectivity_pct"]:.1f}%' if r['mean_cancer'] > 0 else 'N/A'
        print(f'{r["tau_y_mPa"]:5.0f}  {r["E_healthy_Pa"]:5.0f}  {r["DLC_factor"]:4.1f}  '
              f'{r["mean_cancer"]:5.0f}±{r["std_cancer"]:4.0f}  {r["total_healthy"]:7d}  '
              f'{sel:>7}  {r["mean_caps"]:4.1f}')
    
    # Key finding
    any_healthy = any(r['total_healthy'] > 0 for r in results)
    if not any_healthy:
        print(f'\n✅ SELECTIVITY: 100% across ALL {len(results)} parameter combinations')
    else:
        worst = max(results, key=lambda r: r['total_healthy'])
        print(f'\n⚠️  Worst selectivity: τ_y={worst["tau_y_mPa"]}mPa, E_h={worst["E_healthy_Pa"]}Pa, '
              f'DLC={worst["DLC_factor"]}× → {worst["total_healthy"]} healthy kills')


if __name__ == '__main__':
    main()
