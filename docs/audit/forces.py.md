# Audit: `forces.py` (703 lines, 26 functions, 0 module-level constants, 0 classes)

Auditor pass date: 2026-08-02. Repo HEAD `0a03218`.
Scope: `/Users/sid/Downloads/ANLS_Rebuild/forces.py` in full.

## What I actually did

- Read the file in full.
- Enumerated symbols with `ast`: 26 `FunctionDef`, **zero module-level assignments**, zero classes,
  **zero `try/except`** (complies with the project's no-silent-failure rule).
- Grepped every function name across the production tree (excluding `_QUARANTINE/` and `archive/`)
  to establish real callers.
- Executed the functions in `chrono_env` against the real `constants.py` values and compared the
  outputs to the numbers asserted in their own docstrings, and to the standard closed forms.

## What I did NOT do (stated so nobody mistakes this for more than it is)

- I did **not** fetch or read any of the cited papers. Every "CITED" verdict below means *the
  implemented equation matches the standard textbook/canonical form of the named model*, not that I
  confirmed the bibliographic record or that the source contains that exact number.
- Where a docstring names a source but the code implements something the source is unlikely to
  contain (an invented stochastic rule, a fitted coefficient), I say CITED-BUT-UNVERIFIED and say why.
- Any statement below with a number attached was computed, not remembered. Statements without a
  number are structural observations from reading the code.

## Module-level observations

- `forces.py:12` `import numpy as np` — **numpy is never used anywhere in this file** (verified by
  grep: the only occurrence of `numpy`/`np.` is the import itself). Dead import. MARK, do not delete.
- `forces.py:11` `import math` is used. But three functions (`swarm_vortex_velocity:629`,
  `vortex_lateral_force:658`, `swarm_spacing_check:682`) re-`import math` *inside the function body*
  even though it is already at module scope. Harmless, but it signals those three were pasted in from
  elsewhere and never integrated.
- The module docstring promises "SI units throughout (meters, seconds, Pascals, Newtons)". Two
  functions break this: `fahraeus_lindqvist_ratio` takes **micrometres**, and `dlc_amplified_stress`
  /`hertzian_contact_stress` return Pa which is then compared, downstream, against membrane tensions
  in mN/m. See Top Defects.
- The header block `forces.py:595-613` is a physics claim in comment form (rotlet field, vortex
  angular velocity, Leverett shear thresholds). It is audited below with the functions it introduces,
  because the dimensional error in the code originates in that comment block.

---

# Function-by-function

### `magnetic_torque` (line 18)
- **Purpose**: Magnitude of the aligning torque a helical bot feels in the external steering field.
- **Signature**: `mag_moment` (A·m²), `B_field` (T), `angle` (rad, default π/4) -> torque (N·m).
- **Math / physics**: `τ = m·B·sin(θ)`. This is the magnitude of the standard magnetic dipole torque
  `τ = m × B`. **MATCHES** the standard form.
- **Citation status**: CITED (Zhang et al. 2009, APL 94:064107 — the standard dipole torque law; I
  did not read the paper, but the equation is textbook and the docstring writes it correctly).
- **Correctness**:
  1. The docstring writes the cross product `m × B` but the function returns a **scalar magnitude**.
     Direction is discarded. Any caller wanting a torque vector gets a silently wrong answer.
  2. `angle=math.pi/4` is an **arbitrary default**: `sin(π/4)=0.7071` silently discounts the torque by
     29% for every caller that omits the argument. There is no physical justification given for π/4.
  3. Computed: `magnetic_torque(1.19e-11, 5e-3, π/4) = 4.21e-14 N·m`. **CLAUDE.md pins the project's
     rotlet torque at 6.99e-17 N·m** — 602× smaller. These two numbers cannot both describe the same
     bot. Nothing in `forces.py` reconciles them. This needs resolving before either number goes in a
     paper, given CLAUDE.md's own note that this torque "was 858x wrong, never again".
  4. No divide-by-zero, no unit slip inside the function itself.
- **Called by**: **nothing** in the production tree. Only reference outside this file is
  `tools/AUDIT_INVENTORY.md` describing a retired test in `archive/test_forces.py`.
- **VERDICT**: QUARANTINE (mark as uncalled) + CITE (the π/4 default needs a source or removal) +
  FIX (reconcile 4.21e-14 vs CLAUDE.md's 6.99e-17, or state explicitly that they are different
  quantities).

---

### `helical_propulsion_velocity` (line 36)
- **Purpose**: Deliberately disabled tombstone for a superseded slip-model propulsion estimate.
- **Signature**: `pitch` (m), `frequency` (Hz), `slip` (dimensionless) -> raises.
- **Math / physics**: Would have been `v = pitch × freq × slip`. The docstring correctly states this
  is wrong by ~8.5× versus the Resistive Force Theory value.
  Checked: `constants.V_PROP_WALL_FULL = 9.538e-05 m/s = 95.4 μm/s`, and 95.4/11.25 = 8.48. The
  docstring's "~8.5×" is **arithmetically correct**.
- **Citation status**: N-A (function raises).
- **Correctness**: Raises `NotImplementedError` unconditionally. This is the right way to retire a
  wrong function under a "nothing is deleted" rule — it is loud, not silent. No bug.
- **Called by**: nothing.
- **VERDICT**: KEEP (correctly marked dead; exactly the pattern the project rules ask for).

---

### `magnetic_gradient_force` (line 55)
- **Purpose**: The wall-pinning force; the single force the whole navigation strategy rests on.
- **Signature**: `mag_moment` (A·m²), `grad_B` (T/m) -> force (N).
- **Math / physics**: `F = m·∇B`. This is the aligned-dipole reduction of the general
  `F = ∇(m·B) = (m·∇)B`. **MATCHES** the standard form for a dipole saturated and aligned with the
  field, which is the correct assumption for a saturated Ni80Fe20 helix.
- **Citation status**: CITED (Nelson, Kaliakatsos & Abbott 2010, Annu. Rev. Biomed. Eng. 12:55-85 —
  a real magnetic-microrobot review that carries this force law; equation form is standard).
- **Correctness**: The function is correct. **The call site is not.** `bot.py:163` calls
  `magnetic_gradient_force(MAG_MOM, 8.875)` with the gradient **hardcoded as a literal** instead of
  importing `constants.GRAD_B` (which is also 8.875). Two copies of the same physical constant in two
  files is exactly how a constant drifts. Verified numerically:
  - `magnetic_gradient_force(MAG_MOM, 8.875) = 1.0840e-10 N`
  - `constants.F_GRAD = 1.0840e-10 N` (same)
  - `constants.F_GRAD_0 = 1.054e-10 N` (**2.8% different**, and this is the one the kill path uses)
  So the hero radial-force path and the kill path are already running on two different values of the
  same force. `constants.py:253` acknowledges this; `forces.py` does not.
- **Called by**: `bot.py:157,163` (`compute_wall_forces`).
- **VERDICT**: KEEP the function. FIX the call site: `bot.py:163` must import `GRAD_B`, not literal
  `8.875`. Separately, document why `F_GRAD` and `F_GRAD_0` differ by 2.8% or unify them.

---

### `stokes_drag` (line 72)
- **Purpose**: Baseline viscous drag on the bot.
- **Signature**: `velocity` (m/s), `radius` (m), `viscosity` (Pa·s) -> force (N).
- **Math / physics**: `F = 6π η r v`. **Stokes drag**, exact standard form for a rigid sphere at
  Re << 1. MATCHES.
- **Citation status**: CITED-BUT-UNVERIFIED — **misattributed**. The reference given is
  Goldman, Cox & Brenner 1967, which is the *wall-corrected* sphere-near-plane analysis. Plain
  `6πηrv` is Stokes 1851. This function contains **no wall correction at all**, so it is not the
  Goldman result. The citation should be Stokes, or Happel & Brenner.
- **Correctness**: No bug. No divide-by-zero. Units consistent.
  Note the bot is a helix, not a sphere; the project handles this elsewhere via
  `constants.R_EFF = BOT_R * 1.2` and `GAMMA_0`, but this function takes a raw radius and applies no
  shape factor, so calling it with `BOT_R` would understate drag by 20% relative to `GAMMA_0`.
- **Called by**: **nothing**. `constants.GAMMA_0` (= `6π·VISC_0·R_EFF` = 1.1875e-7 kg/s) is used
  instead throughout.
- **VERDICT**: QUARANTINE (uncalled) + CITE (attribution is wrong: Stokes, not Goldman 1967).

---

### `casson_viscosity` (line 90)
- **Purpose**: Shear-thinning apparent viscosity of whole blood; feeds the local drag coefficient.
- **Signature**: `shear_rate` γ̇ (1/s), `tau_y` (Pa), `eta_inf` (Pa·s) -> apparent viscosity (Pa·s).
- **Math / physics**: **Casson model**. Constitutive form `√τ = √τ_y + √(η_∞ γ̇)`, hence
  `η_app = τ/γ̇ = (√τ_y + √(η_∞ γ̇))² / γ̇`. The implementation is the **exact standard Casson form**.
  MATCHES.
- **Citation status**: CITED-BUT-UNVERIFIED. "Pries 1992; Kim 2009 (whole-blood τ_y = 13.8-14.4 mPa,
  Hct=0.45)". The equation is standard and correct. The **number** τ_y = 14 mPa = 0.014 Pa is the
  thing that needs the source, and it is the thing I could not verify. Note `constants.py:134` keeps
  `TAU_Y_LEGACY = 4e-3` (0.004 Pa, the classical Merrill-era value) — a 3.5× change in a constitutive
  constant with only a bare author-year attached. This is a paper-level exposure.
- **Correctness**: Two real defects, both in the low-shear guard at lines 102-103.
  1. **Comment contradicts code.** The comment says "Cap at 350mPa·s". Measured:
     `casson_viscosity(0.0) = 300.0 mPa·s`. The comment was written for `eta_inf = 3.5e-3`
     (`VISC_0`), the default is `3.0e-3` (`ETA_INF`). 17% wrong.
  2. **It is a clamp, not a regularization, and it is violently discontinuous.** Measured across the
     branch boundary at γ̇ = 1e-6:
     - γ̇ = 1.0e-6 (just above) -> **14,013 Pa·s**
     - γ̇ = 0.9e-6 (just below) -> **0.300 Pa·s**
     That is a **46,700× jump**. Calling it "numerical regularization" is not accurate; a
     regularization would be continuous. If a bot's local shear ever crosses this value the drag
     coefficient jumps by four orders of magnitude in one timestep.
  3. Mitigating: the callers mostly clamp first. `bot.py:210` passes `max(shear_rate, 0.01)`, which
     gives 1533 mPa·s, safely above the branch. `blood.py:54` passes the shear rate **unclamped** from
     `local_viscosity`, so the branch is reachable from that path.
  - No divide-by-zero (γ̇ < 1e-6 is intercepted).
