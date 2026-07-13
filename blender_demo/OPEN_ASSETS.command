#!/bin/bash
# Double-click this to open the ANLS assets scene in Blender.
# It opens a PRE-BUILT .blend (assets already imported + arranged), so it can
# never open empty. If the .blend is missing it rebuilds it headless first.
cd "$(dirname "$0")"
BLEND="$PWD/scenes/anls_assets.blend"
if [ ! -f "$BLEND" ]; then
  echo "scene missing, building it headless first..."
  env -u PYTHONPATH /Users/sid/miniforge3/bin/python scripts/safe_blender.py scripts/build_assets_blend.py
fi
echo "opening $BLEND"
open -a Blender "$BLEND"
