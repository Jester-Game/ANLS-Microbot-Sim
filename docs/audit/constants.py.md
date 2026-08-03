# Audit: `constants.py` (full file, 385 lines, 141 module-level constants)

Auditor: subagent, scope = every module-level constant in `/Users/sid/Downloads/ANLS_Rebuild/constants.py`.
Method: read the file, recompute every derived value in Python (chrono_env) AND independently in Wolfram
Language, then grep every symbol across the whole repo (archive/ excluded) to establish real usage.
Nothing below is asserted from a comment alone. Where I could not verify a literature value I say so.

**Verification tooling used**

- `env -u PYTHONPATH OMP_NUM_THREADS=1 /Users/sid/miniforge3/envs/chrono_env/bin/python` for all recomputation.
- `mcp__Wolfram__WolframLanguageEvaluator` as an independent second engine. Wolfram reproduced, to full
  double precision, every one of: `L_arc`, `V_envelope`, `V_wire`, geometric fill `0.237087721`,
  `V_SOLID/V_env = 0.35014087`, coating stack `5.0e-7 m`, `MAG_MOM = 1.2214512e-11`,
  `F_GRAD = 1.0840380e-10`, dipole `B(15 mm) = 7.2382295e-13 T`, `K_per_cell = 3.8586612e-13`,
  and the impossible `Hct = 1.3404` from `D_RBC x sphere(R_RBC)`.
- Usage map built with `ast` over all non-archive `.py` files.

**Definitions used below**

- PROD = referenced by a production module (`sim_engine, interstitial, forces, bot, blood, artery, tumor,
  immune, lysis, ai_models, emf_environment, traffic, stream, ppo_integration`).
- OTHER = referenced only by `scripts/`, `training/`, `blender_demo/`.
- INTERNAL-ONLY = used only to compute another constant inside `constants.py`.
- UNUSED = no reference anywhere outside its own definition.

---

## Cross-cutting findings established before the per-constant entries

These are the facts the individual entries refer back to. All are recomputed, not read off comments.

**X1. The helix geometry is internally inconsistent three ways.**
From the file's own numbers (`BOT_TURNS=4, BOT_PITCH=5e-6, BOT_R=1.5e-6, WIRE_R=0.5e-6`):

```
L_arc      = N * sqrt(pitch^2 + (2*pi*R)^2) = 4 * sqrt(25e-12 + 8.88264e-11) = 4.2675790e-5 m
V_wire     = pi * WIRE_R^2 * L_arc                                          = 3.3517487e-17 m^3
V_envelope = pi * BOT_R^2 * BOT_LENGTH                                      = 1.4137167e-16 m^3
geometric fill = V_wire / V_envelope                                        = 0.2370877
```
So the true solid fraction implied by the stated wire and helix dimensions is **0.237**.
`FILL_FRACTION` is 0.30 (+26.5%). And `V_SOLID = 4.95e-17` satisfies
`V_SOLID / V_envelope = 0.35014`, i.e. **`V_SOLID` was computed with fill 0.35, not with the
`FILL_FRACTION = 0.30` declared eight lines above it**. `V_SOLID / V_wire = 1.4768`.
Consequence: `BOT_MASS` (which uses `V_SOLID`) and `MAG_MOM` (which uses `FILL_FRACTION`) are built on
two different, mutually contradictory, and both-wrong fill fractions.

**X2. The layer stack consumes the entire wire, leaving no body.**
`NI_THICKNESS + DLC_THICKNESS + ZWITTER_THICKNESS = 300 + 100 + 100 nm = 500 nm = WIRE_R exactly`
(Wolfram-confirmed `5.0e-7 == 5.0e-7`). If the coatings are inward there is zero IP-Dip core; if they
are outward the outer radius is 1.0 um and the IP-Dip fraction is `500^2/1000^2 = 25%` with Ni at
`(800^2-500^2)/1000^2 = 39%`. Neither is the 70% IP-Dip / 30% Ni split hardcoded in `BOT_MASS`.
The 70/30 split is therefore not derived from any stated geometry.

**X3. The `V_MAG` shell model does not describe the stated device.**
`V_MAG` treats the bot as a hollow cylinder of outer radius = the **helix** radius 1.5 um with a 300 nm
wall. Physically the permalloy is a 300 nm coating on a 0.5 um-radius **wire**. Computing the Ni volume
the physical way gives `pi*[(0.5e-6)^2-(0.2e-6)^2]*L_arc = 2.82e-17 m^3` (inward) or
`pi*[(0.8e-6)^2-(0.5e-6)^2]*L_arc = 5.23e-17 m^3` (outward), i.e. **1.8x to 3.4x larger** than
`V_MAG = 1.5268e-17`. `MAG_MOM`, `F_GRAD` and `SINGLE_BOT_EMF_T` all inherit this.

**X4. The project's own step-out derivation does not produce the number in the file.**
Running `scripts/ecm_stepout_derivation.py` prints three mutually inconsistent step-out frequencies:
```
Monolith step-out:                                  16.114438 Hz
Literal Task 3 step-out:                             0.009899 Hz
Corrected helical rotational-drag RFT step-out:    307.981299 Hz
```
None is 124.8 Hz. The 124.8 Hz in `constants.py:104` comes from a *different* script
(`scripts/ecm_speed_derivation.py`). Two of the three formulas put step-out **below** the 25 Hz drive
frequency, i.e. the bot would be stalled. The comment's safety claim ("nowhere near stall") survives only
by selecting the single most favourable of three disagreeing formulas.
`scripts/ecm_speed_derivation.py` additionally prints, about its own result,
`WARNING: Speed out of expected bounds (0.5 - 10 um/s)` — and that flagged result was adopted anyway
as `ECM_BOT_SPEED_MS`.

**X5. `constants.py` is missing a constant that another module imports.**
`interstitial.py:35` does `from constants import MAX_WALL_STRAIN, TUMOR_GAP_SIZE`. `TUMOR_GAP_SIZE` is
not defined anywhere in `constants.py`. Verified live:
```
>>> interstitial.compute_wall_deformation(3e-6, 2e-6)
RAISES: ImportError cannot import name 'TUMOR_GAP_SIZE' from 'constants'
```
The only thing saving the run is that `compute_wall_deformation` has zero callers.

**X6. The two most important physics numbers in the project are not in this file.**
`sigma_rupture_cancer = 1.5 mN/m` and `sigma_rupture_healthy = 3.83 mN/m` — the numbers the entire
selectivity claim rests on, and the ones `CLAUDE.md` names first — live as default keyword arguments in
`sim_engine.py:137-138` and `interstitial.py:357,364`. `constants.py` mentions them only in a comment at
line 187. The file's docstring promises "Every parameter has: value with SI units, citation,
justification". For the headline parameters that promise is not kept.

**X7. `ECM_BOT_SPEED_MS` provably has no effect on any output.**
`interstitial.compute_contact_stress` uses `bot_speed` only to build `contact_time`, which feeds
`effective_stress`, which is then **never returned** (the return is `stress_dlc, delta_sigma`). Measured:
```
bot_speed = 2.117e-07 -> (1857.0333075535773, 0.3417872452404507)
bot_speed = 1e-03     -> (1857.0333075535773, 0.3417872452404507)
bot_speed = 1e-09     -> (1857.0333075535773, 0.3417872452404507)
bot_speed = 1.0       -> (1857.0333075535773, 0.3417872452404507)
```
Identical to the last digit. All the commentary at `constants.py:106-116` defending this value is
therefore describing a number with no influence on results. Same applies to `TISSUE_RELAX_TAU/BETA`.

**X8. What actually decides a kill.** `interstitial.py:348` is the live kill increment:
`delta_sigma = (f_grad * DLC_AMPLIFICATION) / (2*pi*a) * 1000` [mN/m].
So kills are driven by exactly three constants from this file: `F_GRAD_0`, `DLC_AMPLIFICATION`, and
`E_DLC` (via the Hertz radius `a`). Measured per-contact increments:
cancer `0.3418 mN/m` (threshold 1.5), healthy `0.6105 mN/m` (threshold 3.83). Note `DLC_AMPLIFICATION`
is *defined* at line 50 as a **stress** concentration factor but is *applied* here to a **force**.

---

# PER-CONSTANT ENTRIES

## Section: BOT GEOMETRY

### `BOT_LENGTH` (line 17)
- **Purpose**: Axial length of the helical microswimmer body; sets envelope volume and magnetic volume.
- **Signature**: scalar, 20e-6 m (20 um).
- **Math / physics**: none, a design dimension. Self-consistency: `BOT_LENGTH / BOT_TURNS = 5e-6 = BOT_PITCH`. Confirmed.
- **Citation status**: CITED-BUT-UNVERIFIED. Lines 30-31 name Zhang 2009 APL 94:064107 and Tottori 2012 Adv Mater 24:811 for the geometry family. I did not obtain either paper, so I cannot confirm 20 um appears in them; it is a plausible artificial-bacterial-flagella scale.
- **Correctness**: no error found.
- **Called by**: `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py`, and internally by `V_MAG`. No production module imports it directly.
- **VERDICT**: KEEP.

### `BOT_R` (line 18)
- **Purpose**: Helix (coil) radius; the lever arm in the RFT propulsion coupling and the indenter radius in Hertz contact.
- **Signature**: scalar, 1.5e-6 m.
- **Math / physics**: appears in `_B_RFT = R sin(a) cos(a) (C_N - C_T)` (RFT coupling) and in `R* = R_bot R_cell/(R_bot+R_cell)` in the Hertz kill.
- **Citation status**: CITED-BUT-UNVERIFIED (same geometry refs, lines 30-31).
- **Correctness**: no error in the value itself. See X1/X2 for the surrounding inconsistency.
- **Called by**: PROD — `artery.py`, `bot.py`, `emf_environment.py`, `immune.py`, `interstitial.py`, `lysis.py`, `sim_engine.py`; plus `training/train_ppo_real.py`.
- **VERDICT**: KEEP.

### `BOT_TURNS` (line 19)
- **Purpose**: Number of helical turns; fixes arc length and hence total drag.
- **Signature**: scalar, 4 (dimensionless count).
- **Math / physics**: `L_arc = N sqrt(p^2 + (2 pi R)^2)`. Verified `L_arc = 4.2675790e-5 m`.
- **Citation status**: CITED-BUT-UNVERIFIED (lines 30-31).
- **Correctness**: none found. Note it cancels out of `V_PROP_FREE` because it multiplies both `_A_RFT` and `_B_RFT` equally, which is why `V_PROP_FREE` is turn-count independent. That is correct RFT behaviour for a bare helix.
- **Called by**: `scripts/ecm_stepout_derivation.py` only. Not PROD.
- **VERDICT**: KEEP.

### `BOT_PITCH` (line 20)
- **Purpose**: Axial rise per turn; sets the helix pitch angle and hence the thrust/drag ratio.
- **Signature**: scalar, 5e-6 m.
- **Math / physics**: `alpha = atan(pitch/(2 pi R))`. Verified `alpha = 27.9467 deg` (comment says 28.0, correct).
- **Citation status**: CITED-BUT-UNVERIFIED (lines 30-31).
- **Correctness**: consistent with `BOT_LENGTH/BOT_TURNS`. No error.
- **Called by**: `blender_demo/scripts/build_closeup_v2.py`, both `scripts/ecm_*_derivation.py`, internally by `_HELIX_ALPHA` and `_LN_TERM`.
- **VERDICT**: KEEP.

### `WIRE_R` (line 22)
- **Purpose**: Radius of the helical filament itself; sets the RFT slenderness log term and the solid volume.
- **Signature**: scalar, 0.5e-6 m.
- **Math / physics**: enters `_LN_TERM = ln(2*lambda/a)` as the slender-body cutoff radius `a`.
- **Citation status**: UNCITED. Line 23 says "Standard IP-Dip two-photon line width: 0.5-1.0 um. Using lower bound." No paper, no Nanoscribe document, no version. A stated range with no source is not a citation.
- **Correctness**: the value is self-consistently used, but see X2: the declared coating stack (300+100+100 nm) exactly equals `WIRE_R`, which leaves zero structural core. Either `WIRE_R` or the coating thicknesses are wrong.
- **Called by**: both `scripts/ecm_*_derivation.py`; internally by `_LN_TERM`. Not PROD.
- **VERDICT**: CITE (and resolve against X2).

### `FILL_FRACTION` (line 24)
- **Purpose**: Fraction of the cylindrical envelope occupied by solid material; scales `V_MAG` and thus every magnetic quantity.
- **Signature**: scalar, 0.30 (dimensionless).
- **Math / physics**: multiplies the annular shell volume in `V_MAG`. The physically correct value from the file's own dimensions is `V_wire/V_envelope = 0.2371` (Wolfram-confirmed).
- **Citation status**: UNCITED. Line 25 says "Project summary states 0.35. Using 0.30 from monolith code." Citing your own earlier code is not a citation, and the file openly records that two different numbers are in circulation.
- **Correctness**: **BUG.** Three values are simultaneously in play: 0.237 (true geometry), 0.30 (this constant), 0.35 (baked into `V_SOLID`). `MAG_MOM` uses 0.30, `BOT_MASS` uses 0.35. The comment at line 26 states this "scales V_MAG and therefore MAG_MOM and F_GRAD by ~17%" — that 17% is exactly the 0.35/0.30 ratio, so the author knew about the discrepancy and left both in.
- **Called by**: both `scripts/ecm_*_derivation.py`; internally by `V_MAG`.
- **VERDICT**: FIX. Pick one fill fraction, derive it from `V_wire/V_envelope = 0.237`, and rebuild `V_SOLID`, `BOT_MASS`, `V_MAG`, `MAG_MOM`, `F_GRAD` and `SINGLE_BOT_EMF_T` from it. If 0.30 is kept deliberately (e.g. to represent a thicker printed line), say so and cite the print parameters.

### `V_SOLID` (line 27)
- **Purpose**: Total solid material volume of the bot; the mass basis.
- **Signature**: scalar, 4.95e-17 m^3, hardcoded literal with the comment "from geometry".
- **Math / physics**: claimed to be from geometry, actually equals `pi*BOT_R^2*BOT_LENGTH*0.35`. Verified: `V_envelope*0.35 = 4.9480e-17`, and `V_SOLID/V_envelope = 0.35014`. The honest geometric value is `V_wire = 3.3517e-17 m^3`, so `V_SOLID` is **47.7% too large**.
- **Citation status**: UNCITED (self-referential "from geometry", which the geometry contradicts).
- **Correctness**: **BUG.** Hardcoded rather than computed, and computed with the wrong fill fraction. Because it is a literal, it silently decoupled from `FILL_FRACTION`.
- **Called by**: INTERNAL-ONLY (`BOT_MASS`).
- **VERDICT**: FIX — replace the literal with `math.pi*WIRE_R**2*BOT_TURNS*math.sqrt(BOT_PITCH**2+(2*math.pi*BOT_R)**2)`, or with `V_envelope*FILL_FRACTION` if the envelope model is intended; either way stop hardcoding it.

### `BOT_MASS` (line 28)
- **Purpose**: Bot inertial mass; used in force/acceleration and settling calculations.
- **Signature**: scalar, `V_SOLID*(0.70*1250 + 0.30*8900)` = 1.754775e-13 kg. Effective density 3545 kg/m^3.
- **Math / physics**: simple rule of mixtures `rho_eff = sum(f_i rho_i)`. The arithmetic is correct (verified 1.754775e-13).
- **Citation status**: UNCITED on all three inputs. The 70/30 volume split has no source. The IP-Dip density **1250 kg/m^3 is a bare literal** with no named constant and no citation. The 8900 kg/m^3 is a bare literal that duplicates `NI_DENSITY` without using it.
- **Correctness**: **BUG (two).** (a) built on the 0.35-based `V_SOLID` while the rest of the magnetics uses 0.30; (b) the 70/30 split contradicts the declared layer thicknesses (X2), which give either 0% or 25% IP-Dip. 8900 kg/m^3 is also pure Ni, not Ni80Fe20 (~8700), a further ~2%.
- **Called by**: PROD — `bot.py`, `forces.py`, `sim_engine.py`.
- **VERDICT**: FIX — derive the volume fractions from the actual concentric-layer geometry, promote 1250 to a cited named constant, and use `NI_DENSITY` instead of the literal.

