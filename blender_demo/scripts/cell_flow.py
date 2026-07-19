"""Cell advection (real physics): seed RBC/WBC/platelet in a vessel segment at accurate
type ratios, carry each along the blood velocity field (Poiseuille parabolic profile +
pulsatile envelope, V_CENTER from constants), recirculate at the segment end. Writes raw
binary per-frame positions + a cell-type array (plain float32/int8 + JSON meta).

Usage: cell_flow.py <s0> <s1> <N> <frames> <dt> <out_prefix> [seed]
Velocity: v_axial(rf,t) = V_CENTER*(1-rf^2)*(1+0.25*sin(2*pi*HR*t))  (Poiseuille + pulsatility).
"""
import sys, json, numpy as np
sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild")
try:
    from constants import V_CENTER
except Exception:
    V_CENTER = 0.25
HR = 1.2  # heart rate Hz

s0, s1, N, F, dt, PREFIX = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
seed = int(sys.argv[7]) if len(sys.argv) > 7 else 7
rng = np.random.default_rng(seed)

cl = np.genfromtxt("/Users/sid/Downloads/ANLS_Rebuild/centerline_blender_FULL.csv", delimiter=",", names=True)
cs = np.asarray(cl["s"])
def col(k): return np.asarray(cl[k])
CX, CY, CZ, CR = col("x"), col("y"), col("z"), col("r")
NX, NY, NZ = col("nx"), col("ny"), col("nz")
BX, BY, BZ = col("bx"), col("by"), col("bz")

# seed cells: uniform s, random angle. Types by ratio RBC:WBC:PLT = 714:1:36, WITH MARGINATION:
# RBCs fill the core (uniform-areal); platelets & WBCs are shoved toward the wall by RBC collisions
# (Fahraeus-Lindqvist cell-free layer + platelet/leukocyte margination). This is why the wall-stuck
# bots meet platelets. Refs: Aarts 1988, Eckstein 1988, Firrell & Lipowsky 1989, Fedosov & Gompper 2014.
s = rng.uniform(s0, s1, N)
th = rng.uniform(0, 2*np.pi, N)
p = np.array([714, 1, 36], float); p /= p.sum()
ctype = rng.choice(3, size=N, p=p).astype(np.int8)   # 0=RBC 1=WBC 2=PLT
is_rbc, is_wbc, is_plt = ctype == 0, ctype == 1, ctype == 2
rf = np.empty(N, dtype=np.float64)
_nr = int(is_rbc.sum())
_rrbc = np.sqrt(rng.uniform(0, 1, _nr))                     # RBC uniform-areal (some DO reach the wall)
# Cell-free layer = a DEPLETION, not a vacuum: thin ~80% of near-wall RBCs inward, leave ~20% at the wall.
_near = _rrbc > 0.88
_drop = _near & (rng.uniform(0, 1, _nr) < 0.80)
_rrbc[_drop] = rng.uniform(0.30, 0.88, int(_drop.sum()))
rf[is_rbc] = _rrbc
rf[is_wbc] = rng.beta(7.0, 1.6, int(is_wbc.sum()))          # WBC marginated to the wall (leukocyte rolling)
rf[is_plt] = rng.beta(9.0, 1.6, int(is_plt.sum()))          # platelets strongly marginated into the cell-free layer
# (representative arteriole-scale margination; direction is exact, magnitude is a labeled demo choice)

def project(s_arr, rf_arr, th_arr):
    x = np.interp(s_arr, cs, CX); y = np.interp(s_arr, cs, CY); z = np.interp(s_arr, cs, CZ)
    R = np.interp(s_arr, cs, CR)
    nx = np.interp(s_arr, cs, NX); ny = np.interp(s_arr, cs, NY); nz = np.interp(s_arr, cs, NZ)
    bx = np.interp(s_arr, cs, BX); by = np.interp(s_arr, cs, BY); bz = np.interp(s_arr, cs, BZ)
    off = rf_arr * R
    px = x + off*(np.cos(th_arr)*nx + np.sin(th_arr)*bx)
    py = y + off*(np.cos(th_arr)*ny + np.sin(th_arr)*by)
    pz = z + off*(np.cos(th_arr)*nz + np.sin(th_arr)*bz)
    return np.stack([px, py, pz], axis=1).astype(np.float32)

all_xyz = np.empty((F, N, 3), dtype=np.float32)
for f in range(F):
    t = f*dt
    v = V_CENTER*(1.0 - rf**2)*(1.0 + 0.25*np.sin(2*np.pi*HR*t))   # axial velocity per cell
    s = s + v*dt
    over = s > s1                                                  # recirculate at segment end
    s[over] = s0 + (s[over] - s1)
    all_xyz[f] = project(s, rf, th)

all_xyz.reshape(-1, 3).tofile(PREFIX + "_xyz.f32")
ctype.tofile(PREFIX + "_type.i8")
with open(PREFIX + "_meta.json", "w") as fh:
    json.dump({"n_frames": F, "n_cells": N, "dt": dt,
               "types": {"RBC": int((ctype == 0).sum()), "WBC": int((ctype == 1).sum()), "PLT": int((ctype == 2).sum())}}, fh)
print(f"[cells] {N} cells x {F} frames (dt={dt}s), RBC/WBC/PLT="
      f"{(ctype==0).sum()}/{(ctype==1).sum()}/{(ctype==2).sum()} -> {PREFIX}_*", flush=True)
