#!/usr/bin/env python3
"""
ANLS Quick Diagnostic — traces one bot through the artery WITHOUT running the sim.
Shows: evidence at each branch, entry probability, kill math per capillary.
Takes ~1 second. No imports from sim_engine needed.

Usage: python3 diagnose.py
"""
import math, random

# ═══════════════════════════════════════════
# PARAMETERS (must match your constants.py)
# ═══════════════════════════════════════════
BOT_R = 1.5e-6
PARENT_R = 1.25e-3
TUMOR_CENTER = 0.050   # 50mm
TUMOR_RADIUS = 0.006   # 6mm
E_TUMOR = 12000
E_HEALTHY = 500
EVIDENCE_THRESHOLD = 0.35
DLC = 7.5
E_DLC = 170e9
F_GRAD = 1.054e-10
BOT_SPEED = 95.4e-6    # RFT propulsion (updated)
DT = 2e-3
ARTERY_LENGTH = 0.2505

# Fatigue thresholds
FATIGUE_CANCER = 35000 * 0.135     # 4725 Pa·s
FATIGUE_HEALTHY = 55000 * 0.5      # 27500 Pa·s
CELL_SPACING = 3e-6
INTERSTITIAL_SPEED = 3e-6

# ═══════════════════════════════════════════
# BRANCH DATA (33 arterioles, trunk filtered)
# ═══════════════════════════════════════════
BRANCHES = [
    # (id, s_position, radius_m, is_tumor)
    ('32', 0.047, 0.39e-3, True),
    ('17', 0.0517, 0.29e-3, True),
    ('27', 0.0517, 0.44e-3, True),
    ('36', 0.0517, 0.44e-3, True),
    ('30', 0.0557, 0.49e-3, True),
    ('9',  0.0661, 0.58e-3, False),
    ('28', 0.0661, 0.87e-3, False),
    ('41', 0.0661, 0.87e-3, False),
    ('20', 0.0797, 0.26e-3, False),
    ('21', 0.0797, 0.20e-3, False),
    ('43', 0.0797, 0.26e-3, False),
    ('11', 0.0968, 0.28e-3, False),
    ('12', 0.0968, 0.43e-3, False),
    ('47', 0.0968, 0.43e-3, False),
    ('18', 0.1158, 0.22e-3, False),
    ('19', 0.1158, 0.35e-3, False),
    ('50', 0.1158, 0.22e-3, False),
    ('51', 0.1158, 0.35e-3, False),
    ('6',  0.1258, 0.83e-3, False),
    ('53', 0.1258, 0.83e-3, False),
    ('5',  0.1258, 0.43e-3, False),
    ('26', 0.149,  0.61e-3, False),
    ('57', 0.149,  0.61e-3, False),
    ('16', 0.1496, 0.31e-3, False),
    ('14', 0.1646, 0.29e-3, False),
    ('15', 0.1646, 0.47e-3, False),
    ('59', 0.1646, 0.47e-3, False),
    ('22', 0.1793, 0.30e-3, False),
    ('23', 0.1793, 0.34e-3, False),
    ('61', 0.1793, 0.34e-3, False),
    ('3',  0.192,  0.87e-3, False),
    ('65', 0.192,  0.87e-3, False),
    ('2',  0.192,  0.48e-3, False),
]

def tissue_stiffness(s):
    dist = abs(s - TUMOR_CENTER)
    if dist > TUMOR_RADIUS * 1.5:
        return E_HEALTHY
    x = (dist - TUMOR_RADIUS) / 0.001
    frac = 1.0 / (1.0 + math.exp(x * 5))
    return E_HEALTHY + frac * (E_TUMOR - E_HEALTHY)

def entry_probability(evidence, branch_r, mode='evidence'):
    flow_frac = (branch_r / PARENT_R) ** 3
    if mode == 'none':
        return flow_frac
    x = (evidence - EVIDENCE_THRESHOLD) / 0.1
    p_steer = 0.7 / (1.0 + math.exp(-x)) if x > -10 else 0.0
    return min(0.85, flow_frac + p_steer)

def kill_math(e_tissue, cell_r=7.5e-6):
    """Compute stress and fatigue for one cell contact."""
    nu_bot, nu_tissue = 0.3, 0.4
    E_star = 1.0 / ((1 - nu_bot**2) / E_DLC + (1 - nu_tissue**2) / e_tissue)
    R_star = (BOT_R * cell_r) / (BOT_R + cell_r)
    if E_star <= 0 or R_star <= 0:
        return 0, 0, 0
    overlap = (3 * F_GRAD / (4 * E_star * math.sqrt(R_star))) ** (2/3)
    F_hertz = (4/3) * E_star * math.sqrt(R_star) * overlap ** 1.5
    sigma = (6 * F_hertz * E_star**2 / (math.pi**3 * R_star**2)) ** (1/3)
    stress_dlc = sigma * DLC
    contact_t = CELL_SPACING / INTERSTITIAL_SPEED
    fatigue = stress_dlc * contact_t
    return stress_dlc, fatigue, overlap