---

## Section: BOT MATERIALS

### `E_IP_DIP` (line 37)
- **Purpose**: Young's modulus of the photoresist body.
- **Signature**: scalar, 4.5e9 Pa.
- **Math / physics**: none applied (never used).
- **Citation status**: UNCITED in the scientific sense. "Nanoscribe spec sheet" names a vendor but no document, revision or date. Published two-photon IP-Dip values cluster around 2.5-4.6 GPa, so the number is plausible; I could not verify it.
- **Correctness**: none found.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (mark as unused, keep for future structural work) and CITE if it is ever used.

### `M_SAT` (line 40)
- **Purpose**: Saturation magnetization of the permalloy shell; sets the magnetic moment.
- **Signature**: scalar, 8e5 A/m.
- **Math / physics**: `MAG_MOM = M_SAT * V_MAG`, the standard definition of moment for a saturated body.
- **Citation status**: CITED (Bozorth 1951, *Ferromagnetism*, Table 5.1). 800 kA/m corresponds to mu0*Ms ~ 1.0 T, which is the textbook permalloy value; the file also states the published range 700-860 kA/m. I could not open Bozorth Table 5.1, so the specific table reference is unverified, but the value matches the standard figure. Wolfram Alpha could not resolve the query, so no independent lookup.
- **Correctness**: none found. Line 43 records a temporary change to 7e5 that was reverted; good hygiene.
- **Called by**: both `scripts/ecm_*_derivation.py`; internally by `MAG_MOM`.
- **VERDICT**: KEEP. Strongest-cited constant in the file.

### `NI_THICKNESS` (line 44)
- **Purpose**: Permalloy shell thickness; sets the magnetic volume.
- **Signature**: scalar, 300e-9 m.
- **Math / physics**: enters `V_MAG` as an annular wall thickness at the **helix** radius (see X3, where this is wrong).
- **Citation status**: UNCITED. No deposition process, no source.
- **Correctness**: participates in X2 (stack = wire radius) and X3 (wrong radius used).
- **Called by**: both `scripts/ecm_*_derivation.py`; internally by `V_MAG`.
- **VERDICT**: CITE.

### `NI_DENSITY` (line 45)
- **Purpose**: Permalloy density for the mass calculation.
- **Signature**: scalar, 8900 kg/m^3.
- **Math / physics**: none applied.
- **Citation status**: UNCITED. 8900 is the density of **pure nickel** (8908); Ni80Fe20 permalloy is ~8700, so this is ~2.3% high for the named alloy.
- **Correctness**: **BUG (dead constant).** `BOT_MASS` hardcodes the literal `8900` instead of referencing this symbol, so the constant is inert and the two can drift apart.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (mark unused) and FIX `BOT_MASS` to use it.

### `E_DLC` (line 48)
- **Purpose**: Young's modulus of the diamond-like-carbon contact face; sets the Hertz reduced modulus `E*` and hence the contact radius `a` that divides the kill increment.
- **Signature**: scalar, 170e9 Pa.
- **Math / physics**: `1/E* = (1-nu_bot^2)/E_DLC + (1-nu_cell^2)/E_cell` (standard Hertz reduced modulus, correct form in `interstitial.py:296`). Because `E_DLC >> E_cell` by 8 orders of magnitude, `E*` is essentially the cell modulus, so kill sensitivity to this value is negligible.
- **Citation status**: UNCITED. No reference line attaches to `E_DLC` (the Persson ref on line 51 belongs to `DLC_AMPLIFICATION`). Published DLC moduli span 100-900 GPa depending on sp3 fraction, so 170 GPa is inside the range but is a choice, not a measurement.
- **Correctness**: none found; low sensitivity by the argument above.
- **Called by**: PROD — `interstitial.py`, `lysis.py`, `sim_engine.py`; plus `training/train_ppo_real.py`.
- **VERDICT**: CITE.

### `DLC_THICKNESS` (line 49)
- **Purpose**: DLC coating thickness.
- **Signature**: scalar, 100e-9 m.
- **Math / physics**: none applied.
- **Citation status**: UNCITED.
- **Correctness**: participates in X2.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `DLC_AMPLIFICATION` (line 50)
- **Purpose**: Nano-asperity stress concentration at the DLC contact; one of only three constants that set the kill rate (X8).
- **Signature**: scalar, 7.5 (dimensionless).
- **Math / physics**: as *defined* (line 50) it is a stress concentration factor, i.e. `sigma_local = K_t * sigma_nominal`. As *used* in `interstitial.py:348` it multiplies a **force**: `delta_sigma = (f_grad * DLC_AMPLIFICATION)/(2 pi a) * 1000`. Multiplying force by a stress-concentration factor and then dividing by a perimeter is not the same operation as concentrating a stress, and it is not a standard contact-mechanics result. It is also applied a second time, correctly this time, at `interstitial.py:326` (`stress_dlc = stress_base * DLC_AMPLIFICATION`) on a quantity that is then discarded (X7).
- **Citation status**: CITED-BUT-UNVERIFIED. "Persson 2023, Tribology Letters 71:99" is named for a 5-10x range; I did not obtain the paper and cannot confirm either the range or that it applies to a DLC asperity against a cell membrane. Line 52 honestly flags "100nm asperity geometry is speculative".
- **Correctness**: **BUG (semantic).** Dimensionally the expression is fine (N/m), but the constant is being used outside its stated meaning, and it enters the kill linearly. A 5 vs 10 choice moves every kill increment by 2x.
- **Called by**: PROD — `interstitial.py`, `lysis.py`; plus `training/train_ppo_real.py`.
- **VERDICT**: FIX (state and justify the line-tension model explicitly, or stop reusing a stress factor as a force factor) and CITE.

### `ZWITTER_THICKNESS` (line 55)
- **Purpose**: Stealth coating thickness.
- **Signature**: scalar, 100e-9 m.
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED (Cabanach 2020, Adv Mater 32:2003013, line 58 covers the zwitterionic block). Paper title matches a real zwitterionic microrobot paper; the specific 100 nm not verified.
- **Correctness**: participates in X2.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `ZWITTER_EVASION` (line 56)
- **Purpose**: Fraction of macrophage encounters evaded while the coating is fresh; drives immune loss.
- **Signature**: scalar, 0.90 (dimensionless probability).
- **Math / physics**: used as a probability in `immune.py`; no formula of its own.
- **Citation status**: CITED-BUT-UNVERIFIED (Cabanach 2020). "~90%" is stated but I did not confirm the paper reports a 90% evasion figure.
- **Correctness**: none found.
- **Called by**: PROD — `bot.py`, `immune.py`, `sim_engine.py`.
- **VERDICT**: CITE (pin to a specific reported number in the paper).

### `ZWITTER_HALF_LIFE` (line 57)
- **Purpose**: Decay timescale of coating integrity; makes immune evasion degrade over the treatment.
- **Signature**: scalar, 345600 s (96 h).
- **Math / physics**: `96 * 3600 = 345600`. Arithmetic verified. Used as an exponential half-life in `immune.py`/`bot.py`.
- **Citation status**: CITED-BUT-UNVERIFIED (Cabanach 2020).
- **Correctness**: none found. Note it is irrelevant in practice: `MAX_T_WALL = 1200 s` is 0.35% of one half-life, so coating integrity is effectively constant over any simulated run.
- **Called by**: PROD — `bot.py`, `immune.py`.
- **VERDICT**: KEEP (add a note that it is inert at the simulated timescale).

---

## Section: MAGNETIC ACTUATION

### `B_FIELD` (line 63)
- **Purpose**: External driving field magnitude; sets the available magnetic torque.
- **Signature**: scalar, 5e-3 T (5 mT).
- **Math / physics**: `tau = m x B`; magnitude `MAG_MOM * B_FIELD` in the derivation scripts.
- **Citation status**: CITED-BUT-UNVERIFIED. Lines 120-122 name Nelson 2010 Ann Rev Biomed Eng 12:55-85 and Gervasoni 2024 (ETH Navion, "30 mT at 1 T/m"). 5 mT being conservative relative to 30 mT is a sound argument, and I accept the reasoning even though I did not open the sources.
- **Correctness**: none found.
- **Called by**: PROD — `bot.py`, `emf_environment.py`, `sim_engine.py`; plus both derivation scripts.
- **VERDICT**: KEEP.

### `FREQ` (line 64)
- **Purpose**: Rotation frequency of the driving field; sets `OMEGA` and hence propulsion speed.
- **Signature**: scalar, 25.0 Hz.
- **Math / physics**: `V_PROP_FREE = (B/A) * OMEGA`, linear in frequency below step-out.
- **Citation status**: N-A (design choice), but the *claim that 25 Hz is safely below step-out* is CITED-BUT-CONTRADICTED — see X4.
- **Correctness**: no error in the value. The supporting margin claim is unsound.
- **Called by**: PROD — `emf_environment.py`, `sim_engine.py`; plus four `blender_demo/scripts/*`.
- **VERDICT**: KEEP (the value), but the step-out margin needs the X4 fix.

### `OMEGA` (line 65)
- **Purpose**: Angular drive frequency.
- **Signature**: derived, `2*pi*FREQ` = 157.0796 rad/s. Verified.
- **Math / physics**: trivial, correct.
- **Citation status**: N-A (definition).
- **Correctness**: none.
- **Called by**: PROD — `bot.py`, `emf_environment.py`; plus four `blender_demo/scripts/*`.
- **VERDICT**: KEEP.

### `V_MAG` (line 71)
- **Purpose**: Magnetic material volume; the basis of the magnetic moment.
- **Signature**: derived, `pi*(BOT_R^2 - (BOT_R-NI_THICKNESS)^2)*BOT_LENGTH*FILL_FRACTION` = 1.5268140e-17 m^3. Verified in Python and Wolfram.
- **Math / physics**: an annular-shell volume. **Deviates from the device it claims to describe** — see X3: it puts the 300 nm shell at the helix radius (1.5 um) rather than on the 0.5 um wire, underestimating the real Ni volume by 1.8x-3.4x. The comment on line 68-69 says the shell and solid-cylinder models "both give ~1.5e-17 m^3 (within 3%)" — that agreement is a coincidence of two wrong models, not evidence either is right.
- **Citation status**: UNCITED (a modelling choice presented as physical).
- **Correctness**: **BUG (model).** Also inherits the `FILL_FRACTION` ambiguity (X1).
- **Called by**: INTERNAL-ONLY (`MAG_MOM`).
- **VERDICT**: FIX — recompute from the coated-wire geometry along `L_arc`, and state which coating side is intended.

### `MAG_MOM` (line 73)
- **Purpose**: Magnetic dipole moment of one bot; sets both the gradient force and the sensing signal.
- **Signature**: derived, `M_SAT * V_MAG` = **1.2214512e-11 A*m^2** (Python and Wolfram agree to 15 digits).
- **Math / physics**: `m = Ms * V`, correct for a saturated body.
- **Citation status**: derived from a CITED `M_SAT` and an UNCITED, physically wrong `V_MAG` (X3).
- **Correctness**: **BUG (stale comment).** The inline comment says `~1.19e-11 A*m^2`. The actual value is 1.2215e-11, off by +2.6%. The correct figure appears later at line 252 (`1.221e-11`), so the file states two different values for the same symbol. This matters because `SINGLE_BOT_EMF_T` was derived from 1.221e-11, not 1.19e-11.
- **Called by**: PROD — `bot.py`, `emf_environment.py`; plus `scripts/ecm_stepout_derivation.py`, `training/train_ppo_v3.py`.
- **VERDICT**: FIX (correct the line-73 comment; and fix `V_MAG` upstream).

### `GRAD_B` (line 76)
- **Purpose**: Magnetic field gradient produced by the coil system; multiplies the moment to give the pinning force that drives every kill.
- **Signature**: scalar, 8.875 T/m.
- **Math / physics**: `F = (m . grad) B`, here reduced to `F = m * dB/dz`. That reduction is the standard aligned-dipole form and is correct.
- **Citation status**: **UNCITED.** "from coil geometry" with no coil specification, no derivation, no measurement, and no reference. It is quoted to four significant figures, which implies a calculation nobody can reproduce from this file.
- **Correctness**: **Serious physical inconsistency.** The file's own reference block (line 121) records the ETH Navion system as "30 mT at 1 T/m". 8.875 T/m is **8.9x above** the gradient of the cited state-of-the-art platform, while line 122 simultaneously claims the actuation is "deliberately conservative". The conservatism argument holds for the field and is inverted for the gradient. Since the gradient force is the pinning force, and pinning force enters the kill increment linearly (X8), an unachievable gradient inflates every kill number.
- **Called by**: INTERNAL-ONLY (`F_GRAD`).
- **VERDICT**: CITE — this is, in my judgement, the single most consequential uncited number in the file.

### `F_GRAD` (line 77)
- **Purpose**: Magnetophoretic pinning force on one bot.
- **Signature**: derived, `MAG_MOM * GRAD_B` = **1.0840380e-10 N** (Python and Wolfram agree).
- **Math / physics**: `F = m dB/dz`. Correct standard form.
- **Citation status**: derived from an UNCITED `GRAD_B`.
- **Correctness**: **BUG (stale comment).** Inline comment says `~1.05e-10 N`; the value is 1.084e-10 (+3.2%). Line 252 states the correct 1.084e-10, so again the file disagrees with itself. Separately, this constant is a near-duplicate of `F_GRAD_0 = 1.054e-10` (ratio 1.0285) and the two are used by different modules: `bot.py`/`interstitial.py` see `F_GRAD`, while `sim_engine.py` and the trainers use `F_GRAD_0`. Two names for one physical quantity, differing by 2.85%, split across the codebase, is a latent divergence.
- **Called by**: PROD — `bot.py`, `interstitial.py`; plus `training/retrain_coil_final.py`.
- **VERDICT**: FIX (correct the comment; unify with `F_GRAD_0` or document precisely why two exist).

### `_HELIX_ALPHA` (line 82)
- **Purpose**: Helix pitch angle for RFT.
- **Signature**: derived, `atan(BOT_PITCH/(2 pi BOT_R))` = 0.48777 rad = **27.9467 deg**. Verified.
- **Math / physics**: standard helix pitch angle. Comment claims 28.0 deg; correct to rounding.
- **Citation status**: N-A (geometric identity).
- **Correctness**: none.
- **Called by**: INTERNAL-ONLY (`_A_RFT`, `_B_RFT`).
- **VERDICT**: KEEP.

### `_LN_TERM` (line 85)
- **Purpose**: Slender-body logarithmic factor in the RFT drag coefficients.
- **Signature**: derived, `ln(2*BOT_PITCH/WIRE_R)` = `ln(20)` = **2.9957323**. Verified; comment says ~3.0, correct.
- **Math / physics**: the `ln(2*lambda/a)` cutoff of Gray-Hancock slender-body theory, where `lambda` is the wavelength (pitch) and `a` the filament radius. Implementation matches the standard form.
- **Citation status**: part of the RFT block; see `_C_T`/`_C_N` for the citation problem.
- **Correctness**: none found. Note the misleading comment on line 84 ("Helix wire radius for MAG_MOM calculation") is copy-pasted from line 21 and does not describe this line.
- **Called by**: INTERNAL-ONLY (`_C_T`, `_C_N`).
- **VERDICT**: KEEP (fix the stray comment).