- **Called by**: `blood.py:54` (`local_viscosity`), `bot.py:208-210` (`local_gamma`).
- **VERDICT**: FIX — (a) correct the "350 mPa·s" comment to 300 mPa·s or make the cap
  `eta_inf * 100` explicit in the docstring, (b) either make the low-shear limit continuous or state
  in the docstring that it is a hard clamp with a 4-decade discontinuity, (c) CITE τ_y = 14 mPa
  properly, including why `TAU_Y_LEGACY = 4e-3` was superseded.

---

### `hertzian_contact_stress` (line 111)
- **Purpose**: Peak contact pressure when the bot is pressed into a cell — the front half of the
  kill mechanism.
- **Signature**: `E_bot` (Pa), `E_cell` (Pa), `R_bot` (m), `R_cell` (m), `overlap` δ (m) -> peak
  contact stress (Pa).
- **Math / physics**: **Hertz sphere-on-sphere contact.** As implemented:
  - `1/E* = (1-ν₁²)/E₁ + (1-ν₂²)/E₂` with ν_bot = 0.3, ν_cell = 0.5 — standard reduced modulus.
  - `1/R* = 1/R₁ + 1/R₂` — standard reduced radius.
  - `F = (4/3)·E*·√R*·δ^(3/2)` — standard Hertz load-displacement.
  - `σ_max = (6·F·E*² / (π³·R*²))^(1/3)` — I verified this algebraically against the canonical
    `p_max = 3F/(2πa²)` with `a = √(R*δ)`: cubing gives exactly `6FE*²/(π³R*²)`. **MATCHES** the
    standard Hertz maximum pressure.
  So the two equations implemented are correct Hertz. **However the docstring's third line,
  "Simplified: σ ≈ E*·√(δ/R*)", is wrong**: the closed form is `(2/π)·E*·√(δ/R*)`. Verified at
  δ=0.5 μm, cancer: code and closed form both give **268.42 Pa**; the docstring "simplified"
  expression gives **421.64 Pa** (57% high). The code is right, the docstring line is wrong.
- **Citation status**: CITED (Johnson 1985, *Contact Mechanics* — the equations are the standard
  Hertz results and match). The ν values are attributed to Fung 1993 in an inline comment; ν=0.5 for
  a cell is the standard incompressibility assumption and is defensible. Kim et al. 2007 J.Biomech.
  40:S364 is an abstract-page citation I could not verify.
- **Correctness**: The arithmetic is right. The **application** is where the science breaks.
  1. **Hertz validity is violated at the overlaps this codebase uses.** Hertz requires δ ≪ R*.
     Computed δ/R* for the docstring's own example values (R*=1.25 μm):
     δ=0.1 μm -> 0.08 (OK), δ=0.5 μm -> **0.40**, δ=1 μm -> **0.80**, δ=3 μm -> **2.40**.
     `lysis.capillary_squeeze_contact` caps overlap at **3 μm**, i.e. δ/R* = 2.4. At that point the
     "sphere" has been pushed 2.4 reduced-radii into the other body — Hertz is meaningless there.
     Additionally, for a cancer cell E=500 Pa the computed stress is 658 Pa, i.e. a strain of order 1;
     linear elasticity does not hold.
  2. **The selectivity direction inverts in the fast path.** `sim_engine.py:978` sets the overlap by
     inverting Hertz at fixed force `F_GRAD_0`. With F fixed, `σ_max ∝ E*^(2/3)`, so a **softer**
     cancer cell yields a **lower** contact stress. Measured with the actual moduli used
     (`interstitial.py:203,209`: cancer 1500 Pa r=8 μm, healthy 8000 Pa r=5.6 μm):

     | cell | E (Pa) | overlap | Hertz σ | ×7.5 DLC | fatigue @ contact |
     |---|---|---|---|---|---|
     | cancer | 1500 | 0.130 μm | 408.5 Pa | **3064 Pa** | 202 Pa·s |
     | healthy | 8000 | 0.044 μm | 1302.7 Pa | **9770 Pa** | 646 Pa·s |

     The healthy cell takes **3.2× more stress** than the cancer cell. That is the opposite of the
     project's stated mechanism.
  3. **That branch cannot kill anything.** `FATIGUE_THRESH_CANCER = 35000 × 0.135 = 4725 Pa·s` and
     `FATIGUE_THRESH_HEALTHY = 55000 × 0.5 = 27500 Pa·s`. At the contact dwell used
     (`cell_spacing/spd` = 3e-6/45.4e-6 = 0.0661 s) the required stresses are **71,483 Pa** (cancer)
     and **534,417 Pa** (healthy). Delivered: 3064 Pa and 9770 Pa. The
     `sim_engine.py:977-987` Hertz kill branch is **structurally unreachable — it yields exactly zero
     kills**, for every bot, at every seed. It is dead physics wearing a live function call.
     (This is consistent with, and an independent confirmation of, CLAUDE.md's own 2026-07-26
     correction that the real kills come from `interstitial.py`.)
  4. `interstitial.py:41` **imports** `hertzian_contact_stress` and `dlc_amplified_stress` and then
     **never calls them** — `interstitial.compute_contact_stress` (line 270) re-derives Hertz inline.
     So the production kill path uses a *second, independent copy* of the Hertz algebra. Two
     implementations of the same equation is a divergence waiting to happen. The comment at
     `interstitial.py:42` claiming it "delegates to forces.py" is **false**.
  5. `if overlap <= 0: return 0.0` — correct guard, no divide-by-zero. `E_bot`/`E_cell` = 0 would
     divide by zero, but no caller does that (`interstitial.py:298` guards with `max(...,1)`, this
     function does not).
- **Called by**: `lysis.py:133` (`compute_contact_stress`, itself imported by `sim_engine.py:85`),
  `sim_engine.py:980` (fast swarm path). Imported-but-unused at `interstitial.py:41`.
- **VERDICT**: KEEP the equations (they are correct Hertz). FIX the docstring's "Simplified" line
  (missing the 2/π). FIX the science around it: state the Hertz validity limit (δ/R* ≤ ~0.1) and
  either enforce it or replace the model above it; and either delete-by-marking the unreachable
  `sim_engine.py:977-987` kill branch or fix its threshold arithmetic. CITE Kim 2007.

---

### `dlc_amplified_stress` (line 148)
- **Purpose**: The stress-concentration multiplier that turns a few-hundred-Pa Hertz contact into
  something that can rupture a membrane. This single number carries the entire kill claim.
- **Signature**: `base_stress` (Pa), `amplification` (dimensionless, default 7.5) -> stress (Pa).
- **Math / physics**: `σ_eff = σ_hertz × 7.5`. Not a model — a scalar multiplier. There is no
  asperity geometry, no contact-area reduction, no roughness spectrum; nothing that would let the
  factor emerge from the surface. The docstring is honest that "the 100nm DLC asperity geometry is
  speculative but bounded".
- **Citation status**: **CITED-BUT-UNVERIFIED, and this is the most consequential unverified number
  in the file.** "Persson 2023, Tribology Letters 71:99" is named for a 5-10× range; I did not read
  it, and I cannot confirm that a factor in that range applies to a 100 nm DLC asperity indenting a
  hydrated cell membrane (Persson's contact-mechanics work is about rough elastic solids, not
  cell membranes). 7.5 is stated to be "the midpoint of 5-10×", which is arithmetically correct but
  is a choice, not a measurement.
- **Correctness**: No bug in the code. The exposure is scientific: because the kill criterion is a
  threshold, **the result scales directly with this factor**. At 5× instead of 7.5×, every stress in
  the pipeline drops 33%; at 10× it rises 33%. No sensitivity analysis over the 5-10× band exists in
  this file.
- **Called by**: `lysis.py:134`, `sim_engine.py:981`. Imported-but-unused at `interstitial.py:41`
  (the production path re-implements the multiplication inline).
- **VERDICT**: CITE — this needs a verified source and a sensitivity sweep across 5-10× before any
  kill number is published. The code itself: KEEP.

---

### `womersley_velocity` (line 168)
- **Purpose**: Axial blood velocity at a radial station and time; drives the bot's advection.
- **Signature**: `r_pos` (m), `R_vessel` (m), `v_mean` (m/s), `t` (s), `heart_rate` (Hz),
  `systolic_ratio` (dimensionless) -> axial velocity (m/s).
- **Math / physics**: `v(r,t) = v_mean·[1-(r/R)²]·[1 + (A-1)·sin(2πft)]`. This is
  **pulsatile Poiseuille (quasi-steady)**, *not* Womersley. The real Womersley solution is a
  Bessel-function series with a radius-dependent phase lag and a flattened core at moderate α; none
  of that is here. The docstring says so, which is good practice — but the **function name still
  claims Womersley**, and downstream comments (`sim_engine.py:519`, `bot.py`) refer to "Womersley
  pulsatile", so the name propagates a claim the code does not honour.
  - Womersley number for this geometry, computed: `α = R√(ωρ/η)` with R = 1.332 mm (ulnar lumen),
    ω = 2π·1.2, ρ = 1060, η = 3.5e-3 -> **α = 2.013**. At R = 1.58 mm (the value `blood.py`'s
    docstring quotes) -> **α = 2.388**. So the "valid for α < 5" claim holds under its own stated
    criterion, though the usual quasi-steady criterion is α ≲ 1, and at α ≈ 2 there is already a
    real phase lag that this form omits entirely. Note `bot.py:243` *does* apply a
    `WOMERSLEY_PHASE_COEFF` phase lag — in its own inline reimplementation, not through this function.
    Two different pulsatile models coexist.
  - `blood.py:139-143` contains a **self-contradiction** worth flagging here because it is the
    justification for this function: it says "α ≈ 2.4" and then, three lines later,
    "justified for α ≈ 3.4 in the main artery". Measured value is 2.39. The 3.4 is wrong.
- **Citation status**: CITED-BUT-UNVERIFIED. Womersley 1957 J.Physiol. 127:553-563 is a real paper
  and the right one for the *actual* Womersley solution — which is not what is implemented. This is a
  citation to a model the code does not use.
