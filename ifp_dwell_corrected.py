import math
from constants import ECM_BOT_SPEED_MS, F_GRAD_0

# IFP gradient at viable zone
P_center = 2000.0
R_tumor = 0.006
r_viable = 0.003
grad_P = 2 * P_center * r_viable / R_tumor**2
print(f"IFP gradient: {grad_P:.0f} Pa/m")

# Force IFP exerts ON THE BOT (pressure × bot cross-sectional area)
R_bot = 1.5e-6
A_bot = math.pi * R_bot**2  # cross-section
F_IFP_on_bot = grad_P * A_bot
print(f"F_IFP on bot: {F_IFP_on_bot:.3e} N")
print(f"F_propulsion (F_GRAD_0): {F_GRAD_0:.3e} N")
print(f"Ratio F_prop/F_IFP: {F_GRAD_0/F_IFP_on_bot:.0f}x")

# Bot wins if F_prop > F_IFP
if F_GRAD_0 > F_IFP_on_bot:
    print("RESULT: Propulsion dominates IFP. Bot penetrates freely.")
    dwell_time = 20e-6 / ECM_BOT_SPEED_MS
    print(f"Correct dwell_time = 20um / ECM_BOT_SPEED = {dwell_time:.1f}s")
else:
    print("RESULT: IFP dominates. Bot cannot penetrate.")
    dwell_time = 25.0
    print(f"Using conservative dwell_time = 25.0s")

print(f"\nFINAL DWELL_TIME = {dwell_time:.1f}s")
