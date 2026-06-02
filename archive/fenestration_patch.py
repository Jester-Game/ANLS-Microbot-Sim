
# === FENESTRATION GATING PATCH ===
# Add after line 519 (INTERSTITIAL_ENTRY_TIME check):
#
#   # Check if this capillary has fenestrations for interstitial exit
#   _cap_is_tumor_fen = cap_is_tumor[bot.cap_idx] if bot.cap_idx is not None and bot.cap_idx < len(cap_is_tumor) else False
#   if not _cap_is_tumor_fen:
#       # Healthy capillary: tight junctions block exit
#       # Bot traverses capillary but cannot enter interstitial space
#       bot._interstitial_done = True
#       bot.cap_dwell = 999  # force exit
#       print(f"      Healthy cap {bot.cap_idx}: tight junctions block exit")
#       # Skip to capillary exit — no kills
#
# This prevents the bot from killing cells in healthy tissue.
# Only tumor neovasculature (with 380-780nm gaps) allows exit.