- **Correctness**:
  1. **`v_mean` is misnamed / mis-united.** The formula multiplies `v_mean` by `[1-(r/R)²]`, so the
     supplied value is the **centreline** velocity, not the cross-sectional mean (for a parabola the
     mean is half the centreline value). `blood.py:38` passes `V_CENTER = 250e-3`, which
     `constants.py:160` calls "mean centerline velocity", so the code is internally consistent — but
     anyone who reads "v_mean: mean flow velocity (m/s)" and passes a true section-mean will get a
     **2× flow error**. This is precisely the kind of unit slip the audit brief warns about.
  2. **No clamp for r > R.** `parabolic = 1-(r/R)²` goes negative outside the wall. Verified:
     `womersley_velocity(1.2e-3, 1.0e-3, 0.1, 0.0) = -0.044 m/s` — reversed flow, silently. The hero
     loop clamps `bot.r` *after* the velocity call (`sim_engine.py:364`), so a transient overshoot can
     be advected backwards for one step. Cheap fix: `max(0.0, 1-(r/R)²)`, which is exactly what
     `bot.py:245` already does in its inline copy.
  3. **Divide-by-zero** if `R_vessel = 0`. No guard. Callers pass live radii, so it is reachable in
     principle at a degenerate centerline point.
  4. The pulsatile factor has cycle-mean exactly 1 (sin averages to zero over whole periods), so mean
     flow is preserved — correct. Range is 0.4× to 1.6× of mean; **flow never reverses**, whereas a
     real ulnar artery does show diastolic reversal. Modeling limitation, worth stating in the paper.
  5. `heart_rate=1.2` Hz (72 bpm) and `systolic_ratio=1.6` are defaults duplicated from
     `constants.HEART_RATE_HZ`/`SYSTOLIC_RATIO`; both callers pass the constants, so no live drift,
     but the duplication is there.
- **Called by**: `blood.py:38` (`blood_velocity`), which is called by `sim_engine.py:287` in the hero
  loop. **Not** used by the fast swarm path.
- **VERDICT**: FIX — (a) rename `v_mean` to `v_centerline` or divide correctly, (b) clamp the
  parabolic term at 0, (c) guard `R_vessel > 0`, (d) rename the function or retitle the docstring so
  the name stops claiming Womersley, (e) correct the α ≈ 3.4 statement in `blood.py:143` to the
  measured 2.39.

---

### `fahraeus_lindqvist_ratio` (line 196)
- **Purpose**: Reduces apparent viscosity in small vessels so capillary transit speeds are realistic.
- **Signature**: `vessel_diameter_um` (**micrometres — the one non-SI input in the file**) ->
  dimensionless ratio.
- **Math / physics**: `η_0.45(D) = 220·e^(-1.3D) + 3.2 - 2.44·e^(-0.06·D^0.645)`, returned as
  `η_0.45(D)/3.2`. This is the **Pries et al. empirical relative-apparent-viscosity law** at Hct 0.45,
  D in μm — the implemented coefficients (220, 1.3, 3.2, 2.44, 0.06, 0.645) reproduce the published
  form exactly as I know it. **MATCHES.** Normalising by 3.2 (the large-D asymptote) to express it
  relative to bulk blood rather than plasma is a legitimate and correctly executed step.
- **Citation status**: **CITED-BUT-UNVERIFIED, and the reference triple looks wrong.** The docstring
  says "Pries et al. 1992, Circ. Res. 75:904-915". To my knowledge Circ. Res. **volume 75, pages
  904-915 is 1994** ("Resistance to blood flow in microvessels in vivo"), while the *tube-flow* law
  actually implemented here is Pries, Neuhaus & Gaehtgens **1992, Am. J. Physiol. 263:H1770**. I did
  not fetch either paper — flagging for verification, not asserting. Either way the year/volume/page
  triple as written is internally inconsistent and must be checked before publication.
- **Correctness**: The equation is right. Everything around it is not.
  1. **The docstring contradicts the code, in the same function.** Docstring: "At ~7μm (capillary),
     viscosity drops to ~60% of bulk". Inline comment three lines later: "minimum ~0.39 near D=7um".
     Measured: `fahraeus_lindqvist_ratio(7.0) = 0.3899`. The **inline comment is right, the docstring
     is wrong** (it states 60% when the code returns 39%).
  2. **The stated return range is wrong.** Docstring: "typically 0.6-1.0". Measured minimum
     over the valid domain: **0.3898 at D = 6.852 μm**. The function routinely returns 0.39-0.50 for
     capillaries and arterioles — exactly the regime the sim spends its kill time in.
  3. **The `max(0.35, …)` floor is unreachable.** Swept D from 3.5 to 300 μm at 200,000 points: true
     minimum is **0.3898**, never below 0.35. Dead branch. MARK it.
  4. **7.6% discontinuity at D = 300 μm.** Measured: `f(299.9) = 0.9291`, `f(300.0) = 0.9292`,
     `f(300.1) = 1.0000`. A vessel crossing 300 μm sees viscosity jump instantaneously.
  5. **The D < 3.5 clamp inverts the physics silently.** Measured: `f(3.5) = 1.0000`, `f(3.0) = 1.0000`
     (via the clamp), `f(4.0) = 0.7208`. So the *smallest* vessels get *no* viscosity reduction while
     4 μm vessels get 28%. The reversal of the FL effect below ~7 μm is real physics, but a hard clamp
     labelled "model floor" is not the same as modelling it, and nothing warns the caller.
  6. `sim_engine.py:523` calls it as `fahraeus_lindqvist_ratio(cap_r_local * 2e6)`, correctly
     converting radius-in-metres to diameter-in-μm. Unit handling at that call site is right.
- **Called by**: `blood.py:58` (`local_viscosity`), `sim_engine.py:521-523` (capillary speed).
- **VERDICT**: FIX — correct the docstring ("~60% of bulk" -> ~39%; "typically 0.6-1.0" -> 0.39-1.0),
  MARK the dead 0.35 floor, smooth or document the D=300 discontinuity, document the D<3.5 clamp as a
  known model limit. CITE — verify and correct the Pries reference (year/journal/volume/pages).

---

### `wall_friction_force` (line 226)
- **Purpose**: Coulomb friction resisting a wall-pinned bot's downstream slide.
- **Signature**: `normal_force` (N), `mu` (dimensionless) -> friction force (N).
- **Math / physics**: `F = μ|N|`. **Coulomb/Amontons friction**, standard form. MATCHES.
- **Citation status**: CITED-BUT-UNVERIFIED for the constant. Bhushan 2005, Wear 259:1507-1531 is a
  real nanotribology reference, but μ = 0.30 "for DLC-coated surface on wet biological tissue" with a
  quoted "published range 0.15-0.45" is a number I cannot verify, and it is a 3× band. The kill
  narrative depends on bots crawling slowly along the wall, and crawl speed depends on μ.
- **Correctness**: No bug. `abs()` correctly makes it magnitude-only.
- **Called by**: **nothing.** `bot.py:259` computes `f_fric = mu_wall * _f_grad_effective` **inline**
  rather than calling this function, using `mu_wall=0.30` passed as a default argument from
  `sim_engine.py:332` (again a literal `0.30`, not `constants.MU_WALL` which is also 0.30). Third
  copy of the same constant.
- **VERDICT**: QUARANTINE (uncalled) + CITE (μ = 0.30, and the 0.15-0.45 range needs a sensitivity
  note). Separately FIX the call sites to import `MU_WALL` rather than re-typing `0.30`.

---

### `van_der_waals_force` (line 246)
- **Purpose**: Short-range attraction holding the bot against the endothelium.
- **Signature**: `gap` d (m), `radius` (m), `hamaker` A (J) -> force (N, negative = attractive).
- **Math / physics**: `F = -A·R/(6·d²)`. **Non-retarded Derjaguin sphere-plane van der Waals force.**
  This is the exact standard form. MATCHES Israelachvili.
- **Citation status**: CITED for the equation (Israelachvili 2011). **UNCITED for the constant**:
  `hamaker = 1e-19 J` is asserted as "~1e-19 for DLC-water-cell" with no source. This matters: across
  water, biological-material Hamaker constants are typically in the 1e-21 to 1e-20 J range; 1e-19 J is
  at the high end normally quoted for high-index solids like metals or diamond across vacuum. If it is
  an order of magnitude high, the adhesion force is an order of magnitude high.
- **Correctness**:
  1. The 1 nm floor prevents the singularity — correct and necessary.
  2. **Retardation is not modelled.** Non-retarded `1/d²` overstates the force beyond ~5 nm.
  3. **Magnitude sanity check (measured, with `constants.HAMAKER`, `BOT_R`):**

     | gap | F_vdW | F_EDL | F_net in `bot.py` | ratio to F_grad |
     |---|---|---|---|---|
     | 1 nm | -2.50e-08 N | 2.95e-09 N | 2.216e-08 N | **204×** |
     | 2 nm | -6.25e-09 N | 1.08e-09 N | 5.274e-09 N | 48.7× |
     | 5 nm | -1.00e-09 N | 5.40e-11 N | 1.054e-09 N | 9.7× |
     | 100 nm | -2.50e-12 N | 3e-52 N | 1.109e-10 N | 1.02× |
     | 500 nm | -1.00e-13 N | ~0 | 1.085e-10 N | 1.00× |

     At the operating gap of ~0.5 μm the surface forces are correctly negligible and F_grad dominates
     — good. But if `gap` ever collapses toward the 1 nm floor, `bot.py:171`'s
     `F_net = F_grad + |F_vdW| - |F_EDL|` spikes to **204× F_grad in a single step**. With
     `dr = F_net/γ_eff·dt` and no force limiter, that is a stiffness cliff. It is a latent
     integrator-blow-up, not a present bug, because `bot.py:364` clamps `bot.r` to `R - BOT_R`.
- **Called by**: `bot.py:157,166` (`compute_wall_forces`).
- **VERDICT**: KEEP the equation. CITE the Hamaker constant (this is a real paper weakness).
  FIX-suggestion: add a note that the model is non-retarded and only valid below ~5 nm; consider a
  force cap in `compute_wall_forces`.

---

### `dlvo_electrostatic_force` (line 266)
- **Purpose**: Electrostatic double-layer repulsion keeping the bot off the wall.
- **Signature**: `gap` (m), `radius` (m), `zeta_bot` (V), `zeta_wall` (V), `debye_length` (m),
  `epsilon_r` (dimensionless) -> force (N, always positive as written).
- **Math / physics**: implemented as `F = 4π·ε·R·ψ₁·ψ₂·κ·e^(-κd)`. This **is** the standard
  weak-overlap / linear-superposition Derjaguin sphere-plate EDL force (differentiate
  `V = 4πεRψ₁ψ₂e^(-κh)`). **MATCHES** the standard LSA form.
  **But the docstring writes a different equation**: `F = 4πεRψ₁ψ₂κe^(-κd) / (1 + e^(-κd))` — with a
  denominator the code does not have. Docstring ≠ code. The code's form is the defensible one; the
  docstring should be corrected to match it.
