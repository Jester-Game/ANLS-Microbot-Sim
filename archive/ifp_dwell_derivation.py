import math

# Constants from workspace
P_center = 2000.0      # Pa, central IFP (Jain 2005, Science 307:58-62)
R_tumor = 0.006        # m, tumor radius
r_viable = 0.003       # m, bot entry depth (viable zone)
k_ECM = 4.2e-15        # m², Jackson-James permeability (phi=0.10)
eta_water = 1e-3       # Pa·s, interstitial fluid viscosity
ECM_BOT_SPEED_MS = 2.117e-07 # Derived from previous step
F_GRAD_0 = 1.054e-10   # N
# Derived in constants.py: GAMMA_0 = 6 * pi * VISC_0 * R_EFF
# VISC_0 = 3.5e-3, R_EFF = 1.5e-6 * 1.2 = 1.8e-6
# GAMMA_0 = 6 * 3.14159 * 3.5e-3 * 1.8e-6 = 1.1875e-7
GAMMA_0 = 1.1875e-7 

# Step 1 — Compute IFP gradient at viable zone entry
grad_P = 2 * P_center * r_viable / R_tumor**2  # Pa/m
print(f"IFP gradient at viable zone: {grad_P:.0f} Pa/m")

# Step 2 — Compute IFP-driven fluid velocity opposing bot
v_IFP = (k_ECM / eta_water) * grad_P  # Darcy velocity (m/s)
print(f"IFP outward fluid velocity: {v_IFP*1e6:.3f} um/s")

# Step 3 — Net bot velocity in ECM against IFP
A_bot = math.pi * (1.5e-6)**2  # bot cross-section
F_IFP = grad_P * A_bot * k_ECM / eta_water  # IFP force on bot (N)
# Note: F_IFP * GAMMA_0 / ECM_BOT_SPEED_MS is the drag-scaling of the IFP velocity
F_net = F_GRAD_0 - (F_IFP * GAMMA_0 / ECM_BOT_SPEED_MS)
v_net = ECM_BOT_SPEED_MS - v_IFP
print(f"Net bot velocity (inward): {v_net*1e6:.3f} um/s")
print(f"Bot can penetrate: {'YES' if v_net > 0 else 'NO - IFP dominates'}")

# Step 4 — Compute equilibrium dwell depth and time
r_entry = 3e-6  # 3μm initial penetration from vessel wall momentum
if v_net < 0:
    dwell_time = 2 * r_entry / abs(v_IFP)
    print(f"IFP-dominated: dwell_time = {dwell_time:.1f}s")
else:
    dwell_time = 20e-6 / v_net
    print(f"Bot-dominated: dwell_time = {dwell_time:.1f}s")
