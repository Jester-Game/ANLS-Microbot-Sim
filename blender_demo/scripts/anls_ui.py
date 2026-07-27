"""ANLS PHASE-1 IN-BLENDER CONTROL PANEL.

Puts the whole demo behind a View3D sidebar tab ("ANLS") plus number-key hotkeys, so the scene is
driven from the viewport instead of by hunting the outliner and hand-toggling nine objects.

--------------------------------------------------------------------------------------------------
HOW TO LAUNCH IT  (pick one - a .blend CANNOT do this by itself, see WHY below)

  A. Terminal, scene + UI in one shot (this is the intended way):

     /Applications/Blender.app/Contents/MacOS/Blender \
       /Users/sid/Downloads/ANLS_Rebuild/blender_demo/scenes/anls_phase1_full.blend \
       --python /Users/sid/Downloads/ANLS_Rebuild/blender_demo/scripts/anls_ui.py

  B. Already inside Blender with the scene open:
     Scripting workspace -> Text -> Open... -> anls_ui.py -> "Run Script" (Alt+P).

  Then: press N in the 3D viewport if the sidebar is closed and click the "ANLS" tab.
  (Launch method A opens the sidebar and selects that tab for you.)

WHY IT CANNOT AUTO-RUN FROM THE .blend
  Preferences > Save & Load > Auto Run Python Scripts is OFF on this machine
  (bpy.context.preferences.filepaths.use_scripts_auto_execute == False), so a text block marked
  "Register" inside the .blend is never executed on open. Turning that preference on would make
  EVERY .blend you ever open able to run arbitrary Python, which is not a trade worth making for a
  camera switcher. Hence: one explicit --python, or one explicit "Run Script".

WHY THIS SCRIPT IS SAFE AT GUI STARTUP
  At "blender file.blend --python x.py" the script runs before the window manager finishes coming
  up. bpy.context.screen already exists, but bpy.context.area is None, so any operator whose poll
  wants an area fails. Measured on this machine, Blender 5.0.0, with anls_phase1_full.blend loaded:

      bpy.context.area                 -> None
      bpy.ops.view3d.view_camera()     -> RuntimeError: poll() failed, context is incorrect
      bpy.ops.object.select_all(...)   -> {'FINISHED'}
      bpy.ops.wm.obj_import(...)       -> {'FINISHED'}          (see note)

  NOTE, because the project brief says otherwise: wm.obj_import did NOT fail here. In Blender 5.0.0
  it imports fine at startup. Whatever broke the old build-at-startup path, it was not this operator
  refusing to poll in 5.0. The rule that DOES hold is narrower and is the one this script obeys:
  anything needing an area or region must wait.

  So this script never builds geometry, and splits itself in two: (1) registering classes and
  reading/writing ID data (scene.camera, object.hide_viewport, mesh attributes) happens immediately,
  which is safe; (2) the handful of things that need a screen - opening the sidebar, selecting the
  ANLS tab, going to camera view, setting the near clip - are deferred into a bpy.app.timers
  callback that fires half a second later, once the UI exists.

WHAT IT GIVES YOU
  * Four big camera buttons; each one also fixes the object visibility that camera needs.
  * Play/Pause, jump-to-start/end, and a frame slider.
  * A live readout: frame, sim time, and how many bots are inside capillaries right now.
    That count is not faked - it is read out of the baked "state" point attribute on the Swarm mesh
    (state == in_cap, written by capture_stream.py from the real run), histogrammed per frame once
    at register time.
  * Number keys 1-4 switch cameras in the 3D view (see the keymap note in _register_keymaps).
"""

import re

import bpy
import numpy as np

# --------------------------------------------------------------------------------------------- data