- **Citation status**: CITED for the theory (Derjaguin & Landau 1941; Verwey & Overbeek 1948) —
  correct primary sources for DLVO. **UNCITED for every number**: ζ_bot = -30 mV, ζ_wall = -20 mV,
  λ_D = 1 nm, ε_r = 80. Notes:
  - λ_D = 1 nm: at physiological ionic strength (~150 mM) the Debye length is ≈0.78 nm, so 1 nm is
    slightly long but in the right ballpark. Still needs a source.
  - ε_r = 80 is water at 20 °C. At body temperature 37 °C it is ≈73.5. A ~9% error in a force that is
    already negligible at the operating gap, so low impact — but it is an uncited number in a file
    whose rule is that every number needs a source.
- **Correctness**: **One real silent-sign bug.**
  - Line 291 `return abs(F)` with the comment "(both surfaces negative → repel)". The comment is true
    *for the defaults*, but `abs()` **forces the sign for all inputs**. Verified: calling with
    `zeta_bot = -30 mV, zeta_wall = +20 mV` (physically an *attraction*) returns
    **+2.947e-09 N, repulsive** — the sign is silently inverted. Any future model of a
    positively-charged wall patch (a plausible tumour-endothelium scenario) would silently get the
    wrong direction. Return the signed value and let the caller take the magnitude.
  - `debye_length = 0` would divide by zero at line 287. No guard. Not currently reachable.
  - `epsilon_0 = 8.854e-12` is hardcoded locally; `constants.py` has no `EPSILON_0` (verified), so
    there is nothing to import — but a physical constant living inside a function body is the kind of
    thing that gets typo'd.
- **Called by**: `bot.py:157,167` (`compute_wall_forces`).
- **VERDICT**: FIX — remove `abs()` and return signed force; correct the docstring equation to match
  the code; guard `debye_length > 0`. CITE — ζ_bot, ζ_wall, λ_D, ε_r (and use 73.5 for 37 °C, or
  justify 80).

---

### `glycocalyx_drag_multiplier` (line 297)
- **Purpose**: Extra hydrodynamic resistance from the endothelial brush layer as the bot nears the
  wall.
- **Signature**: `gap` (m), `glycocalyx_thickness` L (m) -> dimensionless multiplier ≥ 1.
- **Math / physics**: `γ_eff/γ₀ = 1 + (L/d)²` for d < L, else 1. This is an **ad hoc functional
  form**. It is not a Brinkman-medium result, not a brush-theory (Alexander-de Gennes) result, and
  not, as far as I can tell, a result from the cited review. The `(L/d)²` power has no derivation
  anywhere in the file.
- **Citation status**: **CITED-BUT-UNVERIFIED, effectively UNCITED for the law.** Weinbaum,
  Tarbell & Damiano 2007, Annu. Rev. Biomed. Eng. 9:121-167 is the canonical glycocalyx review and is
  the right *topic* citation, but a review being cited does not make `1 + (L/d)²` a published law.
  L = 0.5 μm is a reasonable and commonly quoted glycocalyx thickness; it still needs a page number.
- **Correctness**:
  1. **Unbounded.** Measured at the 1 nm floor: multiplier = **2.5e5**. Compare
     `lubrication_drag_multiplier`, which is capped at 50. The two near-wall drag terms are multiplied
     together at `bot.py:183` and `bot.py:251`, so `γ_eff` can reach ~1.25e7 × base. One capped, one
     not, is inconsistent and makes the near-wall limit arbitrary.
  2. **Step discontinuity at d = L.** Measured: `f(499.9 nm) = 2.0000`, `f(500.0 nm) = 1.0000`. Drag
     halves instantaneously as the bot crosses 0.5 μm. Since the sim's nominal operating gap
     (`sim_engine.py:332`) is exactly 0.5 μm, bots sit **right on this discontinuity**.
  3. 1 nm floor prevents divide-by-zero — correct.
- **Called by**: `bot.py:31,159,182` (`compute_wall_forces`), `bot.py:251` (`compute_axial_velocity`).
- **VERDICT**: FIX (cap it, and make it continuous at d = L, or state both limitations explicitly) +
  CITE (the `(L/d)²` law needs a derivation or a source; a review citation is not enough for a
  functional form).

---

### `brownian_force_magnitude` (line 321)
- **Purpose**: Thermal noise amplitude for the Langevin update of bot position.
- **Signature**: `drag_coeff` γ (kg/s), `temperature` (K), `dt` (s) -> RMS force (N).
- **Math / physics**: `F_rms = √(2·k_B·T·γ/dt)`. This is the **fluctuation-dissipation / discretised
  Langevin** noise amplitude. MATCHES. Dimensional check: J·(kg/s)/s = kg²m²/s⁴ = N², so the sqrt is
  in N — correct.
  **Usage is also correct**, which is worth stating: `sim_engine.py:343` computes
  `dx = F_rms·N(0,1)/γ·dt = √(2k_BT·dt/γ)·N(0,1)`, and the exact Brownian displacement std is
  `√(2D·dt) = √(2k_BT·dt/γ)`. The `1/√dt` in the force and the `dt` in the Euler step cancel
  correctly, so the diffusion coefficient is dt-independent. This is done right.
- **Citation status**: CITED (Einstein 1905; Berg 1993). Standard result, formula matches.
  `k_B = 1.381e-23` hardcoded locally although `constants.K_BOLTZMANN` exists and is imported by
  `bot.py:28` — duplicate constant.
- **Correctness**: No bug in the function. **The docstring contains a self-contradiction and a wrong
  number.** It says the force is "~0.65 pN (0.6% of F_grad), which is ~0.08% of the magnetic gradient
  force". 0.6% and 0.08% are both claimed for the same ratio, one line apart. Measured with
  `GAMMA_0 = 1.1875e-7 kg/s`, T = 310.15 K, dt = 2e-3 s:
  **F_brown = 7.132e-13 N = 0.713 pN = 0.677% of F_GRAD_0.**
  So "0.65 pN" is close (10% low), "0.6%" is right, and "**0.08% is wrong by 8.5×**". Also note the
  docstring says "At 20μm scale" — the bot's relevant scale here is `R_EFF = 1.8 μm`, not 20 μm; 20 μm
  is `BOT_LENGTH`. Ambiguous at best.
- **Called by**: `sim_engine.py:340-341`; imported at `bot.py:158` but `compute_wall_forces`
  deliberately zeroes it at `bot.py:170` ("Removed from here to avoid double-counting (AUDIT S20)") —
  that is a correct and well-documented decision.
- **VERDICT**: KEEP the function. FIX the docstring (delete the wrong 0.08%, update 0.65 -> 0.713 pN,
  clarify the length scale). Minor: import `K_BOLTZMANN` instead of re-typing 1.381e-23.

---

### `rbc_train_blocking` (line 347)
- **Purpose**: Stochastic slowdowns when the bot is stuck behind single-file red cells in a capillary.
- **Signature**: `cap_radius` (m), `progress` (m), `velocity` (m/s), `dt` (s), `rng`,
  `rbc_diameter` (m) -> dimensionless velocity multiplier in {1.0} ∪ [0.1, 0.4].
- **Math / physics**: `confinement = d_RBC/(2·r_cap)`; if confinement < 0.5 return 1.0; else
  `P_block = 0.02·confinement·dt` per step, and on a hit return `0.1 + 0.3·U(0,1)`. This is an
  **invented stochastic rule**, not a physical model. There is no lubrication-layer calculation, no
  Secomb-style axisymmetric RBC squeeze, no bolus flow.
- **Citation status**: **CITED-BUT-UNVERIFIED, effectively UNCITED for the numbers.** Secomb et al.
  1987, Microvasc. Res. 34:46-66 is a real and appropriate topic reference for single-file capillary
  RBC mechanics, but **none of 0.02, the 0.5 confinement threshold, or the 0.1-0.4 slowdown range
  can plausibly come from it** — they are model parameters chosen here.
- **Correctness**:
  1. **Two parameters are accepted and never used**: `progress` and `velocity` appear in the
     signature and in the docstring with units, and are referenced nowhere in the body. `sim_engine.py:548`
     dutifully passes `bot.cap_progress` and `cap_speed` into a void. Dead parameters mislead anyone
     reading the call site into thinking the blocking depends on position or speed. It does not.
  2. Rate/probability handling is dimensionally sound: `P = rate·dt` with rate = 0.02 s⁻¹ at full
     confinement, matching the comment "~2% per second". Correct.
  3. `confinement` is unclamped and exceeds 1 for `cap_radius < 4 μm`, giving `P > 0.02·dt`. Not
     wrong per se, but undocumented.
  4. `cap_radius = 0` divides by zero. No guard. `sim_engine.py:547` supplies a 5e-6 fallback, so not
     currently reachable.
  5. No `try/except`, no silent fallback.
- **Called by**: `sim_engine.py:546-548` (hero capillary path only; the fast swarm path does not use
  it).
- **VERDICT**: FIX (remove or actually use `progress`/`velocity`; guard `cap_radius > 0`) + CITE
  (0.02, 0.5, 0.1-0.4 all need sources or an explicit "model parameter, not measured" label).

---

### `blood_cell_collision_force` (line 383)
- **Purpose**: Stochastic kicks on the bot from red cells in the artery.
- **Signature**: `velocity` (m/s), `rbc_density` (Hct, dimensionless), `cell_radius` (m),
  `bot_radius` (m) -> force magnitude (N).
- **Math / physics**: **The docstring and the code implement different physics.**
  - Docstring: `F ~ ½·ρ_eff·v²·A_cross` — an inertial/drag-pressure estimate.
  - Code: `F = 6π·η·r_RBC·(0.1·v) × Hct` — a Stokes drag estimate.
  The Stokes route is the right choice at Re ≪ 1 (an inline comment says so), but the headline
  equation in the docstring is simply not what runs.
- **Citation status**: CITED-BUT-UNVERIFIED. Leverett et al. 1972, Biophys. J. 12:257-273 is a real
  paper about shear-induced RBC damage — it is **not** a source for a bot-RBC collision force model.
  `delta_v = 0.1·velocity` ("~10% velocity perturbation per collision") is **UNCITED**, as is the
  choice to scale by Hct.