### `_C_T` (line 86)
- **Purpose**: Tangential viscous drag coefficient per unit filament length.
- **Signature**: derived, `2*pi*3.5e-3/(_LN_TERM-0.5)` = **8.8115015e-3 Pa*s** (N*s/m per unit length).
- **Math / physics**: this is `C_T = 2*pi*eta / (ln(2 lambda / b) - 0.5)`, which is the **Gray & Hancock (1955)** resistive force theory coefficient. The code comment (line 83) labels the block "Lighthill drag coefficients" and line 80 cites "Lighthill 1976". To the best of my knowledge Lighthill's 1976 coefficients use a different cutoff, `C_T = 2 pi eta / ln(0.18 lambda / b)` and `C_N = 4 pi eta / (ln(0.18 lambda / b) + 0.5)`, which is not what is implemented. I verified the *form* against my knowledge of the two standard results; I did not obtain either paper, so I flag this as a probable misattribution rather than a certainty.
- **Citation status**: CITED-BUT-UNVERIFIED, and probably MISCITED (Gray-Hancock form attributed to Lighthill).
- **Correctness**: the formula as written is internally correct Gray-Hancock; the label is wrong. Additional note: the viscosity `3.5e-3` is hardcoded here rather than referencing `VISC_0`, so changing `VISC_0` would silently fail to change the propulsion model.
- **Called by**: INTERNAL-ONLY (`_A_RFT`, `_B_RFT`).
- **VERDICT**: CITE (name Gray & Hancock 1955 if that is the intended model) and FIX the hardcoded viscosity to use `VISC_0`.

### `_C_N` (line 87)
- **Purpose**: Normal viscous drag coefficient per unit filament length.
- **Signature**: derived, `4*pi*3.5e-3/(_LN_TERM+0.5)` = **1.2581712e-2 Pa*s**. Ratio `C_N/C_T = 1.4279`, which is in the expected 1.4-2.0 band for slender bodies (the ideal slender limit is 2).
- **Math / physics**: Gray & Hancock (1955) normal coefficient. Same misattribution as `_C_T`.
- **Citation status**: CITED-BUT-UNVERIFIED / probably MISCITED.
- **Correctness**: same hardcoded-viscosity issue as `_C_T`.
- **Called by**: INTERNAL-ONLY.
- **VERDICT**: CITE + FIX hardcoded viscosity.

### `_A_RFT` (line 89)
- **Purpose**: Net axial drag coefficient of the rotating helix (the "A" of the RFT mobility matrix).
- **Signature**: derived, `C_T cos^2(alpha) + C_N sin^2(alpha)` = **9.6395627e-3**.
- **Math / physics**: standard RFT projection of the anisotropic drag onto the swim axis. Matches the textbook form. The arc-length factor `L_arc` is omitted from both `A` and `B`, which is legitimate because it cancels in `B/A`.
- **Citation status**: N-A (algebraic consequence of `_C_T`/`_C_N`).
- **Correctness**: none found.
- **Called by**: INTERNAL-ONLY (`V_PROP_FREE`).
- **VERDICT**: KEEP.

### `_B_RFT` (line 90)
- **Purpose**: Rotation-translation coupling coefficient (the "B" of the RFT mobility matrix).
- **Signature**: derived, `BOT_R sin(alpha) cos(alpha) (C_N - C_T)` = **2.3412881e-9 m*Pa*s**.
- **Math / physics**: standard RFT coupling term. Correctly vanishes when `C_N = C_T` (isotropic drag gives no propulsion), which is the correct physical limit.
- **Citation status**: N-A.
- **Correctness**: none found.
- **Called by**: INTERNAL-ONLY.
- **VERDICT**: KEEP.

### `V_PROP_FREE` (line 92)
- **Purpose**: Free-swimming (unbounded fluid) translation speed of the rotating helix.
- **Signature**: derived, `(_B_RFT/_A_RFT)*OMEGA` = 3.8152008e-5 m/s = **38.152 um/s**. Comment says ~38.2; correct.
- **Math / physics**: force-free RFT swimming, `-A V + B omega = 0 => V = (B/A) omega`. Correct standard form for a bare helix with no cell body. Caveat worth recording for the paper: Rodenborn et al. 2013 PNAS (cited elsewhere in this project) is specifically a demonstration that RFT mispredicts helix propulsion relative to slender-body theory and experiment, sometimes substantially. Using RFT and citing Rodenborn is in tension.
- **Citation status**: CITED-BUT-UNVERIFIED (RFT block; see `_C_T` misattribution).
- **Correctness**: none found in the algebra.
- **Called by**: INTERNAL-ONLY (`V_PROP_WALL_RFT`).
- **VERDICT**: KEEP.

### `WALL_ENHANCEMENT` (line 95)
- **Purpose**: Multiplier converting free-swimming speed into near-wall speed; the swarm's entire transport speed hangs on it.
- **Signature**: scalar, 2.5 (dimensionless), "midpoint of 2-3x published range".
- **Math / physics**: a bare multiplier, no model.
- **Citation status**: CITED-BUT-UNVERIFIED. "Lauga & Powers 2009, Rep Prog Phys; Felderhof 2010" are named. I could not verify that either source reports a 2-3x **speed** enhancement for a rotating helix near a no-slip wall. I want to record my concern honestly rather than assert: the near-wall literature I am aware of reports much smaller effects for helical swimmers (order tens of percent), and wall proximity can also *reduce* speed. A 2.5x factor is a strong claim carried by a range with no page reference.
- **Correctness**: no arithmetic error. The scientific exposure is that this single unverified factor multiplies `V_PROP_WALL_FULL`, which is the speed used throughout production.
- **Called by**: `scripts/ecm_stepout_derivation.py`; internally by `V_PROP_WALL_RFT`.
- **VERDICT**: CITE — pin to a specific figure/table, or replace with a computed lubrication result.

### `V_PROP_WALL_RFT` (line 97)
- **Purpose**: Near-wall propulsion speed from RFT.
- **Signature**: derived, `V_PROP_FREE * WALL_ENHANCEMENT` = 9.5380020e-5 m/s = **95.380 um/s**. Comment says ~95.4; correct.
- **Math / physics**: multiplication only.
- **Citation status**: inherits an UNVERIFIED enhancement factor. Note a documentation defect outside this file: `CLAUDE.md` lists `V_PROP_WALL = 95.4 um/s (Rodenborn 2013)`. That attribution is wrong as a description of how the number is produced — the code produces it as Gray-Hancock RFT free speed times an uncited 2.5 wall factor sourced to Lauga & Powers / Felderhof. Rodenborn 2013 is not the origin of 95.4.
- **Correctness**: arithmetic correct.
- **Called by**: INTERNAL-ONLY (`V_PROP_WALL_FULL`).
- **VERDICT**: KEEP the value, FIX the `CLAUDE.md` attribution.

### `V_PROP_WALL_FULL` (line 98)
- **Purpose**: The production wall-propulsion speed symbol.
- **Signature**: alias of `V_PROP_WALL_RFT`, 9.538e-5 m/s.
- **Math / physics**: none.
- **Citation status**: inherits.
- **Correctness**: none found. The comment "replaces old 118.75 calibration" is good provenance hygiene.
- **Called by**: PROD — `bot.py`, `forces.py`, `sim_engine.py`; plus three `blender_demo/scripts/*`.
- **VERDICT**: KEEP.

### `ECM_STEPOUT_FREQ_HZ` (line 104)
- **Purpose**: Frequency at which magnetic torque can no longer keep the bot synchronous with the field inside tumour ECM; the basis of the "the bot is not stalled" claim.
- **Signature**: scalar, 124.8 Hz.
- **Math / physics**: claimed "derived from Brinkman effective viscosity" using `C_rot = (C_N sin^2 a + C_T cos^2 a) R^2 L` with `eta_eff = G''/(2 pi f)`. No numbers are shown in the file.
- **Citation status**: **UNCITED and CONTRADICTED BY THE PROJECT'S OWN DERIVATION.** See X4: `scripts/ecm_stepout_derivation.py` outputs 16.11 Hz, 0.0099 Hz and 307.98 Hz — none equal 124.8. Two of the three place step-out **below** the 25 Hz drive. The 124.8 figure comes from the other script, `scripts/ecm_speed_derivation.py`.
- **Correctness**: the arithmetic in the comment is self-consistent (`25/124.8 = 20.03%`), but the premise is not established. Also, the comment's `eta_eff = G''/(2 pi f)` is a loss-modulus-to-viscosity conversion that is only valid for a Maxwell-like linear viscoelastic response and needs its own justification against the Brinkman route the same paragraph invokes; two different effective-viscosity models are being blended.
- **Called by**: **nothing**. UNUSED (its influence is purely rhetorical, via the comment).
- **VERDICT**: FIX — reconcile the three formulas, publish the winner with its derivation, and if step-out really is 16 Hz then the 25 Hz drive frequency is the thing that must change.

### `ECM_BOT_SPEED_MS_SYNC_UPPER` (line 105)
- **Purpose**: Upper bound on ECM traversal speed (the synchronous, no-ECM-resistance limit).
- **Signature**: scalar, 95.4e-6 m/s.
- **Math / physics**: it is `V_PROP_WALL_RFT` re-typed as a literal.
- **Citation status**: N-A (a copy).
- **Correctness**: **BUG (latent).** Hardcoding 95.4e-6 instead of referencing `V_PROP_WALL_RFT` means any change upstream silently desynchronises this. The upstream value is actually 95.380e-6, so it is already 0.02% off.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (mark unused; if revived, alias the symbol rather than the number).

### `ECM_BOT_SPEED_MS` (line 106)
- **Purpose**: Bot translation speed inside tumour interstitium.
- **Signature**: scalar, 2.117e-7 m/s (0.2117 um/s).
- **Math / physics**: produced by `scripts/ecm_speed_derivation.py` via Jackson-James permeability `kappa = (r_f^2/(4 phi))(-ln phi - 0.931)` and Brinkman effective viscosity, giving `eta_eff = 0.628 Pa*s` (179.55x blood) and `v_ECM = 0.21 um/s`. The Jackson-James correlation is a real published form and is implemented in the standard shape.
- **Citation status**: **UNCITED as adopted.** The file itself says the value is "ESTIMATED", "NOT derivable from Brinkman-Ogston viscosity scaling against V_PROP_WALL (which would require phi_collagen > 100% - physically impossible)", and "set conservatively". Separately, the generating script prints `WARNING: Speed out of expected bounds (0.5 - 10 um/s)` about its own answer. So the number was adopted over its own generator's objection.
- **Correctness**: **The value has zero effect on any result** — proved in X7 by sweeping `bot_speed` over 9 orders of magnitude and getting bit-identical outputs, because `effective_stress` is computed and then discarded in `interstitial.compute_contact_stress`. The paragraph at lines 107-116 defending this number is therefore defending an inert parameter.
- **Called by**: PROD — imported by `interstitial.py:287`, but inert per above.
- **VERDICT**: QUARANTINE — mark clearly as "computed but discarded; has no effect on kills", so nobody reasons about therapy from it. If the SLS relaxation path is meant to be live, that is a separate `interstitial.py` fix.

### `INTERSTITIAL_DWELL_TIME_S` (line 117)
- **Purpose**: How long a bot remains in the interstitial kill zone per capillary entry; multiplies the number of contacts and therefore multiplies kills directly.
- **Signature**: scalar, 25.0 s.
- **Math / physics**: the comment offers an IFP argument ("at IFP = 7.56 mmHg, Darcy outflow opposes bot at ~0.2117 um/s"), but the Darcy calculation, the permeability used, and the 7.56 mmHg are not shown anywhere in the file. Internal arithmetic that IS checkable holds: `0.2117 um/s * 25 s = 5.29 um`, and `5.29/20 = 26.5%` of a 20 um zone, matching the comment.
- **Citation status**: **UNCITED**, and worse than uncited.
- **Correctness**: **The most serious defect in the file.** Line 116 states outright: *"25.0s is the conservative residence time that yields the physically honest 2.6 cancer kills/bot result."* That is a parameter selected to produce a desired outcome. It does not matter that the outcome is described as "honest"; the number was not derived and then evaluated, it was chosen because of what it produces. Every kill count in the paper is linear in this parameter, and `CLAUDE.md` already records that kill counts carry 1.9x-5.9x re-entry inflation on top of this. A reviewer who reads line 116 will discount the yield entirely.
- **Called by**: PROD — `sim_engine.py:63,594` (passed as `dwell_time=` into the interstitial kill).
- **VERDICT**: FIX — derive the dwell time from the IFP/Darcy argument with the numbers written out and cited, publish the resulting value whatever it is, and report kills as a function of dwell time (a sensitivity curve) rather than at one tuned point.

---

## Section: BLOOD PROPERTIES

### `RHO_BLOOD` (line 127)
- **Purpose**: Blood density; inertial and buoyancy terms.
- **Signature**: scalar, 1060 kg/m^3.
- **Math / physics**: none of its own.
- **Citation status**: UNCITED (no reference line attaches to it). 1060 is the standard textbook value; it is not controversial, but per the project's own rule it needs a source.
- **Correctness**: none found.
- **Called by**: PROD — `blood.py`.
- **VERDICT**: CITE.

### `VISC_0` (line 128)
- **Purpose**: Bulk whole-blood apparent viscosity; the reference viscosity throughout.
- **Signature**: scalar, 3.5e-3 Pa*s.
- **Math / physics**: used as the Newtonian reference in `GAMMA_0 = 6 pi eta R_eff` and in the Casson model in `blood.py`.
- **Citation status**: CITED-BUT-UNVERIFIED, and the reference appears garbled. The file says "Pries et al. 1992, Circ Res 75:904-915". Circulation Research volume 75 is 1994, not 1992; the well-known Pries 1992 blood-viscosity paper is in Am J Physiol. So the year and the volume do not belong to the same paper. I could not resolve which was intended.
- **Correctness**: the value 3.5 mPa*s is standard and I found no error. Separate defect: `_C_T`/`_C_N` hardcode `3.5e-3` instead of importing `VISC_0`, so the RFT block will not track a change here.
- **Called by**: PROD — `blood.py`; internally by `GAMMA_0`.
- **VERDICT**: CITE (fix the reference) and FIX the hardcoded duplicate in the RFT block.

### `TAU_Y` (line 133)
- **Purpose**: Casson yield stress of blood; sets the low-shear plug behaviour.
- **Signature**: scalar, 14e-3 Pa.
- **Math / physics**: Casson model, `sqrt(tau) = sqrt(tau_y) + sqrt(eta_inf * gammadot)`. `blood.py:54` calls `casson_viscosity(shear_rate, TAU_Y, ETA_INF)`, so the standard two-parameter Casson form is being used, which is correct in shape.
- **Citation status**: CITED-BUT-UNVERIFIED, with a units concern I want on the record. The comment attributes "PUBLISHED standard for Hct=45%: 14.0 mPa" to Kim et al. 2009 and Kim et al. 2011. Two problems: (a) the surrounding paragraph is about **viscosity** (Pries) and the quoted unit is written "mPa", one character away from the "mPa*s" of the viscosity discussion, so there is a real risk a viscosity figure has been adopted as a yield stress; (b) the classical Casson yield stress for blood at Hct ~40-45% (Merrill and successors) is nearer 4-10 mPa, which is exactly the `TAU_Y_LEGACY = 4e-3` value this constant replaced. Raising the yield stress 3.5x is a substantive physical change and the justification given is one unverified line.
- **Correctness**: no arithmetic error. The units/provenance risk above is the issue.
- **Called by**: PROD — `blood.py`, `bot.py`, `forces.py`.
- **VERDICT**: CITE — quote the exact number, its units, and the Hct it was measured at, from one named paper.

### `TAU_Y_LEGACY` (line 134)
- **Purpose**: Preserved previous value of the Casson yield stress.
- **Signature**: scalar, 4e-3 Pa.
- **Math / physics**: none.
- **Citation status**: N-A (a historical record).
- **Correctness**: none. Keeping it is correct under the project's no-deletion rule.
- **Called by**: **nothing**. UNUSED (by design).
- **VERDICT**: QUARANTINE (already effectively marked; add an explicit "superseded, retained for provenance" tag).

### `ETA_INF` (line 135)
- **Purpose**: High-shear-limit viscosity in the Casson model.
- **Signature**: scalar, 3.0e-3 Pa*s.
- **Math / physics**: the `eta_inf` of the Casson equation. Correct role.
- **Citation status**: **UNCITED.** No reference at all. It is physically sensible that `ETA_INF < VISC_0` (shear thinning), and 3.0 mPa*s is a common asymptotic value, but there is no source.
- **Correctness**: none found.
- **Called by**: PROD — `blood.py`, `bot.py`.
- **VERDICT**: CITE.

