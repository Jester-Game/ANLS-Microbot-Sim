# Audit: `artery.py`, `stream.py`, `traffic.py`

Auditor: automated fidelity audit, 2026-08-02.
Scope: the three files in full. Nothing outside these files was modified.
Every claim below that says "measured" or "verified" was produced by running code in
`/Users/sid/miniforge3/envs/chrono_env`. Claims I could not verify are labelled as such.

## Ground truth gathered before auditing

Run against `centerline_blender_FULL.csv` (the file every production entry point loads):

| Quantity | Measured value |
|---|---|
| centerline points | 394 |
| `s` range | 0.0 to 0.25045687 m |
| `ds` between points | 3.8734e-4 to 1.02885e-3 m, strictly increasing |
| local radius `r` | 3.6796e-4 to 1.83707e-3 m, mean 1.33161e-3 m |
| points with `r < 1.5e-3` m | 315 of 394 (79.9%) |
| tangent vector norms | 0.99999999 to 1.00000001 |
| max abs(tz) | 0.49854 |
| points with abs(tz) > 0.9 | 0 |
| crossings of the abs(tz)=0.9 threshold | 0 |

Traffic capacities as actually constructed by `sim_engine.py:842` and `:1148`:

| Quantity | Measured value |
|---|---|
| per capillary capacity | min 1777, max 33639 |
| total swarm capacity across 33 mouths | 385454 bots |
| production swarm size | 300 (sanity) to 1000 (reference benchmark) |
| capacity if a real 5 um capillary radius were used | 1 bot |

Sanity benchmark re-run during this audit (single thread, seed 42, 300 bots, 120 s):
`1389c/18h sel=98.7%`, `735 cap entries, 0 jams`, `distinct caps used=5/44`.
So the benchmark is intact and the traffic capacity limiter fired zero times.

Cross-file numeric equivalence check (2000 random `(s, r, theta)` samples):
`artery.to_3d` vs `stream.project_bots_3d` max absolute difference **1.39e-17 m**.
They agree to double-precision roundoff on the artery path.

---

# `artery.py`

Module purpose: turn an arc-length coordinate `s` into vessel geometry (3D position,
tangent, local radius) and enforce the wall as a hard boundary.

### `CenterlinePoint` (line 16)
- **Purpose**: the record type for one sample of the artery centerline, so that all downstream physics can ask "what is the vessel like at arc-length s".
- **Signature**: dataclass. `s, x, y, z, r` all metres. `T` unit tangent (dimensionless 3-vector). `N` 3-vector. `curvature` (1/m, inferred from the CSV values around 165 at s=0.39 mm, which is 1/m for a ~6 mm radius of curvature; the unit is never stated in code). `stiffness` (Pa, inferred, never stated).
- **Math / physics**: none, it is a container. It is the discrete sampling of a space curve with an attached radius field, the standard tube-around-a-curve model.
- **Citation status**: N-A for the structure. See the three field-default entries below for the magic numbers it carries.
- **Correctness**: no bug in the class itself. Two documentation defects. (a) The module docstring line 8 claims "At each s, we know: position (3D), tangent, normal, radius, curvature." The normal is never known: it is left at its default for every point ever constructed (verified: `cl[0].N == [0,1,0]` after loading, while the CSV row 0 carries `nx,ny,nz = 0.99796, -0.06384, 0.0`). (b) `curvature` and `stiffness` are carried and interpolated but never read by any consumer (grep across the repo excluding `archive/` and `_QUARANTINE/`).
- **Called by**: `sim_engine.py:67,206,229,242`, `artery.py` itself, `stream.centerline_arrays`.
- **VERDICT**: KEEP the class. FIX the module docstring at line 8 to stop claiming a normal is known, and MARK `curvature` and `stiffness` as carried-but-unused.

### `CenterlinePoint.N` default `np.array([0,1,0])` (line 25)
- **Purpose**: nominally the vessel normal direction at this station.
- **Signature**: dimensionless unit 3-vector.
- **Math / physics**: in the Frenet-Serret frame the principal normal is `N = (dT/ds)/|dT/ds|`. A fixed global `[0,1,0]` is not that, and it is not even perpendicular to `T` in general.
- **Citation status**: UNCITED magic vector.
- **Correctness**: it is a lie that never bites, because nothing reads `N`. But the real frame **is available and is being thrown away**: the CSV has `nx,ny,nz,bx,by,bz` columns and `load_centerline_from_csv` does not read them. `to_3d` then reconstructs a different, arbitrary frame from scratch. That is why azimuth `theta` in this codebase has no anatomical meaning (see `to_3d`).
- **Called by**: nothing reads it. Written only by the dataclass default and by `interpolate_centerline` (which does not even copy it, so the interpolated point also gets the default).
- **VERDICT**: FIX. Either populate `N` (and a binormal) from the CSV columns that already exist, or delete the field from the constructor path and MARK it as removed. Leaving a fake normal in a geometry class is the kind of thing that silently poisons a later feature.

### `CenterlinePoint.curvature` default `0.0` (line 26)
- **Purpose**: local centerline curvature, for Dean-flow / secondary-flow physics.
- **Signature**: presumed 1/m. Not documented.
- **Math / physics**: kappa = |dT/ds|. The CSV supplies real values (165.0 at s=0.389 mm). Loaded correctly at line 51.
- **Citation status**: N-A (data, not a constant), but the **unit is undeclared**, which is exactly the unit-slip risk this codebase is warned about. Dean number scales as `sqrt(a/R_c)` so getting 1/m vs 1/mm wrong is a factor-of-31.6 error in secondary flow.
- **Correctness**: loaded and interpolated correctly. Never consumed. `blood.dean_secondary_velocity` exists and is imported by `sim_engine.py:80` but does not receive `cp.curvature` from this path.
- **Called by**: written by loader and interpolator, read by nobody.
- **VERDICT**: CITE (declare the unit in the dataclass comment) and MARK as unused.

### `CenterlinePoint.stiffness` default `500.0` (line 27)
- **Purpose**: local vessel wall stiffness.
- **Signature**: presumed Pa. Not documented.
- **Math / physics**: none applied.
- **Citation status**: **UNCITED**. 500.0 appears with no source, no derivation, no unit. For comparison `constants.py` uses `HEALTHY_STIFFNESS = 5000` Pa and `TUMOR_STIFFNESS = 12000` Pa, so this 500 is 10x below the codebase's own healthy tissue value with no explanation.
- **Correctness**: never read, so it cannot currently corrupt a result. It is interpolated at line 88, which is wasted work and, worse, makes it look load-bearing.
- **Called by**: nothing.
- **VERDICT**: QUARANTINE (mark as dead) or CITE if it is ever wired up.