- **Correctness**: Three defects.
  1. **Dead code**: `A = π(r_bot + r_cell)²` (line 401) and `rho_eff = 1060·Hct` (line 403) are both
     computed and then **never used**. They are the remains of the inertial formula in the docstring.
  2. **Hardcoded duplicate constant**: `eta_blood = 3.5e-3` at line 407 instead of importing
     `constants.VISC_0` (also 3.5e-3). Fourth instance of this pattern in the file.
  3. **The docstring's magnitude is wrong by ~119×.** It claims "At typical velocities (~100μm/s),
     this is ~0.01 pN". Measured: `blood_cell_collision_force(100e-6, 0.45) = 1.188e-12 N = 1.188 pN`.
     That is ~1.1% of F_GRAD_0, not the 0.01% the docstring implies — i.e. this force is two orders of
     magnitude more significant than the docstring says, and roughly 1.7× the Brownian force.
  4. **The call site misuses it as a noise amplitude.** `sim_engine.py:349`:
     `collision_dr = F_collision·N(0,1)·dt/γ_eff`. Because `F_collision` has **no `1/√dt` scaling**
     (unlike `brownian_force_magnitude`, which does), the resulting random-walk step std scales as
     `dt`, so the effective collision diffusivity is **proportional to dt** — halve the timestep and
     the physics changes. This is a genuine numerical-consistency defect: the result is dt-dependent.
- **Called by**: `sim_engine.py:346-349` (hero loop).
- **VERDICT**: FIX — (a) MARK the dead `A`/`rho_eff` lines, (b) correct the docstring equation to the
  Stokes form actually implemented and the magnitude to 1.19 pN, (c) import `VISC_0`, (d) either add
  `1/√dt` scaling so the diffusion is dt-independent or document that this term is dt-dependent.
  CITE the 0.1 perturbation factor and replace the Leverett attribution with something appropriate.

---

### `immune_adhesion_drag` (line 417)
- **Purpose**: Drag penalty as the zwitterionic stealth coating degrades and immune cells attach.
- **Signature**: `base_drag` (N), `coating_integrity` (0-1), `encounter_rate` (dimensionless) ->
  modified drag (N).
- **Math / physics**: `F = F_drag·(1 + 5.0·(1-C)²)`. The docstring's own equation is
  `F = F_drag·(1 + k·(1-C))` — **linear** — while the code is **quadratic** with k fixed at 5.0.
  Docstring ≠ code again.
- **Citation status**: **UNCITED for the model.** Kroemer 2013 (immunology review) and Cabanach 2020
  (zwitterionic microrobot coatings) are plausible topic references, but neither supplies "5.0" or a
  quadratic ramp. The "~90% evasion when fresh" and "half-life ~96hr" claims in the docstring are
  numbers without sources here (96 h does at least match `constants.ZWITTER_HALF_LIFE`).
- **Correctness**:
  1. **`encounter_rate` is accepted, documented with a default of 1e-5, and never used.** Pure dead
     parameter.
  2. No guard on `coating_integrity` range; passing C > 1 or C < 0 silently produces a nonsense
     multiplier.
  3. No divide-by-zero.
- **Called by**: **nothing.**
- **VERDICT**: QUARANTINE (uncalled — mark it) + FIX (remove/use `encounter_rate`; reconcile the
  linear docstring with the quadratic code) + CITE (the factor 5.0 and the quadratic form).

---

### `gravitational_force` (line 445)
- **Purpose**: Body force on the bot, used to argue gravity is negligible.
- **Signature**: `mass` (kg), `g` (m/s²) -> force (N).
- **Math / physics**: `F = m·g`. Trivially correct as written. **But it is the wrong force for a body
  immersed in blood** — the physically relevant quantity is the buoyant weight
  `(ρ_bot − ρ_blood)·V·g`. With ρ_bot = 0.70·1250 + 0.30·8900 = **3545 kg/m³** (from
  `constants.py:28`) and ρ_blood = 1060, buoyancy removes 30% of it. Using `m·g` **overstates the net
  body force by ~1.43×**.