CAMS = {
    1: ("Cam1_Overview", "Overview", "Whole vessel. Bots are exaggerated markers so they read at "
                                     "this scale"),
    2: ("Cam2_InLumenFollow", "In-Lumen", "Inside the lumen riding with the swarm, real 26um bots"),
    3: ("Cam3_HeroFollow", "Hero", "One bot at TRUE 26um inside true-density marginated blood"),
    4: ("Cam4_TopDownMap", "Top-Down", "Orthographic map. Every bot is a marker"),
}
BLOOD = ("RBCcloud", "WBCcloud", "PLTcloud")
STATS_OBJ = "Swarm"        # carries the baked per-point "fr" and "state" attributes

_STATS = None              # (total_per_frame, incap_per_frame) as int arrays indexed by frame
_SIM = None                # (total_sim_seconds, where_that_number_came_from)
_KEYMAPS = []              # [(KeyMap, KeyMapItem), ...] created by us, removed on unregister


def _stats():
    """Per-frame (bots, bots-in-capillary), histogrammed once from the baked mesh attributes."""
    global _STATS
    if _STATS is not None:
        return _STATS
    ob = bpy.data.objects.get(STATS_OBJ)
    if ob is None or ob.type != "MESH":
        _STATS = (None, None)
        return _STATS
    me = ob.data
    if "fr" not in me.attributes or "state" not in me.attributes:
        _STATS = (None, None)
        return _STATS
    n = len(me.vertices)
    fr = np.empty(n, dtype=np.float32)
    st = np.empty(n, dtype=np.float32)
    me.attributes["fr"].data.foreach_get("value", fr)
    me.attributes["state"].data.foreach_get("value", st)
    idx = np.rint(fr).astype(np.int64)
    size = int(idx.max()) + 1 if n else 1
    total = np.bincount(idx, minlength=size).astype(np.int64)
    incap = np.bincount(idx, weights=(st > 0.5).astype(np.float64), minlength=size).astype(np.int64)
    _STATS = (total, incap)
    print(f"[anls_ui] per-frame stats from '{STATS_OBJ}': {n} baked points over {size - 1} frames, "
          f"peak {int(total.max())} bots, peak {int(incap.max())} in capillaries", flush=True)
    return _STATS


def _sim_seconds():
    """Total simulated seconds the 540 baked frames represent, and where that number came from."""
    global _SIM
    if _SIM is not None:
        return _SIM
    sc = bpy.context.scene
    if "anls_sim_time_s" in sc.keys():
        _SIM = (float(sc["anls_sim_time_s"]), "scene property")
        return _SIM
    txt = bpy.data.texts.get("ANLS_README")
    if txt is not None:
        m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*s\s+sim\s+time", txt.as_string())
        if m:
            _SIM = (float(m.group(1)), "ANLS_README")
            return _SIM
    fps = sc.render.fps if sc.render.fps else 30
    _SIM = ((sc.frame_end - sc.frame_start + 1) / fps, "video length (no metadata)")
    return _SIM


def apply_camera(n):
    """Switch camera AND the object visibility that camera requires. Pure data assignment."""
    if n not in CAMS:
        n = 1
    sc = bpy.context.scene
    cam = bpy.data.objects.get(CAMS[n][0])
    if cam is not None:
        sc.camera = cam
    hero = (n == 3)                 # blood clouds only make sense in the true-scale hero view
    close = n in (2, 3)             # close views use the real 26um microbot, wide views use markers
    for name in BLOOD:
        ob = bpy.data.objects.get(name)
        if ob is not None:
            ob.hide_viewport = ob.hide_render = not hero
    for name, on in (("Swarm", not close), ("SwarmTrueScale", close), ("Artery", True)):
        ob = bpy.data.objects.get(name)
        if ob is not None:
            ob.hide_viewport = ob.hide_render = not on
    return n


def _current_cam():
    sc = bpy.context.scene
    name = sc.camera.name if sc.camera else ""
    for k, v in CAMS.items():
        if v[0] == name:
            return k
    return 0


# ---------------------------------------------------------------------------------------- operators