### `load_centerline_from_csv` (line 30)
- **Purpose**: read the meshed artery centerline off disk into the geometry objects the whole simulation runs on.
- **Signature**: `filepath: str` -> `List[CenterlinePoint]`. CSV columns `s,x,y,z,r` in metres, `tx,ty,tz` dimensionless, `curvature` in 1/m.
- **Math / physics**: normalises the tangent, `T <- T/|T|` when `|T| > 0`. Sorts by `s`. No model.
- **Citation status**: N-A (it is I/O).
- **Correctness**: several real issues.
  1. **Silent fallback on a degenerate tangent.** Line 42: `if T_norm > 0: T = T/T_norm`. If a row has a zero tangent, the point is kept with `T = [0,0,0]` and no error. Downstream `to_3d` line 120 then returns the bare centerline for that station, so a bot silently snaps to the axis. Verified not to occur in the production CSV (tangent norms all 1.0 to 6e-9), but this is an unguarded data-quality hole, and the project rule is no silent fallbacks.
  2. **Discards the real geometric frame.** Columns `nx,ny,nz,bx,by,bz` are present in the file and are never read. See the `N` entry.
  3. **No validation** that `s` is strictly increasing, that `r > 0`, or that the file is non-empty. An empty file yields an empty list, and `interpolate_centerline(cl, s)` then raises `IndexError` on `cl[0]` with no useful message.
  4. `row.get('curvature', 0)` tolerates a missing column but every other column is a hard `row['...']`. Inconsistent strictness with no stated reason.
  5. The `import csv` is inside the function body. Harmless, just untidy.
- **Called by**: `sim_engine.py:215,220,818,824,1033,1039`, `training/train_ppo_v2.py:26`, `train_ppo_v3.py:38`, `train_ppo_v3_real.py:56`, `train_ppo_real_coil.py:98`. This is the single geometry entry point for both the benchmark and all PPO training.
- **VERDICT**: FIX. Raise on a zero-norm tangent instead of passing it through, assert `s` strictly increasing and `r > 0`, and either load `nx..bz` or add an explicit comment saying they are deliberately ignored.

### `interpolate_centerline` (line 57)
- **Purpose**: give a bot at an arbitrary arc-length the vessel properties at that exact point.
- **Signature**: `(cl: List[CenterlinePoint], s: float [m]) -> CenterlinePoint`. Position and radius in metres.
- **Math / physics**: piecewise-linear interpolation, `t = (s - s_lo)/(s_hi - s_lo)`, `q = q_lo + t*(q_hi - q_lo)` per component, then the tangent is renormalised. This is standard C0 linear interpolation on a polyline. It **matches** the standard form. The tangent handling is a lerp-then-normalise (nlerp), not a slerp; for the measured maximum inter-point tangent turn on this centerline the difference is far below any physical scale, so the approximation is defensible, but it is an approximation and is not labelled as one.
- **Citation status**: N-A (numerical method, not a physical law).
- **Correctness**:
  1. **Divide-by-zero is guarded** correctly at line 76 (`ds < 1e-12` returns `cl[lo]`). No divide-by-zero risk.
  2. Binary search at lines 67 to 74 is correct and requires sorted `s`, which the loader guarantees.
  3. **Aliasing hazard**: the three early-return paths (lines 63, 65, 77) return the *actual list element by reference*, not a copy, while the normal path returns a fresh object. A caller that mutated the returned point would corrupt the shared centerline for every bot, and the two paths behave differently. Verified by grep that no current caller mutates the result, so this is latent, not active.
  4. `N` is **not** propagated to the interpolated point (line 80 to 89 omit it), so the result silently gets the `[0,1,0]` default. Consistent with `N` being dead, but it means if anyone ever populates `N` the interpolator will quietly drop it.
  5. Endpoint clamping is documented and correct. It means a bot pushed past `s_max` sees frozen geometry rather than an error.
- **Called by**: `artery.to_3d`, `artery.wall_distance`, `artery.clamp_radial_position`, `sim_engine.py:260,280,362`, `training/train_ppo_v2.py:26`.
- **VERDICT**: FIX (return a copy on the early-return paths so the contract is uniform, and either propagate `N` or drop it). Math itself: KEEP.

### `to_3d` (line 96)
- **Purpose**: convert a bot's `(s, r, theta)` tube coordinates into a world-space `(x,y,z)` so it can be rendered and so its position can be tested against the 3D tumor voxel grid.
- **Signature**: `(s [m], r [m, ABSOLUTE offset from axis], theta [rad], cl, in_cap: bool) -> np.ndarray [m], shape (3,)`.
- **Math / physics**: builds an orthonormal frame at the station and offsets radially:
  ```
  T = T(s)/|T(s)|
  ref = [0,0,1]  if |T . [0,0,1]| <= 0.9  else  [1,0,0]
  N = (T x ref)/|T x ref|
  B = T x N
  offset = r*(cos(theta)*N + sin(theta)*B)
  world = center(s) + offset
  ```
  I verified the frame is orthonormal and right-handed: `N x B = N x (T x N) = T(N.N) - N(N.T) = T`, and `|B| = |T||N| = 1` since `N` is perpendicular to `T`. So the frame algebra is correct.
- **Citation status**: **CITED-BUT-UNVERIFIED, and the citation is wrong.** The docstring at line 101 says "Uses parallel transport to avoid N-vector flipping at curve points." **The implementation contains no parallel transport.** Parallel transport (the rotation-minimising frame, Bishop 1975; Wang, Juttler, Zheng, Liu 2008) propagates the frame from the previous station by rotating it with the tangent. This code recomputes the frame from scratch at each call using a fixed world reference vector. The two are different algorithms with different failure modes. This is a false claim in a physics module.
- **Correctness**:
  1. **The stated purpose is not achieved.** The fixed-reference construction is exactly the construction that *does* flip, at the `ref` switch. I measured the size of the flip: for a tangent walked across the `|T.z| = 0.9` threshold at a representative radius `r = 1.33 mm`, the world position jumps by **1.881 mm** with no motion of the bot. That is larger than the vessel radius. On the *production* centerline this never fires (max `|tz| = 0.4986`, 0 threshold crossings measured), so **the branch at lines 127 to 128 is unreachable dead code for this artery** and the benchmark is not affected. It is a live landmine for any other geometry, including any future vessel that runs closer to the world z axis.
  2. **`theta` has no anatomical meaning.** Because `N` comes from a fixed *world* reference, `theta = 0` points in an arbitrary direction that is not tied to gravity, to the curvature plane, or to the coil axis. Any physics that assumes a lab-frame azimuth (a magnetic field gradient direction, buoyancy, a preferred wall side) would be wrong when expressed in this `theta`. I did not find such a consumer in the current code, so this is a latent hazard rather than an active error, but it must be stated in the paper if `theta` is reported.
  3. **Dead guard**: `cp.r < 1e-6` at line 115 can never be true (measured minimum local radius 3.68e-4 m).
  4. **Silent fallback**: lines 115, 120 and 134 all return the bare centerline instead of raising. For `r < 1e-6` that is a deliberate and harmless sub-micron cutoff (documented at line 113). For `|T| < 1e-10` and `|T x ref| < 1e-10` it is a silent failure that hides bad geometry, which the project rules forbid.
  5. **Caller misuse worth recording even though it is out of scope**: `sim_engine.py:1057` and `sim_engine.py:1475` call `to_3d(s, 1.5e-3, theta, centerline)` with a hardcoded absolute radial offset of 1.5 mm. Measured, **315 of 394 stations (79.9%) have a local lumen radius below 1.5 mm**, minimum 0.368 mm. So this places the point outside the vessel wall at four fifths of the artery, by up to a factor of 4.08 in radius. Line 1475 is the point handed to `voxel_grid.activate_cells()` to decide which tumor cells the bot meets. `to_3d` itself does not defend against this: it happily returns a point outside the tube. Adding an assertion `r <= cp.r` here would have caught it.