### `HEMATOCRIT` (line 137)
- **Purpose**: RBC volume fraction; drives Fahraeus-Lindqvist and margination.
- **Signature**: scalar, 0.45 (dimensionless).
- **Math / physics**: none of its own, but it passes a genuine internal cross-check: `D_RBC = 5e6/uL = 5e15/m^3`, times a physiological MCV of 90 fL, gives exactly `0.45`. Verified. The blood-cell block and the hematocrit are mutually consistent.
- **Citation status**: UNCITED explicitly, but 45% is the standard male reference value and it is corroborated by the `D_RBC` cross-check above.
- **Correctness**: none found. This is one of the better-behaved constants.
- **Called by**: PROD — `blood.py`, `bot.py`, `sim_engine.py`.
- **VERDICT**: KEEP.

### `RBC_DIAMETER` (line 138)
- **Purpose**: RBC diameter.
- **Signature**: scalar, 8e-6 m.
- **Math / physics**: duplicates `2 * R_RBC = 8e-6` defined at line 353.
- **Citation status**: UNCITED (8 um is textbook).
- **Correctness**: redundant duplicate of `R_RBC`. Not wrong, but two symbols for one dimension is a divergence risk.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

---

## Section: CARDIAC CYCLE

### `HEART_RATE_HZ` (line 143)
- **Purpose**: Cardiac frequency; drives the pulsatile flow term and the Womersley number.
- **Signature**: scalar, 1.2 Hz.
- **Math / physics**: `1.2 * 60 = 72 bpm`. Consistent with the comment.
- **Citation status**: N-A (a standard resting physiological choice, and stated as such).
- **Correctness**: none found.
- **Called by**: PROD — `blood.py`, `bot.py`, `sim_engine.py`.
- **VERDICT**: KEEP.

### `SYSTOLIC_RATIO` (line 144)
- **Purpose**: Ratio of peak systolic to mean velocity; sets the amplitude of the pulsatile waveform.
- **Signature**: scalar, 1.6 (dimensionless).
- **Math / physics**: a waveform shape factor, no model.
- **Citation status**: **UNCITED.** For a peripheral muscular artery with a triphasic waveform the peak/mean ratio is typically much larger than 1.6 (often 4-6), so this is not obviously a peripheral-artery number. Note also it appears to conflict in role with `PULSE_AMP = 0.30` (line 256), which is described as "velocity pulsatility amplitude" — two constants apparently parameterising the same waveform, used by different modules (`blood.py` vs `bot.py`).
- **Correctness**: no arithmetic error; the physiological realism and the duplication with `PULSE_AMP` both need resolving.
- **Called by**: PROD — `blood.py`.
- **VERDICT**: CITE.

### `COMPLIANCE_AMP` (line 145)
- **Purpose**: Fractional arterial wall displacement per beat.
- **Signature**: scalar, 0.04 (4%).
- **Math / physics**: a radial strain amplitude, applied as `r(t) = r0 (1 + amp sin(...))` style modulation.
- **Citation status**: CITED-BUT-UNVERIFIED. "muscular arteries 3-5% compliance (Nichols & O'Rourke 2005)" is a real standard textbook; no chapter or page. Note 4% is the midpoint of the quoted range, so the choice is at least stated.
- **Correctness**: none found.
- **Called by**: PROD — `blood.py`, `sim_engine.py`.
- **VERDICT**: CITE (add page).

### `CARDIAC_PHASE_DEFAULT` (line 147)
- **Purpose**: Default phase offset into the cardiac cycle.
- **Signature**: scalar, 0.0 (dimensionless phase).
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: none.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

---

## Section: VESSEL GEOMETRY

### `ARTERY_RADIUS` (line 152)
- **Purpose**: Mean lumen radius of the ulnar artery model; sets the wall position bots are pinned against.
- **Signature**: scalar, 1.332e-3 m.
- **Math / physics**: claimed to be the mean of the `r` column of `centerline_blender_FULL.csv` over n=394 stations.
- **Citation status**: CITED to a primary artifact in the repo, and **I VERIFIED IT.** Recomputed from the CSV: `mean r = 1.331610e-3 m`, relative difference 0.029%. The min/max claims also check out: `min 3.6796e-4 at s=0.0829 m` and `max 1.83707e-3 at s=0.0010 m`, matching the comment's "min 0.368mm (s=83mm), max 1.837mm (s=1mm)" exactly.
- **Correctness**: none found. This is the best-documented and best-verified constant in the file, and it is the template the rest should follow.
- **Called by**: PROD — `sim_engine.py` (lines 231, 388).
- **VERDICT**: KEEP.

### `ARTERY_RADIUS_EFF` (line 158)
- **Purpose**: Claimed resistance-weighted effective radius for Hagen-Poiseuille flow through the tapered vessel.
- **Signature**: scalar, 1.252e-3 m.
- **Math / physics**: For Poiseuille resistance `R = integral 8 eta / (pi r^4) ds`, the equivalent uniform radius is `R_eff = (L / integral(ds/r^4))^(1/4)`. **I recomputed this from the same CSV and got 1.1231e-3 m** (trapezoidal: 1.1240e-3; using `L = 0.242` instead of the CSV arclength: 1.1135e-3). The stated 1.252e-3 is **10.3% off** and does not match any weighting I tried: mean 1.3316e-3, RMS 1.3503e-3, median 1.3213e-3, geometric mean 1.3106e-3, `(<r^-4>)^(-1/4)` 1.1329e-3. **The number is not reproducible from the described method.**
- **Citation status**: UNCITED and unreproducible.
- **Correctness**: **BUG (two).** (a) the value does not follow from the stated `1/r^4` weighting; (b) the comment asserts *"this is what run_swarm_fast uses for the occluded volumetric flow Q"* and that is **false** — grep finds zero references to `ARTERY_RADIUS_EFF` anywhere in the repo. `sim_engine.py` imports `ARTERY_RADIUS`, not `ARTERY_RADIUS_EFF`. A comment describing production behaviour that does not exist is exactly the kind of claim that will end up in a methods section.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: FIX — either delete the false usage claim and mark the constant unused, or recompute it correctly (1.123e-3) and wire it in.

### `ARTERY_LENGTH` (line 159)
- **Purpose**: Arc length of the modelled artery; sets residence time and the axial coordinate range.
- **Signature**: scalar, 0.242 m (242 mm).
- **Math / physics**: should equal `max(s) - min(s)` of the centerline. **Measured from the CSV: 0.25045687 m.** The constant is **3.4% short** (8.5 mm missing).
- **Citation status**: cited to the same CSV as `ARTERY_RADIUS`, but unlike `ARTERY_RADIUS` it does not match the file.
- **Correctness**: **BUG.** A 3.4% length error propagates into transit time and into any per-unit-length rate. It also means the axial domain and the centerline disagree at the distal end, which is where the tumour gates sit (`CLAUDE.md` lists gates out to 76.83 mm, so this particular consequence is probably benign, but the mismatch is real).
- **Called by**: PROD — `sim_engine.py`.
- **VERDICT**: FIX — set to 0.25046, or state explicitly which sub-segment 0.242 refers to.

### `V_CENTER` (line 160)
- **Purpose**: Reference centerline blood velocity.
- **Signature**: scalar, 250e-3 m/s (25 cm/s).
- **Math / physics**: used as the peak/reference of the Poiseuille-plus-Womersley profile.
- **Citation status**: **UNCITED.** "Ref: typical Doppler ulnar artery measurements" names no study, no cohort, no value.
- **Correctness**: **BUG (naming/semantics).** The inline label says "mean centerline velocity (normal, non-occluded)" while the very next comment line says "Near peak systolic". A constant cannot be both the mean and near the peak. Typical ulnar artery time-averaged mean velocity is well below 25 cm/s while peak systolic is well above it, so which one this is materially changes transit time and shear. This is precisely the kind of ambiguity the audit brief warns about.
- **Called by**: PROD — `blood.py`, `bot.py`, `emf_environment.py`, `sim_engine.py`; plus four visualization scripts.
- **VERDICT**: FIX (decide mean vs peak, rename accordingly) and CITE.

---

## Section: TUMOR PROPERTIES

### `TUMOR_RADIUS` (line 167)
- **Purpose**: Radius of the modelled sarcoma; sets the tumour zone extent.
- **Signature**: scalar, 6e-3 m (12 mm diameter).
- **Math / physics**: none.
- **Citation status**: **UNCITED.** A scenario choice, which is legitimate, but it should be labelled as a scenario parameter rather than sitting in a physical-constants file with no provenance.
- **Correctness**: none found.
- **Called by**: PROD — `tumor.py`; plus two Blender visualization scripts.
- **VERDICT**: CITE (or reclassify as a scenario parameter).

### `TUMOR_STIFFNESS` (line 168)
- **Purpose**: Tumour ECM Young's modulus; the "stiff side" of the mechanical contrast.
- **Signature**: scalar, 12000 Pa.
- **Math / physics**: enters `ECM_RATIO` and the tumour mechanics in `tumor.py`.
- **Citation status**: **UNCITED for sarcoma specifically, and the file says so** (line 174: "LIMITATION: No published sarcoma-specific stiffness measurement"). A range is given for other tumours (breast 4 kPa Paszek 2005, liver 12 kPa, colon 5-68 kPa) and 12 kPa is asserted as "mid-range for sarcoma" by analogy. That is an honest declaration of a gap, which I credit, but it remains uncited.
- **Correctness**: none found.
- **Called by**: PROD — `tumor.py`; internally by `ECM_RATIO`.
- **VERDICT**: CITE.

### `HEALTHY_STIFFNESS` (line 169)
- **Purpose**: Healthy tissue ECM modulus; the "soft side" of the contrast.
- **Signature**: scalar, 5000 Pa.
- **Math / physics**: enters `ECM_RATIO`.
- **Citation status**: CITED-BUT-UNVERIFIED (Discher 2005, forearm muscle ECM). Discher, Janmey & Wang 2005 Science 310:1139 is a real and appropriate review; I could not confirm 5 kPa is the forearm-muscle figure it gives (values around 8-17 kPa for muscle are also commonly quoted from it).
- **Correctness**: none found. **Credit where due:** lines 175-178 record a real sensitivity study (selectivity 98.2/98.2/98.4% at E_healthy = 500/2000/5000 Pa) with a pointer to `docs/healthy_stiffness_sensitivity.txt`, and correctly conclude selectivity is not driven by this parameter. That is exactly the right way to handle an uncertain constant, and it is the only such study in the file.
- **Called by**: PROD — `bot.py`, `tumor.py`; internally by `ECM_RATIO`.
- **VERDICT**: CITE (page number), otherwise exemplary.

### `ECM_RATIO` (line 179)
- **Purpose**: Tumour-to-healthy stiffness contrast.
- **Signature**: derived, `TUMOR_STIFFNESS/HEALTHY_STIFFNESS` = **2.4** exactly. Verified.
- **Math / physics**: a ratio; correct.
- **Citation status**: N-A (derived), inherits from its two inputs.
- **Correctness**: none found. The note at lines 180-181 explaining that a 24x figure elsewhere refers to loose interstitial ECM at 500 Pa is a useful disambiguation and should be kept.
- **Called by**: PROD — `tumor.py`.
- **VERDICT**: KEEP.

---

## Section: LYSIS THRESHOLDS (self-declared deprecated)

Note applying to all four: the file marks these DEPRECATED at line 184-188 and states they feed only
`lysis.py` and the unreachable `run_swarm()`. I verified the surrounding claim: `sim_engine.py:84`
does import from `lysis`, and `lysis.py:99-101` uses these thresholds in `check_lysis`, but grepping
inside `run_swarm_fast` (the production entry point, `sim_engine.py:1027`) finds no lysis, fatigue,
`LYSIS_*` or `FATIGUE` symbols. The deprecation claim holds for the production path.

### `LYSIS_CANCER_PA` (line 189)
- **Purpose**: Legacy stress threshold for cancer-cell lysis in the retired stress-x-time fatigue model.
- **Signature**: scalar, 35000 Pa.
- **Math / physics**: `lysis.py:20` forms `FATIGUE_THRESH_CANCER = LYSIS_CANCER_PA * LYSIS_CANCER_TIME` (a stress-time product, units Pa*s) and `lysis.py:99` uses `stress >= LYSIS_CANCER_PA and contact_time >= LYSIS_CANCER_TIME`.
- **Citation status**: UNCITED (no source, marked deprecated).
- **Correctness**: none found within the deprecated model; not reachable from production.
- **Called by**: `lysis.py` only.
- **VERDICT**: QUARANTINE (already marked; keep the marking).

### `LYSIS_CANCER_TIME` (line 190)
- **Purpose**: Legacy contact-time threshold for cancer lysis.
- **Signature**: scalar, 0.135 s.
- **Math / physics**: as above.
- **Citation status**: UNCITED.
- **Correctness**: none found.
- **Called by**: `lysis.py` only.
- **VERDICT**: QUARANTINE.

### `LYSIS_HEALTHY_PA` (line 191)
- **Purpose**: Legacy stress threshold for healthy-cell lysis.
- **Signature**: scalar, 55000 Pa.
- **Math / physics**: as above. Note the legacy contrast was `55000/35000 = 1.57x` in stress and `0.5/0.135 = 3.7x` in time, versus the live model's `3.83/1.5 = 2.55x` in membrane tension. Different mechanisms, different contrasts; worth recording so nobody quotes the old ratio.
- **Citation status**: UNCITED.
- **Correctness**: none found.
- **Called by**: `lysis.py` only.
- **VERDICT**: QUARANTINE.

### `LYSIS_HEALTHY_TIME` (line 192)
- **Purpose**: Legacy contact-time threshold for healthy lysis.
- **Signature**: scalar, 0.5 s.
- **Math / physics**: as above.
- **Citation status**: UNCITED.
- **Correctness**: none found.
- **Called by**: `lysis.py` only.
- **VERDICT**: QUARANTINE.

---

## Section: SAFETY

### `K_PER_CELL` (line 197)
- **Purpose**: Moles of potassium released per lysed cell; the basis of the tumour-lysis-syndrome safety check.
- **Signature**: scalar, 3.86e-13 mol/cell.
- **Math / physics**: **I reverse-engineered the derivation and it is exact.** A sphere at `R_CANCER = 8.5e-6 m` has volume `(4/3) pi r^3 = 2.5724408e-15 m^3`; at an intracellular potassium concentration of 150 mmol/L = 150 mol/m^3 this gives `3.8586612e-13 mol` (Wolfram-confirmed). Stated value 3.86e-13. At 140 mM it would be 3.60e-13, so the intended concentration is specifically 150 mM.
- **Citation status**: **UNCITED.** Neither the derivation nor the 150 mM intracellular potassium figure appears in the file. The derivation is sound and standard; it simply is not written down.
- **Correctness**: no error. One coupling note: the derivation silently depends on `R_CANCER = 8.5e-6`, while the interstitial model uses `CANCER_CELL_R_EFF = 7.95e-6`. At 7.95 um the value would be `3.16e-13`, i.e. 18% lower. So the safety model and the kill model disagree about how big a cancer cell is.
- **Called by**: PROD — `lysis.py`, `sim_engine.py`.
- **VERDICT**: CITE — write the two-line derivation into the file and cite the 150 mM intracellular [K+].

### `K_DANGER_MMOL_L` (line 198)
- **Purpose**: Serum potassium threshold above which tumour lysis syndrome is clinically dangerous.
- **Signature**: scalar, 6.0 mmol/L.
- **Math / physics**: a comparison threshold.
- **Citation status**: CITED by name ("Cairo-Bishop"). The Cairo-Bishop laboratory TLS definition does use potassium >= 6.0 mmol/L, so the value matches the named criterion. The full reference (Cairo & Bishop 2004, Br J Haematol 127:3-11) is not given in the file.
- **Correctness**: none found.
- **Called by**: PROD — `lysis.py`.
- **VERDICT**: KEEP (add the full reference).