class ANLS_OT_set_camera(bpy.types.Operator):
    bl_idname = "anls.set_camera"
    bl_label = "ANLS Camera"
    bl_description = "Switch to this ANLS camera and set the object visibility it needs"
    bl_options = {"REGISTER", "UNDO"}

    n: bpy.props.IntProperty(name="Camera", default=1, min=1, max=4)

    @classmethod
    def poll(cls, context):
        # This poll is load-bearing for the hotkeys, not decoration. When a keymap item's operator
        # fails poll, Blender does NOT consume the event - it keeps walking the handler stack. So
        # pressing 1 anywhere that is not a 3D viewport (Outliner, Image editor, Node editor...)
        # falls straight through to whatever that editor normally binds. See _register_keymaps.
        return context.area is not None and context.area.type == "VIEW_3D"

    def execute(self, context):
        n = apply_camera(self.n)
        for area in context.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            area.tag_redraw()
        self.report({"INFO"}, f"ANLS camera {n}: {CAMS[n][0]}")
        return {"FINISHED"}


class ANLS_OT_look_through(bpy.types.Operator):
    bl_idname = "anls.look_through"
    bl_label = "Look Through Camera"
    bl_description = ("Put this viewport back in camera view and set the near clip to 1 micron so "
                      "26um geometry does not get clipped away")

    def execute(self, context):
        for area in context.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.clip_start, space.clip_end = 1e-6, 100.0
            space.region_3d.view_perspective = "CAMERA"
            area.tag_redraw()
        return {"FINISHED"}


# -------------------------------------------------------------------------------------------- panel

class ANLS_PT_control(bpy.types.Panel):
    bl_label = "ANLS Phase 1"
    bl_idname = "ANLS_PT_control"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "ANLS"

    def draw(self, context):
        sc = context.scene
        layout = self.layout
        active = _current_cam()

        box = layout.box()
        box.label(text="Camera", icon="CAMERA_DATA")
        grid = box.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        grid.scale_y = 1.9
        for n in (1, 2, 3, 4):
            op = grid.operator("anls.set_camera", text=f"{n}  {CAMS[n][1]}",
                               depress=(n == active))
            op.n = n
        box.operator("anls.look_through", icon="VIEW_CAMERA")
        space = context.space_data
        if space is not None and hasattr(space, "shading"):
            row = box.row(align=True)
            row.prop(space.shading, "type", expand=True, text="")

        box = layout.box()
        box.label(text="Playback", icon="PLAY")
        row = box.row(align=True)
        row.scale_y = 1.6
        row.operator("screen.frame_jump", text="", icon="REW").end = False
        playing = context.screen.is_animation_playing
        row.operator("screen.animation_play", text="Pause" if playing else "Play",
                     icon="PAUSE" if playing else "PLAY")
        row.operator("screen.frame_jump", text="", icon="FF").end = True
        box.prop(sc, "frame_current", text="Frame", slider=True)

        total, incap = _stats()
        f = sc.frame_current
        span = max(sc.frame_end - sc.frame_start, 1)
        sim_total, sim_src = _sim_seconds()
        t = (f - sc.frame_start) / span * sim_total

        box = layout.box()
        box.label(text="Readout", icon="INFO")
        col = box.column(align=True)

        def field(key, value):
            row = col.split(factor=0.45, align=True)
            row.label(text=key)
            row.label(text=value)

        field("Camera", CAMS[active][0] if active else "(not an ANLS camera)")
        field("Frame", f"{f} / {sc.frame_end}")
        field("Sim time", f"{t:.1f} s  of {sim_total:.0f} s")
        if total is None:
            col.label(text="No baked 'state' attribute on Swarm", icon="ERROR")
        else:
            i = min(max(f, 0), len(total) - 1)
            nb, nc = int(total[i]), int(incap[i])
            pct = (100.0 * nc / nb) if nb else 0.0
            field("Bots", f"{nb}")
            field("In capillary", f"{nc}   ({pct:.1f}%)")
            if hasattr(box, "progress"):
                box.progress(factor=(nc / nb) if nb else 0.0, type="BAR",
                             text=f"{nc} / {nb} in capillary")

        box = layout.box()
        box.prop(context.window_manager, "anls_hotkeys")
        box.label(text="Sim time from " + sim_src, icon="DOT")