- **Called by**: `bot.py:503`, `sim_engine.py:667,1057,1475`.
- **VERDICT**: FIX. (a) Delete or correct the false "parallel transport" claim at line 101. (b) Either implement a rotation-minimising frame or state plainly that the frame is a fixed-reference construction with a documented discontinuity at `|T.z| = 0.9` and that this artery never reaches it. (c) Raise instead of silently returning `center` on degenerate tangents. (d) Add a guard or at minimum a comment that `r` must be an absolute offset in metres and should not exceed the local `cp.r`.

### `wall_distance` (line 144)
- **Purpose**: report the clearance between the bot's outer surface and the pulsating vessel wall, so wall forces and the pinned state can be computed.
- **Signature**: `(s [m], r [m absolute], cl, t [s], heart_rate [Hz], compliance [dimensionless fraction], cardiac_phase [rad]) -> float [m], >= 0`.
- **Math / physics**:
  ```
  R_pulse(s,t) = r_local(s) * (1 + A*sin(2*pi*f*t + phi))
  gap = R_pulse - r - BOT_R
  return max(gap, 0)
  ```
  This is a first-order sinusoidal arterial distension model. It is the same functional form used by `blood.pulsatile_radius`, so at least the two are structurally consistent. Real arterial distension waveforms are not sinusoidal (they carry the systolic upstroke and the dicrotic notch), so this is a leading-harmonic approximation and should be described that way in the paper.
- **Citation status**: **UNCITED as written.** The two physical numbers appear as bare literals in the signature: `heart_rate = 1.2` and `compliance = 0.03`. Neither carries a source in this file. `constants.py:143-146` does carry a source (`COMPLIANCE_AMP = 0.04  # Ref: muscular arteries 3-5% compliance (Nichols & O'Rourke 2005)`), but this function does not import it.
- **Correctness**:
  1. **Compliance amplitude conflict, verified.** `artery.py` defaults to `compliance = 0.03`. `constants.COMPLIANCE_AMP = 0.04`. `blood.pulsatile_radius` uses the constant 0.04 while its own docstring says "Compliance amplitude is 3%". So the same artery pulsates by 3% in the wall-clearance code and 4% in the flow code, and one docstring contradicts the value it uses. On a 1.332 mm mean radius that is a 13.3 um versus 17.8 um wall excursion, which is 8.9 to 11.9 bot diameters of difference in the near-wall gap that drives the pinning and wall-force physics. This is a real inconsistency, not a cosmetic one.
  2. `heart_rate = 1.2` duplicates `constants.HEART_RATE_HZ = 1.2` as a literal instead of importing it. Values currently agree, so no active error, but it is a divergence waiting to happen and it is a second uncited literal.
  3. No divide-by-zero, no sign error. `max(gap, 0)` correctly floors at contact.
  4. Units are internally consistent: `cp.r` metres, `r` metres, `BOT_R = 1.5e-6` metres.
- **Called by**: **NOTHING.** Grep across the repo (excluding `archive/` and `_QUARANTINE/`) finds only the definition at `artery.py:144` and the import at `sim_engine.py:68`. It is imported and never invoked. `training/train_ppo_real_coil.py:32` mentions the name only in a comment describing an observation slot. The gap actually used in the hero path is computed elsewhere and passed into `bot.compute_wall_forces`.
- **VERDICT**: QUARANTINE (mark as unused, do not delete per project rule) **and** CITE if it is ever revived. If it is revived it must import `COMPLIANCE_AMP` and `HEART_RATE_HZ` rather than re-declaring them.

### `clamp_radial_position` (line 160)
- **Purpose**: the anti-phasing hard constraint. Stops a bot's integrated radial motion from putting it through the vessel wall.
- **Signature**: `(r [m absolute], s [m], cl, t [s], heart_rate [Hz], compliance [fraction], cardiac_phase [rad]) -> float [m]`.
- **Math / physics**: `r <- min(r, R_pulse(s,t) - BOT_R)` then `r <- max(r, 0)`. Same pulsation model as `wall_distance`. This is a projection onto the feasible interval `[0, R_pulse - BOT_R]`, which is the correct pairing with `wall_distance` (the clamp permits exactly `gap = 0` and no less).
- **Citation status**: **UNCITED**, same two literals `1.2` and `0.03` re-declared in the signature (lines 162 to 163). Same conflict with `constants.COMPLIANCE_AMP = 0.04`.
- **Correctness**:
  1. The compliance conflict above applies here and it is *active*, because unlike `wall_distance` this function is genuinely called, from `bot.py:485`, in the hero trial. So the hero bot's wall is 3% compliant while the blood flow around it assumes a 4% compliant wall.
  2. **Unused import**: line 170 imports `UM` from `constants` and never uses it. Dead.
  3. **Ordering is correct**: `min` then `max` means that if `R_pulse < BOT_R` the result is 0 rather than negative. Cannot occur here (`R_pulse >= 3.68e-4` m versus `BOT_R = 1.5e-6` m) so the branch is unreachable on this geometry, but the ordering is defensively right.
  4. **Unit-slip hazard, real and undocumented.** This function's `r` is an **absolute offset in metres** (`bot.r` is documented at `bot.py:56` as "radial distance from centerline (m)"). But the production engine `run_swarm_fast` stores `r` as a **dimensionless fraction of the local radius** (`sim_engine.py:1514` multiplies `r[_si] * rad_table[_sidx]` to get metres). Two different `r` conventions coexist in this codebase. If a fraction in [0,1] were ever passed here, `min(r, ~1.33e-3)` would clamp every bot to the wall and the function would return silently wrong values with no error. There is no assertion, no type distinction, and no docstring warning.
  5. No divide-by-zero, no sign error.