### `RENAL_CLEARANCE` (line 199)
- **Purpose**: Rate at which the kidneys clear the released potassium; the sink in the safety balance.
- **Signature**: scalar, 5.8e-5 mol/min.
- **Math / physics**: converting, `5.8e-5 mol/min * 1440 min/day = 0.0835 mol/day = 83.5 mmol/day`, which sits inside the normal 40-120 mmol/day urinary potassium excretion range. So the value is physiologically plausible, and I state that as my own check, not as the file's.
- **Citation status**: **UNCITED.** No source at all for a constant that directly determines whether the therapy is declared safe.
- **Correctness**: none found. Modelling caveat worth recording: renal potassium excretion is not a fixed zero-order rate, it is load- and aldosterone-dependent, so a constant sink will understate risk during a rapid lysis burst.
- **Called by**: PROD — `lysis.py`.
- **VERDICT**: CITE.

---

## Section: SURFACE INTERACTIONS

### `MU_WALL` (line 204)
- **Purpose**: Friction coefficient between the bot's DLC face and the endothelium; converts the pinning normal force into a retarding force.
- **Signature**: scalar, 0.30 (dimensionless).
- **Math / physics**: Coulomb friction, `f = mu * N`, with `N = F_GRAD_0 * (gradient/0.5)` in `bot.py:259`. Standard form.
- **Citation status**: CITED-BUT-UNVERIFIED and probably inapplicable. "Bhushan 2005, Wear 259:1507-1531" is a real DLC tribology venue, but DLC friction coefficients reported there are for DLC against hard counterfaces in air or water, typically 0.05-0.2, not for DLC sliding on a hydrated, glycocalyx-covered endothelium. Transferring a dry/solid tribology number to a lubricated biological interface needs its own justification.
- **Correctness**: no arithmetic error. Note it is numerically duplicated by `MU_K_BASE = 0.30` (line 261), an unused second friction constant.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: CITE.

### `HAMAKER` (line 206)
- **Purpose**: Hamaker constant for the van der Waals attraction in the DLC-water-cell DLVO balance.
- **Signature**: scalar, 1e-19 J.
- **Math / physics**: enters DLVO as `F_vdW = -A R / (6 h^2)` for sphere-plane. Used in `bot.py`.
- **Citation status**: CITED-BUT-UNVERIFIED. "Israelachvili 2011, Intermolecular and Surface Forces" is the right book but no table or page is given. My own sanity check: across water, most condensed-phase Hamaker constants are ~0.4-4e-20 J; carbon/graphitic materials are at the high end and 1e-19 J is defensible for a carbon-water-organic system, but it is at the top of the plausible band, which biases the model toward adhesion.
- **Correctness**: none found.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: CITE (table and page).

### `DEBYE_LENGTH` (line 208)
- **Purpose**: Electrostatic screening length in blood; sets the range of the DLVO repulsion.
- **Signature**: scalar, 1e-9 m.
- **Math / physics**: **derivable and I checked it.** For a 1:1 electrolyte at 25 C, `kappa^-1 [nm] = 0.304 / sqrt(I [M])`; at blood ionic strength I ~ 0.15 M this gives **0.785 nm**. So 1 nm is a rounded-up but correct order and within ~27% of the physiological value.
- **Citation status**: **UNCITED** (no reference line), even though it is trivially derivable.
- **Correctness**: none found; the derivation supports it.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: CITE (one line: ionic strength and the Debye formula).

### `ZETA_BOT` (line 209)
- **Purpose**: Bot surface zeta potential; the repulsive side of DLVO.
- **Signature**: scalar, -30e-3 V (-30 mV).
- **Math / physics**: enters the DLVO electrostatic term, which goes as `zeta_1 * zeta_2`.
- **Citation status**: **UNCITED.** No measurement, no source. -30 mV is a common "colloidally stable" round number, which is precisely why it needs a source rather than an assumption.
- **Correctness**: none found. Sign is correct (both surfaces negative, hence repulsive).
- **Called by**: PROD — `bot.py`.
- **VERDICT**: CITE.

### `ZETA_WALL` (line 210)
- **Purpose**: Endothelial surface zeta potential.
- **Signature**: scalar, -20e-3 V (-20 mV).
- **Math / physics**: as above.
- **Citation status**: **UNCITED.**
- **Correctness**: none found.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: CITE.

### `GLYCOCALYX_THICKNESS` (line 211)
- **Purpose**: Thickness of the endothelial surface layer; the standoff distance that keeps the bot off the bare membrane.
- **Signature**: scalar, 0.5e-6 m (500 nm).
- **Math / physics**: a geometric standoff.
- **Citation status**: CITED and the value matches the source's known content. Weinbaum, Tarbell & Damiano 2007, Ann Rev Biomed Eng 9:121-167, is the standard glycocalyx review and reports an endothelial surface layer of roughly 400-500 nm in vivo. Volume, pages and year all check out as a real reference.
- **Correctness**: none found.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: KEEP.

---

## Section: ENVIRONMENT

### `G` (line 217)
- **Purpose**: Standard gravitational acceleration.
- **Signature**: scalar, 9.81 m/s^2.
- **Math / physics**: none.
- **Citation status**: N-A (universally known).
- **Correctness**: none.
- **Called by**: `scripts/ecm_stepout_derivation.py`; internally by `G_AXIAL`.
- **VERDICT**: KEEP.

### `G_AXIAL` (line 218)
- **Purpose**: Component of gravity along the vessel axis for a forearm held at 30 degrees; sets the sedimentation/axial-drift bias.
- **Signature**: derived, `G * sin(30 deg)` = **4.905 m/s^2**. Verified.
- **Math / physics**: correct trigonometric projection.
- **Citation status**: N-A for the trigonometry; the 30-degree posture is an UNCITED scenario assumption but is clearly labelled as such.
- **Correctness**: none found.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: KEEP.

### `K_BOLTZMANN` (line 219)
- **Purpose**: Boltzmann constant for thermal (Brownian) forcing.
- **Signature**: scalar, 1.381e-23 J/K.
- **Math / physics**: enters `D = kT/gamma` (Stokes-Einstein) and the Brownian force amplitude.
- **Citation status**: N-A. CODATA exact value is 1.380649e-23; 1.381e-23 is correct to 4 significant figures.
- **Correctness**: none.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: KEEP.

### `T_BODY` (line 220)
- **Purpose**: Body temperature in kelvin.
- **Signature**: scalar, 310.15 K.
- **Math / physics**: `37 + 273.15 = 310.15`. Correct.
- **Citation status**: N-A.
- **Correctness**: none.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: KEEP.

---

## Section: SIMULATION PARAMETERS

### `DT` (line 225)
- **Purpose**: Integration timestep.
- **Signature**: scalar, 2e-3 s.
- **Math / physics**: none of its own, but it is the exponent base of `FATIGUE_DECAY` and the implicit denominator of `IMMUNE_HALT_PROB`.
- **Citation status**: **UNCITED as a claim.** "verified by convergence test" names no test, no file, no result. There is no artifact I could find to check. Under the project's own rules, a numerical claim without a reproducible check is not verified.
- **Correctness**: no error in the value. Sanity: at `V_PROP_WALL_FULL = 95.4 um/s`, one step advances the bot 0.19 um, which is 13% of `BOT_R` — plausible for stability, but that is my estimate, not the file's evidence.
- **Called by**: PROD — `bot.py`, `immune.py`, `lysis.py`, `sim_engine.py`; plus `make_demo_video.py` and two Blender scripts. Internally by `FATIGUE_DECAY`.
- **VERDICT**: CITE (point to the convergence-test artifact, or run and record one).

### `MAX_T_WALL` (line 226)
- **Purpose**: Maximum simulated treatment duration.
- **Signature**: scalar, 1200.0 s.
- **Math / physics**: `1200 s = 20 min`, matching the comment.
- **Citation status**: N-A (a clinical scenario choice).
- **Correctness**: none found. Note the sanity benchmark in `CLAUDE.md` uses 120 s and the reference benchmark 300 s, so this ceiling is not the operating point.
- **Called by**: PROD — `bot.py`, `sim_engine.py`.
- **VERDICT**: KEEP.

### `EVIDENCE_THRESHOLD` (line 227)
- **Purpose**: Bayesian evidence level a bot must accumulate before attempting capillary entry; the targeting gate.
- **Signature**: scalar, 0.35 (dimensionless log-odds/evidence units).
- **Math / physics**: compared directly against `bot.evidence` in `sim_engine.py:403,407,918` and used to scale steering at 457, 465, 923, 927. There is no stated prior, likelihood or update rule in this file, so "Bayesian" is a label rather than a specified model.
- **Citation status**: **UNCITED.** A tuning parameter with no derivation.
- **Correctness**: no error found. Note `CLAUDE.md` states that `run_swarm_fast` now uses "entry by wall-proximity+geometry (no ground-truth evidence gate)"; grep shows `EVIDENCE_THRESHOLD` is nonetheless referenced at `sim_engine.py:918,923,927` inside the fast path via an `aggregate_evidence` variable, so the constant is live in a modified role. The documentation and the code do not clearly agree on what the gate now is.
- **Called by**: PROD — `bot.py`, `emf_environment.py`, `sim_engine.py`.
- **VERDICT**: CITE (or reclassify explicitly as a tuned control parameter with a sensitivity sweep).

### `EVIDENCE_RATE_TUMOR` (line 228)
- **Purpose**: Rate at which evidence accumulates while a bot is in the tumour zone.
- **Signature**: scalar, 0.08 per second.
- **Math / physics**: `evidence += rate * dt`, a linear accumulator (not a Bayesian update).
- **Citation status**: **UNCITED.** The only provenance given is "(monolith line 3697)", which is a pointer to the project's own retired code. Self-reference is not a citation.
- **Correctness**: no error found. With `EVIDENCE_THRESHOLD = 0.35` this implies 4.4 s in-zone before entry is permitted, which is a checkable and reportable design fact that should be stated.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: CITE.

---

## Section: AI MODELS

### `CNN_CLASSES` (line 233)
- **Purpose**: Number of tissue classes the perception CNN outputs.
- **Signature**: scalar, 4 (count).
- **Math / physics**: N-A (network architecture).
- **Citation status**: N-A.
- **Correctness**: none found.
- **Called by**: PROD — `ai_models.py`.
- **VERDICT**: KEEP.

### `BC_ACTIONS` (line 234)
- **Purpose**: Behavioural-cloning action-space size.
- **Signature**: scalar, 4 (count).
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: none found.
- **Called by**: PROD — `ai_models.py`.
- **VERDICT**: KEEP.

### `PPO_STATE_DIM` (line 235)
- **Purpose**: Observation vector width for the PPO controller.
- **Signature**: scalar, 12 (count).
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: none found here, but this value must match the shipped `ppo_v3_real_best.pth` checkpoint or loading will fail or, worse, silently mis-slice the observation. There is no assertion in this file tying the two together. Not a defect in `constants.py` itself; recorded as a coupling risk.
- **Called by**: PROD — `ai_models.py`.
- **VERDICT**: KEEP.

### `PPO_HIDDEN` (line 236)
- **Purpose**: PPO hidden-layer widths.
- **Signature**: list, `[128, 64]`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: minor software note, not physics: this is a **mutable** module-level object in a constants module. Any importer that mutates it changes it for every other importer. Everything else in the file is an immutable scalar.
- **Called by**: PROD — `ai_models.py`.
- **VERDICT**: KEEP (consider making it a tuple).

---

## Section: IMMUNE SYSTEM

### `IMMUNE_HALT_PROB` (line 241)
- **Purpose**: Per-timestep probability that a bot is captured and halted by the immune system.
- **Signature**: scalar, 1e-5 **per timestep** (not per second).
- **Math / physics**: a per-step Bernoulli probability. **This is the wrong parameterisation.** A per-step probability is not a physical quantity: at `DT = 2e-3` it implies a hazard rate of `5e-3 /s` (mean survival 200 s), but halve the timestep and the physical capture rate halves too. A rate in s^-1 converted with `p = 1 - exp(-lambda dt)` would be dt-invariant; this is not.
- **Citation status**: **UNCITED.**
- **Correctness**: **BUG (latent, currently dormant).** dt-dependent physics. Dormant only because the constant is unused.
- **Called by**: **nothing**. UNUSED — `immune.py` does not import it.
- **VERDICT**: QUARANTINE (mark unused AND mark the dt-dependence so it is not revived as-is).

### `MACROPHAGE_SPEED` (line 242)
- **Purpose**: Macrophage migration speed; enters the bot-macrophage encounter rate.
- **Signature**: scalar, 10e-6 **m/s** (10 um/s).
- **Math / physics**: `immune.py:77` computes `v_rel = bot_velocity + MACROPHAGE_SPEED` and `immune.py:78` returns `macrophage_density * sigma * v_rel` with `sigma = pi (BOT_R + R_mac)^2`. That is the standard kinetic-theory collision-rate form `Z = n sigma v_rel`, correctly implemented.
- **Citation status**: CITED-BUT-UNVERIFIED, and **I believe the units are wrong by a factor of ~60**. The comment says "Pixley 2012, Int J Cell Biol — macrophage migration 5-20 um/s". Macrophage crawling speeds in the literature are conventionally quoted in **um/min**, typically single digits; 10 um/s would be 600 um/min, which for a ~20 um cell means traversing 30 body lengths per minute by amoeboid crawling. I did not obtain Pixley 2012 and so I flag this as a strong suspicion of a per-second / per-minute slip, not a proven error. It needs checking against the paper.
- **Correctness**: if the 60x slip is real, the encounter rate is overestimated 60x in the macrophage term. Mitigating factor I checked: `bot_velocity` is ~9.5e-5 m/s, so `MACROPHAGE_SPEED` contributes only ~10% of `v_rel`; correcting it to 1.67e-7 m/s would change the encounter rate by about 10%, not 60x. So the consequence is modest, but the constant as written is very likely dimensionally wrong.
- **Called by**: PROD — `immune.py`.
- **VERDICT**: FIX (verify against Pixley 2012 and convert to m/s explicitly, showing the conversion).

---

## Section: VELOCITY MODEL

### `F_GRAD_0` (line 250)
- **Purpose**: The gradient pinning force actually used by the production kill path; with `DLC_AMPLIFICATION` it sets every membrane-tension increment (X8).
- **Signature**: scalar, 1.054e-10 N.
- **Math / physics**: stated as `1.2 nN x VOL_RATIO` with `VOL_RATIO = (1.5^2 * 20)/(4.0^2 * 32)`. **I verified the arithmetic exactly**: `VOL_RATIO = 45/512 = 0.087890625`, and `1.2e-9 * 0.087890625 = 1.0546875e-10`, matching 1.054e-10. So the stated computation reproduces the number.
- **Citation status**: **UNCITED at the root.** The 1.2 nN force for the "original 4 um bot" has no source anywhere in the file or the repo. The whole kill magnitude therefore traces back to an unsourced nanonewton. Additionally, `VOL_RATIO` scales as `R^2 L`, i.e. a **solid-cylinder** volume scaling, which is inconsistent with the **hollow-shell** model used for `V_MAG`; the two magnetics models in this file do not agree with each other.
- **Correctness**: arithmetic correct. Two structural problems: (a) it duplicates `F_GRAD = 1.0840e-10` to within 2.85%, with different modules importing different symbols (see `F_GRAD`); (b) the scaling law contradicts `V_MAG`. The file's own note at lines 252-255 acknowledges the 2.85% split and calls both "valid within measurement uncertainty" — but there is no measurement, so there is no measurement uncertainty to appeal to.
- **Called by**: PROD — `bot.py:233,259`, `sim_engine.py:387,820,979,1035`; plus `training/train_ppo_real.py`, `training/train_ppo_v3.py`.
- **VERDICT**: CITE — this is the second most consequential uncited number in the file after `GRAD_B`, because kills are linear in it.

### `PULSE_AMP` (line 256)
- **Purpose**: Amplitude of the velocity pulsatility applied to the bot.
- **Signature**: scalar, 0.30 (dimensionless fraction).
- **Math / physics**: a sinusoidal modulation amplitude on velocity.
- **Citation status**: **UNCITED.** The comment usefully distinguishes it from wall compliance ("NOT wall compliance"), which is good, but no source. See also the apparent overlap with `SYSTOLIC_RATIO = 1.6` in `blood.py`: two constants describing pulsatile amplitude, consumed by different modules, neither reconciled with the other.
- **Correctness**: no error found; the duplication of role is the concern.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: CITE.