- **Citation status**: N-A for `g`. The docstring's masses need checking (below).
- **Correctness**:
  1. **The docstring quotes two different bot masses.** Line 451: "mass: bot bot mass (kg), typical
     **8.2e-14**". Line 455: "At BOT_MASS=**1.75e-13** kg". Measured `constants.BOT_MASS =
     1.754775e-13 kg`, so the Note is right and the parameter line is wrong by 2.1×.
  2. The Note's arithmetic checks out: measured `F_g = 1.721e-12 N = **1.63%** of F_GRAD_0`, and the
     docstring says ~1.6%. Correct. (With buoyancy it would be ~1.14%.)
  3. `g = 9.81` uncited but universal; fine.
- **Called by**: **nothing.** `bot.py:296` computes `v_grav = BOT_MASS * G_AXIAL / GAMMA_0` inline
  instead — note that uses `G_AXIAL` (an axial projection), also without buoyancy.
- **VERDICT**: QUARANTINE (uncalled) + FIX (delete the wrong 8.2e-14 in the docstring; add buoyancy
  or state explicitly that buoyancy is neglected and that this therefore overstates the body force by
  1.43×).

---

### `interstitial_fluid_pressure` (line 467)
- **Purpose**: Elevated tumour IFP that should oppose bot penetration into the tumour.
- **Signature**: `distance_from_tumor_center` (m), `tumor_radius` (m), `P_center` (Pa) ->
  pressure (Pa).
- **Math / physics**: `P(r) = P_c·[1 − (r/R)²]` for r < R, else 0. This is a **parabolic ansatz**.
  The canonical tumour IFP profile (Baxter & Jain 1989) is *not* parabolic — it is the solution of a
  Starling-source Poisson problem and has the form `P(r) ∝ 1 − (R/r)·sinh(αr/R)/sinh(α)`, which is
  flat in the core and drops sharply at the rim. The parabolic form has the right *qualitative*
  shape (max at centre, zero at rim) and the wrong *quantitative* one; real tumours show a
  characteristic plateau that a parabola cannot reproduce.
- **Citation status**: **CITED-BUT-UNVERIFIED.** Jain 2005, Science 307:58-62 is a real and
  appropriate review of tumour IFP, but it is not the source of a parabolic profile.
  `P_center = 2000 Pa` (≈15 mmHg) is within the commonly quoted 5-40 mmHg tumour IFP band, but the
  docstring's "~2000 Pa for sarcoma" is an assertion without a measurement reference.
- **Correctness**: The function is fine. **Its only call site throws the answer away and then does
  something dimensionally wrong.** At `sim_engine.py:534-544`:
  1. `ifp = interstitial_fluid_pressure(...)` at line 537 — **`ifp` is never read again anywhere in
     the file** (verified by grep: exactly one occurrence). Dead assignment.
  2. Line 542 re-derives the gradient by hand as `2 * 2000 * d / R²`, **re-hardcoding `P_center` as a
     bare literal 2000** instead of using the function's parameter. A fifth duplicated constant.
  3. Line 543: `v_ifp = ifp_grad * A_bot / GAMMA_0`. Units: `[Pa/m]·[m²]/[kg/s]` = `(N/m³)·m²/(kg/s)`
     = **1/s, not m/s**. It is then subtracted from a velocity. **Dimensional error.**
  4. Consequence, measured with `TUMOR_RADIUS = 0.006 m`, `A_bot = π(1.5e-6)²`, `GAMMA_0`:

     | d from centre | ∇P | `v_ifp` | vs `cap_speed` 45.4 μm/s |
     |---|---|---|---|
     | 0.10 mm | 1.11e4 Pa/m | 0.661 | floor hit |
     | 1.00 mm | 1.11e5 Pa/m | 6.61 | floor hit |
     | 3.00 mm | 3.33e5 Pa/m | 19.8 | floor hit |
     | 5.40 mm | 6.00e5 Pa/m | 35.7 | floor hit |

     `cap_speed = max(cap_speed*0.1, cap_speed - v_ifp)` therefore **saturates to the 10% floor at
     every position inside the tumour, always**. The "IFP opposes bot entry" physics is, in practice,
     a hardcoded 10× slowdown with a dimensionally-wrong formula standing behind it.
- **Called by**: `sim_engine.py:534-537` — called, but its return value is discarded.
- **VERDICT**: FIX (top-tier) — either use the returned `ifp`/add a proper `interstitial_pressure_
  gradient()` with correct units, or replace `sim_engine.py:538-544` with an honest constant slowdown
  and say so. CITE — the parabolic profile is not Jain 2005; either cite Baxter & Jain 1989 and match
  its form, or label the parabola as an ansatz. CITE `P_center = 2000 Pa`.

---

### `viscoelastic_stress_decay` (line 495)
- **Purpose**: Contact stress relaxing as a cell creeps under sustained load.
- **Signature**: `initial_stress` (Pa), `time_since_contact` (s), `tau_relax` (s) -> stress (Pa).
- **Math / physics**: `σ(t) = σ₀·exp(−t/τ)`. This is a **Maxwell-element** relaxation: stress decays
  to **zero**. Cells are not Maxwell fluids on these timescales — a standard-linear-solid has a
  non-zero equilibrium modulus, and the modern consensus (Fabry et al. 2001 and successors) is that
  cells relax as a weak **power law**, not a single exponential. Relaxing all the way to zero
  monotonically overstates the protection a slow-moving bot gives a cell.
- **Citation status**: CITED-BUT-UNVERIFIED. Verdier 2003, J. Theor. Med. 5:67-91 is a real review of
  living-material rheology. `tau_relax = 0.5 s` is **UNCITED**.
- **Correctness**: No coding bug. No divide-by-zero unless `tau_relax = 0` (no guard). The physics
  issue is the model choice, above.
- **Called by**: **nothing.** `interstitial.py`'s docstring (line 281-283) explicitly says its own
  SLS block is "vestigial from the retired stress×time fatigue model", so this whole line of physics
  was retired without this function being marked.
- **VERDICT**: QUARANTINE (uncalled — mark it, alongside the retired SLS block in `interstitial.py`)
  + CITE (τ = 0.5 s) + note the Maxwell-vs-power-law limitation if it is ever revived.

---

### `cumulative_fatigue` (line 518)
- **Purpose**: Bot surface effectiveness decaying with repeated cell contacts.
- **Signature**: `n_contacts` (integer count), `decay_per_contact` (dimensionless) -> effectiveness
  multiplier in (0, 1].
- **Math / physics**: `eff = 0.97^n`. Geometric decay. Not derived from anything — there is no
  asperity blunting model, no fouling kinetics, no adsorption isotherm. The docstring says the
  asperities "**may** blunt or accumulate protein fouling", which is an honest admission that this is
  a guess.
- **Citation status**: **UNCITED. No reference at all — the only function in the file with zero
  citation line.** 0.97 is a pure magic number.
- **Correctness**: Arithmetic is right: verified `0.97^100 = 0.0476`, matching the docstring's
  "~5% after ~100 contacts". No bug.
  **Naming hazard**: `lysis.py:42` has a dataclass **field** also called `cumulative_fatigue`, and
  `sim_engine.py:609,613` construct `LysisEvent(..., cumulative_fatigue=4725)`. A grep for
  `cumulative_fatigue` therefore returns hits that look like calls but are not. I confirmed the
  function itself has **zero call sites**.
- **Called by**: **nothing.**
- **VERDICT**: QUARANTINE (uncalled) + CITE (0.97 has no source of any kind). Consider renaming to
  avoid collision with the `LysisEvent` field.

---

### `lubrication_drag_multiplier` (line 538)
- **Purpose**: Near-wall drag enhancement. Together with the glycocalyx term this sets how slowly a
  pinned bot crawls, which sets contact dwell, which sets kills. It is in the hot path.
- **Signature**: `gap` (m), `radius` (m) -> dimensionless multiplier, 1.0 to 50.0.
- **Math / physics**: `λ = R/(R+gap)`, then a three-branch piecewise:
  - λ < 0.4: `K = 1 + 2.105λ + 2.0865λ³`
  - 0.4 ≤ λ < 0.9: `K = 1/max(1−λ, 0.02)²`
  - λ ≥ 0.9 or gap ≤ 0: `K = 50`, and the whole thing is capped at 50.

  **This matches neither cited source, and the first branch appears to be a corrupted transcription.**
  The coefficients 2.105 and 2.0865 are recognisably **Faxén's cylindrical-tube wall-correction
  coefficients** (2.10444 and 2.08877), which appear in
  `K = 1/(1 − 2.10444λ + 2.08877λ³ − 0.94813λ⁵ − 1.372λ⁶ + …)` with **λ = a/R_tube**. Three things
  went wrong:
  1. **Sign flip on the linear term** (`+2.105λ` instead of `−2.10444λ`).
  2. **Reciprocal dropped** — Faxén's expression is the *denominator*; here the polynomial is used
     directly as the multiplier.
  3. **λ redefined** — Faxén's λ is sphere-radius/tube-radius; here it is `R/(R+gap)`, a
     sphere-to-wall-distance ratio. Different physical quantity.

  Neither is the Goldman/Cox/Brenner result: for **parallel** translation near a plane the drag
  diverges only **logarithmically** (`~ −(8/15)ln(gap/a)`), and for **normal** approach lubrication
  gives `K ~ a/gap = λ/(1−λ)`. The code's `1/(1−λ)²` is **neither**.
- **Citation status**: **CITED-BUT-UNVERIFIED and, on the evidence of the coefficients, mis-sourced.**
  Goldman et al. 1967 and Bungay & Brenner 1973 are the right topic references, but the implemented
  expressions are not theirs. The 50× cap is **UNCITED**.
- **Correctness**: Measured, with R = 1.5 μm:

  | gap | λ | K (code) | note |
  |---|---|---|---|
  | 3.00 μm | 0.3333 | 1.779 | branch 1 |
  | 2.30 μm | 0.3947 | 1.959 | branch 1, just below split |
  | 2.25 μm | 0.4000 | **2.778** | branch 2 — **+41.8% jump** |
  | 1.00 μm | 0.6000 | 6.250 | |
  | **0.50 μm** | **0.7500** | **16.000** | **the sim's nominal gap** |
  | 0.30 μm | 0.8333 | 36.000 | |
  | 0.167 μm | 0.9000 | 50.000 | cap |
  | ≤ 0 | — | 50.000 | |

  1. **Branch discontinuity of 41.8% at λ = 0.4** (1.9755 -> 2.7778). A bot drifting across
     gap = 2.25 μm has its drag jump by 42% in one step.
  2. **Branch 1 disagrees with the formula it was derived from by 28%.** At λ = 0.3: true Faxén
     `1/(1 − 2.10444·0.3 + 2.08877·0.3³) = 2.3526`; code gives `1.6878`. The sign flip makes the code
     **understate** drag.
  3. **The operating point is in the mangled branch.** `sim_engine.py:332` uses `gap = 0.5e-6`, so
     λ = 0.75 and K = 16 comes from `1/(1−λ)²` — an unsourced exponent. If the correct scaling were
     `λ/(1−λ)` (normal lubrication) K would be 3.0, i.e. **5.3× smaller**. Bot crawl speed, dwell
     time and therefore kill counts scale off this.
  4. The `max(1−λ, 0.02)` guard plus the `min(K, 50)` cap prevent divergence — no divide-by-zero.
  5. `gap ≤ 0` returning 50.0 (not raising) is a silent fallback for a non-physical input.
- **Called by**: `bot.py:31,159,183` (`compute_wall_forces`), `bot.py:250` (`compute_axial_velocity`).
  **Hot path, both hero force paths.**
- **VERDICT**: **FIX (highest priority in this file after the vortex units).** Specifically: restore
  the correct sign and reciprocal form if Faxén's tube correction is what is wanted (and then use
  λ = a/R_vessel, not a/(a+gap)); or replace with the actual Goldman parallel-translation correction;
  or replace with `λ/(1−λ)` normal lubrication. Whichever is chosen, make the branches continuous,
  CITE the 50× cap, and **re-run the 3-seed benchmark**, because this term directly scales crawl
  speed.

---

### `protein_corona_drag` (line 572)
- **Purpose**: Slowly rising drag as serum proteins adsorb onto the bot.
- **Signature**: `base_drag` (N), `time_in_blood` (s), `half_life` (s) -> modified drag (N).
- **Math / physics**: `τ = t_½/ln2`; `f = 1 − e^(−t/τ)`; `F = F₀·(1 + 0.3·f)`. The τ conversion is
  **correct** — it makes `f = 0.5` exactly at `t = t_½`, i.e. half the corona has formed at the
  half-life. Saturating-exponential adsorption is a standard first-order Langmuir-type kinetic.
  MATCHES a first-order model.
- **Citation status**: CITED-BUT-UNVERIFIED (Yang et al. 2019, Adv. Mater. 31:1805043). The
  hardcoded **0.3** (max 30% drag increase) is asserted from a "~10-30%" radius increase; since Stokes
  drag is linear in radius, 30% radius -> 30% drag is **internally consistent**. But 10-30% itself is
  unverified, and taking the top of the range is a choice.
  **Conceptual conflation**: `half_life = 345600 s` = 96 h is the **zwitterionic coating degradation**
  half-life (`constants.ZWITTER_HALF_LIFE`), reused here as the **corona formation** time constant.
  Those are two different physical processes. Protein corona formation in serum is typically
  seconds-to-minutes for the soft corona and minutes-to-hours for the hard corona, not 96 hours.
  Using 96 h makes corona formation essentially invisible over a 20-minute treatment — which may be
  the intent, but it is not justified.
- **Correctness**: **The docstring's magnitude is wrong by ~14×.** It says "At 96hr half-life, drag
  increase is ~1% at 20 min treatment time". Measured: `protein_corona_drag(1.0, 1200.0) = 1.000721`,
  i.e. **+0.072%**, not 1%. No coding bug otherwise; `half_life = 0` would divide by zero (no guard).
- **Called by**: `bot.py:32,269` (`compute_axial_velocity`, pinned branch only).
- **VERDICT**: FIX (correct "~1%" -> ~0.07%; guard `half_life > 0`) + CITE (the 0.3 factor, and
  justify or replace the 96 h corona timescale, which is borrowed from a different process).

---

## Swarm vortex block (`forces.py:595-703`)

### Module comment block (lines 595-613)
- **Purpose**: States the rotlet model and the clotting-risk thresholds that the three functions below
  implement.
- **Math / physics**: The comment states the rotlet velocity field correctly:
  `v(r) = (τ × r̂)/(8πμr²)` — **this is a velocity field, and the comment says so.**
  It then writes `ω_vortex = N·τ/(8πμR_int²)` and calls the *same expression* an **angular velocity**.
  That is the origin of the dimensional error below: one expression cannot be both m/s and rad/s.
- **Citation status**: Lauga & Powers 2009 (Rep. Prog. Phys.) and Alapan 2019 (Sci. Robot.) are real
  and appropriate topic references for microswimmer hydrodynamics and swarm microrobots. The rotlet
  field form is standard and correctly written. The **Leverett 1972 thresholds are the problem** —
  see below.
- **VERDICT**: FIX (the comment asserts a dimensionally impossible identity).

---

### `swarm_vortex_velocity` (line 615)
- **Purpose**: Collective rotation of a bot cluster and the resulting hemolysis/platelet-activation
  risk. This is a **safety claim**.
- **Signature**: `n_nearby` (count), `torque` (N·m), `viscosity` (Pa·s), `interaction_r` (m) ->
  `(omega [claimed rad/s], shear_rate [claimed 1/s], clot_risk [0-1])`.
- **Math / physics**: `omega = N·τ/(8πμR²)`, then `shear_rate = omega·R`.
  **DIMENSIONAL ERROR, confirmed by hand:**
  - `[N·m] / ([Pa·s]·[m²]) = (N·m)·m²/(N·s·m²) = m/s`. So `omega` is a **velocity in m/s**, not an
    angular velocity in rad/s. It is the rotlet velocity magnitude at distance R, exactly as the
    module comment's own field equation says.
  - Consequently `shear_rate = omega·R` has units **m²/s**, not s⁻¹. To obtain a shear rate from a
    velocity you divide by a length (`v/R`), not multiply. **The expression is wrong by a factor of
    R²** — for R ~ 50 μm that is a factor of 2.5e-9.
- **Citation status**: CITED-BUT-UNVERIFIED, and the thresholds look misattributed. The code treats
  **1500 and 4000 as shear RATES in s⁻¹** and credits Leverett 1972. Leverett et al. 1972's
  well-known result is a hemolysis threshold expressed as a **shear STRESS** (the widely quoted figure
  is ~1500 dyn/cm² = 150 Pa). 150 Pa in blood at μ = 3.5e-3 Pa·s corresponds to a shear rate of
  ~4.3e4 s⁻¹, not 1500 s⁻¹. The numerical coincidence of "1500" strongly suggests a stress number was
  copied into a rate slot. **I did not read the paper** — flagging for verification, not asserting.
- **Correctness**: Measured with τ = 6.99e-17 N·m (CLAUDE.md's rotlet torque), μ = 3.5e-3:

  | N | R_int | `omega` | `shear_rate` | `clot_risk` |
  |---|---|---|---|---|
  | 2 | 20 μm | 3.97e-06 | 7.95e-11 | 0.0 |
  | 10 | 50 μm | 3.18e-06 | 1.59e-10 | 0.0 |
  | 100 | 100 μm | 7.95e-06 | 7.95e-10 | 0.0 |
  | 1000 | 1 mm | 7.95e-07 | 7.95e-10 | 0.0 |

  `shear_rate` is ~1e-10 against a 1500 threshold. **The `clot_risk` branches at lines 645-648 are
  structurally unreachable — the function returns 0.0 risk for every physically achievable input.**
  A safety check that can never fire is worse than no safety check, because it reads like evidence.
  Even computed correctly (`γ̇ ≈ v/R ≈ 0.06 s⁻¹`) the conclusion "vortex is negligible" would still
  hold — but it would then be a *result*, not an artefact.
  - `n_nearby < 2 or interaction_r < 1e-9` guard prevents divide-by-zero. Good.
  - Redundant `import math` inside the function.
- **Called by**: `vortex_lateral_force` (line 662) only. **Nothing in the production tree calls
  either.**
- **VERDICT**: **FIX (top defect).** Correct the units: either return the rotlet velocity and compute
  `γ̇ = v/R`, or derive a genuine angular velocity. Re-derive the thresholds in the units the code
  actually uses, and verify the Leverett attribution (stress vs rate). Until then this function must
  not be cited as evidence that the swarm is hemocompatible. QUARANTINE it in the meantime — it is
  uncalled anyway.

---

### `vortex_lateral_force` (line 652)
- **Purpose**: Inward spiral force on a bot from the collective vortex.
- **Signature**: `n_nearby`, `torque` (N·m), `viscosity` (Pa·s), `bot_r_from_center` (m),
  `interaction_r` (m) -> claimed force (N).
- **Math / physics**: The comment block writes the **Saffman lift** correctly
  (`F_L = 6.46·a²·√(ρ·γ̇/μ)·v_slip`) and then implements something entirely different:
  `F_lat = μ·a·ω·r`, labelled "Simplified" with **no derivation**. That is not a simplification of
  Saffman lift; it is an unrelated expression.
  Dimensions: with ω in its *intended* units (rad/s), `[Pa·s]·[m]·[1/s]·[m] = N` — dimensionally a
  force. But `swarm_vortex_velocity` actually returns m/s, so as executed the product is **N·m**, not
  N. The upstream units bug propagates.
- **Citation status**: **UNCITED for what is implemented.** Saffman is named for a formula that is not
  used.
- **Correctness**:
  1. Inherits the `swarm_vortex_velocity` dimensional error in full.
  2. `a = 1.5e-6` is **hardcoded** instead of importing `constants.BOT_R` (also 1.5e-6). Sixth
     duplicated constant in this file.
  3. Docstring says "positive = toward center", but the return is unconditionally non-negative
     regardless of where the bot is relative to the centre. **There is no direction logic at all** —
     a bot on either side gets the same sign, so it cannot describe an inward spiral.
  4. Redundant `import math`; `math` is not actually used in the body.
- **Called by**: **nothing.**
- **VERDICT**: QUARANTINE (uncalled) + FIX (units, direction sign, hardcoded `a`) + CITE (derive the
  "simplified" form or drop the Saffman reference, which currently implies a rigour the code does not
  have).

---

### `swarm_spacing_check` (line 673)
- **Purpose**: Safety check that bot density will not obstruct flow or trigger clotting.
- **Signature**: `n_bots_local` (count), `vessel_radius` (m) ->
  `(safe: bool, spacing_um: float, recommendation: str)`.
- **Math / physics**: `vol = π·R²·L`; `bot_vol = π·(1.5e-6)²·20e-6` (cylinder);
  `vol_frac = N·bot_vol/vol`; `spacing = (vol/N)^(1/3)·1e6`. Structurally fine as a volume-fraction
  estimate.
- **Citation status**: **UNCITED.** The 0.001 and 0.01 volume-fraction thresholds for "safe" and
  "acceptable" have no source. This is a safety threshold with no reference.
- **Correctness**: **A hard unit error that makes the check always pass.**
  1. **`length_per_bot = 1.0  # assume 1mm segment`** (line 686-687). In an SI codebase `1.0` metre
     is **1000× larger** than the 1 mm the comment intends. The control volume is therefore 1000×
     too big, so `vol_frac` is **1000× too small** and `spacing` is `1000^(1/3) = 10×` too big.
  2. Measured consequence:
     - `swarm_spacing_check(1000, 1.332e-3)` -> `(True, **1773 μm**, 'safe — negligible flow
       obstruction')`
     - `swarm_spacing_check(20000, 1.332e-3)` -> `(True, **653 μm**, 'safe — negligible flow
       obstruction')`
     A claimed 653 μm mean bot spacing inside a vessel of **1332 μm diameter** is self-evidently
     impossible for 20,000 bots. With the intended 1 mm segment the spacing would be ~65 μm and the
     volume fraction 1000× higher. **The function returns "safe" for every input anyone would try.**
  3. **The docstring computes a different quantity from the code.** "20K bots in 250mm artery:
     average spacing = 12.5μm" is a **1-D** spacing (250 mm / 20000 = 12.5 μm along the centreline);
     the code returns a **3-D** cube-root spacing. Comparing them is meaningless.
  4. `bot_vol` hardcodes 1.5e-6 and 20e-6 instead of importing `constants.BOT_R` (1.5e-6) and
     `constants.BOT_LENGTH` (2e-5). Seventh duplicated-constant instance.
  5. `max(vol, 1e-30)` and `max(n_bots_local, 1)` prevent divide-by-zero. Good.
  6. Returns a human-readable string as part of a physics API — makes it untestable programmatically.
