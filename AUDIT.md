# Physics Parameter Audit — March 25, 2026

## VERIFIED (published sources confirm our values)

| Parameter | Our Value | Published Range | Source | Status |
|-----------|-----------|-----------------|--------|--------|
| M_SAT | 8×10⁵ A/m | 700-860 kA/m | Bozorth 1951; ResearchGate surveys | ✅ |
| E_DLC | 170 GPa | 100-800 GPa (sp3 dependent) | DLC literature review | ✅ |
| Tumor stiffness | 12 kPa | 4-25 kPa | Paszek 2005, Cancer Cell | ✅ |
| Healthy stiffness | 500 Pa | 100-1000 Pa | Literature range | ✅ |
| Hamaker constant | 1e-19 J | 1e-20 to 1e-19 J | Israelachvili 2011 | ✅ |
| Zwitterionic evasion | ~90% | 80-95% | Cabanach 2020 Adv Mater | ✅ |
| RBC diameter | 8 μm | 6-8 μm | Standard physiology | ✅ |
| Blood density | 1060 kg/m³ | 1050-1060 | Standard physiology | ✅ |
| Heart rate | 1.2 Hz (72 bpm) | 60-80 bpm typical | Standard physiology | ✅ |

## UNCERTAIN (requires sensitivity analysis)

| Parameter | Our Value | Published Value | Impact | Action |
|-----------|-----------|-----------------|--------|--------|
| TAU_Y (Casson) | 4 mPa | 13.8-14.4 mPa | HIGH — affects bot mobility and kill count | Run at both 4 and 14 mPa |
| Artery radius | 1.577 mm | Mesh-specific | MEDIUM — affects flow velocity | Measured from actual mesh ✅ |
| Curvature cap | 80.0 /m | Uncapped in reality | LOW — Dean flow correction only | Remove cap in rebuild |

## SPECULATIVE (acknowledged limitations)

| Parameter | Our Value | Basis | Paper Statement |
|-----------|-----------|-------|-----------------|
| DLC amplification | 7.5× (5-10×) | General contact mechanics, NOT DLC-specific measurement | "Stress concentration factor estimated from contact mechanics theory; experimental validation required" |
| Healthy lysis threshold | 55 kPa | Estimated, no published source | "Healthy cell rupture threshold is estimated; published measurements not available" |
| 100nm DLC asperities | Assumed geometry | No published measurement at this scale | "Nano-asperity geometry is speculative but bounded by published stress concentration range" |

## KEY FINDING: TAU_Y

The Casson yield stress parameter is the single most impactful uncertainty.
Published values (Kim 2009, Kim 2011) consistently report 13.8-14.4 mPa for
whole blood at 45% hematocrit. Our simulation uses 4 mPa, which produced
the verified 172,176 kill result. 

The paper MUST include a sensitivity analysis running identical trials at
both TAU_Y = 4 mPa and TAU_Y = 14 mPa to demonstrate result robustness.

## CRITICAL FINDING: SELECTIVITY MECHANISM ANALYSIS

### Cell Stiffness (CORRECTED)
The monolith uses OPPOSITE values from what we initially coded:
  E_CANCER  = 5,000 Pa  (we had 500 — 10× too low)
  E_HEALTHY = 2,000 Pa  (we had 5,000 — 2.5× too high)

Cancer cells are STIFFER than healthy cells in the monolith.
This contradicts "cancer cells softer" from AFM literature.
The discrepancy needs discussion in the paper.

### How Selectivity ACTUALLY Works (from monolith code audit)

TWO independent selectivity barriers:

BARRIER 1 — SPATIAL (where the bot goes):
  Tissue stiffness 12 kPa (tumor ECM) vs 500 Pa (healthy)
  → Evidence accumulator only triggers in tumor zone
  → Bot only enters capillaries near cancer cells
  → 92% of bot time spent in tumor zone

BARRIER 2 — MECHANICAL (what the bot kills):
  Cancer: E=5kPa (higher stress) + threshold 4,725 Pa·s (lower bar) = KILLS
  Healthy: E=2kPa (lower stress) + threshold 27,500 Pa·s (higher bar) = SURVIVES
  Blood cells: threshold 55,000 Pa·s (2× healthy) = VERY SAFE

  Cancer is 5.8× EASIER to kill than healthy.
  Both stress AND threshold favor cancer killing.

### Kill Model Discrepancy
Monolith: CUMULATIVE fatigue (stress × time accumulates across contacts, decays between)
Our lysis.py: SINGLE contact check (stress >= threshold AND time >= minimum)
→ lysis.py needs to be updated to match cumulative fatigue model

### Cell Properties from Monolith (ground truth)
| Cell Type | Radius | E (Pa) | Tissue Stiff | Fatigue Thresh |
|-----------|--------|--------|-------------|----------------|
| RBC       | 4 μm   | 26,000 | 500 (healthy) | 55,000 Pa·s |
| WBC       | 6 μm   | 30,000 | 500 (healthy) | 55,000 Pa·s |
| Platelet  | 1.5 μm | 5,000  | 500 (healthy) | 55,000 Pa·s |
| Cancer    | 8.5 μm | 5,000  | 12,000 (tumor)| 4,725 Pa·s  |
| Healthy   | 6 μm   | 2,000  | 500 (healthy) | 27,500 Pa·s |
| Neo-endo  | 4.8 μm | 1,000  | 12,000 (tumor)| special     |

## PARAMETER DISCREPANCIES FOUND AND FIXED (March 25 audit)

| Parameter | Was | Now | Source |
|-----------|-----|-----|--------|
| EVIDENCE_RATE_TUMOR | 0.5 /s | 0.08 /s | Monolith line 3697 |
| EVIDENCE_DECAY | 0.1 /s | 0.02 /s | Monolith line 3698 |
| DEAN_FACTOR | 0.03 | 0.01 | Monolith line 212 |
| COMPLIANCE_AMP | 0.03 | 0.04 | Monolith line 211 |
| IMMUNE_ONSET | none | 300s delay | Monolith line 196 |
| Cell stiffness cancer | 500 Pa | 5000 Pa | Monolith line 218 |
| Cell stiffness healthy | 5000 Pa | 2000 Pa | Monolith line 219 |

## STILL NEEDS IMPLEMENTATION

1. Cumulative fatigue model (FATIGUE_DECAY=0.97) — lysis.py uses single-contact, monolith accumulates
2. Protein corona drag (CORONA_RATE=3.3e-4/s, CORONA_MAX=1.5x) — we have fibrin model instead
3. V_MAG uses 0.30 fill fraction in monolith (line 152), we have 0.35 — affects magnetic moment by 17%
4. Capillary flow hardcoded: feeder=3mm/s, terminal=0.8mm/s — we use Poiseuille calculation
5. Cell-free layer CFL_THICKNESS=4um not implemented
6. Womersley phase coefficient 0.35 not implemented
7. Immune model: monolith uses simple ramp function, we have physics-derived encounter rate — different approach, both valid
8. Hertz uses individual cell E (E_CANCER=5kPa), NOT tissue stiffness for contact stress — VERIFIED correct
