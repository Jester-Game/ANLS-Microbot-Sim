"""Tile the hero-asset thumbnails into one labeled contact sheet."""
import os, glob
from PIL import Image, ImageDraw, ImageFont

THUMB = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/thumbs"
OUT   = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/hero_contact_sheet.png"
ORDER = ["ulnar_artery", "bot_hero", "macrophage", "antibody", "cancer_cell",
         "healthy_cell", "rbc", "wbc", "platelet", "coil", "microbot_full"]

# artery render is bigger; make a 512 copy for the grid
paths = {}
for name in ORDER:
    p = f"{THUMB}/{name}.png"
    if not os.path.exists(p) and name == "ulnar_artery":
        p = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/artery_colored.png"
    if os.path.exists(p):
        paths[name] = p

CELL, PAD, LABEL = 512, 12, 34
cols = 4
rows = (len(paths) + cols - 1) // cols
W = cols * CELL + (cols + 1) * PAD
H = rows * (CELL + LABEL) + (rows + 1) * PAD
sheet = Image.new("RGB", (W, H), (18, 18, 22))
draw = ImageDraw.Draw(sheet)
try: font = ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", 26)
except Exception: font = ImageFont.load_default()

for i, name in enumerate([n for n in ORDER if n in paths]):
    r, c = divmod(i, cols)
    x = PAD + c * (CELL + PAD)
    y = PAD + r * (CELL + LABEL + PAD)
    im = Image.open(paths[name]).convert("RGB")
    im = im.resize((CELL, CELL))
    sheet.paste(im, (x, y))
    draw.text((x + 6, y + CELL + 4), name, fill=(230, 230, 235), font=font)
sheet.save(OUT)
print("WROTE", OUT, sheet.size)