### `WOMERSLEY_PHASE_COEFF` (line 257)
- **Purpose**: Phase lag between pressure gradient and flow in pulsatile flow.
- **Signature**: scalar, 0.35 (dimensionless).
- **Math / physics**: **Not a standard Womersley quantity.** In Womersley's solution the phase lag is not a free constant; it follows from the Womersley number `alpha = R sqrt(omega rho / mu)` via Bessel functions of complex argument. For this vessel, `alpha = 1.332e-3 * sqrt(2 pi * 1.2 * 1060 / 3.5e-3) ~ 3.1`, and the phase lag is then determined, not chosen. Hardcoding a coefficient labelled "Womersley" replaces a derivable quantity with a fitted one.
- **Citation status**: **UNCITED**, and the name implies a model the implementation does not solve.
- **Correctness**: no arithmetic error, but the model is a stand-in for Womersley rather than Womersley.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: CITE (or derive it from the actual Womersley number and remove the free parameter).

### `MU_K_BASE` (line 261)
- **Purpose**: Base kinetic friction coefficient (a second, unused friction model).
- **Signature**: scalar, 0.30 (dimensionless).
- **Math / physics**: none applied.
- **Citation status**: **UNCITED**, and numerically duplicates `MU_WALL = 0.30`.
- **Correctness**: dead duplicate.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `MU_K_STD` (line 262)
- **Purpose**: Spatial standard deviation of the friction coefficient.
- **Signature**: scalar, 0.08 (dimensionless).
- **Math / physics**: none applied.
- **Citation status**: UNCITED.
- **Correctness**: none found.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `MU_K_MIN` (line 263)
- **Purpose**: Lower clamp on the spatially varying friction coefficient.
- **Signature**: scalar, 0.10.
- **Math / physics**: none applied.
- **Citation status**: UNCITED.
- **Correctness**: none found.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `MU_K_MAX` (line 264)
- **Purpose**: Upper clamp on the friction coefficient.
- **Signature**: scalar, 0.55.
- **Math / physics**: none applied.
- **Citation status**: UNCITED.
- **Correctness**: none found. Note `MU_K_BASE +/- 3*MU_K_STD` spans 0.06-0.54, roughly consistent with the min/max clamps, so the four were designed together.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

---

## Section: PROTEIN CORONA

### `CORONA_RATE` (line 269)
- **Purpose**: Rate at which serum proteins adsorb onto the bot, increasing hydrodynamic drag.
- **Signature**: derived, `0.02/60.0` = **3.3333e-4 /s**. Verified; comment says 3.3e-4, correct.
- **Math / physics**: a linear accumulation rate toward `CORONA_MAX`.
- **Citation status**: **UNCITED.** The "2% per minute" has no source. Protein corona formation on nanoparticles in serum is typically fast (seconds to minutes) for the hard corona, so a 50-minute time-to-saturation is a modelling choice needing justification.
- **Correctness**: no arithmetic error. Note that at `MAX_T_WALL = 1200 s` the corona reaches `0.4` of full, so it does matter within a run.
- **Called by**: PROD — `immune.py`.
- **VERDICT**: CITE.

### `CORONA_MAX` (line 270)
- **Purpose**: Saturation drag multiplier from the protein corona.
- **Signature**: scalar, 1.5 (dimensionless multiplier).
- **Math / physics**: multiplies the Stokes drag.
- **Citation status**: **UNCITED.** A 50% drag increase implies roughly a 50% increase in effective hydrodynamic radius (Stokes drag is linear in radius), i.e. ~750 nm of corona on a 1.5 um-radius helix. That is physically large for a protein corona (typically 10-30 nm) and deserves a check.
- **Correctness**: no arithmetic error; the magnitude looks high on the Stokes-radius argument above, which is my own check, not the file's.
- **Called by**: PROD — `immune.py`.
- **VERDICT**: CITE.

---

## Section: CAPILLARY FLOW

### `CAP_FLOW_FEEDER` (line 275)
- **Purpose**: Blood velocity in a feeder capillary.
- **Signature**: scalar, 3e-3 m/s (3 mm/s).
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-CONTRADICTED. The comment on line 277 gives "Published capillary flow: 0.8-2.5 mm/s (Ivanov 1981, Microvascular Res)" — and 3 mm/s is **above** that stated range. The file cites a range and then uses a value outside it without comment.
- **Correctness**: value inconsistent with its own cited bound.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (and if revived, bring inside the cited range or justify the excursion).

### `CAP_FLOW_TERMINAL` (line 276)
- **Purpose**: Blood velocity in a terminal capillary.
- **Signature**: scalar, 0.8e-3 m/s (0.8 mm/s).
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED (Ivanov 1981); 0.8 mm/s is the bottom of the quoted range, so it is at least inside it.
- **Correctness**: none found.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

---

## Section: FATIGUE

### `FATIGUE_DECAY_PER_SEC` (line 287)
- **Purpose**: Fraction of accumulated membrane fatigue retained per second (elastic rebound / repair).
- **Signature**: scalar, 0.97 per second.
- **Math / physics**: exponential decay, `fatigue(t) = fatigue_0 * 0.97^t`, i.e. a time constant of `-1/ln(0.97) = 32.8 s`.
- **Citation status**: CITED-BUT-UNVERIFIED, and the citation does not support the number. "Qiang 2019 PNAS 116:19828" is invoked for "measurable after 15-60 cycles" — a **damage accumulation** result — and then the file states cell repair is on the order of hours. But 0.97/s gives a 33-second recovery time constant, which is neither the cycle-count result nor the hours-scale repair the same comment describes. The comment calls 0.97/s "conservative", yet 33 s is far faster than "hours", so it is conservative in the direction of *fewer* kills only if you accept a recovery timescale the comment itself contradicts.
- **Correctness**: internal inconsistency between the stated repair timescale and the implemented one.
- **Called by**: INTERNAL-ONLY (`FATIGUE_DECAY`).
- **VERDICT**: CITE (reconcile the timescale with the cited biology).

### `FATIGUE_DECAY` (line 288)
- **Purpose**: Per-timestep fatigue retention factor.
- **Signature**: derived, `FATIGUE_DECAY_PER_SEC ** DT` = **0.9999390834405195**. Verified; comment says ~0.99994, correct.
- **Math / physics**: correct conversion of a per-second rate to a per-step factor, `p_step = p_sec^dt`. Converting via exponent (rather than multiplying by dt) is the right way to do it and I credit that.
- **Citation status**: inherits from `FATIGUE_DECAY_PER_SEC`.
- **Correctness**: **BUG (latent).** The conversion is frozen at import time using the module-level `DT = 2e-3`. `SimConfig` exposes `dt` as a configurable field (the `CLAUDE.md` sanity command passes `dt=2e-3` explicitly, implying other values are possible). If a run uses any dt other than 2e-3, `FATIGUE_DECAY` will silently be wrong and the decay will no longer be 0.97/s. This is exactly the dt-dependence trap, one level removed.
- **Called by**: PROD — `lysis.py`.
- **VERDICT**: FIX — make it a function of the actual dt in use, or assert `config.dt == DT` at run start.

---

## Section: DERIVED QUANTITIES

### `R_EFF` (line 292)
- **Purpose**: Effective hydrodynamic radius of the helix for Stokes drag.
- **Signature**: derived, `BOT_R * 1.2` = **1.8e-6 m**.
- **Math / physics**: a scalar shape correction applied to a sphere-drag formula. Physically, a helix has an **anisotropic** drag tensor (the file itself computes `C_N/C_T = 1.43` twelve lines earlier), so collapsing it to one isotropic radius is a real simplification. The 1.2 factor has no derivation.
- **Citation status**: **UNCITED.** "1.2x correction for non-spherical helix shape" with no source and no derivation.
- **Correctness**: no arithmetic error. The modelling tension with the RFT block above it is worth stating in the paper: the same object is treated anisotropically for propulsion and isotropically for drag.
- **Called by**: `training/train_ppo_v3.py`; internally by `GAMMA_0`.
- **VERDICT**: CITE.

### `GAMMA_0` (line 293)
- **Purpose**: Translational drag coefficient of the bot; the denominator of every mobility calculation.
- **Signature**: derived, `6 * pi * VISC_0 * R_EFF` = **1.1875220e-7 N*s/m**. Verified.
- **Math / physics**: **Stokes drag**, `gamma = 6 pi eta a`. The implementation matches the standard form exactly. Only the effective radius is non-standard (see `R_EFF`).
- **Citation status**: N-A for the formula (Stokes is universal); inherits the uncited 1.2 shape factor.
- **Correctness**: none found.
- **Called by**: PROD — `bot.py`, `immune.py`, `sim_engine.py`.
- **VERDICT**: KEEP.

### `UM` (line 294)
- **Purpose**: Micrometre unit shorthand.
- **Signature**: scalar, 1e-6.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: none.
- **Called by**: PROD — `artery.py`, `bot.py`, `sim_engine.py`.
- **VERDICT**: KEEP.

### `PI` (line 295)
- **Purpose**: Alias for pi.
- **Signature**: scalar, `math.pi`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: none; strictly redundant with `math.pi`, but it is genuinely imported.
- **Called by**: PROD — `bot.py`.
- **VERDICT**: KEEP (redundant but used).

---

## Section: BACK-EMF SWARM SENSING

### `SINGLE_BOT_EMF_T` (line 300)
- **Purpose**: Magnetic field one bot produces at the sensing coil; the unit of the swarm-sensing signal.
- **Signature**: scalar, 0.724e-12 T (0.724 pT) at 15 mm depth.
- **Math / physics**: on-axis dipole field `B = (mu0/4 pi) * 2 m / d^3`. **I verified this exactly** in both Python and Wolfram: with `m = MAG_MOM = 1.2214512e-11` and `d = 15e-3`, `B = 7.2382295e-13 T = 0.724 pT`. The formula is the correct standard on-axis dipole expression and the arithmetic is right to three significant figures. The file's note that a previous 5e-12 was 6.9x overestimated is consistent (`5/0.724 = 6.9`).
- **Citation status**: CITED and VERIFIED (dipole formula, Wolfram-checked, as the comment claims).
- **Correctness**: two issues, neither arithmetic. (a) **Naming**: this is a magnetic flux density in tesla, not a back-EMF in volts. Calling a field an EMF will confuse any reviewer, and the whole section is named "BACK-EMF SWARM SENSING" while dealing in T. (b) **Coupling**: it is a hardcoded literal derived from `MAG_MOM`, so if `MAG_MOM` is corrected (which X3 says it should be, by 1.8-3.4x) this number silently goes stale. It should be computed from `MAG_MOM`.
- **Called by**: INTERNAL-ONLY (`AGGREGATE_EMF_T`).
- **VERDICT**: FIX (rename to a field, and compute it from `MAG_MOM` rather than hardcoding).

### `SWARM_COUNT` (line 304)
- **Purpose**: Number of bots assumed present when computing the aggregate sensing signal.
- **Signature**: scalar, 20000 (count).
- **Math / physics**: a multiplier.
- **Citation status**: N-A (a scenario number).
- **Correctness**: **Inconsistent with the simulations that are actually run.** The `CLAUDE.md` sanity benchmark uses `n_swarm=300` and the reference benchmark uses 1000. At 1000 bots the aggregate signal would be `0.724 nT`, i.e. **below** the ~1 nT fluxgate resolution the comment relies on. So the "detectable" conclusion is stated for a swarm 20-67x larger than anything simulated.
- **Called by**: INTERNAL-ONLY (`AGGREGATE_EMF_T`).
- **VERDICT**: FIX — state the detection margin at the swarm sizes actually simulated, or justify 20000 as the clinical dose.

### `AGGREGATE_EMF_T` (line 305)
- **Purpose**: Total sensed field from the whole swarm; the basis of the "swarm sensing is detectable" claim and of the global-coil controller's observation.
- **Signature**: derived, `SINGLE_BOT_EMF_T * SWARM_COUNT` = **1.448e-8 T (14.48 nT)**. Verified; comment says ~14.5 nT, correct.
- **Math / physics**: **This is a linear coherent sum, and that is the wrong model.** It assumes all 20000 dipoles are at the same 15 mm distance and perfectly aligned so their fields add in phase. In the simulation the bots are distributed along a 242 mm artery with radii varying from 0.37 to 1.84 mm, so distances (and hence `1/d^3`) vary by orders of magnitude and the dipole orientations vary with the local vessel tangent, producing partial cancellation. The honest figure is bounded above by 14.5 nT and could be far smaller; for incoherent orientations the sum would scale closer to `sqrt(N)`, giving ~0.1 nT.
- **Citation status**: UNCITED for the coherence assumption. The "~1 nT commercial fluxgate resolution" claim is also uncited.
- **Correctness**: **BUG (model).** The arithmetic is right; the physical assumption is an unstated best case presented as the expected signal. This matters because `CLAUDE.md` says the deployed v3-real controller senses "only aggregate back-EMF", so the controller's entire input is this quantity.
- **Called by**: PROD — `emf_environment.py`.
- **VERDICT**: FIX — compute the aggregate from the actual bot positions and orientations, or state explicitly that 14.5 nT is a coherent upper bound and give the realistic figure alongside.

---

## Section: CAPILLARY BOT SPEEDS

### `CAP_BOT_SPEED_HEALTHY` (line 318)
- **Purpose**: Bot translation speed inside a healthy capillary.
- **Signature**: scalar, 36e-6 m/s (36 um/s).
- **Math / physics**: the comment lays out a Faxen-plus-lubrication estimate: `v_bot = v_blood * Faxen / K`, with `Faxen ~ 0.75` and `K ~ 4` at confinement ratio `lambda = 0.5`, giving `800 * 0.75/4 ~ 150 um/s`. **The file's own derivation gives 150 um/s and the constant is set to 36 um/s**, a factor of 4.2 lower, with the admission "36 um/s may be conservative — sensitivity analysis recommended".
- **Citation status**: **UNCITED**, and explicitly at odds with the only derivation offered for it. The Faxen correction and lubrication factor `K` have no source either.
- **Correctness**: value does not follow from its own stated derivation. The recommended sensitivity analysis has not, as far as I can find, been done.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (mark unused and mark the 4.2x gap so it is not revived silently).

### `CAP_BOT_SPEED_TUMOR` (line 319)
- **Purpose**: Bot speed in tumour interstitium.
- **Signature**: scalar, 3e-6 m/s (3 um/s).
- **Math / physics**: none given.
- **Citation status**: **UNCITED.** Also inconsistent with `ECM_BOT_SPEED_MS = 0.2117 um/s`, the other tumour-interstitium speed in this same file — a 14x disagreement between two constants describing the same thing.
- **Correctness**: contradicts `ECM_BOT_SPEED_MS`.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

---

## Section: SLS VISCOELASTIC / MISC TISSUE

### `TISSUE_RELAX_TAU` (line 324)
- **Purpose**: Standard Linear Solid stress-relaxation time constant for tissue.
- **Signature**: scalar, 0.3 s.
- **Math / physics**: the SLS relaxation form given at line 322, `sigma(t) = sigma_0 (1 - beta (1 - exp(-t/tau)))`, is a legitimate normalised SLS relaxation function and is implemented in exactly that shape at `interstitial.py:339`.
- **Citation status**: **UNCITED as a value.** "Fung 1993" is named for the model (correct: Fung, *Biomechanics: Mechanical Properties of Living Tissues*, is the standard SLS reference) but the 0.3 s comes from "monolith value", i.e. the project's own old code.
- **Correctness**: **BUG (dead duplicate).** `interstitial.py:337-338` hardcodes `sls_tau = 0.3` and `sls_beta = 0.4` as local literals instead of importing these constants, so the constants are inert and can silently diverge from the code. And per X7, that whole block feeds `effective_stress`, which is discarded.
- **Called by**: **nothing**. UNUSED (duplicated as a literal).
- **VERDICT**: QUARANTINE (mark unused, mark the duplication in `interstitial.py:337`).