- **Called by**: **nothing.**
- **VERDICT**: **FIX + QUARANTINE.** Fix `length_per_bot` to `1e-3` (or make the segment length a
  parameter with an explicit unit), import `BOT_R`/`BOT_LENGTH`, reconcile the 1-D docstring example
  with the 3-D code, CITE the 0.001/0.01 thresholds. Mark it uncalled. **Do not cite this function's
  "safe" verdict anywhere** until the metre/millimetre error is fixed.

---

# Summary

## Counts

- **Functions audited: 26** (plus 1 module-level physics comment block; **0 module-level constants**,
  0 classes, 0 `try/except` — the no-silent-failure rule is respected).
- **KEEP: 4** — `helical_propulsion_velocity` (correctly retired), `magnetic_gradient_force`,
  `brownian_force_magnitude`, `hertzian_contact_stress` (equations correct; application is not).
- **FIX: 11** — `casson_viscosity`, `hertzian_contact_stress` (application/validity),
  `womersley_velocity`, `fahraeus_lindqvist_ratio`, `dlvo_electrostatic_force`,
  `glycocalyx_drag_multiplier`, `rbc_train_blocking`, `blood_cell_collision_force`,
  `interstitial_fluid_pressure`, `lubrication_drag_multiplier`, `protein_corona_drag`.
- **QUARANTINE (uncalled — mark, never delete): 10** — `magnetic_torque`, `stokes_drag`,
  `wall_friction_force`, `immune_adhesion_drag`, `gravitational_force`,
  `viscoelastic_stress_decay`, `cumulative_fatigue`, `swarm_vortex_velocity`,
  `vortex_lateral_force`, `swarm_spacing_check`. Also mark the dead `import numpy as np` (line 12).
- **CITE (needs a source before publication): 14** — `magnetic_torque` (π/4 default),
  `stokes_drag` (misattributed to Goldman), `casson_viscosity` (τ_y), `hertzian_contact_stress`
  (Kim 2007), `dlc_amplified_stress` (**the single most load-bearing citation in the file**),
  `womersley_velocity`, `fahraeus_lindqvist_ratio` (reference triple is inconsistent),
  `wall_friction_force` (μ), `van_der_waals_force` (Hamaker), `dlvo_electrostatic_force`
  (all four constants), `glycocalyx_drag_multiplier` (the `(L/d)²` law), `rbc_train_blocking`,
  `interstitial_fluid_pressure` (profile + P_center), `lubrication_drag_multiplier` (mis-sourced),
  `protein_corona_drag`, `cumulative_fatigue` (**zero citation of any kind**),
  `swarm_spacing_check` (safety thresholds).
  (Categories overlap: several functions are both FIX and CITE.)

## Top defects, most serious first

1. **`forces.py:634-637` — `swarm_vortex_velocity` has a hard dimensional error that makes the
   hemocompatibility check structurally unreachable.** `τ/(8πμR²)` is a velocity (m/s), not an
   angular velocity (rad/s); `shear_rate = omega·R` is therefore m²/s and is wrong by a factor of R².
   Measured shear rates are ~1e-10 against a 1500 s⁻¹ threshold, so `clot_risk` returns **0.0 for
   every physically achievable input** — the platelet-activation and hemolysis branches at lines
   645-648 can never execute. Why it matters: this is the only clotting-safety calculation in the
   force library. A safety check that always returns "safe" because of a units bug is affirmative
   evidence of nothing, and would be read by a reviewer as a positive result. Compounded by the
   likely stress-vs-rate misattribution of the Leverett 1972 thresholds.

2. **`forces.py:538-564` — `lubrication_drag_multiplier` implements neither cited source, has a sign
   error, and is discontinuous inside the operating band — and it is in the hot path.** The λ<0.4
   polynomial carries Faxén's cylindrical-tube coefficients (2.10444, 2.08877) with the linear term's
   **sign flipped** and the **reciprocal dropped**, applied to a redefined λ. Measured: at λ = 0.3 the
   code gives 1.688 versus Faxén's 2.353 (**−28%**), and the two branches disagree by **41.8%**
   across λ = 0.4 (1.9755 vs 2.7778). The sim's nominal gap of 0.5 μm lands at λ = 0.75, squarely in
   the unsourced `1/(1−λ)²` branch (K = 16; a standard normal-lubrication `λ/(1−λ)` would give 3.0, a
   5.3× difference). Why it matters: this multiplier sets near-wall drag, which sets crawl speed,
   which sets contact dwell, which sets the kill counts the paper reports.

3. **`sim_engine.py:977-987` + `forces.py:111` — the Hertz kill branch is unreachable AND its stress
   ordering is inverted relative to the selectivity claim.** Under the force-controlled inversion
   `δ = (3F/(4E*√R*))^(2/3)`, `σ_max ∝ E*^(2/3)`, so the **softer** cancer cell receives **less**
   stress. Measured with the production moduli: cancer (E=1500 Pa) -> 3064 Pa amplified;
   healthy (E=8000 Pa) -> **9770 Pa**, i.e. 3.2× more. Required to cross the fatigue thresholds:
   **71,483 Pa** (cancer) and **534,417 Pa** (healthy). This branch therefore produces **exactly zero
   kills at every seed**. Additionally Hertz validity is violated: δ/R* reaches **0.40 to 2.40** at
   the overlaps used, far outside the small-strain regime Hertz requires. Why it matters: the code
   presents a live, cited Hertz calculation whose stress ordering contradicts the "cancer is softer
   so cancer dies" thesis, and which contributes nothing to the reported numbers.

