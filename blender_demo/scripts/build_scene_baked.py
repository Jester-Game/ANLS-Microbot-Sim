"""BUILD THE FULL PHASE-1 SCENE, HEADLESS, AND SAVE IT AS A .blend THE USER JUST OPENS.

WHY THIS EXISTS (the failure it fixes):
  Running "blender --python live_demo_full.py" builds the scene at GUI STARTUP, where the bpy
  context is restricted. bpy.ops.wm.obj_import raises "poll() failed, context is incorrect", the
  build aborts, and the user opens Blender to an EMPTY SCENE. Headless (blender -b) has a valid
  context, so headless renders looked fine while the GUI was broken.
  ARCHITECTURE: build headless (context is valid) -> save .blend -> user opens the .blend.
  Nothing is imported or built at open time, so there is nothing left to fail.

WHY IT PLAYS WITH SPACEBAR AND NEEDS NO PYTHON:
  Bot motion is BAKED. Every captured frame's bot positions are stored as points in ONE mesh, each
  point tagged with its frame index, heading, corkscrew phase and state. A Geometry Nodes tree reads
  Scene Time and deletes every point whose frame != the current frame, then instances the real
  microbot on what remains. No handlers, no drivers, no auto-run scripts.
  Blood advection is likewise procedural (Set Position driven by Scene Time), so it flows on its own.

Usage: build_scene_baked.py <capture_prefix> <out.blend> [n_anim_frames]
"""
import bpy, sys, math, json, numpy as np
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREFIX = A[0] if A else "/tmp/run_full"
OUTB = A[1] if len(A) > 1 else "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/scenes/anls_phase1_full.blend"
NF = int(A[2]) if len(A) > 2 else 600
SRC_A = int(A[3]) if len(A) > 3 else 0        # first captured frame to bake
SRC_B = int(A[4]) if len(A) > 4 else -1       # last captured frame to bake (-1 = end)

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
LIB = REPO + "/blender_demo/ASSET_LIBRARY"
sys.path.insert(0, REPO); sys.path.insert(0, REPO + "/blender_demo/scripts")
from bot_geometry import nose_dir, describe
from constants import FREQ, OMEGA, V_CENTER

CSV = REPO + "/centerline_blender_FULL.csv"
BOT_SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
RBC_OBJ = "/Users/sid/Downloads/ANLS_Models/07_RBC/model_0.obj"
SIM_DT = 2e-3
HR = 1.2
BOT_SIZE = 2.2e-4          # exaggerated so bots read at whole-vessel scale in the overview cameras
CELL_SPACING = 5.85e-6
CELL_BOX = (1.5e-4, 1.5e-4, 4.0e-4)
CELL_TIME_SCALE = 0.030    # labeled slowdown. Real core blood crosses this box in ~1 ms, which is
                           # a blur; this is fast enough to read as flowing while staying watchable.
HERO_LENS = 55.0

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


# ---------------------------------------------------------------- helpers
def deselect_all():
    for o in bpy.context.view_layer.objects:
        if o.select_get():
            o.select_set(False)


def join_selected(name):
    objs = [o for o in bpy.context.view_layer.objects if o.select_get() and o.type == "MESH"]
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob


def load_asset(path, target, name, rgba, is_obj=False, decimate=None, emit=0.0,
               metal=0.0, rough=0.4, state_ramp=False, only=None, tex=None):
    """only: exact object name to pull from a .blend. Without it we would join EVERY object in the
    file into one mesh (that silently turned the 26um microbot into a 220um blob of the whole scene)."""
    if is_obj:
        bpy.ops.wm.obj_import(filepath=path)          # safe: we are headless, context is valid
    else:
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = [only] if only else list(src.objects)
        for o in [x for x in dst.objects if x]:
            bpy.context.scene.collection.objects.link(o)
        deselect_all()
        for o in [x for x in dst.objects if x and x.type == "MESH"]:
            o.select_set(True)
    ob = join_selected(name)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if decimate:
        m = ob.modifiers.new("dec", "DECIMATE"); m.ratio = decimate
        bpy.ops.object.modifier_apply(modifier="dec")
    ob.data.transform(Matrix.Scale(target / (max(ob.dimensions) or 1), 4)); ob.data.update()
    # MANDATORY: centre geometry on its origin. transform_apply(location=True) bakes the source's
    # world position into the mesh and the rescale multiplies it; an off-origin instance source
    # draws every instance at that offset (the platelet asset was 0.27 m off = 79,000x its size).
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    mat = bpy.data.materials.new(name + "M"); mat.use_nodes = True
    nt = mat.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if state_ramp:
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_type = "INSTANCER"; at.attribute_name = "state"
        rp = nt.nodes.new("ShaderNodeValToRGB")
        # The bot is a POLISHED STEEL DEVICE, so it reads by specular highlights on its helix, not
        # by glowing. Emission was blowing it to a featureless white lozenge. State is now a subtle
        # tint on top of the metal instead of a floodlight.
        rp.color_ramp.elements[0].color = (0.02, 0.10, 0.16, 1)     # transit: whisper of cool
        rp.color_ramp.elements[1].color = (0.16, 0.02, 0.09, 1)     # in capillary: whisper of magenta
        nt.links.new(at.outputs["Fac"], rp.inputs["Fac"])
        nt.links.new(rp.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    elif emit > 0:
        b.inputs["Emission Color"].default_value = rgba
        b.inputs["Emission Strength"].default_value = emit
    if tex:
        wire_pbr(mat, tex)
    ob.data.materials.clear(); ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    ob.location = (0, 0, 0)
    # MEASURED in Blender 5.0: hiding an instance SOURCE does NOT hide its instances (3/3 survive
    # hide_render and hide_viewport). Hiding them keeps the outliner clean and stops View-All from
    # framing an 8.7 m void around parked sources.
    ob.hide_viewport = ob.hide_render = True
    return ob


MODELS = "/Users/sid/Downloads/ANLS_Models"
TEX = {
    # Real downloaded PBR sets. Note the double extension (.jpg.png) - that is how they are on disk.
    "RBC": dict(base=f"{MODELS}/04_BloodClot_Fibrin/RBC_Base_Color.jpg.png",
                rough=f"{MODELS}/04_BloodClot_Fibrin/RBC_Roughness.jpg.png",
                metal=f"{MODELS}/04_BloodClot_Fibrin/RBC_Metallic.jpg.png",
                normal=f"{MODELS}/04_BloodClot_Fibrin/RBC_Normal_OpenGL.jpg.png"),
    "WBC": dict(base=f"{MODELS}/04_BloodClot_Fibrin/Lymphocyte_Base_Color.jpg.png",
                rough=f"{MODELS}/04_BloodClot_Fibrin/Lymphocyte_Roughness.jpg.png",
                metal=f"{MODELS}/04_BloodClot_Fibrin/Lymphocyte_Metallic.jpg.png",
                normal=f"{MODELS}/04_BloodClot_Fibrin/Lymphocyte_Normal_OpenGL.jpg.png"),
    "PLT": dict(base=f"{MODELS}/04_BloodClot_Fibrin/platelets_Base_Color.jpg.png",
                rough=f"{MODELS}/04_BloodClot_Fibrin/platelets_Roughness.jpg.png",
                metal=f"{MODELS}/04_BloodClot_Fibrin/platelets_Metallic.jpg.png",
                normal=f"{MODELS}/04_BloodClot_Fibrin/platelets_Normal_OpenGL.jpg.png"),
}


def wire_pbr(mat, maps):
    """Wire a real PBR map set into the Principled BSDF. Flat colours are what made the cells look
    like plastic; these are Sid's own downloaded maps and the meshes carry UVs."""
    nt = mat.node_tree
    b = nt.nodes.get("Principled BSDF")
    import os
    def img(path, non_color):
        if not os.path.exists(path):
            print(f"[build] MISSING TEXTURE {path}", flush=True)
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        if non_color:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    n = img(maps.get("base"), False)
    if n: nt.links.new(n.outputs["Color"], b.inputs["Base Color"])
    n = img(maps.get("rough"), True)
    if n: nt.links.new(n.outputs["Color"], b.inputs["Roughness"])
    n = img(maps.get("metal"), True)
    if n: nt.links.new(n.outputs["Color"], b.inputs["Metallic"])
    n = img(maps.get("normal"), True)
    if n:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return mat


def centerline():
    cl = np.genfromtxt(CSV, delimiter=",", names=True)
    g = lambda k: np.asarray(cl[k], dtype=np.float64)
    return dict(s=g("s"), x=g("x"), y=g("y"), z=g("z"), r=g("r"),
                nx=g("nx"), ny=g("ny"), nz=g("nz"), bx=g("bx"), by=g("by"), bz=g("bz"))


def frame_at(cl, sv):
    i = int(np.clip(np.searchsorted(cl["s"], sv), 1, len(cl["s"]) - 2))
    C = Vector((cl["x"][i], cl["y"][i], cl["z"][i]))
    N = Vector((cl["nx"][i], cl["ny"][i], cl["nz"][i])).normalized()
    B = Vector((cl["bx"][i], cl["by"][i], cl["bz"][i])).normalized()
    T = N.cross(B)
    return C, float(cl["r"][i]), N, B, (T.normalized() if T.length > 1e-12 else Vector((0, 0, 1)))


def nearest_s(cl, p):
    d = (cl["x"] - p[0]) ** 2 + (cl["y"] - p[1]) ** 2 + (cl["z"] - p[2]) ** 2
    return float(cl["s"][int(np.argmin(d))])


# ---------------------------------------------------------------- captured run
meta = json.load(open(PREFIX + "_meta.json"))
counts = np.fromfile(PREFIX + "_counts.i64", dtype=np.int64)
steps = np.fromfile(PREFIX + "_frames.i64", dtype=np.int64)
xyz_all = np.fromfile(PREFIX + "_xyz.f32", dtype=np.float32).reshape(-1, 3)
st_all = np.fromfile(PREFIX + "_state.f32", dtype=np.float32)
id_all = np.fromfile(PREFIX + "_id.i32", dtype=np.int32)
off = np.concatenate([[0], np.cumsum(counts)]).astype(np.int64)
hi = (len(counts) - 1) if SRC_B < 0 else min(SRC_B, len(counts) - 1)
sel = np.linspace(SRC_A, hi, NF).astype(int)
# The bots reach the tumor and park: after they are all in capillaries their published positions
# stop changing, so baking the whole run spends most of the video on a still image. Bake the window
# that actually moves (spawn -> travel -> arrival -> capillary entry).
print(f"[build] capture: {len(counts)} frames, {meta['sim_time_s']:.0f}s sim, peak {meta['peak_bots']} bots"
      f" -> baking {NF} animation frames from captured {SRC_A}..{hi} "
      f"({(steps[hi]-steps[SRC_A])*SIM_DT:.0f}s of sim time)", flush=True)

cl = centerline()

# Per animation frame gather positions, and derive per-bot heading by matching bot_id to the NEXT
# sampled frame. Heading is the bot's OWN velocity direction, which is what makes it turn correctly.
pts, frs, heads, phases, states = [], [], [], [], []
for k, fi in enumerate(sel):
    a, b = off[fi], off[fi + 1]
    p = xyz_all[a:b]; ids = id_all[a:b]; stt = st_all[a:b]
    nxt = sel[min(k + 1, len(sel) - 1)]
    a2, b2 = off[nxt], off[nxt + 1]
    p2, ids2 = xyz_all[a2:b2], id_all[a2:b2]
    lut = np.full(int(max(ids.max(), ids2.max())) + 1, -1, dtype=np.int64)
    lut[ids2] = np.arange(len(ids2))
    j = lut[ids]
    nxtp = np.where((j >= 0)[:, None], p2[np.clip(j, 0, len(p2) - 1)], p)
    d = nxtp - p
    n = np.linalg.norm(d, axis=1, keepdims=True)
    h = np.where(n > 1e-12, d / np.maximum(n, 1e-12), np.array([1.0, 0.0, 0.0], dtype=np.float32))
    t_sim = float(steps[fi]) * SIM_DT
    pts.append(p); frs.append(np.full(len(p), k + 1, dtype=np.float32))
    heads.append(-h.astype(np.float32))                      # +X -> -heading puts the NOSE first
    phases.append(np.full(len(p), (OMEGA * t_sim) % (2 * math.pi), dtype=np.float32))
    states.append(stt)
PTS = np.concatenate(pts); FRS = np.concatenate(frs); HEAD = np.concatenate(heads)
PHASE = np.concatenate(phases); STATE = np.concatenate(states)
print(f"[build] baked point cloud: {len(PTS)} points ({len(PTS)//NF} bots/frame avg)", flush=True)

# hero = the bot present for the most frames, so the hero camera always has a subject
uniq, cnt = np.unique(id_all, return_counts=True)
HERO_ID = int(uniq[int(np.argmax(cnt))])
hero_track = []
for fi in sel:
    a, b = off[fi], off[fi + 1]
    ids = id_all[a:b]
    w = np.where(ids == HERO_ID)[0]
    hero_track.append(xyz_all[a:b][w[0]] if len(w) else (hero_track[-1] if hero_track else xyz_all[a]))
hero_track = np.array(hero_track, dtype=np.float64)
print(f"[build] hero bot id={HERO_ID}, present in {int(cnt.max())}/{len(counts)} captured frames", flush=True)


# ---------------------------------------------------------------- stage
with bpy.data.libraries.load(LIB + "/ulnar_artery_LOD.blend", link=False) as (s_, d_):
    d_.meshes = [m for m in s_.meshes]
art = bpy.data.objects.new("Artery", [m for m in d_.meshes if m][0])
bpy.context.collection.objects.link(art)
am = bpy.data.materials.new("ArteryM"); am.use_nodes = True
ab = am.node_tree.nodes.get("Principled BSDF")
ab.inputs["Base Color"].default_value = (0.50, 0.07, 0.07, 1)
ab.inputs["Roughness"].default_value = 0.6
am.use_backface_culling = False
art.data.materials.append(am)

w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.075, 0.020, 0.020, 1)  # warm bounce
sc.world = w
for rot, e, col in (((0.7, 0.2, 0.4), 3.6, (1.0, 0.94, 0.88)),      # warm key
                    ((-0.6, -0.3, 1.1), 1.5, (0.86, 0.90, 1.0)),     # cool fill
                    ((0.2, 1.0, 0.5), 1.1, (1.0, 0.86, 0.80))):      # warm rim
    l = bpy.data.lights.new("Fill", "SUN"); l.energy = e; l.color = col
    l.angle = 0.35                                                    # soft shadows, not clinical
    o = bpy.data.objects.new("Fill", l); o.rotation_euler = rot
    bpy.context.collection.objects.link(o)