### `TISSUE_RELAX_BETA` (line 325)
- **Purpose**: Fraction of stress that relaxes in the SLS model (60% retained at steady state).
- **Signature**: scalar, 0.4 (dimensionless).
- **Math / physics**: as above; `1 - beta = 0.6` retained, matching the comment.
- **Citation status**: UNCITED as a value ("monolith value").
- **Correctness**: same dead-duplicate problem as `TISSUE_RELAX_TAU`.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `T_TUMOR_EXCESS` (line 327)
- **Purpose**: Temperature elevation of tumour tissue over body temperature.
- **Signature**: scalar, 2.0 K (stated as "tumor is 1-2 C warmer").
- **Math / physics**: none applied. Would enter as `T = T_BODY + T_TUMOR_EXCESS` in any thermal or Brownian term.
- **Citation status**: CITED-BUT-UNVERIFIED (Stefanadis 2001, J Clin Oncol). Note the constant takes the **top** of its own quoted 1-2 C range without saying why.
- **Correctness**: none found. Physically the effect would be tiny anyway: a 2 K change on 310 K is 0.6%, so Brownian amplitudes would shift by 0.3%.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `CAP_SQUEEZE_FORCE` (line 329)
- **Purpose**: Force resisting a bot squeezing through a sub-diameter capillary.
- **Signature**: scalar, 2e-9 N (2 nN).
- **Math / physics**: none given.
- **Citation status**: **UNCITED.** Provenance is "from monolith L263", self-reference again.
- **Correctness**: none found. Context note: 2 nN is 19x larger than `F_GRAD_0 = 0.105 nN`, so if this were live the magnetic actuation could not push a bot through a constriction; that is a physically meaningful statement that is currently unexercised.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `CAP_STALL_TIME` (line 330)
- **Purpose**: Maximum time a bot may remain stalled in a capillary before being counted as lost.
- **Signature**: scalar, 120.0 s.
- **Math / physics**: none.
- **Citation status**: **UNCITED.**
- **Correctness**: none found.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `CAP_MIN_DIA` (line 331)
- **Purpose**: Smallest capillary diameter a bot can enter.
- **Signature**: scalar, 6e-6 m (6 um).
- **Math / physics**: none given. Sanity: the bot's helix diameter is `2*BOT_R = 3 um`, so this is a 2:1 clearance criterion. That is a defensible rule but it is not stated as one.
- **Citation status**: **UNCITED.**
- **Correctness**: none found.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `CELL_SPACING` (line 333)
- **Purpose**: Centre-to-centre spacing of cells in the interstitial packing model; sets how many cells a bot passes per unit distance.
- **Signature**: scalar, 3e-6 m (3 um).
- **Math / physics**: a lattice spacing used to populate the interstitial space.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999, *Nanomedicine* Vol I). No volume section or page. Physical concern I want on record: a 3 um centre-to-centre spacing is **smaller than one cancer cell radius** (`CANCER_CELL_R_EFF = 7.95 um`, `R_CANCER = 8.5 um`), so as a centre-to-centre distance it would imply massively overlapping cells. If it is meant as a gap between cell **surfaces** the code must add `2*r`; I did not trace `sim_engine.py`'s use closely enough to say which it does, so I flag it rather than assert it.
- **Correctness**: possible geometric inconsistency with the cell radii in this same file; needs checking against `sim_engine.py`'s packing.
- **Called by**: PROD — `sim_engine.py`; plus two Blender scripts.
- **VERDICT**: CITE (and confirm centre-to-centre vs surface-to-surface).

### `CANCER_CELL_R_EFF` (line 336)
- **Purpose**: Effective radius of a cancer cell for Hertz contact; sets the contact radius `a` and therefore the kill increment.
- **Signature**: scalar, 7.95e-6 m.
- **Math / physics**: stated as `(SA/(4 pi))^0.5` from the Blender mesh `CancerCell_Template_1`. That formula is the equivalent-sphere radius from surface area, `r = sqrt(A/(4 pi))`, which is correct.
- **Citation status**: cited to a repo asset, but **not reproducible from this file** — the surface area is not recorded, so nobody can check the 7.95 um without opening the OBJ. Recording the measured SA would make it verifiable.
- **Correctness**: **BUG (conflict).** The file defines a second cancer-cell radius, `R_CANCER = 8.5e-6` (line 356), 6.9% larger, and the safety model's `K_PER_CELL` is derived from that one (verified in the `K_PER_CELL` entry). So the kill model and the potassium model use different cell sizes. Also the inline comment says "8.0um" for a 7.95e-6 value, which reads as a diameter/radius slip even though it is not one.
- **Called by**: PROD — `interstitial.py`; plus `blender_demo/scripts/build_tumor_scene.py`.
- **VERDICT**: FIX — record the measured surface area, and reconcile with `R_CANCER`.

### `HEALTHY_CELL_R_EFF` (line 337)
- **Purpose**: Effective radius of a healthy cell for Hertz contact.
- **Signature**: scalar, 5.55e-6 m.
- **Math / physics**: same equivalent-sphere formula.
- **Citation status**: same as above — cited to a mesh whose surface area is not recorded here.
- **Correctness**: **BUG (conflict).** Duplicates and disagrees with `R_HEALTHY_CELL = 6e-6` (line 357), 8.1% larger. Two healthy-cell radii, neither reconciled. Note this radius is a first-order driver of selectivity: because the healthy cell is both smaller and stiffer, its Hertz contact radius is smaller, so the per-contact membrane tension is **higher** for healthy cells (measured: 0.6105 mN/m healthy vs 0.3418 mN/m cancer). Selectivity therefore survives only because the healthy rupture threshold is 2.55x higher. This constant is load-bearing for the headline result.
- **Called by**: PROD — `interstitial.py`.
- **VERDICT**: FIX — record the measured surface area, reconcile with `R_HEALTHY_CELL`.

---

## Section: MICROCATHETER PHYSICS

### `CATHETER_OD` (line 340)
- **Purpose**: Outer diameter of the delivery microcatheter.
- **Signature**: scalar, 1.33e-3 m (1.33 mm, about 4 French).
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED ("Arepally 2005", section header, no journal, volume or page).
- **Correctness**: **suspicious coincidence.** `CATHETER_OD = 1.33e-3` is numerically all but identical to `ARTERY_RADIUS = 1.332e-3`. A catheter whose **outer diameter** equals the artery's **radius** occupies 25% of the lumen area, which is possible but is exactly the kind of copy-paste-looking coincidence that should be confirmed rather than assumed. It could equally be a radius/diameter slip.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (and confirm it is not a radius/diameter slip before revival).

### `CATHETER_TIP_S` (line 341)
- **Purpose**: Arc-length position along the centerline at which bots are injected.
- **Signature**: scalar, 5e-3 m (s = 5 mm).
- **Math / physics**: a coordinate, not a physical constant.
- **Citation status**: **UNCITED** (a procedural choice). Consistent with `CLAUDE.md`'s "catheter spawn s=5mm".
- **Correctness**: none found. Sanity: at s = 1 mm the artery radius is at its maximum 1.837 mm, so injecting at 5 mm is in the wide proximal segment, which is sensible.
- **Called by**: PROD — `sim_engine.py`.
- **VERDICT**: CITE (or reclassify as a scenario parameter).

### `CATHETER_FLOW_REDUCTION` (line 342)
- **Purpose**: Factor by which the catheter's presence reduces arterial flow.
- **Signature**: scalar, 0.67 (dimensionless) — **and the direction is ambiguous**: "reduction" of 0.67 could mean flow becomes 0.67x or that flow drops by 0.67 (to 0.33x). The name does not disambiguate and no formula pins it down.
- **Math / physics**: none given. For an annulus with a 1.33 mm-OD catheter in a 2.66 mm-diameter lumen, the area ratio alone is 0.75, and the annular Poiseuille correction would push the flow ratio lower; 0.67 is in the plausible band for "becomes 0.67x", which is my inference, not the file's statement.
- **Citation status**: **UNCITED** ("Arepally 2005" header only).
- **Correctness**: ambiguous semantics.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (and rename to `CATHETER_FLOW_FRACTION` or similar if revived).

---

## Section: CAPILLARY WALL DEFORMATION

### `CAP_WALL_E` (line 345)
- **Purpose**: Young's modulus of the capillary wall.
- **Signature**: scalar, 2000 Pa.
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED ("Mathur 2001", no journal/volume/page). Mathur et al. 2001 (J Biomech) measured endothelial cell moduli by AFM in the low-kPa range, so 2 kPa is plausible for an endothelial cell; whether it is right for a whole capillary wall (endothelium plus basement membrane plus pericytes) is a different question and is not addressed.
- **Correctness**: none found.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `CAP_WALL_THICK` (line 346)
- **Purpose**: Capillary wall thickness.
- **Signature**: scalar, 0.5e-6 m (500 nm).
- **Math / physics**: none applied.
- **Citation status**: **UNCITED.**
- **Correctness**: none found. 500 nm is at the thin (peripheral, non-nuclear) end of an endothelial cell and excludes the basement membrane; plausible as a minimum, not as a typical value.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `MAX_WALL_STRAIN` (line 347)
- **Purpose**: Strain above which the bot cannot squeeze through a capillary (and, in the dead function, forms a gap).
- **Signature**: scalar, 0.30 (dimensionless engineering strain).
- **Math / physics**: `wall_strain = (d_bot - d_cap)/d_cap`, compared against 0.30 in `interstitial.py:36`. Simple engineering strain, correctly formed.
- **Citation status**: **UNCITED.** No source for a 30% failure/passage strain in endothelium.
- **Correctness**: the constant itself is fine, but its **only** consumer is `compute_wall_deformation`, which raises `ImportError` on `TUMOR_GAP_SIZE` before it can use it (X5), and which has zero callers. So it is effectively unused, and its consumer is broken.
- **Called by**: PROD by import (`interstitial.py:35`) but the importing function is dead and raises.
- **VERDICT**: FIX — define the missing `TUMOR_GAP_SIZE` (with a citation; the same function's docstring points at "Hobbs 1998" for 380-780 nm tumour vessel gaps, which is exactly the number that is missing) or explicitly mark `compute_wall_deformation` as dead.

---

## Section: BLOOD CELL PHYSICS

### `R_RBC` (line 353)
- **Purpose**: Red blood cell radius for the cell-scale blood model.
- **Signature**: scalar, 4e-6 m.
- **Math / physics**: correct as the radius of the biconcave disc (8 um diameter), as the comment says. **But it is dangerous as a sphere radius**: a sphere of radius 4 um has volume 268 fL versus the real RBC's ~90 fL. I checked the consequence: `D_RBC * (4/3) pi R_RBC^3 = 1.3404`, i.e. any code that builds a volume fraction from these two constants gets a **134% hematocrit** (Wolfram-confirmed). That is physically impossible and would silently corrupt any margination or packing calculation.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999 for the block). 8 um diameter is textbook.
- **Correctness**: **latent BUG.** Dormant only because the constant is unused in production. `blender_demo/scripts/blood_particles.py` uses `D_RBC`, so the pairing is one import away from being live.
- **Called by**: **nothing** in production. UNUSED.
- **VERDICT**: QUARANTINE (mark unused AND record the sphere-volume trap explicitly).

### `R_WBC` (line 354)
- **Purpose**: White blood cell radius.
- **Signature**: scalar, 6e-6 m (12 um diameter).
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999). 12 um is a reasonable typical leukocyte diameter.
- **Correctness**: none found.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `R_PLT` (line 355)
- **Purpose**: Platelet radius.
- **Signature**: scalar, 1.5e-6 m (3 um diameter).
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999). 2-3 um is the standard platelet diameter.
- **Correctness**: none found. Note it coincidentally equals `BOT_R`, which is a useful fact for the paper (the bot is platelet-sized) and worth stating deliberately rather than by accident.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `R_CANCER` (line 356)
- **Purpose**: Cancer cell radius.
- **Signature**: scalar, 8.5e-6 m.
- **Math / physics**: none applied directly, **but it is the hidden basis of `K_PER_CELL`** — I showed in the `K_PER_CELL` entry that `(4/3) pi (8.5e-6)^3 * 150 mol/m^3 = 3.8587e-13`, matching `K_PER_CELL = 3.86e-13` exactly. So this "unused" constant silently determines the safety model.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999 block; "sarcoma, larger than blood cells").
- **Correctness**: **BUG (conflict).** Disagrees with `CANCER_CELL_R_EFF = 7.95e-6` by 6.9%, and the two are used by different subsystems (safety vs kill).
- **Called by**: **nothing** by name, but implicitly baked into `K_PER_CELL`.
- **VERDICT**: FIX — reconcile with `CANCER_CELL_R_EFF`, and make `K_PER_CELL` compute from whichever survives so the dependency is visible.

### `R_HEALTHY_CELL` (line 357)
- **Purpose**: Healthy tissue cell radius.
- **Signature**: scalar, 6e-6 m.
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999 block).
- **Correctness**: conflicts with `HEALTHY_CELL_R_EFF = 5.55e-6` (8.1% apart).
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (mark as superseded by `HEALTHY_CELL_R_EFF`).

### `E_RBC` (line 360)
- **Purpose**: RBC Young's modulus.
- **Signature**: scalar, 26e3 Pa.
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED. "Dao 2003 J Mech Phys Solids" is a real RBC mechanics paper (Dao, Lim & Suresh, optical tweezers). That work is usually reported as a membrane **shear modulus** in uN/m; converting it to a bulk Young's modulus in Pa requires an assumed membrane thickness, which is not stated here. So the number may be a legitimate derived value or a unit conflation; I cannot tell from the file.
- **Correctness**: none found (unused).
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (and CITE with the conversion if revived).

### `E_WBC` (line 361)
- **Purpose**: White blood cell Young's modulus.
- **Signature**: scalar, 30e3 Pa.
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED, and I have a specific doubt. "Tsai 1993 Biophys J" is, to my knowledge, the neutrophil rheology work that characterises leukocytes as a **power-law viscous fluid** and reports a cytoplasmic viscosity, not a Young's modulus. Attributing an elastic modulus to it may be a category error. I did not obtain the paper, so this is flagged, not asserted.
- **Correctness**: none found (unused).
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (and CITE properly if revived).

### `E_PLT` (line 362)
- **Purpose**: Platelet Young's modulus.
- **Signature**: scalar, 5e3 Pa.
- **Math / physics**: none applied.
- **Citation status**: CITED-BUT-UNVERIFIED ("Lam 2011 Nat Mater", a real single-platelet mechanics paper).
- **Correctness**: none found (unused).
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `E_CANCER_CELL` (line 363)
- **Purpose**: Cancer cell Young's modulus; the soft side of the cell-level mechanical contrast.
- **Signature**: scalar, 1500 Pa.
- **Math / physics**: none applied here, but 1500 Pa is exactly the stiffness I passed into `interstitial.compute_contact_stress` to reproduce the kill increment, i.e. this is the value the kill model effectively uses — **as a hardcoded literal elsewhere, not via this constant**.
- **Citation status**: CITED-BUT-UNVERIFIED, and I doubt the match. "Cross 2007 Nat Nanotech" is the well-known AFM study showing metastatic cells are softer than benign ones; the figures usually quoted from it are around 0.5 kPa (metastatic) and 2.0 kPa (benign). 1500 Pa matches neither and looks like a midpoint. The direction of the claim (cancer softer) is correct and is the physical basis of the whole project, so this constant deserves the exact number from the paper.
- **Correctness**: **BUG (dead constant with a live twin).** The constant is unused; the number is duplicated as a literal in the kill path. Same hazard as `TISSUE_RELAX_*`.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: FIX — make the kill path import this symbol, and CITE the exact Cross 2007 value.

### `E_HEALTHY_CELL` (line 364)
- **Purpose**: Healthy cell Young's modulus.
- **Signature**: scalar, 8000 Pa.
- **Math / physics**: none applied here; 8000 Pa is the value the kill path effectively uses for healthy cells.
- **Citation status**: CITED-BUT-UNVERIFIED (Discher 2005 Science).
- **Correctness**: unused, duplicated as a literal in the kill path. Also worth stating clearly for the paper, because it looks like a contradiction and is not: at **tissue** level healthy (5000 Pa) is softer than tumour (12000 Pa), while at **cell** level healthy (8000 Pa) is stiffer than cancer (1500 Pa). Both are correct and well-established, but the file never says so and a reader will trip over it.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (or wire into the kill path alongside `E_CANCER_CELL`).