# ------------------------------------------------------------------------------------------- keymap

HOTKEY_KEYMAP = ("Object Mode", "EMPTY")


def _conflicts():
    """Report anything in the factory keyconfig that already owns a bare 1/2/3/4. Printed at
    register so the choice below stays checkable instead of being a claim in a comment."""
    kc = bpy.context.window_manager.keyconfigs.default
    if kc is None:
        return []
    keys = {"ONE", "TWO", "THREE", "FOUR"}
    out = {}
    for km in kc.keymaps:
        for kmi in km.keymap_items:
            if kmi.type in keys and not (kmi.ctrl or kmi.alt or kmi.shift or kmi.oskey):
                out.setdefault(f"{km.name}[{km.space_type}]", set()).add(kmi.idname)
    return {k: sorted(v) for k, v in sorted(out.items())}


def _register_keymaps():
    """Bind bare 1-4 to the four cameras, in the one keymap where that costs nothing.

    THE CLOBBER QUESTION, answered from measurement rather than from folklore.
    Dumped every bare-1 binding in the factory AND user keyconfigs of this Blender 5.0.0 install
    (probe output is in the task log). The complete list of keymaps that own a bare number key:

        Outliner[OUTLINER]        -> object.hide_collection      <- the collection-visibility one
        Mesh[EMPTY]               -> mesh.select_mode            <- Edit Mode vert/edge/face
        UV Editor[EMPTY]          -> mesh.select_mode / uv.select_mode
        Curves, Sculpt Curves     -> curves.set_selection_domain
        Vertex/Weight/Image Paint -> wm.context_toggle
        Particle                  -> wm.context_set_enum
        Grease Pencil x3          -> selection mode toggles
        Image / Node / Sequencer  -> editor-specific
        3D View, 3D View Generic, Object Mode, Object Non-modal, Frames, Window, Screen -> NOTHING

    So in Blender 5.0 the bare number keys are NOT bound to anything in the 3D viewport in Object
    Mode. Collection visibility on 1-0 lives in the OUTLINER keymap, not the 3D View. Taking 1-4 for
    cameras therefore shadows nothing the user can reach from the viewport.

    Three independent guards keep it that way, so this cannot trap anyone:
      1. Keymap scope. The items go in the "Object Mode" keymap, which Blender only consults while
         the object is in Object Mode. Edit Mode's 1/2/3 select modes, and every sculpt/paint mode
         binding above, live in different mode keymaps that stay untouched by construction.
      2. Operator poll. ANLS_OT_set_camera.poll() requires context.area.type == 'VIEW_3D'. A keymap
         item whose operator fails poll does not consume the event - Blender continues down the
         handler stack. Hover the Outliner and press 1 and you still get object.hide_collection.
      3. A live off switch. The items are created in keyconfigs.addon (never in the user or default
         keyconfig, so nothing is written to preferences), and the "Number keys 1-4 = cameras"
         checkbox in the ANLS panel flips kmi.active on them. Untick it and bare 1-4 are handed back
         immediately, same session, no restart. unregister() then deletes exactly the items it made.
    """
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    if kc is None:
        print("[anls_ui] no addon keyconfig (background mode) - hotkeys skipped", flush=True)
        return
    name, space = HOTKEY_KEYMAP
    km = kc.keymaps.new(name=name, space_type=space)
    for n, key in enumerate(("ONE", "TWO", "THREE", "FOUR"), start=1):
        kmi = km.keymap_items.new(ANLS_OT_set_camera.bl_idname, key, "PRESS")
        kmi.properties.n = n
        _KEYMAPS.append((km, kmi))
    hits = _conflicts()
    mine = hits.get(f"{name}[{space}]", [])
    print(f"[anls_ui] hotkeys 1-4 -> cameras, bound in keymap '{name}' (addon keyconfig)", flush=True)
    print(f"[anls_ui] factory bare-1/2/3/4 owners: {', '.join(hits) if hits else 'none'}", flush=True)
    print(f"[anls_ui] collision inside '{name}': {mine if mine else 'NONE - nothing shadowed'}",
          flush=True)