4. **`forces.py:467` + `sim_engine.py:534-544` — `interstitial_fluid_pressure`'s output is discarded
   and replaced by a dimensionally wrong hand-derived force that saturates a floor at every
   position.** `ifp` (line 537) is assigned and never read (verified by grep). Line 543 computes
   `v_ifp = ∇P·A_bot/γ`, whose units are **1/s, not m/s**, and then subtracts it from a velocity.
   Measured `v_ifp` ranges **0.66 to 35.7** against a `cap_speed` of 45.4 μm/s, so
   `max(cap_speed*0.1, cap_speed − v_ifp)` **always** collapses to the 10% floor. Why it matters: the
   simulation claims to model IFP resistance to tumour penetration; what it actually applies is a
   hardcoded 10× slowdown with a broken formula standing behind it. The parabolic P(r) also does not
   match the Baxter-Jain profile the Jain citation implies.

5. **`forces.py:686-687` — `swarm_spacing_check` uses `length_per_bot = 1.0` (one metre) where the
   comment says 1 mm, making the safety verdict always "safe".** The control volume is 1000× too
   large, so volume fraction is 1000× too small and spacing 10× too large. Measured: 20,000 bots in a
   1.332 mm-diameter vessel returns `(True, 653 μm, 'safe — negligible flow obstruction')` — a
   claimed mean spacing half the vessel diameter, for twenty thousand bots. Why it matters: this is
   the only bot-density / flow-obstruction safety check in the file, its thresholds (0.001, 0.01) are
   uncited, and it cannot return anything but "safe".

6. **`forces.py:148` — `dlc_amplified_stress`'s factor of 7.5 is the single most load-bearing
   unverified number in the codebase.** It is a bare scalar with no asperity model behind it,
   sourced to "Persson 2023, Tribology Letters 71:99" for a 5-10× range that I could not verify and
   that concerns rough elastic solids rather than hydrated cell membranes. Because the kill criterion
   is a threshold, every reported stress scales linearly with this factor (±33% across the stated
   band) and no sensitivity sweep exists. Why it matters: if this number is wrong, every kill number
   in the paper is wrong by the same factor.

7. **`forces.py:291` — `dlvo_electrostatic_force` returns `abs(F)`, silently converting attraction
   into repulsion.** Verified: with `zeta_bot = -30 mV, zeta_wall = +20 mV` (physically attractive)
   the function returns **+2.947e-09 N repulsive**. Also the docstring's headline equation carries a
   `/(1 + e^(−κd))` denominator the code does not have. Why it matters: a sign that cannot be wrong
   because it is forced is a sign that carries no information; a future positively-charged-wall case
   would silently get inverted physics.

8. **`forces.py:400-411` — `blood_cell_collision_force` has dead code, a docstring equation that is
   not what runs, a magnitude wrong by 119×, and is used at the call site as a dt-dependent noise
   term.** `A` (line 401) and `rho_eff` (line 403) are computed and discarded. The docstring's
   inertial `½ρv²A` is not implemented; a Stokes form is. Docstring claims ~0.01 pN at 100 μm/s;
   measured **1.188 pN**. At `sim_engine.py:349` it is multiplied by `N(0,1)·dt/γ` **without** the
   `1/√dt` scaling that `brownian_force_magnitude` correctly has, so the effective collision
   diffusivity is proportional to dt — halving the timestep changes the physics.

9. **`forces.py:102-103` — the Casson low-shear guard is a 46,700× discontinuity mislabelled as
   "regularization", and its own comment is 17% wrong.** Measured: η(γ̇=1.0e-6) = **14,013 Pa·s**,
   η(γ̇=0.9e-6) = **0.300 Pa·s**. The comment claims the cap is "350 mPa·s"; it is 300 mPa·s
   (the comment was written for `VISC_0`, the default is `ETA_INF`). Reachable from `blood.py:54`,
   which does not clamp the shear rate.

10. **`forces.py:196-220` — `fahraeus_lindqvist_ratio` has a correct equation surrounded by four
    wrong statements.** Docstring says "~60% of bulk" at 7 μm; measured **0.3899** (its own inline
    comment says 0.39 — the function contradicts itself). Stated return range "typically 0.6-1.0";
    true range **0.3898-1.0**. The `max(0.35, …)` floor is **unreachable** (swept 200,000 points;
    true minimum 0.3898 at D = 6.852 μm). **7.6% discontinuity at D = 300 μm** (0.9292 -> 1.0000).
    And the reference triple "Pries et al. 1992, Circ. Res. 75:904-915" appears to conflate two
    different Pries papers — flag for verification, I did not fetch either.

11. **Duplicated physical constants — seven instances, all live.** `bot.py:163` hardcodes the field
    gradient `8.875` instead of `GRAD_B`; `sim_engine.py:332` and `bot.py:226` hardcode `0.30`
    instead of `MU_WALL`; `sim_engine.py:542` hardcodes `2000` instead of the IFP `P_center`
    parameter; `forces.py:407` hardcodes `3.5e-3` instead of `VISC_0`; `forces.py:337` hardcodes
    `1.381e-23` instead of `K_BOLTZMANN`; `forces.py:668` and `forces.py:690` hardcode `1.5e-6`
    instead of `BOT_R` and `20e-6` instead of `BOT_LENGTH`. Related: `F_GRAD` (1.0840e-10 N,
    computed, used by the hero radial path) and `F_GRAD_0` (1.054e-10 N, used by the kill path)
    differ by **2.8%** — the two halves of the simulation run on different values of the same force.

12. **Docstring numbers that are simply wrong** (each would be an error in a paper drawing on this
    file): `brownian_force_magnitude:333-334` claims both 0.6% **and** 0.08% of F_grad for the same
    ratio (measured 0.677%, so 0.08% is 8.5× off); `gravitational_force:451,455` quotes two different
    bot masses, 8.2e-14 and 1.75e-13 (measured `BOT_MASS = 1.754775e-13`), and neglects buoyancy
    (ρ_bot = 3545 vs ρ_blood = 1060, so `m·g` overstates the net body force by **1.43×**);
    `protein_corona_drag:587` claims ~1% drag increase at 20 min (measured **0.072%**, 14× off);
    `hertzian_contact_stress:118` writes the simplified stress as `E*√(δ/R*)`, missing the `2/π`
    (measured 421.6 Pa vs the correct 268.4 Pa); `blood.py:143` says the Womersley number is
    "α ≈ 3.4" three lines after saying 2.4 (measured **2.388** at R=1.58 mm, **2.013** at the actual
    1.332 mm lumen).

13. **Dead parameters and dead imports.** `rbc_train_blocking` accepts `progress` and `velocity` and
    uses neither (and `sim_engine.py:548` passes both); `immune_adhesion_drag` accepts
    `encounter_rate` and never uses it; `forces.py:12` imports numpy which is never used;
    `interstitial.py:41` imports `hertzian_contact_stress` and `dlc_amplified_stress` and calls
    neither, while the comment at `interstitial.py:42` claims it "delegates to forces.py" — **that
    comment is false**, `interstitial.compute_contact_stress` re-implements Hertz inline. Two
    independent copies of the Hertz algebra now exist.

## Uncited numbers, listed explicitly

These are the paper's weakest points. Grouped by how much damage a wrong value does.

**Tier 1 — a wrong value here changes the headline result:**
1. `dlc_amplified_stress:148` — **amplification = 7.5** (claimed midpoint of 5-10×, Persson 2023
   unverified). Every reported stress scales linearly with this.
2. `lubrication_drag_multiplier:558,561,563` — **2.105**, **2.0865**, the `1/(1−λ)²` exponent, and
   the **50× cap**. All four unsourced as used; the coefficients appear mis-transcribed from Faxén.
3. `casson_viscosity:90` — **τ_y = 14e-3 Pa** (vs the retired `TAU_Y_LEGACY = 4e-3`, a 3.5× change),
   and **η_∞ = 3.0e-3 Pa·s**, and the low-shear cap **×100**.
4. `van_der_waals_force:246` — **Hamaker A = 1e-19 J**. Plausibly an order of magnitude high for a
   hydrated bio-interface.
5. `glycocalyx_drag_multiplier:315` — the **`(L/d)²`** functional form itself (no derivation), and
   **L = 0.5e-6 m**.

**Tier 2 — safety and selectivity claims rest on these:**
6. `swarm_vortex_velocity:643,645,647` — **1500 s⁻¹** and **4000 s⁻¹** clot thresholds; almost
   certainly shear-*stress* numbers placed in shear-*rate* slots.
7. `swarm_spacing_check:698,700` — **0.001** and **0.01** volume-fraction safety thresholds.
8. `wall_friction_force:226` — **μ = 0.30**, with a quoted 0.15-0.45 range (a 3× band) and no
   sensitivity analysis.
9. `interstitial_fluid_pressure:468` — **P_center = 2000 Pa**, plus the parabolic profile shape.
10. `dlvo_electrostatic_force:266-268` — **ζ_bot = -30 mV**, **ζ_wall = -20 mV**, **λ_D = 1 nm**
    (physiological value is ≈0.78 nm), **ε_r = 80** (water at 20 °C; at 37 °C it is ≈73.5).

**Tier 3 — model parameters currently invisible in the results, but still unsourced:**
11. `cumulative_fatigue:518` — **0.97**. The only function in the file with **no citation line at
    all**.
12. `rbc_train_blocking:369,372,374` — **0.5** confinement threshold, **0.02** blocking rate,
    **0.1 + 0.3·U(0,1)** slowdown range.
13. `blood_cell_collision_force:408` — **0.1** ("~10% velocity perturbation per collision").
14. `immune_adhesion_drag:438` — **5.0** and the quadratic exponent (docstring says linear).
15. `protein_corona_drag:592` — **0.3** max drag increase; plus reusing the **96 h** coating
    half-life as the corona *formation* timescale (two different physical processes).
16. `viscoelastic_stress_decay:496` — **τ_relax = 0.5 s**, plus the choice of a single-exponential
    Maxwell relaxation over the power-law rheology that cell mechanics literature supports.
17. `magnetic_torque:18` — default **angle = π/4** (silently discounts torque by 29%).
18. `womersley_velocity:168-169` — **heart_rate = 1.2 Hz**, **systolic_ratio = 1.6** (duplicated from
    `constants.py`; both callers pass the constants, so no live drift).
19. `hertzian_contact_stress:133` — **ν_bot = 0.3**, **ν_cell = 0.5** (attributed to Fung 1993 in an
    inline comment only; ν=0.5 is the standard incompressibility assumption and is defensible).
20. `fahraeus_lindqvist_ratio:214,220` — the **3.5 μm clamp** and the **0.35 floor** (the floor is
    provably unreachable).