- **Called by**: `bot.py:485` only (hero path). Not called by `run_swarm_fast`, which is the engine that produces the benchmark numbers.
- **VERDICT**: FIX. Import `COMPLIANCE_AMP` and `HEART_RATE_HZ` from `constants` instead of hardcoding 0.03 and 1.2; remove the dead `UM` import; document in the docstring that `r` is absolute metres and add an assertion, given that a sibling engine uses the fraction convention.

---

# `stream.py`

Module purpose: broadcast live bot world positions out of the running simulation to
visualisation subscribers. This is a **visualisation-only** path. Verified via
`sim_engine.py:1230` that it is fully gated behind `config.stream_port` and therefore
does not touch the benchmark when unset.

### `MAGIC = b'BOTS'` (line 26)
- **Purpose**: 4-byte frame sentinel so a subscriber can reject non-bot traffic on the socket.
- **Signature**: `bytes`, length 4.
- **Math / physics**: N-A.
- **Citation status**: N-A (a protocol tag, not a physical quantity).
- **Correctness**: no issue. Length 4 matches the `msg[:4]` slice in `parse_frame`.
- **Called by**: `BotStreamPublisher.publish` (line 98), `parse_frame` (line 112).
- **VERDICT**: KEEP.

### `STRIDE = 6` (line 27)
- **Purpose**: number of float32 fields per bot in the wire payload.
- **Signature**: `int`, dimensionless count.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: consistent between `publish` (allocates `(n,6)`) and `parse_frame` (reshapes to `(n,6)`), verified by a round-trip test that returned shape `(5,6)`. **However the module docstring at lines 20 to 21 is stale**: it declares `float32[n_bots, 5]` and "the 5 per-bot floats", while `STRIDE` is 6 and a `bot_id` column was appended. `make_demo_video.py:45` also carries a stale `arr[n,5]` comment. Live consumers read column 5 correctly (`blender_demo/scripts/live_demo_full.py:545,664`), so no functional break, only a wrong spec in the header comment.
- **Called by**: `publish` (93, 97, 98), `parse_frame` (115).
- **VERDICT**: FIX the docstring at lines 20 to 21 to say 6 floats and name the `bot_id` column.