def _unregister_keymaps():
    for km, kmi in _KEYMAPS:
        if kmi in km.keymap_items.values():
            km.keymap_items.remove(kmi)
    _KEYMAPS.clear()


def _hotkeys_update(self, context):
    for _km, kmi in _KEYMAPS:
        kmi.active = self.anls_hotkeys


# ------------------------------------------------------------------------------------- redraw + boot

def _on_frame(scene, depsgraph=None):
    """Keep the readout honest while the animation is playing."""
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            for region in area.regions:
                if region.type == "UI":
                    region.tag_redraw()


_TAB_TRIES = [0]


def _sidebar_regions():
    out = []
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            for region in area.regions:
                if region.type == "UI":
                    out.append((area, region))
    return out


def _focus_tab():
    """Try to land the sidebar on the ANLS tab. Returns (give_up, note).

    Region.active_panel_category is flagged writable statically but is dynamically read-only until
    the region has actually been drawn. Measured, Blender 5.0.0:
        region.bl_rna.properties["active_panel_category"].is_readonly  -> False   (lies)
        region.is_property_readonly("active_panel_category")           -> True    (correct)
        region.active_panel_category                                   -> 'UNSUPPORTED'
    So: ask the dynamic check, never the static flag, and retry a few times while the UI settles.
    If it never becomes writable, say so plainly rather than pretending the tab was selected.
    """
    hits = _sidebar_regions()
    if not hits:
        return True, "no 3D viewport sidebar found"
    for area, region in hits:
        if region.is_property_readonly("active_panel_category"):
            continue
        region.active_panel_category = "ANLS"
        area.tag_redraw()
    showing = sorted({r.active_panel_category for _a, r in hits})
    if showing == ["ANLS"]:
        return True, "ANLS tab selected"
    return False, f"tab shows {showing}"


def _retry_tab():
    _TAB_TRIES[0] += 1
    done, note = _focus_tab()
    if done:
        print(f"[anls_ui] sidebar: {note}", flush=True)
        return None
    if _TAB_TRIES[0] >= 12:
        print(f"[anls_ui] sidebar: could not select the tab from script - "
              f"Region.active_panel_category is read-only in this build ({note}). "
              f"Click the 'ANLS' tab on the right edge of the viewport once.", flush=True)
        return None
    return 0.5


def _startup():
    """Runs half a second after load, when a real screen exists. Everything here needs an area."""
    n = apply_camera(_current_cam() or 1)
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.show_region_ui = True
            space.clip_start, space.clip_end = 1e-6, 100.0
            space.region_3d.view_perspective = "CAMERA"
            area.tag_redraw()
    sc = bpy.context.scene
    print(f"[anls_ui] ready. camera {n} = {CAMS[n][0]} | frames {sc.frame_start}-{sc.frame_end} @ "
          f"{sc.render.fps}fps | sidebar open | press 1-4 for cameras, SPACE to play", flush=True)
    bpy.app.timers.register(_retry_tab, first_interval=0.5)
    return None


# ------------------------------------------------------------------------------------ register

CLASSES = (ANLS_OT_set_camera, ANLS_OT_look_through, ANLS_PT_control)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.anls_hotkeys = bpy.props.BoolProperty(
        name="Number keys 1-4 = cameras", default=True, update=_hotkeys_update,
        description="Untick to hand the bare 1-4 keys back to Blender's collection visibility")
    _register_keymaps()
    if _on_frame not in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.append(_on_frame)
    _stats()
    print("[anls_ui] registered: " + ", ".join(c.__name__ for c in CLASSES), flush=True)


def unregister():
    if _on_frame in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.remove(_on_frame)
    _unregister_keymaps()
    if hasattr(bpy.types.WindowManager, "anls_hotkeys"):
        del bpy.types.WindowManager.anls_hotkeys
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    print("[anls_ui] unregistered", flush=True)


if __name__ == "__main__":
    register()
    bpy.app.timers.register(_startup, first_interval=0.5)