# WIDE VIEWS USE A MARKER, NOT A SCALE MODEL. At whole-vessel framing one pixel is ~200um, so a
# real 26um bot is far smaller than a pixel; drawing 800 full-res 128k-face bots there costs 102M
# faces (16.7 s/frame measured) and still shows nothing. A glowing marker is honest (it is labelled
# a marker, not the bot) and cheap. The close views use the real microbot at TRUE 26um.
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=BOT_SIZE, location=(5, 5, 5))
botsrc = bpy.context.view_layer.objects.active; botsrc.name = "MarkerSrc"
_mm = bpy.data.materials.new("MarkerM"); _mm.use_nodes = True
_nt = _mm.node_tree; _b = _nt.nodes.get("Principled BSDF")
_at = _nt.nodes.new("ShaderNodeAttribute"); _at.attribute_type = "INSTANCER"; _at.attribute_name = "state"
_rp = _nt.nodes.new("ShaderNodeValToRGB")
_rp.color_ramp.elements[0].color = (0.18, 0.88, 1.0, 1)
_rp.color_ramp.elements[1].color = (1.0, 0.32, 0.08, 1)
_nt.links.new(_at.outputs["Fac"], _rp.inputs["Fac"])
_nt.links.new(_rp.outputs["Color"], _b.inputs["Emission Color"])
_nt.links.new(_rp.outputs["Color"], _b.inputs["Base Color"])
_b.inputs["Emission Strength"].default_value = 2.0   # AgX washes anything brighter to pure white
botsrc.data.materials.clear(); botsrc.data.materials.append(_mm)
bpy.ops.object.shade_smooth()
botsrc.location = (0, 0, 0)
botsrc.hide_viewport = botsrc.hide_render = True

