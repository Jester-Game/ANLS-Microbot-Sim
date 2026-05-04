# ANLS Codebase Audit Findings

Based on an independent review of the provided files and the diagnostic command output, here are the answers to your specific questions:

### 1. What are the current sigma_rupture values in interstitial.py and do they have citations?
In `interstitial.py` (lines 316-317), the values are currently set to:
*   `sigma_rupture_cancer = 6.0` (Citation: *"Needham 1989/1992, bare lipid bilayer limit for compromised cortex"*)
*   `sigma_rupture_healthy = 3.83` (Citation: *"Requires intact actin cortex yielding"*)

**Conclusion:** The cancer rupture threshold is improperly set *higher* than the healthy threshold. This fundamentally breaks the selectivity model, as the underlying physics dictate cancer cells should be softer and easier to lyse. (The CODEX notes cancer should be ~1.5 mN/m).

### 2. Does retrain_coil_final.py use real simulate_interstitial() calls or fake random kills?
It uses **real** `simulate_interstitial()` calls. In `retrain_coil_final.py` (lines 168-183), when the bot enters a tumor capillary, it instantiates `InterstitialSpace.from_voxel_grid` and runs the full interstitial physics using the actual bot position and stiffness to get physical cancer and healthy kills.

### 3. What is the current ECM bot speed and where does it come from?
The speed is currently a broken, inconsistent mix:
*   In `constants.py`, the derived speed is `ECM_BOT_SPEED_MS = 2.117e-07` (0.2117 μm/s) based on Brinkman-Ogston interstitial mobility.
*   The `simulate_interstitial()` definition defaults to this correct `0.2117` μm/s.
*   **HOWEVER**, inside `compute_contact_stress()` (line 292 of `interstitial.py`), the speed is completely **hardcoded** to `bot_speed = 1.5e-6` (1.5 μm/s, cited as Freitas 1999). 
*   Furthermore, in `InterstitialSpace.from_voxel_grid()` (line 147), `nav.bot_speed` is set to `1.5`.

**Conclusion:** Because `compute_contact_stress` forces the speed to 1.5 μm/s, the computed `contact_time` (which dictates how long the DLC asperity applies stress to the membrane) is ~7x shorter than it physically should be.

### 4. Is the PPO actually making physical decisions or falling back to evidence threshold?
It is falling back to a handcrafted equation gated by the evidence threshold. 
In `ppo_integration.py`, the `ppo_decide_entry` function calculates an entry probability based on `gradient` and `frequency`. However, it explicitly penalizes the probability (`p_entry *= 0.1`) if `bot.evidence < 0.15`. The discrete PPO "entry action" (Action 1) is never directly used to force an entry; it only biases the lateral gradient force. The final entry decision is made by random chance against this handcrafted threshold equation.

### 5. What is the single most broken thing in the codebase right now?
The inverted `sigma_rupture` values combined with the hardcoded 1.5 μm/s contact speed.
Setting the cancer rupture threshold to 6.0 mN/m makes healthy cells (3.83 mN/m) mechanically easier to kill. This is exactly why the benchmark produced healthy kills (`seed=1: 2c/2h`, `seed=3: 2c/2h`). The bot is fighting an incorrectly high cancer threshold with an incorrectly short contact time.

### 6. What should be done first?
Before doing any further tuning or PPO training, we must fix the fundamental physical kill model in `interstitial.py`:
1.  **Fix thresholds:** Revert `sigma_rupture_cancer` to `1.5 mN/m` (as specified in the CODEX). Do not touch the healthy 3.83 mN/m value.
2.  **Fix contact time:** Remove the hardcoded `1.5e-6` speed in `compute_contact_stress`. Pass the actual dynamically derived `bot_speed` (Brinkman-Ogston 0.2117 μm/s) down into `compute_contact_stress` so the contact time correctly aligns with the bot's true ECM mobility.
