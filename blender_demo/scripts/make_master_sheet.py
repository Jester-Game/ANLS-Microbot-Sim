"""One master contact sheet of the ENTIRE consolidated ASSET_LIBRARY."""
import os, glob
from PIL import Image, ImageDraw, ImageFont

LIB   = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/ASSET_LIBRARY"
THUMB = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/thumbs"
OUT   = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/ALL_ASSETS.png"

# grouped, biologically sensible order
ORDER = ["ulnar_artery_colored","bot_hero","microbot_full","coil","ultrasound_probe",
         "cancer_cell","healthy_cell","macrophage","antibody","nkcell",
         "cart_tcell","lymphocyte","dendritic","fibroblast","smooth_muscle",
         "pericyte","collagen","rbc","wbc","platelet","bloodclot"]
names = [os.path.basename(p)[:-6] for p in sorted(glob.glob(f"{LIB}/*.blend"))]
ordered = [n for n in ORDER if n in names] + [n for n in names if n not in ORDER]

CELL, PAD, LABEL, COLS = 460, 10, 32, 5
rows = (len(ordered) + COLS - 1) // COLS
W = COLS*CELL + (COLS+1)*PAD
H = rows*(CELL+LABEL) + (rows+1)*PAD + 60
sheet = Image.new("RGB", (W, H), (16,16,20)); draw = ImageDraw.Draw(sheet)
try:
    font  = ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", 24)
    tfont = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 34)
except Exception:
    font = tfont = ImageFont.load_default()
draw.text((PAD+4, 14), f"ANLS ASSET LIBRARY  -  {len(ordered)} assets, all in blender_demo/ASSET_LIBRARY/",
          fill=(235,235,240), font=tfont)

for i, name in enumerate(ordered):
    r, c = divmod(i, COLS)
    x = PAD + c*(CELL+PAD); y = 60 + PAD + r*(CELL+LABEL+PAD)
    t = f"{THUMB}/{name}.png"
    if os.path.exists(t):
        sheet.paste(Image.open(t).convert("RGB").resize((CELL,CELL)), (x, y))
    else:
        draw.rectangle([x,y,x+CELL,y+CELL], fill=(40,20,20))
        draw.text((x+10,y+CELL//2), "no thumb", fill=(200,120,120), font=font)
    draw.text((x+6, y+CELL+3), name, fill=(225,225,230), font=font)
sheet.save(OUT)
print("WROTE", OUT, sheet.size)