### `D_RBC` (line 367)
- **Purpose**: Red blood cell number density.
- **Signature**: scalar, 5_000_000 per microlitre (= 5e15 /m^3).
- **Math / physics**: **passes a real internal consistency check**: `5e15 /m^3 * 90 fL = 0.45`, exactly `HEMATOCRIT`. Verified. So the density and the hematocrit were chosen consistently with a physiological MCV.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999), but 4.5-5.5 M/uL is the standard clinical reference range and the internal check corroborates it.
- **Correctness**: none found in the constant. See `R_RBC` for the sphere-volume trap when the two are combined naively.
- **Called by**: `blender_demo/scripts/blood_particles.py`. Not PROD.
- **VERDICT**: KEEP.

### `D_WBC` (line 368)
- **Purpose**: White blood cell number density.
- **Signature**: scalar, 7_500 per microlitre.
- **Math / physics**: none.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999); 4000-11000 /uL is the standard clinical range and 7500 is its midpoint.
- **Correctness**: none found.
- **Called by**: `blender_demo/scripts/blood_particles.py`.
- **VERDICT**: KEEP.

### `D_PLT` (line 369)
- **Purpose**: Platelet number density.
- **Signature**: scalar, 250_000 per microlitre.
- **Math / physics**: none.
- **Citation status**: CITED-BUT-UNVERIFIED (Freitas 1999); 150k-400k /uL is the standard range and 250k is central.
- **Correctness**: none found.
- **Called by**: `blender_demo/scripts/blood_particles.py`.
- **VERDICT**: KEEP.

### `CFL_THICKNESS` (line 372)
- **Purpose**: Cell-free layer thickness at the vessel wall; the region where a marginated bot sits.
- **Signature**: scalar, 4e-6 m (4 um).
- **Math / physics**: none applied. Named for the Fahraeus-Lindqvist effect, which is the right physical phenomenon.
- **Citation status**: **UNCITED** (section header names the effect, not a source for the value).
- **Correctness**: none found, but a physical concern: 4 um is a typical CFL for **arterioles and small venules** (tens of um diameter). This vessel is 2.66 mm in diameter, roughly 100x larger, where the CFL is substantially thicker. Applying a small-vessel CFL to a conduit artery understates the wall region the bot occupies, which matters because margination and wall-pinning are central to this project.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (and CITE a diameter-appropriate value if revived).

### `CONTACT_COOLDOWN` (line 375)
- **Purpose**: Minimum interval before the same cell can register another contact; the anti-double-counting guard.
- **Signature**: scalar, 3e-3 s (3 ms).
- **Math / physics**: a refractory period. At 3 ms, a single cell can register up to **333 contacts per second**.
- **Citation status**: **UNCITED.**
- **Correctness**: none in the arithmetic, but this is scientifically important and I want it on record: `CLAUDE.md` already documents that kill counts carry "re-entry inflation 1.9x-5.9x" and that `run_swarm_fast` has "no visited_caps guard". A 3 ms cooldown is a very weak guard against exactly that class of double counting, and the constant that is supposed to prevent it is **not used anywhere in production**.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE (mark unused and mark its relevance to the documented kill-inflation problem).

### `COL_DT` (line 376)
- **Purpose**: Timestep for collision checking.
- **Signature**: scalar, 2e-3 s.
- **Math / physics**: duplicates `DT = 2e-3`.
- **Citation status**: **UNCITED**; a numerical parameter.
- **Correctness**: redundant duplicate of `DT`; if `DT` changed, this would not follow.
- **Called by**: `blender_demo/scripts/blood_particles.py`. Not PROD.
- **VERDICT**: QUARANTINE (or alias to `DT`).

---

## Section: SWARM VORTEX FORMATION

Note applying to all three: the project's own 4-agent code audit (recorded in `MEMORY.md` as
`Code audit 2026-07-18`) concluded "vortex negligible at any N". Combined with the grep result that
none of the three is used in production, this whole block is inert.

### `VORTEX_RADIUS` (line 383)
- **Purpose**: Interaction range within which two bots' rotational flows couple.
- **Signature**: scalar, 50e-6 m (50 um).
- **Math / physics**: a cutoff radius, no model. Physically, a rotlet flow decays as `1/r^2`, so a hard cutoff is a crude approximation and 50 um (33 bot radii) is a choice, not a derived screening length.
- **Citation status**: CITED-BUT-UNVERIFIED (Alapan 2019 Sci Robot, a real collective-microrobot paper) for the concept; the 50 um value is UNCITED.
- **Correctness**: none found; unused.
- **Called by**: INTERNAL-ONLY (referenced in the `SWARM_JAM_THRESHOLD` comment only).
- **VERDICT**: QUARANTINE.

### `VORTEX_COUPLING` (line 384)
- **Purpose**: Strength of the inter-bot hydrodynamic coupling.
- **Signature**: scalar, 0.1 (dimensionless).
- **Math / physics**: none given. No formula in which this would be a coefficient is stated anywhere.
- **Citation status**: **UNCITED.**
- **Correctness**: none found; unused.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

### `SWARM_JAM_THRESHOLD` (line 385)
- **Purpose**: Number of neighbouring bots within `VORTEX_RADIUS` that constitutes a jam.
- **Signature**: scalar, 5 (count).
- **Math / physics**: a counting threshold. Sanity check I ran mentally: 5 bots within a 50 um sphere is a number density of ~1e13 /m^3, versus a 1000-bot swarm spread over a 0.25 m artery of 1.33 mm radius (volume 1.4e-6 m^3) giving ~7e8 /m^3 — four orders of magnitude below the threshold. That is consistent with the audit's "vortex negligible at any N" finding and explains why it never fires.
- **Citation status**: **UNCITED.**
- **Correctness**: none found; unreachable in practice at simulated densities.
- **Called by**: **nothing**. UNUSED.
- **VERDICT**: QUARANTINE.

---

# Summary

## Counts

- **Module-level constants audited: 141** (complete; enumerated via `ast`, every one has an entry above).
- **KEEP: 37**
- **FIX: 22**
- **QUARANTINE: 46** (unused; to be MARKED, never deleted, per project rule)
- **CITE: 36**

Usage breakdown from the grep map: 63 constants are referenced by a production module, 12 only by
`scripts/`, `training/` or `blender_demo/`, 15 are used only inside `constants.py` itself, and
**51 are referenced nowhere at all**. Roughly 36% of this file is dead weight, which is fine under the
no-deletion rule but must be marked so nobody reasons about the physics from an inert number.

## Top defects, most serious first

1. **`constants.py:117` `INTERSTITIAL_DWELL_TIME_S = 25.0` is fitted to its own output.** The comment
   states the value "is the conservative residence time that yields the physically honest 2.6 cancer
   kills/bot result". Kills are linear in dwell time, and this parameter was chosen by the result it
   produces. Any reviewer who reads that line will discount every yield figure in the paper.
   Fix: derive it from the stated IFP/Darcy argument with numbers shown, and publish kills as a
   function of dwell time.

2. **`constants.py:76` `GRAD_B = 8.875 T/m` is uncited and ~8.9x above the state of the art the file
   itself cites.** Line 121 records the ETH Navion system as "30 mT at 1 T/m", and line 122 calls the
   actuation "deliberately conservative". The field is conservative; the gradient is not achievable.
   Since `F_GRAD = MAG_MOM * GRAD_B` is the pinning force and kills are linear in it
   (`interstitial.py:348`), an unachievable gradient inflates every kill count. Four significant
   figures "from coil geometry" with no coil specification is not reproducible.

3. **`constants.py:104` `ECM_STEPOUT_FREQ_HZ = 124.8` contradicts the project's own derivation script.**
   `scripts/ecm_stepout_derivation.py` outputs 16.11 Hz, 0.0099 Hz and 307.98 Hz. Two of the three put
   step-out **below** the 25 Hz drive frequency, meaning the bot would be stalled in ECM. The "nowhere
   near stall" claim survives only by selecting the most favourable of three disagreeing formulas from
   a different script. If 16 Hz is right, `FREQ = 25.0` is wrong.

4. **`constants.py:24,27,28` the bot's fill fraction has three mutually contradictory values.**
   The file's own geometry gives `V_wire/V_envelope = 0.2371`; `FILL_FRACTION` is 0.30; and
   `V_SOLID = 4.95e-17` satisfies `V_SOLID/V_envelope = 0.35014`, i.e. it was computed with 0.35.
   `BOT_MASS` therefore uses 0.35 while `MAG_MOM` uses 0.30, and neither matches the real 0.237.
   Compounding this, `NI_THICKNESS + DLC_THICKNESS + ZWITTER_THICKNESS = 500 nm = WIRE_R` exactly, so
   the coating stack consumes the entire filament and the 70% IP-Dip / 30% Ni mass split in `BOT_MASS`
   cannot be right. All Wolfram-confirmed.

5. **`constants.py:250` `F_GRAD_0 = 1.054e-10 N` traces to an uncited 1.2 nN, and duplicates `F_GRAD`.**
   The arithmetic `1.2e-9 * 45/512 = 1.0546875e-10` checks out exactly, but the 1.2 nN base force for
   the "original 4 um bot" has no source anywhere in the repo, and the `R^2 L` scaling is a solid-cylinder
   law that contradicts the hollow-shell `V_MAG` model used twelve lines earlier. Meanwhile `F_GRAD`
   (line 77) is the same quantity at 1.084e-10, 2.85% different, and the two are imported by different
   modules (`bot.py`/`interstitial.py` vs `sim_engine.py`/trainers). This is the number that sets every
   kill increment.

Runners-up worth immediate attention: **`constants.py:158`** `ARTERY_RADIUS_EFF = 1.252e-3` is not
reproducible from the described `1/r^4` weighting (I get 1.1231e-3, 10.3% off) and its comment falsely
claims `run_swarm_fast` uses it when grep shows zero references anywhere; **`constants.py:305`**
`AGGREGATE_EMF_T` sums 20000 dipoles coherently at one distance when the swarm is spread over 242 mm,
and 20000 is 20-67x the swarm sizes actually simulated, so the "detectable" conclusion does not apply
to any run in the benchmark; **`interstitial.py:35`** imports `TUMOR_GAP_SIZE` which `constants.py`
never defines (verified `ImportError`); **`constants.py:159`** `ARTERY_LENGTH = 0.242` versus the CSV's
0.25046 (3.4% short); and **`constants.py:242`** `MACROPHAGE_SPEED = 10 um/s` looks like a per-minute /
per-second slip of about 60x.

## Uncited numbers

These are the paper's weakest points: values with no source, or whose stated source does not establish
the number. **58 items.**

**No source at all (37):**
`GRAD_B` 8.875 T/m (76) · the 1.2 nN base of `F_GRAD_0` (250) · `V_SOLID` 4.95e-17 (27) ·
the 70/30 IP-Dip/Ni mass split and the bare literal `1250` kg/m^3 for IP-Dip density (28) ·
`FILL_FRACTION` 0.30 (24) · `WIRE_R` 0.5 um (22) · `NI_THICKNESS` 300 nm (44) · `NI_DENSITY` 8900 (45) ·
`E_DLC` 170 GPa (48) · `DLC_THICKNESS` 100 nm (49) · `ETA_INF` 3.0 mPa*s (135) · `RHO_BLOOD` 1060 (127) ·
`SYSTOLIC_RATIO` 1.6 (144) · `ARTERY_RADIUS_EFF` 1.252 mm (158) · `V_CENTER` 250 mm/s (160) ·
`TUMOR_RADIUS` 6 mm (167) · `RENAL_CLEARANCE` 5.8e-5 mol/min (199) · the 150 mM intracellular [K+]
implicit in `K_PER_CELL` (197) · `DEBYE_LENGTH` 1 nm (208) · `ZETA_BOT` -30 mV (209) ·
`ZETA_WALL` -20 mV (210) · `DT` 2e-3 s and its unlocatable "convergence test" (225) ·
`EVIDENCE_THRESHOLD` 0.35 (227) · `EVIDENCE_RATE_TUMOR` 0.08 /s (228) · `IMMUNE_HALT_PROB` 1e-5 (241) ·
`PULSE_AMP` 0.30 (256) · `WOMERSLEY_PHASE_COEFF` 0.35 (257) · `MU_K_BASE`/`MU_K_STD`/`MU_K_MIN`/`MU_K_MAX`
0.30/0.08/0.10/0.55 (261-264) · `CORONA_RATE` 2%/min (269) · `CORONA_MAX` 1.5 (270) ·
the 1.2 shape factor in `R_EFF` (292) · `CAP_STALL_TIME` 120 s (330) · `CAP_MIN_DIA` 6 um (331) ·
`CATHETER_TIP_S` 5 mm (341) · `CATHETER_FLOW_REDUCTION` 0.67 (342) · `CAP_WALL_THICK` 0.5 um (346) ·
`MAX_WALL_STRAIN` 0.30 (347) · `CFL_THICKNESS` 4 um (372) · `CONTACT_COOLDOWN` 3 ms (375) ·
`COL_DT` 2 ms (376) · `VORTEX_RADIUS` 50 um (383) · `VORTEX_COUPLING` 0.1 (384) ·
`SWARM_JAM_THRESHOLD` 5 (385).

**Source is the project's own retired code, which is not a citation (5):**
`FILL_FRACTION` 0.30 "from monolith code" (24) · `EVIDENCE_RATE_TUMOR` "monolith line 3697" (228) ·
`CAP_SQUEEZE_FORCE` 2 nN "from monolith L263" (329) · `TISSUE_RELAX_TAU` 0.3 s "monolith value" (324) ·
`TISSUE_RELAX_BETA` 0.4 "monolith value" (325).

**Adopted despite the file's own derivation or bounds saying otherwise (6):**
`ECM_STEPOUT_FREQ_HZ` 124.8 Hz, contradicted by the project's own script (104) ·
`ECM_BOT_SPEED_MS` 2.117e-7 m/s, which its generator flags as out of bounds and which the file admits
is "NOT derivable" (106) · `INTERSTITIAL_DWELL_TIME_S` 25.0 s, chosen for its output (117) ·
`CAP_BOT_SPEED_HEALTHY` 36 um/s against its own 150 um/s derivation (318) ·
`CAP_BOT_SPEED_TUMOR` 3 um/s, 14x at odds with `ECM_BOT_SPEED_MS` (319) ·
`CAP_FLOW_FEEDER` 3 mm/s, above its own cited 0.8-2.5 mm/s range (275).

**Source named but the formula or value does not obviously match it (10):**
`_C_T`/`_C_N` (86-87), Gray-Hancock 1955 coefficients attributed to Lighthill 1976 ·
`WALL_ENHANCEMENT` 2.5x (95), sourced to Lauga & Powers / Felderhof without a figure ·
`VISC_0` (128), "Pries et al. 1992, Circ Res 75:904-915" mixes a 1992 year with a 1994 volume ·
`TAU_Y` 14 mPa (133), a yield stress quoted in a viscosity paragraph, 3.5x the classical Casson value ·
`MU_WALL` 0.30 (204), DLC-on-DLC tribology applied to a hydrated endothelium ·
`MACROPHAGE_SPEED` 10 um/s (242), almost certainly a um/min figure ·
`FATIGUE_DECAY_PER_SEC` 0.97/s (287), a 33 s time constant cited to a cycle-count damage paper that the
same comment says implies hours ·
`E_WBC` 30 kPa (361), an elastic modulus attributed to a viscous-fluid rheology paper ·
`E_CANCER_CELL` 1500 Pa (363), matching neither the ~0.5 kPa nor the ~2.0 kPa commonly quoted from
Cross 2007.

Two structural gaps, finally, that are not "numbers" but belong on this list: **`sigma_rupture_cancer`
(1.5 mN/m) and `sigma_rupture_healthy` (3.83 mN/m) are not in this file at all** — they live as default
arguments in `sim_engine.py:137-138` and `interstitial.py:357,364`, so the two values the entire
selectivity claim rests on are outside the citation regime this file exists to enforce; and
**`TUMOR_GAP_SIZE` is imported from `constants.py` by `interstitial.py:35` but never defined**, which
raises `ImportError` on call (verified) and is only harmless because the calling function is dead.