herosrc = load_asset(BOT_SRC, 26e-6, "MicrobotHeroSrc", (0.90, 0.92, 0.95, 1),
                     metal=1.0, rough=0.14, emit=0.12, state_ramp=True, only="Microbot_Asy")
print(f"[build] hero bot {describe(herosrc)}", flush=True)
rbc = load_asset(RBC_OBJ, 8e-6, "RBCsrc", (0.72, 0.11, 0.09, 1), is_obj=True, tex=TEX["RBC"])   # FULL 15,600 polys
wbc = load_asset(LIB + "/lymphocyte.blend", 12e-6, "WBCsrc", (0.93, 0.95, 1.0, 1), tex=TEX["WBC"])   # FULL res
# NO texture on the platelet: its 48-poly template carries no usable UVs, so the real map projects
# as black/white speckle and they render as golf balls. A clean material beats a broken texture.
plt = load_asset(LIB + "/platelet.blend", 4e-6, "PLTsrc", (0.94, 0.72, 0.34, 1), rough=0.35, metal=0.0)


# ---------------------------------------------------------------- baked swarm
def build_swarm(name, src, scale_note):
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.from_pydata([tuple(p) for p in PTS], [], [])
    for nm, tp, data in (("fr", "FLOAT", FRS), ("phase", "FLOAT", PHASE), ("state", "FLOAT", STATE)):
        me.attributes.new(nm, tp, "POINT")
        me.attributes[nm].data.foreach_set("value", data.ravel())
    me.attributes.new("head", "FLOAT_VECTOR", "POINT")
    me.attributes["head"].data.foreach_set("vector", HEAD.ravel())

    ng = bpy.data.node_groups.new(name + "GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    # keep only the points belonging to the CURRENT frame -> this is the whole animation
    tnode = ng.nodes.new("GeometryNodeInputSceneTime")
    fr_at = ng.nodes.new("GeometryNodeInputNamedAttribute"); fr_at.data_type = "FLOAT"
    fr_at.inputs["Name"].default_value = "fr"
    cmp = ng.nodes.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "NOT_EQUAL"
    cmp.inputs["Epsilon"].default_value = 0.25
    ng.links.new(fr_at.outputs["Attribute"], cmp.inputs[0])
    ng.links.new(tnode.outputs["Frame"], cmp.inputs[1])
    dele = ng.nodes.new("GeometryNodeDeleteGeometry"); dele.domain = "POINT"
    ng.links.new(gi.outputs["Geometry"], dele.inputs["Geometry"])
    ng.links.new(cmp.outputs["Result"], dele.inputs["Selection"])

    iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
    if "As Instance" in [i.name for i in oi.inputs]:
        oi.inputs["As Instance"].default_value = True
    hd = ng.nodes.new("GeometryNodeInputNamedAttribute"); hd.data_type = "FLOAT_VECTOR"
    hd.inputs["Name"].default_value = "head"
    al = ng.nodes.new("FunctionNodeAlignEulerToVector"); al.axis = "X"
    ng.links.new(hd.outputs["Attribute"], al.inputs["Vector"])
    ng.links.new(dele.outputs["Geometry"], iop.inputs["Points"])
    ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(al.outputs["Rotation"], iop.inputs["Rotation"])

    st_at = ng.nodes.new("GeometryNodeInputNamedAttribute"); st_at.data_type = "FLOAT"
    st_at.inputs["Name"].default_value = "state"
    sto = ng.nodes.new("GeometryNodeStoreNamedAttribute"); sto.data_type = "FLOAT"; sto.domain = "INSTANCE"
    sto.inputs["Name"].default_value = "state"
    ng.links.new(iop.outputs["Instances"], sto.inputs["Geometry"])
    ng.links.new(st_at.outputs["Attribute"], sto.inputs["Value"])

    # CORKSCREW: spin each instance about its own local +X (its nose axis) by its baked phase
    ph = ng.nodes.new("GeometryNodeInputNamedAttribute"); ph.data_type = "FLOAT"
    ph.inputs["Name"].default_value = "phase"
    cxyz = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(ph.outputs["Attribute"], cxyz.inputs["X"])
    rot = ng.nodes.new("GeometryNodeRotateInstances")
    rot.inputs["Local Space"].default_value = True
    ng.links.new(sto.outputs["Geometry"], rot.inputs["Instances"])
    ng.links.new(cxyz.outputs["Vector"], rot.inputs["Rotation"])
    ng.links.new(rot.outputs["Instances"], go.inputs["Geometry"])
    ob.modifiers.new(name + "GN", "NODES").node_group = ng
    print(f"[build] swarm '{name}' baked ({scale_note})", flush=True)
    return ob


swarm = build_swarm("Swarm", botsrc, f"MARKERS {BOT_SIZE*1e6:.0f}um for the wide views (cam 1 and 4)")
swarm_hero = build_swarm("SwarmTrueScale", herosrc, "real microbot at TRUE 26um (cam 2 and 3)")
swarm_hero.hide_render = swarm_hero.hide_viewport = True


# ---------------------------------------------------------------- blood, procedural
anchor = bpy.data.objects.new("HeroAnchor", None)
anchor.empty_display_size = 3e-5
bpy.context.collection.objects.link(anchor)
for k in range(NF):
    anchor.location = Vector(tuple(hero_track[k]))
    anchor.keyframe_insert("location", frame=k + 1)
if anchor.animation_data and anchor.animation_data.action:
    pass  # interpolation left default (bezier) -> smooth follow

rng = np.random.default_rng(11)
nx = max(1, int(CELL_BOX[0] / CELL_SPACING)); ny = max(1, int(CELL_BOX[1] / CELL_SPACING))
nz = max(1, int(CELL_BOX[2] / CELL_SPACING))
gx = (np.arange(nx) - (nx - 1) / 2) * CELL_SPACING
gy = (np.arange(ny) - (ny - 1) / 2) * CELL_SPACING
gz = (np.arange(nz) - (nz - 1) / 2) * CELL_SPACING
P = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1).reshape(-1, 3)
P += rng.uniform(-0.3, 0.3, P.shape) * CELL_SPACING
# Push the field downstream: span [-0.18L, +0.82L] instead of [-0.5L, +0.5L] so the near face sits
# well beyond the lens and the hero bot is not occluded by giant foreground cells.
# The hero camera views the bot BROADSIDE (across the flow), because looking ALONG the flow shows a
# 26um bot end-on as a 3um dot. So the field is shifted off the camera along N (local x), and the
# flow axis (local z) stays symmetric so cells stream across the frame.
BOX_SHIFT = 0.34 * CELL_BOX[0]
P[:, 0] += BOX_SHIFT