### `HEADER_FMT = '<II'` (line 28)
- **Purpose**: little-endian frame header layout, `uint32 frame_idx` then `uint32 n_bots`.
- **Signature**: `struct` format string, 8 bytes.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: explicit `<` little-endian is the right choice for a cross-process binary protocol (Blender's Python and the sim Python could in principle differ in native endianness). The payload itself is written with `blob.tobytes()`, which is **native**-endian, not forced little-endian. On any big-endian consumer the header would parse and the floats would be garbage. Both ends are x86/arm64 little-endian here so this is latent, not active. Worth one comment line.
- **Called by**: `publish` (98), `parse_frame` (114).
- **VERDICT**: KEEP, with a note that the float payload is native-endian while the header is not.

### `centerline_arrays` (line 31)
- **Purpose**: flatten the centerline object list into contiguous numpy arrays once, so the per-frame projection can be vectorised instead of looping.
- **Signature**: `(centerline: List[CenterlinePoint]) -> (s [N] m, pos [N,3] m, T [N,3] dimensionless)`, all float64.
- **Math / physics**: none, it is a data reshape.
- **Citation status**: N-A.
- **Correctness**: correct and faithful. It relies on the list already being sorted by `s`, which `load_centerline_from_csv` guarantees, and which `np.interp` in `project_bots_3d` requires. That precondition is not asserted or documented here. Empty centerline would produce zero-length arrays and `np.interp` would then raise, which is acceptable behaviour but undocumented.
- **Called by**: `BotStreamPublisher.__init__` (line 84).
- **VERDICT**: KEEP. Minor: add a one-line note that `s` must be increasing because `np.interp` assumes it.

### `project_bots_3d` (line 39)
- **Purpose**: the vectorised many-bot equivalent of `artery.to_3d`, so a 1000-bot frame can be projected in one numpy pass.
- **Signature**: `(s_bot [n] m, r_abs [n] m ABSOLUTE, theta [n] rad, cl_s [N] m, cl_pos [N,3] m, cl_T [N,3]) -> [n,3] m`.
- **Math / physics**: identical construction to `to_3d`: linear interpolation of centre and tangent, renormalise, fixed-reference double cross product, `offset = r*(cos(theta)*N + sin(theta)*B)`. Same standard tube parameterisation, same non-parallel-transport frame.
- **Citation status**: N-A (geometry, not a physical law). The claim it *does* make is checked below.
- **Correctness**:
  1. **The equivalence claim is verified for the main path**: over 2000 random `(s, r, theta)` samples the maximum absolute difference against `artery.to_3d` was **1.39e-17 m**. That is roundoff. Excellent.
  2. **But the docstring claim at line 14, "the exact vectorized equivalent of artery.to_3d", is false in two branches.**
     - **`in_cap` is not handled.** `to_3d(..., in_cap=True)` returns the bare centerline point. `project_bots_3d` has no `in_cap` argument and always applies the radial offset. `publish` receives `in_cap` and passes it through as a *display flag* only. Measured divergence for a bot at `s=0.05 m, r=1.2e-3 m, theta=1.0 rad`: **1.2 mm**, i.e. the full radial offset. `sim_engine.py:1512` selects `_si = np.where(active)[0]`, which **includes** in-capillary bots, so this divergence is exercised on every streamed frame that has bots in capillaries. Consequence: in the live visualisation, bots that are inside a capillary are drawn pinned at the artery wall rather than on the axis where `to_3d` would put them. Visualisation only, no effect on any reported number, but the docstring should not claim exactness.
     - **The `cp.r < 1e-6` guard is missing.** `to_3d` line 115 also returns the centre when the *local vessel radius* is sub-micron. Unreachable on this artery (measured min 3.68e-4 m), so no active divergence.
  3. `np.divide(..., out=np.zeros_like(...), where=... > 1e-10)` correctly avoids divide-by-zero and yields a zero vector rather than a NaN. This is a **silent fallback**: a bot with a degenerate tangent gets `N = 0`, therefore `offset = 0`, and lands on the centreline with no warning. Same behaviour as `to_3d`, so at least they are consistently silent, but it is still a silent fallback.
  4. `ref[np.abs(T[:,2]) > 0.9] = [1,0,0]` reproduces the same 1.881 mm frame discontinuity as `to_3d`. Measured 0 occurrences on the production centerline.
  5. `n == 0` early return at line 47 is correct, verified to return shape `(0,3)`.
  6. Handedness and orthonormality identical to `to_3d`, checked above.
- **Called by**: `BotStreamPublisher.publish` (line 91).
- **VERDICT**: FIX the docstring at lines 14 and 40 to state the two divergences (`in_cap` and the `cp.r` guard). Math: KEEP, it is verified numerically identical on the path it covers.

### `BotStreamPublisher` (line 72)
- **Purpose**: own the ZeroMQ PUB socket and the cached centerline arrays for the lifetime of a run.
- **Signature**: class.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: no defect in the class structure.
- **Called by**: `sim_engine.py:1231,1233`.
- **VERDICT**: KEEP.

### `BotStreamPublisher.__init__` (line 75)
- **Purpose**: bind the publisher socket and precompute the centerline arrays.
- **Signature**: `(port: int, centerline: List[CenterlinePoint], host: str = "127.0.0.1") -> None`.
- **Math / physics**: N-A.
- **Citation status**: N-A. Two magic protocol numbers: `SNDHWM = 4` (line 80) and `LINGER = 0` (line 81). Both are engineering choices, not physics, and both are explained by the adjacent comment ("Don't let unsent frames pile up"). `SNDHWM = 4` is uncited but harmless and correctly reasoned for a latest-frame-wins visual stream.
- **Correctness**: defaults to `127.0.0.1`, which is the right privacy-preserving default (does not expose the sim on a public interface). `bind` will raise `zmq.error.ZMQError` if the port is taken, which is correct loud behaviour. `import zmq` inside the function keeps `pyzmq` an optional dependency, which is the right call given the gating.
- **Called by**: `sim_engine.py:1233`.
- **VERDICT**: KEEP.

### `BotStreamPublisher.publish` (line 87)
- **Purpose**: project one frame of active bots and push it on the wire.
- **Signature**: `(frame_idx: int, s_bot [n] m, r_abs [n] m, theta [n] rad, cum_kills [n] count, in_cap [n] 0/1, bot_id [n] index) -> None`.
- **Math / physics**: delegates to `project_bots_3d`. No physics of its own.
- **Citation status**: N-A.
- **Correctness**:
  1. Column packing matches `parse_frame` and matches the live Blender consumers.
  2. **float32 downcast is safe here**: positions are order 1e-1 m with float32 resolution around 1e-8 m, far below the 1.5 um bot radius; `cum_kills` and `bot_id` are integers well under 2^24. No precision defect.
  3. `int(frame_idx) & 0xFFFFFFFF` wraps at 2^32 frames, which at the production `stream_every = 25` and `dt = 2e-3` is unreachable. Fine.
  4. No length validation: if `r_abs`, `theta`, `cum_kills`, `in_cap` or `bot_id` had a different length from `s_bot`, the numpy assignment into `blob` would raise, which is loud and acceptable.
  5. The caller `sim_engine.py:1514` correctly converts the fractional `r` to absolute metres (`r[_si] * rad_table[_sidx]`), matching this function's documented `r_abs` contract. Verified by reading the call site.
- **Called by**: `sim_engine.py:1514`.
- **VERDICT**: KEEP.

### `BotStreamPublisher.close` (line 102)
- **Purpose**: release the socket at end of run.
- **Signature**: `() -> None`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: **This is a direct violation of a stated project rule.** `CLAUDE.md` says "No try/except/pass anywhere". Lines 103 to 106 are exactly `try: ... except Exception: pass`. It swallows every failure mode of `sock.close(0)`, including a `zmq.ZMQError` that would indicate the stream never worked. Nothing else in the three audited files uses `except` (verified by grep).
- **Called by**: `sim_engine.py:1519`.
- **VERDICT**: FIX. Remove the bare swallow. If a specific benign exception must be tolerated, catch that exact class and log it.

### `parse_frame` (line 109)
- **Purpose**: the subscriber-side decoder, so test harnesses and Blender read the same bytes the sim wrote.
- **Signature**: `(msg: bytes) -> (frame_idx: int, arr [n,6] float32) | None`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: verified by direct test.
  - Valid 5-bot frame decodes to shape `(5,6)`. Correct.
  - Non-`BOTS` payload returns `None`. Correct.
  - A 4-byte message returns `None` (the `len(msg) < 12` guard). Correct.
  - A **truncated** valid-header frame raises `ValueError: cannot reshape array of size 28 into shape (5,6)`. This is loud rather than silent, which is the right behaviour for this project, but it is undocumented in the docstring, which promises "or None if not a BOTS frame" and implies `None` is the only failure mode. A caller doing `if p:` (as `sim_dashboard.py:58` and `make_demo_video.py:44` do) will not be protected.
  - `np.frombuffer` returns a **read-only view onto the message bytes**. Consumers that try to write into `arr` will get `ValueError: assignment destination is read-only`. `blender_demo/scripts/live_demo_full.py:620` does `arr[:, 5] = np.arange(n)`, which would fail on a view. That path is guarded by a separate branch I did not trace to a conclusion, so I am flagging it as a hazard rather than asserting it is broken. Not verified either way.
- **Called by**: `sim_dashboard.py:58`, `stream_receiver.py:46`, `make_demo_video.py:43`, and seven scripts under `blender_demo/scripts/`.
- **VERDICT**: FIX (docstring: state that a truncated frame raises, and that the returned array is a read-only view). Logic: KEEP.

---

# `traffic.py`

Module purpose: cap how many bots may be inside one capillary at once, and count refusals.
The module docstring calls this "the ONLY bot-to-bot interaction in the production engine".

### `SwarmTrafficManager` (line 16)
- **Purpose**: enforce per-capillary occupancy so the swarm cannot pack an arbitrary number of bots into one microvessel.
- **Signature**: class.
- **Math / physics**: capacity model only, stated in the module docstring as `floor(0.10 * pi * r^2 / a_bot)`.
- **Citation status**: **UNCITED and mis-described**, see `__init__`.
- **Correctness**: the headline finding is below under `__init__` and `request_entry`. The class docstring at lines 19 to 22 says "In reality, capillaries are 6-15 um wide and 200-500 um long. A 3 um bot fills part of the lumen." The capacities actually handed to this class are computed from **arteriole mouth radii of 0.20 to 0.87 mm** (`sim_engine.py:838`), which is 40 to 170 times wider in radius than the 3 to 7.5 um the docstring describes. The class therefore does not model the constriction its own docstring says it models.
- **Called by**: `sim_engine.py:822,843` (in the deprecated `run_swarm`) and `sim_engine.py:1037,1149` (in the production `run_swarm_fast`).
- **VERDICT**: FIX (see `__init__`), and correct the docstring so it describes the arteriole mouth, not the capillary.

### `STATE_WALL = 0` (line 23)
- **Purpose**: bot is on the artery wall, not in a capillary.
- **Signature**: `int` enum-like class constant.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: correct and used (`__init__` zero-init, `exit_capillary` line 63, `stats` line 71).
- **Called by**: `traffic.py` internally. Not referenced from `sim_engine.py`.
- **VERDICT**: KEEP.

### `STATE_CAP_ENTRY = 1` (line 24)
- **Purpose**: bot is inside a capillary.
- **Signature**: `int`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: set at line 53, read at line 72. Correct.
- **Called by**: `traffic.py` internally.
- **VERDICT**: KEEP.

### `STATE_TISSUE = 2` (line 25)
- **Purpose**: nominally, bot has left the capillary into interstitial tissue.
- **Signature**: `int`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: **never assigned anywhere in the repository** (verified by grep across all non-archive Python). Only read, at `stats()` line 73, where it therefore always contributes 0.
- **Called by**: read once in `stats`, never written.
- **VERDICT**: QUARANTINE (mark as never set).

### `STATE_CAP_EXIT = 3` (line 26)
- **Purpose**: nominally, bot is leaving a capillary.
- **Signature**: `int`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: **never assigned anywhere.** `stats()['n_exiting']` at line 74 is therefore **always 0**, and that value is printed as if it were a measurement.
- **Called by**: read once in `stats`, never written.
- **VERDICT**: QUARANTINE (mark as never set).

### `STATE_DONE = 4` (line 27)
- **Purpose**: nominally, bot has finished.
- **Signature**: `int`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: **never assigned anywhere in traffic's `bot_state` array.** `stats()['n_done']` is always 0. Note it collides numerically with the unrelated `bot.STATE_DONE = 4` (`bot.py:40`), which *is* assigned, but into a different array. Two distinct state machines share a value and a name. That is a trap.
- **Called by**: read once in `stats`, never written.
- **VERDICT**: QUARANTINE and rename if ever revived, to avoid the collision with `bot.STATE_DONE`.

### `SwarmTrafficManager.__init__` (line 29)
- **Purpose**: allocate the occupancy bookkeeping and set each capillary's bot capacity.
- **Signature**: `(n_bots: int, n_capillaries: int, cap_capacity: int | list | ndarray [bots]) -> None`.
- **Math / physics**: the capacity itself is computed by the caller. The model, from `traffic.py:4` and `sim_engine.py:842`:
  ```
  a_bot     = pi * BOT_R^2                       = 7.0686e-12 m^2
  capacity  = floor(0.10 * pi * r_mouth^2 / a_bot)
  ```
  This is a **2D cross-sectional packing count**: how many bot cross-sections tile 10% of the vessel cross-section. Three problems with it as physics.
  1. The docstring calls it "a 10% volume fraction". It is not a volume fraction. It is an **area** ratio. A genuine volume-fraction capacity would be `phi * (pi r^2 L) / V_bot` and would depend on capillary length `L`, which is nowhere in the formula. The class docstring itself says capillaries are "200-500 um long" and that "multiple bots can occupy different positions along the capillary length", so the code and its own docstring disagree about whether length matters.
  2. The `0.10` obstruction fraction is a bare literal with **no source anywhere in the repo** (grep for "10% area", "10% volume", "obstruction" found only the two `sim_engine.py` call sites and the `traffic.py` docstring restating it). For comparison, `constants.HEMATOCRIT = 0.45` is the physically motivated occupancy scale in blood. 0.10 is asserted.
  3. `a_bot` is built from `BOT_R` (the helix radius) only, so it is the *axial* projected area of the bot. A helix advancing nose-first blocks `pi*BOT_R^2`; broadside it blocks about `2*BOT_R*BOT_LENGTH`. The orientation assumption is not stated.
- **Citation status**: **UNCITED** for the `0.10` fraction. CITED-BUT-UNVERIFIED at best for the geometric reasoning, since the description ("volume fraction") does not match the formula (area ratio).
- **Correctness**:
  1. **The capacity limiter is provably inert at production swarm sizes.** I computed the capacities the production code actually builds: **minimum 1777 bots per capillary, maximum 33639, total 385454** across the 33 mouths. Production runs use `n_swarm = 300` (sanity) to `1000` (reference benchmark). Since a single bot can occupy at most one capillary at a time, occupancy can never exceed 1000, which is below the smallest capacity of 1777. The constraint can therefore never bind for `n_swarm <= 1777`. **Confirmed empirically**: the sanity benchmark I ran reports `735 cap entries, 0 jams`. The module docstring's claim that this is "the ONLY bot-to-bot interaction in the production engine" is therefore true in code and **false in effect**: there is currently *no* bot-to-bot interaction of any kind in the production engine, because the only one present never activates. That should be stated plainly in the paper.
  2. If the capacity were derived from a genuine capillary radius instead of the arteriole mouth radius, it would be **1 bot** (measured: `floor(0.10*pi*(5e-6)^2 / a_bot) = 1`). So the choice of vessel generation changes the capacity by roughly a factor of 1800 and changes the model from "no constraint at all" to "strictly single file". This is the single most consequential undocumented modelling choice in the file.
  3. `np.array(cap_capacity, dtype=np.int32)` **silently truncates** a float capacity toward zero. Currently the callers pass an already-floored int array, so no active error.
  4. **No length validation**: if `len(cap_capacity) != n_capillaries` the mismatch is not caught here and surfaces later as an out-of-range index or a broadcast error at an unrelated line.
  5. `cap_queue = [[] for _ in range(n_capillaries)]` allocates correctly (no shared-list aliasing bug). Good.
- **Called by**: `sim_engine.py:843` (deprecated path) and `sim_engine.py:1149` (production).
- **VERDICT**: CITE and FIX. The `0.10` needs a source or a derivation. The docstring must say "area ratio", not "volume fraction". And the report must state that at `n_swarm <= 1777` this limiter never fires.

### `SwarmTrafficManager.request_entry` (line 44)
- **Purpose**: ask permission for one bot to enter one capillary, and refuse if it is full.
- **Signature**: `(bot_id: int, cap_id: int) -> bool`.
- **Math / physics**: pure bookkeeping, `occupants < capacity`.
- **Citation status**: N-A.
- **Correctness**:
  1. **The refusal branch (lines 47 to 51) is unreachable in the production engine.** `run_swarm_fast` at `sim_engine.py:1381-1382` pre-filters candidates to those with `occupants + temp_occ < capacity` and only then calls `request_entry` on line 1387. So by construction the occupancy test at line 47 always passes. The class's own `total_jams` counter is therefore always 0 in production; the "jams" figure that gets printed at `sim_engine.py:1557` comes from an **external** increment at `sim_engine.py:1384`, bypassing this method. Two different code paths write the same counter and only one of them is in this class.
  2. **`cap_queue` is write-only dead state.** The only code that drains it is `sim_engine.py:939-944`, which lives inside `run_swarm`, and `run_swarm` raises `NotImplementedError` at `sim_engine.py:812` ("deprecated and has a broken kill model"). So in every reachable execution path the queue is appended to and never popped. Because line 48 dedupes with `bot_id not in ...`, it is bounded by `n_bots` and cannot blow up memory, but `stats()['queue_lengths']` is meaningless.
  3. **`total_jams` semantics are wrong even where it does increment.** It counts *refused requests*, and a refused bot retries every timestep, so with `dt = 2e-3` a single bot blocked for one second contributes 500 to the count. It is a step-count, not an event count, and it is printed as if it were "jams".
  4. **`bot_id` is not bounds-checked** while `cap_id` is (line 45). `self.bot_state[bot_id]` with a negative `bot_id` would wrap under numpy indexing and silently corrupt a different bot's state instead of raising. Not triggered by current callers, which pass loop indices.
  5. `bot_id not in self.cap_queue[cap_id]` is an O(len) list scan per call. Irrelevant at current sizes.
  6. No divide-by-zero, no sign error, no unit error (this method has no units).
- **Called by**: `sim_engine.py:932` (unreachable, inside deprecated `run_swarm`), `sim_engine.py:944` (unreachable), `sim_engine.py:1387` (production, where it always succeeds).
- **VERDICT**: FIX. Bounds-check `bot_id`. Rename `total_jams` to something honest like `refused_requests_per_step`, or count distinct blocked bots per step. MARK `cap_queue` as dead pending revival of `run_swarm`.

### `SwarmTrafficManager.exit_capillary` (line 58)
- **Purpose**: release a bot's capillary slot when it finishes its transit.
- **Signature**: `(bot_id: int) -> None`.
- **Math / physics**: bookkeeping.
- **Citation status**: N-A.
- **Correctness**:
  1. `max(0, occupants - 1)` prevents a negative count. Correct, though it also **silently masks** a double-exit bug: calling `exit_capillary` twice for the same bot would be caught by the `cap_id < 0` early return on the second call, so the `max(0, ...)` clamp is belt-and-braces. Fine.
  2. **`bot_id` not bounds-checked**, same as `request_entry`. A negative `bot_id` wraps under numpy indexing.
  3. `total_exits` increments only on a real exit. Correct.
  4. The commented-out line 67 (`self.cap_queue[cap_id].clear()  <-- REMOVED BUG`) documents a past fix and correctly leaves the removal visible per the project's no-deletion rule. Good practice, keep it.
  5. Returns `None` on the no-op path with no signal to the caller, so a caller cannot distinguish "released a slot" from "this bot was not in a capillary". `sim_engine.py:1462` ignores the return anyway.
- **Called by**: `sim_engine.py:996` (unreachable, deprecated `run_swarm`), `sim_engine.py:1462` (production).
- **VERDICT**: FIX (bounds-check `bot_id`). Otherwise KEEP.

### `SwarmTrafficManager.stats` (line 69)
- **Purpose**: report traffic-manager state for the end-of-run summary.
- **Signature**: `() -> dict` with 8 keys, all counts (dimensionless).
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: **three of the eight reported fields are structurally always zero** and are printed as if they were measurements.
  - `n_exiting` reads `STATE_CAP_EXIT`, never assigned. Always 0.
  - `n_done` reads `STATE_DONE`, never assigned. Always 0.
  - `queue_lengths` reads `cap_queue`, which is never populated in any reachable path (see `request_entry`). Always all zeros in production.
  - `total_jams` is always 0 *from this class*; the printed number comes from the external increment at `sim_engine.py:1384`.
  - `n_on_wall` and `n_in_cap` are correct but are a snapshot of the *final* step only, and `n_in_cap` sums `STATE_CAP_ENTRY` plus the never-set `STATE_TISSUE`, so the second term is a no-op.
  - `total_entries` and `total_exits` are correct.
  No crash risk, no unit issue.
- **Called by**: `sim_engine.py:885,1003` (both inside deprecated `run_swarm`) and `sim_engine.py:1541` (production, feeding the `"{ce} cap entries, {stats['total_jams']} jams"` print at line 1557).
- **VERDICT**: FIX. Either populate the three dead fields or MARK them in the returned dict / docstring as always-zero placeholders, so nobody reports a zero as a finding.

### Trailing comment banner (lines 83 to 85)
- **Purpose**: none. It reads `# INTEGRATED AI AGENT: CNN + BC Policy + Heuristic Fallback`, a section header for code that does not exist in this file.
- **Signature**: N-A.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: misleading. A reader auditing "where is the AI agent" would be sent here and find nothing. The actual control lives in `sim_engine.py:1212-1224` and `training/train_ppo_v3_real.py`.
- **Called by**: N-A.
- **VERDICT**: QUARANTINE (mark it as a stale header pointing at code that was moved, and name where the control code actually lives).

---

## Summary

### Counts

- **Entries audited: 31** (artery.py 9, stream.py 10, traffic.py 12), covering every function, class, method, module-level constant and effective magic-number default in the three files.

| Verdict | Count | Which |
|---|---|---|
| **KEEP** | 8 | `CenterlinePoint` (structure), `MAGIC`, `HEADER_FMT`, `centerline_arrays`, `BotStreamPublisher`, `__init__` (publisher), `publish`, `STATE_WALL`, `STATE_CAP_ENTRY` |
| **FIX** | 13 | `CenterlinePoint.N`, `load_centerline_from_csv`, `interpolate_centerline`, `to_3d`, `clamp_radial_position`, `STRIDE` (docstring), `project_bots_3d` (docstring), `close`, `parse_frame` (docstring), `SwarmTrafficManager` (docstring), `__init__` (traffic), `request_entry`, `exit_capillary`, `stats` |
| **QUARANTINE** | 6 | `CenterlinePoint.stiffness`, `wall_distance`, `STATE_TISSUE`, `STATE_CAP_EXIT`, `STATE_DONE`, trailing comment banner |
| **CITE** | 4 | `CenterlinePoint.curvature` (unit), `wall_distance` (0.03 / 1.2), `clamp_radial_position` (0.03 / 1.2), traffic `__init__` (0.10) |

(Several entries carry two verdicts, for example `wall_distance` is QUARANTINE **and** CITE; the table counts each entry under every verdict that applies, so the column total exceeds 31.)

Two KEEP items are worth calling out as verified-good rather than merely unobjectionable:
`project_bots_3d` agrees with `artery.to_3d` to **1.39e-17 m** over 2000 random samples, and
the sanity benchmark still returns **1389c/18h, 98.7% selectivity** with the stream path inert.

### Top defects, most serious first

1. **`traffic.py:4` and `sim_engine.py:842,1148` - the capacity limiter is inert, and the paper's only bot-to-bot interaction therefore does not exist.**
   Measured capacities: minimum **1777** bots per capillary, total **385454** across 33 mouths, against a production swarm of 300 to 1000. Confirmed empirically: the sanity run reports **0 jams**. The module docstring asserts this is "the ONLY bot-to-bot interaction in the production engine" while also describing 6 to 15 um capillaries, but the capacities are built from **0.20 to 0.87 mm arteriole mouth radii**, 40 to 170 times wider. Using a real 5 um capillary radius gives a capacity of exactly **1** bot. Why it matters to the science: the paper cannot claim any crowding or queueing physics. The swarm is a set of fully independent single-bot trajectories, and the reported kill totals contain no competition for microvascular access whatsoever.

2. **`artery.py:101` - `to_3d` claims parallel transport and does not implement it.**
   The docstring says "Uses parallel transport to avoid N-vector flipping at curve points." The body builds a fresh fixed-reference frame every call, which is the construction that flips. I measured the flip: **1.881 mm of instantaneous world-position jump** at `r = 1.33 mm` when the tangent crosses `|T.z| = 0.9`, larger than the vessel radius. On the production centerline the max is `|T.z| = 0.4986` with **0 crossings**, so the benchmark is unaffected and lines 127 to 128 are dead code today. Why it matters: a false algorithm claim in a physics module is a citation defect on its own, and the landmine fires on any vessel geometry closer to the world z axis.

3. **`artery.py:146,163` versus `constants.py:145` - two different arterial compliance amplitudes are in use simultaneously.**
   `artery.py` hardcodes `compliance = 0.03` in `wall_distance` and `clamp_radial_position`. `constants.COMPLIANCE_AMP = 0.04` (cited to Nichols and O'Rourke 2005) is what `blood.pulsatile_radius` actually uses, and that function's own docstring says "3%" while using 0.04. `clamp_radial_position` is live in the hero path via `bot.py:485`. Why it matters: the hero bot's wall pulsates 3% while the blood flowing past it assumes a 4% wall. On a 1.332 mm radius that is 13.3 um versus 17.8 um of excursion, roughly 9 to 12 bot diameters of disagreement in the very gap that sets the pinning state and the wall forces.

4. **`artery.py:96` contract versus `sim_engine.py:1475` - a hardcoded 1.5 mm radial offset puts the tumor-lookup point outside the vessel at 80% of stations.**
   `to_3d(s[i], 1.5e-3, theta, centerline)` supplies an absolute 1.5 mm offset, but I measured **315 of 394 centerline stations (79.9%) with a local lumen radius below 1.5 mm**, minimum 0.368 mm, so the point is outside the wall by up to 4.08x in radius. `to_3d` accepts this without complaint (no `r <= cp.r` guard) and the result is fed straight to `voxel_grid.activate_cells()`. The call site is out of my scope, but `to_3d`'s missing guard is in scope and is what allows it. Why it matters: this is the geometry that decides which tumor cells a bot meets, and it is the same call already implicated in the 83.4% empty-grid fallback recorded in `CLAUDE.md`.

5. **`stream.py:102-106` - `try / except Exception: pass` violates an explicit project rule.**
   `CLAUDE.md` states "No try/except/pass anywhere". This is the only `except` in the three audited files and it silently swallows every failure of `sock.close(0)`. Why it matters: a failed close is the symptom that tells you the stream never bound, and this hides it. Adjacent to it, three of the eight fields returned by `traffic.stats()` (`n_exiting`, `n_done`, `queue_lengths`) are structurally always zero because `STATE_CAP_EXIT`, `STATE_DONE` and `cap_queue` are never written on any reachable path, and those zeros are printed as if they were measurements.

### Uncited numbers

These are the paper's weakest points in these three files. Each is a bare literal with no source, no derivation and, in three cases, no declared unit.

| # | Value | Location | What it claims to be | Status |
|---|---|---|---|---|
| 1 | `0.10` | `traffic.py:4`, restated at `sim_engine.py:842,1148` | capillary obstruction fraction, described as a "volume fraction" but computed as an **area** ratio | **UNCITED**, and the description does not match the formula. Sets the capacity that never binds. |
| 2 | `0.03` | `artery.py:146` (`wall_distance`) | arterial compliance amplitude | **UNCITED**, and **conflicts** with the cited `constants.COMPLIANCE_AMP = 0.04` |
| 3 | `0.03` | `artery.py:163` (`clamp_radial_position`) | arterial compliance amplitude | **UNCITED**, same conflict, and this one is **live** in the hero path |
| 4 | `1.2` | `artery.py:146` (`wall_distance`) | heart rate, Hz | **UNCITED here.** Duplicates `constants.HEART_RATE_HZ = 1.2 # 72 bpm`; values agree today |
| 5 | `1.2` | `artery.py:163` (`clamp_radial_position`) | heart rate, Hz | **UNCITED here.** Same duplication |
| 6 | `500.0` | `artery.py:27` (`CenterlinePoint.stiffness`) | vessel wall stiffness, presumed Pa | **UNCITED**, unit undeclared, 10x below the codebase's own `HEALTHY_STIFFNESS = 5000` Pa, and read by nothing |
| 7 | `[0, 1, 0]` | `artery.py:25` (`CenterlinePoint.N`) | vessel normal direction | **UNCITED** magic vector. It is not a Frenet normal and is not generally perpendicular to `T`. The real frame (`nx..bz`) sits unused in the CSV |
| 8 | `0.9` | `artery.py:127`, `stream.py:58` | tangent-verticality threshold for the reference-vector switch | **UNCITED** heuristic. Measured never reached on this centerline (max 0.4986) |
| 9 | `1e-6` | `artery.py:115`, `stream.py:68` | sub-micron radial cutoff, m | Reasoned in the comment at `artery.py:113` (0.1% of a 1.5 mm artery) but **not derived against `BOT_R = 1.5e-6`**, which is 1.5x larger than the cutoff |
| 10 | `4` (`SNDHWM`) | `stream.py:80` | ZeroMQ send high-water mark, frames | **UNCITED** but non-physical and correctly reasoned in the adjacent comment. Lowest priority |

Items 3 and 1 are the two that can move a reported number. Items 2, 4, 5, 6, 7 are documentation
and consistency defects that a reviewer will find. Items 8, 9, 10 are latent or benign but should
still carry a one-line justification before publication.

### Undeclared units (a separate risk from missing citations)

- `CenterlinePoint.curvature` (`artery.py:26`): no unit stated. Data implies 1/m. Dean number scales as `sqrt(a/R_c)`, so a 1/m versus 1/mm confusion is a 31.6x error in secondary flow.
- `CenterlinePoint.stiffness` (`artery.py:27`): no unit stated.
- **`r` has two incompatible conventions in this codebase.** `artery.wall_distance` and `artery.clamp_radial_position` take **absolute metres** (matching `bot.py:56`, "radial distance from centerline (m)"). The production engine `run_swarm_fast` stores `r` as a **dimensionless fraction of the local radius** and converts at `sim_engine.py:1514`. Neither `artery.py` function documents or asserts which it expects. Passing a fraction would clamp every bot to the wall and return silently wrong values.