def run_diagnostic(seed=42, mode='evidence', verbose=True):
    rng = random.Random(seed)
    s = 0.001
    evidence = 0.0
    entered = []
    visited = set()
    total_cancer, total_healthy = 0, 0
    
    if verbose:
        print(f'\n{"="*70}')
        print(f'DIAGNOSTIC: seed={seed}, mode={mode}')
        print(f'{"="*70}')
        print(f'Tumor zone: {(TUMOR_CENTER-TUMOR_RADIUS)*1e3:.1f}–{(TUMOR_CENTER+TUMOR_RADIUS)*1e3:.1f}mm')
        print()
    
    # Sort branches by position for encounter order
    branches_sorted = sorted(BRANCHES, key=lambda b: b[1])
    branch_encounter_s = {b[0]: b[1] for b in branches_sorted}
    
    step = 0
    while s < ARTERY_LENGTH:
        speed = BOT_SPEED * (1 + rng.gauss(0, 0.05))
        s += speed * DT
        step += 1
        
        # Evidence model
        stiff = tissue_stiffness(s)
        E_wall = 2000 + 0.5 * max(0, stiff - 500)
        signal_clean = min(E_wall / 12000.0, 1.0)
        noise = rng.gauss(0, 0.05) * signal_clean + rng.gauss(0, 0.03) + rng.gauss(0, 0.001)
        signal = max(0, signal_clean + noise)
        alpha = DT / 0.5
        evidence += alpha * (signal - evidence)
        evidence = max(0, evidence)
        
        # Check branch encounters
        for bid, bs, br, is_tumor in branches_sorted:
            if bid in visited:
                continue
            if abs(s - bs) < speed * DT:
                p_murray = (br / PARENT_R) ** 3
                p_entry = entry_probability(evidence, br, mode)
                roll = rng.random()
                enters = roll < p_entry
                label = 'TUMOR' if is_tumor else 'healthy'
                
                if verbose:
                    flag = '→ ENTER' if enters else '  skip'
                    print(f'  s={s*1e3:6.1f}mm  Branch {bid:>3s} [{label:7s}]  '
                          f'r={br*1e3:.2f}mm  Murray={p_murray*100:5.2f}%  '
                          f'P={p_entry*100:5.1f}%  ev={evidence:.3f}  '
                          f'roll={roll:.3f}  {flag}')
                
                if enters:
                    visited.add(bid)
                    entered.append((bid, is_tumor))
                    
                    # Simulate capillary traversal (quick math)
                    cap_length = 1.0e-3  # 1mm effective
                    n_cells = int(cap_length / CELL_SPACING)
                    e_t = tissue_stiffness(bs)
                    
                    c_kills, h_kills = 0, 0
                    for _ in range(n_cells):
                        if abs(bs - TUMOR_CENTER) < TUMOR_RADIUS:
                            # 72% cancer, 20% healthy, 8% other (post-RBC-fix)
                            r2 = rng.random()
                            if r2 < 0.72:
                                ct = 'cancer'
                            elif r2 < 0.92:
                                ct = 'healthy'
                            else:
                                ct = 'other'
                        else:
                            ct = 'healthy'
                        
                        if ct in ('cancer', 'healthy'):
                            cr = 7.5e-6 if ct == 'cancer' else 6e-6
                            stress, fatigue, _ = kill_math(e_t, cr)
                            thresh = FATIGUE_CANCER if ct == 'cancer' else FATIGUE_HEALTHY
                            if fatigue > thresh:
                                if ct == 'cancer': c_kills += 1
                                else: h_kills += 1
                    
                    total_cancer += c_kills
                    total_healthy += h_kills
                    
                    if verbose:
                        print(f'         → {n_cells} cells contacted, {c_kills}c/{h_kills}h killed')
                break  # only process nearest branch per step
    
    if verbose:
        print(f'\n{"─"*50}')
        print(f'RESULT: {total_cancer}c/{total_healthy}h  '
              f'branches entered: {len(entered)}  '
              f'tumor branches: {sum(1 for _,t in entered if t)}/{len([b for b in BRANCHES if b[3]])}')
        sel = total_cancer / max(total_cancer + total_healthy, 1) * 100
        print(f'Selectivity: {sel:.1f}%')
        print(f'Entered: {[b[0] for b in entered]}')
    
    return total_cancer, total_healthy, entered


def main():
    print('ANLS QUICK DIAGNOSTIC')
    print('=====================')
    
    # Kill math verification
    print('\n--- KILL MATH ---')
    for label, e_t in [('Tumor (12kPa)', 12000), ('Healthy (500Pa)', 500), ('Healthy (5kPa)', 5000)]:
        stress, fatigue, overlap = kill_math(e_t)
        thresh_c = FATIGUE_CANCER
        thresh_h = FATIGUE_HEALTHY
        print(f'  {label}: σ_DLC={stress:.0f}Pa  fatigue={fatigue:.0f}Pa·s  '
              f'vs cancer={thresh_c:.0f} {"KILL" if fatigue>thresh_c else "safe"}  '
              f'vs healthy={thresh_h:.0f} {"KILL" if fatigue>thresh_h else "safe"}')
    
    # Mode comparison
    print('\n--- MODE COMPARISON (5 seeds) ---')
    for mode in ['none', 'evidence']:
        all_c, all_h, all_branches = [], [], []
        for seed in [42, 100, 200, 300, 400]:
            c, h, entered = run_diagnostic(seed, mode, verbose=False)
            all_c.append(c)
            all_h.append(h)
            all_branches.append(len(entered))
        
        mean_c = sum(all_c) / len(all_c)
        std_c = (sum((x - mean_c)**2 for x in all_c) / len(all_c)) ** 0.5
        print(f'  {mode:>10s}: {mean_c:.0f}±{std_c:.0f}c  {sum(all_h)}h  '
              f'avg_branches={sum(all_branches)/len(all_branches):.1f}  '
              f'per_seed={all_c}')
    
    # Detailed trace for one seed
    print()
    run_diagnostic(seed=42, mode='evidence', verbose=True)
    run_diagnostic(seed=42, mode='none', verbose=True)


if __name__ == '__main__':
    main()