# radial fraction of each cell, measured at the hero's own position in the vessel
# Sample the blood composition where the bot ends up doing its work (wall-adherent at the tumor),
# not mid-travel: composition is a function of radial position, and the wall layer is the
# interesting one (platelet-rich, RBC-depleted).
s_hero = nearest_s(cl, hero_track[-1])
C0, R0, N0, B0, T0 = frame_at(cl, s_hero)
rel = np.array(hero_track[-1]) - np.array(C0)
u0 = float(np.dot(rel, np.array(N0))); v0 = float(np.dot(rel, np.array(B0)))
rf = np.sqrt((P[:, 0] + u0) ** 2 + (P[:, 1] + v0) ** 2) / max(R0, 1e-9)
# Bulk blood is RBC:WBC:PLT = 714:1:36. Margination enriches platelets and WBCs at the wall, but
# WBCs stay rare because they start 36x rarer than platelets.
wallness = np.clip((rf - 0.80) / 0.20, 0, 1)
p_plt = 0.02 + 0.33 * wallness
p_wbc = 0.0013 + 0.020 * wallness
roll = rng.uniform(0, 1, len(rf))
ctype = np.zeros(len(rf), dtype=np.int8)
ctype[roll < p_plt] = 2
ctype[(roll >= p_plt) & (roll < p_plt + p_wbc)] = 1
drop = (ctype == 0) & (rf > 0.88) & (rng.uniform(0, 1, len(rf)) < 0.70)   # cell-free layer: a depletion
# CLEARANCE TUNNEL in front of the hero bot. The bot sits at local (0,0,0) and the camera looks
# down -Z at it; without this, cells between lens and bot bury it completely. A swimming 26um bot
# does displace the cells immediately around it, so a small clearance is physical, but the length
# of the tunnel toward the camera is a labelled viewing device, not a claim about the flow.
R_TUNNEL, Z_TUNNEL = 20e-6, 18e-6
tunnel = (np.sqrt(P[:, 1] ** 2 + P[:, 2] ** 2) < R_TUNNEL) & (P[:, 0] < Z_TUNNEL)
drop = drop | tunnel
keep = (~drop) & (rf <= 1.0)
vz = V_CENTER * (1.0 - np.clip(rf, 0, 1) ** 2)      # Poiseuille speed at each cell's own radius
print(f"[build] blood @ rf={math.sqrt(u0*u0+v0*v0)/R0:.2f}: "
      f"{int(((ctype==0)&keep).sum())}R / {int(((ctype==1)&keep).sum())}W / "
      f"{int(((ctype==2)&keep).sum())}P of {int(keep.sum())} kept", flush=True)

