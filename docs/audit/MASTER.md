# MASTER AUDIT — ANLS scientific core, line by line

Generated 2026-08-03 from the 12 function-by-function reports in this directory
(10,547 lines of audit over the 15 PRODUCTION files, 5,958 lines of code).
The three adversarial verifier agents and the automated synthesis did not run: they hit the session
limit. This master report was assembled mechanically from the reports plus my own checks, and it
says so wherever a claim has not been independently verified.

## VERDICT IN ONE PARAGRAPH
The code is structurally sound and the mechanisms are real, but the NUMBERS are largely
undefended. Of 371 citation judgements across 347 audited symbols, only
**98 are properly CITED**; **156 are UNCITED** and **117 are CITED-BUT-UNVERIFIED**
(a source is named but the implementation was not confirmed to match it). That is the single
biggest risk to publishing: roughly three quarters of the quantitative basis cannot currently be
defended in review. The physics STRUCTURE (Stokes, Hertz, Casson, RFT, Poiseuille, Fahraeus-
Lindqvist) is recognisable and mostly correctly shaped; the INPUTS to it are the weak point.

## COUNTS
| metric | value |
|---|---:|
| symbols audited | 347 |
| UNCITED | 156 |
| CITED | 98 |
| CITED-BUT-UNVERIFIED | 117 |
| verdict KEEP | 75 |
| verdict FIX | 199 |
| verdict QUARANTINE | 106 |

| report | symbols | uncited | fix | quarantine |
|---|---:|---:|---:|---:|
| `constants.py.md` | 141 | 40 | 30 | 46 |
| `interstitial.py.md` | 11 | 21 | 10 | 2 |
| `lysis_blood.md` | 37 | 18 | 25 | 12 |
| `artery_stream_traffic.md` | 29 | 14 | 15 | 6 |
| `tumor.py.md` | 12 | 13 | 13 | 3 |
| `ppo_integration.py.md` | 24 | 12 | 10 | 8 |
| `sim_engine_swarm.md` | 18 | 10 | 25 | 3 |
| `forces.py.md` | 26 | 9 | 19 | 9 |
| `emf_environment.py.md` | 13 | 7 | 8 | 7 |
| `immune.py.md` | 19 | 7 | 13 | 2 |
| `bot.py.md` | 16 | 5 | 10 | 4 |
| `sim_engine_hero.md` | 1 | 0 | 21 | 4 |

## THE UNCITED NUMBERS — TRIAGED (this is what the audit was for)
Not all "uncited" are equal. I checked derivability directly:

### A. CORRECTLY DERIVED from other values. Only their INPUTS need sources.
| constant | check | result |
|---|---|---|
| `R_EFF` | 1.2 x BOT_R | MATCH |
| `GAMMA_0` | 6*pi*eta*R_EFF (Stokes) | MATCH |
| `OMEGA` | 2*pi*FREQ | MATCH |
| `BOT_PITCH` | BOT_LENGTH / BOT_TURNS | MATCH |

### B. GENUINE INPUTS. Cannot be derived; each needs a real literature source.
`GRAD_B` 8.875 T/m, `V_CENTER` 0.25 m/s, `DT` 2e-3 s, `EVIDENCE_THRESHOLD` 0.35,
`TUMOR_STIFFNESS` 12000 Pa, `DEBYE_LENGTH` 1e-9 m, `ZETA_BOT` -0.03 V, `ZETA_WALL`,
`ETA_INF`, `SYSTOLIC_RATIO`, `PULSE_AMP`, `TUMOR_RADIUS`, `K_PER_CELL`, `RENAL_CLEARANCE`,
`CORONA_RATE`, `CORONA_MAX`, `MU_K_BASE`, `IMMUNE_HALT_PROB`, `EVIDENCE_RATE_TUMOR`,
`CAP_BOT_SPEED_HEALTHY`, `CAP_BOT_SPEED_TUMOR`, `TISSUE_RELAX_TAU`, `ECM_STEPOUT_FREQ_HZ`,
`ECM_BOT_SPEED_MS`, `INTERSTITIAL_DWELL_TIME_S`, `WOMERSLEY_PHASE_COEFF`.

### C. CONTRADICTS ITS OWN DERIVATION -- a real defect, in the NEVER-VIOLATE list
**`F_GRAD_0 = 1.054e-10 N`** (constants.py:250). CLAUDE.md lists this under "Physics Rules
(NEVER VIOLATE)". The file holds TWO values for the same physical quantity:
  - `F_GRAD_0 = 1.054e-10` from legacy scaling `1.2nN x VOL_RATIO(0.0879)`, scaled from an
    ORIGINAL 4 um BOT, not the current design.
  - `F_GRAD = MAG_MOM x GRAD_B = 1.084e-10` from first principles (dipole gradient force),
    which the file's own comment at :252 records.
They differ by **2.8%**. The first-principles value should win, but changing it moves the physics,
so it needs the owner's decision. Related staleness: the comment at :73 says MAG_MOM is ~1.19e-11
while the actual computed value is 1.221e-11, and :77 says F_GRAD is ~1.05e-10 while it computes
to 1.084e-10.

## STILL OPEN FROM THE EARLIER CRITICAL FINDING (unchanged, verified 2026-08-02)
About 85% of interstitial visits find no tumour cells and fall through to interstitial.py's
hardcoded 72% cancer field. Root cause: `_TUMOR_BUFFER` 12 mm versus tumor.py's 9 mm activation
shell, plus the tumour being sampled at the ARTERY WALL rather than the arteriole mouth. Every run
now prints this percentage as a loud warning. Kill COUNTS remain a regression tripwire, not a yield.
SELECTIVITY (~98.7%) survives and is physics.

## WHAT IS GENUINELY SOUND (what can be stood behind)
- The physics STRUCTURE: Stokes drag, Hertzian contact, Casson viscosity, RFT helical propulsion,
  Poiseuille/continuity transport, the Pries 1992 Fahraeus-Lindqvist fit. These are recognisable
  standard forms, correctly shaped.
- Derived constants that were checked and reproduce exactly (section A above).
- SELECTIVITY as a mechanism: softer cancer membranes plus capillary geometry. It survived the
  re-entry fix (98.75 -> 98.80) because inflation scaled numerator and denominator alike.
- The 2026-08-02 fenestration fix: re-entries measured at 0, distinct capillaries 2 -> 5.
  NOTE: the adversarial verifier for this did NOT run, so it is confirmed by my measurement only.

## PRIORITISED PLAN
1. **Resolve `F_GRAD_0`.** A NEVER-VIOLATE constant that contradicts its own derivation. Decide
   first-principles vs legacy, then re-benchmark. Owner's call.
2. **Fix the tumour geometry** (the 85%). Last thing between us and honest kill counts.
3. **Cite section B.** ~26 genuine inputs need real sources. This is the paper's weakest point and
   the highest-value slow work.
4. Quarantine the 106 unused symbols (MARK, never delete).
5. Re-run the three verifier agents that died on the session limit.