# rotate the local box into the vessel frame so 'along the box' really is 'along the flow'
Mrot = np.stack([np.array(N0), np.array(B0), np.array(T0)], axis=1)


def build_blood(key, src, code):
    m = keep & (ctype == code)
    local = P[m] @ Mrot.T
    me = bpy.data.meshes.new(key + "cloud")
    ob = bpy.data.objects.new(key + "cloud", me)
    bpy.context.collection.objects.link(ob)
    me.from_pydata([tuple(p) for p in local], [], [])
    me.attributes.new("vz", "FLOAT", "POINT")
    me.attributes["vz"].data.foreach_set("value", vz[m].astype(np.float32).ravel())
    ob.parent = anchor                              # the whole field rides with the hero bot

    ng = bpy.data.node_groups.new(key + "GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    # PROCEDURAL ADVECTION: displace along the flow axis by v*t, wrapped inside the box. Driven by
    # Scene Time, so the blood flows on playback with no script running.
    tnode = ng.nodes.new("GeometryNodeInputSceneTime")
    vza = ng.nodes.new("GeometryNodeInputNamedAttribute"); vza.data_type = "FLOAT"
    vza.inputs["Name"].default_value = "vz"
    mul = ng.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    ng.links.new(tnode.outputs["Seconds"], mul.inputs[0])
    ng.links.new(vza.outputs["Attribute"], mul.inputs[1])
    scale = ng.nodes.new("ShaderNodeMath"); scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = CELL_TIME_SCALE
    ng.links.new(mul.outputs["Value"], scale.inputs[0])
    off_v = ng.nodes.new("ShaderNodeCombineXYZ")
    # flow direction in the object's local space is +Z after the Mrot rotation above
    ng.links.new(scale.outputs["Value"], off_v.inputs["Z"])
    pos = ng.nodes.new("GeometryNodeInputPosition")
    add = ng.nodes.new("ShaderNodeVectorMath"); add.operation = "ADD"
    ng.links.new(pos.outputs["Position"], add.inputs[0])
    ng.links.new(off_v.outputs["Vector"], add.inputs[1])
    sep = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(add.outputs["Vector"], sep.inputs["Vector"])
    wrapz = ng.nodes.new("ShaderNodeMath"); wrapz.operation = "WRAP"
    wrapz.inputs[1].default_value = CELL_BOX[2] / 2.0
    wrapz.inputs[2].default_value = -CELL_BOX[2] / 2.0
    ng.links.new(sep.outputs["Z"], wrapz.inputs[0])
    comb = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(sep.outputs["X"], comb.inputs["X"])
    ng.links.new(sep.outputs["Y"], comb.inputs["Y"])
    ng.links.new(wrapz.outputs["Value"], comb.inputs["Z"])
    setp = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(gi.outputs["Geometry"], setp.inputs["Geometry"])
    ng.links.new(comb.outputs["Vector"], setp.inputs["Position"])

    iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
    if "As Instance" in [i.name for i in oi.inputs]:
        oi.inputs["As Instance"].default_value = True
    rv = ng.nodes.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"
    rv.inputs["Min"].default_value = (0, 0, 0)
    rv.inputs["Max"].default_value = (6.2832, 6.2832, 6.2832)
    ng.links.new(setp.outputs["Geometry"], iop.inputs["Points"])
    ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(rv.outputs["Value"], iop.inputs["Rotation"])
    ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
    ob.modifiers.new(key + "GN", "NODES").node_group = ng
    ob.hide_render = ob.hide_viewport = True        # hero view only; enabled by the camera switcher
    return ob


blood = {k: build_blood(k, s, c) for k, s, c in (("RBC", rbc, 0), ("WBC", wbc, 1), ("PLT", plt, 2))}


# ---------------------------------------------------------------- cameras (keyframed)
cams = {}
for idx, nm in ((1, "Cam1_Overview"), (2, "Cam2_InLumenFollow"), (3, "Cam3_HeroFollow"), (4, "Cam4_TopDownMap")):
    cd = bpy.data.cameras.new(nm)
    cam = bpy.data.objects.new(nm, cd)
    bpy.context.collection.objects.link(cam)
    cd.clip_start, cd.clip_end = 1e-6, 100.0
    cams[idx] = cam

allp = PTS
mid = allp.mean(axis=0)
cams[1].data.lens = 35
cams[1].location = Vector((mid[0] + 0.115, mid[1] - 0.145, mid[2] + 0.085))
tgt = bpy.data.objects.new("CamTarget", None); tgt.location = Vector(tuple(mid))
bpy.context.collection.objects.link(tgt)
c = cams[1].constraints.new("TRACK_TO"); c.target = tgt
c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
cams[4].data.type = "ORTHO"; cams[4].data.ortho_scale = 0.26

HERO_BACK = 9.0e-5   # broadside: 26um bot spans ~45% of frame; 8um RBC ~14% (Sid's reference scale)
for k in range(NF):
    hp = Vector(tuple(hero_track[k]))
    nxt = Vector(tuple(hero_track[min(k + 1, NF - 1)]))
    dirv = (nxt - hp)
    dirv = dirv.normalized() if dirv.length > 1e-12 else Vector((1, 0, 0))
    up = Vector((0, 0, 1))
    side = dirv.cross(up)
    side = side.normalized() if side.length > 1e-9 else Vector((0, 1, 0))
    # in-lumen follow: behind and beside the bolus
    a, b = off[sel[k]], off[sel[k] + 1]
    ctr = Vector(tuple(xyz_all[a:b].mean(axis=0)))
    cams[2].location = ctr - dirv * 6.0e-4 + side * 2.0e-4
    cams[2].rotation_euler = (ctr - cams[2].location).to_track_quat("-Z", "Y").to_euler()
    cams[2].keyframe_insert("location", frame=k + 1); cams[2].keyframe_insert("rotation_euler", frame=k + 1)
    # hero: stand off along the VESSEL tangent so we are never inside the blood box
    _, _, Nv, Bv, Tv = frame_at(cl, nearest_s(cl, np.array(hp)))
    cams[3].data.lens = HERO_LENS
    cams[3].location = hp - Nv * HERO_BACK + Bv * (CELL_BOX[1] * 0.10) + Tv * (CELL_BOX[2] * 0.05)
    cams[3].rotation_euler = (hp - cams[3].location).to_track_quat("-Z", "Y").to_euler()
    cams[3].keyframe_insert("location", frame=k + 1); cams[3].keyframe_insert("rotation_euler", frame=k + 1)
    cams[4].location = Vector((ctr.x, ctr.y, ctr.z + 0.30))
    cams[4].rotation_euler = (0, 0, 0)
    cams[4].keyframe_insert("location", frame=k + 1)

sc.camera = cams[1]
sc.frame_start, sc.frame_end = 1, NF
sc.render.fps = 30
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try:
        sc.render.engine = e; break
    except TypeError:
        continue
sc.view_settings.view_transform = "Standard"      # AgX turned the emissive swarm into a white blob
for scr in bpy.data.screens:
    for ar in scr.areas:
        if ar.type == "VIEW_3D":
            for sp in ar.spaces:
                if sp.type == "VIEW_3D":
                    sp.clip_start, sp.clip_end = 1e-6, 100.0
                    # MEASURED: "RENDERED" does NOT survive a headless save (reloads as SOLID).
                    # "MATERIAL" does, and with scene world+lights it looks the same here.
                    sp.shading.type = "MATERIAL"
                    sp.shading.use_scene_world = True
                    sp.shading.use_scene_lights = True
                    sp.overlay.show_floor = False          # a 1 m grid dwarfs a 0.23 m artery
                    sp.overlay.show_axis_x = sp.overlay.show_axis_y = False
                    sp.overlay.show_extras = False
                    sp.show_gizmo = False
                    if sp.region_3d is not None:
                        sp.region_3d.view_perspective = "CAMERA"

# a text datablock so the .blend documents itself inside Blender
txt = bpy.data.texts.new("ANLS_README")
txt.write(
    "ANLS PHASE 1 - full baked scene\n"
    "===============================\n"
    f"Real simulation run: {meta['sim_time_s']:.0f}s sim time, peak {meta['peak_bots']} bots,\n"
    f"baked into {NF} animation frames. Press SPACEBAR to play. No scripts need to run.\n\n"
    "CAMERAS (View > Cameras, or select the camera and Ctrl+Numpad0):\n"
    "  Cam1_Overview        whole vessel; bots exaggerated so they read at that scale\n"
    "  Cam2_InLumenFollow   inside the lumen, riding with the swarm\n"
    "  Cam3_HeroFollow      ONE bot at TRUE 26um in true-density marginated blood\n"
    "  Cam4_TopDownMap      orthographic map, every bot a marker\n\n"
    "For Cam3 also: unhide RBCcloud / WBCcloud / PLTcloud and SwarmTrueScale, hide Swarm+Artery.\n"
    "The 'anls_view.py' text block does that for you: open it and press 'Run Script'.\n\n"
    "HONEST NOTES\n"
    "  - Blood is true 5.85um spacing but only in a box that rides with the hero bot; the full\n"
    "    lumen holds ~28M RBC per mm and cannot be meshed. The sim owns the real counts.\n"
    "  - Cell motion is slowed (CELL_TIME_SCALE) because core blood crosses the visible box in\n"
    "    about a millisecond. Bot positions are real simulation output, not slowed.\n"
    f"  - Corkscrew spin is the true {FREQ:.0f} Hz; at this capture rate it aliases between frames.\n"
)

view = bpy.data.texts.new("anls_view.py")
view.write(
    "import bpy\n"
    "def anls_cam(n):\n"
    "    S = bpy.context.scene\n"
    "    names = {1:'Cam1_Overview',2:'Cam2_InLumenFollow',3:'Cam3_HeroFollow',4:'Cam4_TopDownMap'}\n"
    "    S.camera = bpy.data.objects[names[n]]\n"
    "    hero = (n == 3)\n"
    "    close = n in (2, 3)          # close views use the REAL 26um microbot\n"
    "    for k in ('RBCcloud','WBCcloud','PLTcloud'):\n"
    "        o = bpy.data.objects[k]; o.hide_viewport = o.hide_render = not hero\n"
    "    for k, on in (('Swarm', not close), ('SwarmTrueScale', close), ('Artery', True)):\n"
    "        o = bpy.data.objects[k]; o.hide_viewport = o.hide_render = not on\n"
    "    for a in bpy.context.screen.areas:\n"
    "        if a.type == 'VIEW_3D':\n"
    "            a.spaces[0].region_3d.view_perspective = 'CAMERA'\n"
    "            a.spaces[0].shading.type = 'RENDERED'\n"
    "    print('ANLS camera ->', names[n])\n"
    "\n"
    "anls_cam(1)   # change to 2, 3 or 4 and press Run Script again\n"
)

bpy.ops.wm.save_as_mainfile(filepath=OUTB)
print(f"[build] SAVED {OUTB}", flush=True)
print(f"[build] objects: {[o.name for o in bpy.data.objects]}", flush=True)
