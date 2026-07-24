"""ANLS LIVE DEMO (FULL) — sim streamed into Blender with corkscrew spin, real blood, 4 cameras.

  sim (run_swarm_fast, stream_port) --ZeroMQ--> this script --> Blender viewport, live.

What this adds over live_demo.py / live_demo_simple.py:
  1. CORKSCREW SPIN. Bots align their nose to their own velocity (heading by bot_id) AND spin about
     that axis at the real FREQ=25 Hz (constants.py), via GN RotateInstances in LOCAL space. The
     rotation math stays vectorized in Geometry Nodes, so it holds at high N.
  2. REAL BLOOD. A marginated cell field rides with the camera: RBCs fill the core with a partial
     cell-free layer at the wall, WBCs and platelets marginate INTO that layer, and every cell
     advects on the Poiseuille profile at its own radius. Cell type is chosen from each cell's
     actual radial fraction, so margination is a property of position, not a paint job.
  3. FOUR CAMERAS: overview / in-lumen follow / hero-follow / top-down map. Switch with the number
     keys 1-4 in the viewport, or call anls_cam(n) from Blender's Python console.
  4. Bots stay 1:1 with the backend by bot_id; in_cap drives colour (cyan transit -> orange in cap).

HONEST SCALE + TIME NOTES (these are labeled visualization choices, not physics):
  * Blood at TRUE 5.85um spacing is only renderable in a small box near the camera. The full lumen
    holds ~28M RBC per mm, which cannot be meshed. Beyond the box the lumen is the wall material.
    The sim owns the real counts; only the picture aggregates.
  * Core blood moves ~0.25 m/s and crosses the visible box in about a millisecond, so cell motion
    is slowed by CELL_TIME_SCALE for legibility. Bot positions are always live sim data.
  * The 25 Hz spin is computed from true sim time. At the default stream_every=25 (50 ms per frame)
    a 25 Hz spin advances 1.25 turns between frames, so it aliases. For a smooth corkscrew in
    close-ups run the sim with stream_every=2.

Run:   blender --python live_demo_full.py -- [port] [--cam N] [--bots-true-scale]
Then:  run the sim with SimConfig(stream_port=<port>)
Test:  blender -b --python live_demo_full.py -- --selftest
"""
import bpy, sys, math, numpy as np
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def _flag(name, default=None, cast=str):
    return cast(ARGS[ARGS.index(name) + 1]) if name in ARGS else default
PORT = int(ARGS[0]) if ARGS and ARGS[0].isdigit() else 5556
SELFTEST = "--selftest" in ARGS
START_CAM = _flag("--cam", 2, int)
TRUE_SCALE = "--bots-true-scale" in ARGS

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
LIB = REPO + "/blender_demo/ASSET_LIBRARY"
sys.path.insert(0, REPO)
sys.path.insert(0, REPO + "/blender_demo/scripts")
sys.path.insert(0, REPO + "/blender_demo/deps")
from bot_geometry import nose_dir, describe
from constants import FREQ, OMEGA, V_CENTER

CSV = REPO + "/centerline_blender_FULL.csv"
BOT_SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
RBC_OBJ = "/Users/sid/Downloads/ANLS_Models/07_RBC/model_0.obj"

BOT_TRUE = 26e-6            # real microbot length
BOT_OVERVIEW = 3.0e-4       # exaggerated so bots read at whole-vessel scale
SIM_DT = 2e-3               # sim timestep (constants) -> sim time = frame_idx * SIM_DT
HR = 1.2                    # heart rate, Hz (pulsatile envelope)

# blood field budget (LOD): true 5.85um spacing inside a small box that rides with the camera
CELL_SPACING = 5.85e-6
CELL_BOX = (1.5e-4, 1.5e-4, 4.0e-4)   # (across N, across B, along flow T), sized to fill the hero frame
CELL_TIME_SCALE = 0.002               # labeled slowdown for cell advection (see header)
CAM_BACK, CAM_LIFT = 4.0e-4, 1.2e-4   # in-lumen bolus-follow offsets
# Hero distance is derived, not guessed: with a 55mm lens on a 36mm sensor the frustum width is
# 2*D*tan(atan(18/55)) = 0.655*D, so D = box_width/0.655 puts the blood box exactly across the frame.
HERO_LENS = 55.0
HERO_BACK = CELL_BOX[0] / (2.0 * (18.0 / HERO_LENS))

S = {}      # scene handles


# ------------------------------------------------------------------ centerline
def load_centerline():
    cl = np.genfromtxt(CSV, delimiter=",", names=True)
    g = lambda k: np.asarray(cl[k], dtype=np.float64)
    return dict(s=g("s"), x=g("x"), y=g("y"), z=g("z"), r=g("r"),
                nx=g("nx"), ny=g("ny"), nz=g("nz"), bx=g("bx"), by=g("by"), bz=g("bz"))


def frame_at(cl, s_val):
    """Local vessel frame at arc-length s: centre C, radius R, normal N, binormal B, tangent T."""
    i = int(np.clip(np.searchsorted(cl["s"], s_val), 1, len(cl["s"]) - 2))
    C = Vector((cl["x"][i], cl["y"][i], cl["z"][i]))
    N = Vector((cl["nx"][i], cl["ny"][i], cl["nz"][i])).normalized()
    B = Vector((cl["bx"][i], cl["by"][i], cl["bz"][i])).normalized()
    T = N.cross(B)
    T = T.normalized() if T.length > 1e-12 else Vector((0, 0, 1))
    return C, float(cl["r"][i]), N, B, T


def nearest_s(cl, p):
    d = (cl["x"] - p[0]) ** 2 + (cl["y"] - p[1]) ** 2 + (cl["z"] - p[2]) ** 2
    return float(cl["s"][int(np.argmin(d))])


# ------------------------------------------------------------------ assets
def _join_selected(name):
    objs = [o for o in bpy.context.view_layer.objects if o.select_get() and o.type == "MESH"]
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob


def _deselect_all():
    # context.selected_objects does not exist at GUI --python startup; view_layer always does.
    for o in bpy.context.view_layer.objects:
        if o.select_get():
            o.select_set(False)


def load_mesh_asset(path, target_size, name, rgba, is_obj=False, decimate=None,
                    emit=0.0, metal=0.0, rough=0.4):
    if is_obj:
        bpy.ops.wm.obj_import(filepath=path)
    else:
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = list(src.objects)
        for o in [x for x in dst.objects if x]:
            bpy.context.scene.collection.objects.link(o)
        _deselect_all()
        for o in [x for x in dst.objects if x and x.type == "MESH"]:
            o.select_set(True)
    ob = _join_selected(name)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if decimate:
        m = ob.modifiers.new("dec", "DECIMATE"); m.ratio = decimate
        bpy.ops.object.modifier_apply(modifier="dec")
    ob.data.transform(Matrix.Scale(target_size / (max(ob.dimensions) or 1), 4)); ob.data.update()
    # CENTRE THE GEOMETRY ON ITS ORIGIN. transform_apply(location=True) bakes the source object's
    # world position into the mesh, and the scale above multiplies that offset. An instance source
    # whose geometry is off its origin draws every instance at that offset, i.e. off-screen.
    # Measured before this fix: the platelet asset sat 0.27 m from its origin (79,000x its own 4um
    # size), so all 10,980 platelets rendered a quarter-metre away and looked like they were missing.
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    mat = bpy.data.materials.new(name + "M"); mat.use_nodes = True
    b = mat.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit > 0:
        b.inputs["Emission Color"].default_value = rgba
        b.inputs["Emission Strength"].default_value = emit
    ob.data.materials.clear(); ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    ob.location = (5, 5, 5)                      # park sources far outside the vessel
    ob.hide_render = ob.hide_viewport = False    # a hidden source hides its instances
    return ob


def build_stage(cl):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    with bpy.data.libraries.load(LIB + "/ulnar_artery_LOD.blend", link=False) as (src, dst):
        dst.meshes = [m for m in src.meshes]
    art = bpy.data.objects.new("Artery", [m for m in dst.meshes if m][0])
    bpy.context.collection.objects.link(art)
    am = bpy.data.materials.new("ArteryM"); am.use_nodes = True
    ab = am.node_tree.nodes.get("Principled BSDF")
    ab.inputs["Base Color"].default_value = (0.45, 0.06, 0.06, 1)
    ab.inputs["Roughness"].default_value = 0.62
    am.use_backface_culling = False    # the in-lumen cameras look at the INNER surface
    art.data.materials.append(am)
    S["artery"] = art

    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.030, 0.008, 0.008, 1)
    sc.world = w
    for rot, e in (((0.7, 0.2, 0.4), 3.0), ((-0.6, -0.3, 1.1), 1.8), ((0.2, 1.0, 0.5), 1.2)):
        l = bpy.data.lights.new("Fill", "SUN"); l.energy = e
        o = bpy.data.objects.new("Fill", l); o.rotation_euler = rot
        bpy.context.collection.objects.link(o)
    hd = bpy.data.lights.new("Head", "POINT"); hd.energy = 1.2e-3; hd.shadow_soft_size = 5e-5
    S["head_lamp"] = bpy.data.objects.new("Head", hd)
    bpy.context.collection.objects.link(S["head_lamp"])

    for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = e
            break
        except TypeError:
            continue
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    return art


def build_bot_source():
    with bpy.data.libraries.load(BOT_SRC, link=False) as (src, dst):
        dst.objects = ["Microbot_Asy"]
    mb = [o for o in dst.objects if o][0]
    bpy.context.collection.objects.link(mb)
    _deselect_all(); mb.select_set(True)
    mb = _join_selected("MicrobotSrc")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    size = BOT_TRUE if TRUE_SCALE else BOT_OVERVIEW
    mb.data.transform(Matrix.Scale(size / (max(mb.dimensions) or 1), 4)); mb.data.update()
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")

    m = bpy.data.materials.new("BotM"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.60, 0.70, 0.86, 1)
    b.inputs["Metallic"].default_value = 0.72
    b.inputs["Roughness"].default_value = 0.28
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = "INSTANCER"; a.attribute_name = "state"
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.18, 0.88, 1.0, 1)     # transit
    r.color_ramp.elements[1].color = (1.0, 0.34, 0.10, 1)     # in a capillary
    nt.links.new(a.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 6.5 if TRUE_SCALE else 9.0
    mb.data.materials.clear(); mb.data.materials.append(m)
    mb.location = (5, 5, 5); mb.hide_render = mb.hide_viewport = False
    print(f"[full] bot: {describe(mb)} | render size "
          f"{(BOT_TRUE if TRUE_SCALE else BOT_OVERVIEW)*1e6:.0f}um "
          f"({'TRUE scale' if TRUE_SCALE else 'exaggerated for vessel-scale views'})", flush=True)
    return mb


def build_marker_source():
    """Bright emissive blob: at whole-vessel scale a real bot is sub-pixel, so the map view needs
    a marker. This is a readability device, not the bot."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=6.0e-4, location=(5, 5, 5))
    ob = bpy.context.view_layer.objects.active; ob.name = "MarkerSrc"
    m = bpy.data.materials.new("MarkerM"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = "INSTANCER"; a.attribute_name = "state"
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.18, 0.90, 1.0, 1)
    r.color_ramp.elements[1].color = (1.0, 0.34, 0.10, 1)
    nt.links.new(a.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], b.inputs["Emission Color"])
    nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Emission Strength"].default_value = 6.0   # readable without blowing out to white
    ob.data.materials.clear(); ob.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    ob.hide_render = ob.hide_viewport = False
    return ob


# ------------------------------------------------------------------ swarm GN
def build_swarm(botsrc, markersrc):
    """Points -> instances. Nose aligns to per-bot heading; RotateInstances spins each bot about
    its OWN axis (Local Space) by its per-bot corkscrew phase."""
    me = bpy.data.meshes.new("SwarmPts")
    ob = bpy.data.objects.new("SwarmPts", me)
    bpy.context.collection.objects.link(ob)
    for nm, tp in (("head", "FLOAT_VECTOR"), ("state", "FLOAT"), ("phase", "FLOAT")):
        me.attributes.new(nm, tp, "POINT")

    def tree(name, src, spin):
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
        iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
        oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
        if "As Instance" in [i.name for i in oi.inputs]:
            oi.inputs["As Instance"].default_value = True
        head = ng.nodes.new("GeometryNodeInputNamedAttribute"); head.data_type = "FLOAT_VECTOR"
        head.inputs["Name"].default_value = "head"
        align = ng.nodes.new("FunctionNodeAlignEulerToVector"); align.axis = "X"
        ng.links.new(head.outputs["Attribute"], align.inputs["Vector"])
        ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"])
        ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
        ng.links.new(align.outputs["Rotation"], iop.inputs["Rotation"])

        geo = iop.outputs["Instances"]
        # carry state onto instances so the shader's INSTANCER attribute can read it
        st_in = ng.nodes.new("GeometryNodeInputNamedAttribute"); st_in.data_type = "FLOAT"
        st_in.inputs["Name"].default_value = "state"
        st_store = ng.nodes.new("GeometryNodeStoreNamedAttribute")
        st_store.data_type = "FLOAT"; st_store.domain = "INSTANCE"
        st_store.inputs["Name"].default_value = "state"
        ng.links.new(geo, st_store.inputs["Geometry"])
        ng.links.new(st_in.outputs["Attribute"], st_store.inputs["Value"])
        geo = st_store.outputs["Geometry"]

        if spin:
            # CORKSCREW: rotate each instance about its own local +X (= its nose axis after align)
            ph = ng.nodes.new("GeometryNodeInputNamedAttribute"); ph.data_type = "FLOAT"
            ph.inputs["Name"].default_value = "phase"
            cxyz = ng.nodes.new("ShaderNodeCombineXYZ")
            ng.links.new(ph.outputs["Attribute"], cxyz.inputs["X"])
            rot = ng.nodes.new("GeometryNodeRotateInstances")
            rot.inputs["Local Space"].default_value = True
            ng.links.new(geo, rot.inputs["Instances"])
            ng.links.new(cxyz.outputs["Vector"], rot.inputs["Rotation"])
            geo = rot.outputs["Instances"]

        ng.links.new(geo, go.inputs["Geometry"])
        mod = ob.modifiers.new(name, "NODES"); mod.node_group = ng
        return mod

    S["mod_bots"] = tree("BotsGN", botsrc, spin=True)
    S["mod_marks"] = tree("MarksGN", markersrc, spin=False)
    S["mod_marks"].show_viewport = S["mod_marks"].show_render = False   # map view only
    S["swarm_obj"], S["swarm_mesh"] = ob, me
    return ob, me


# ------------------------------------------------------------------ blood field
def build_blood(cl):
    """Marginated cells packed at true spacing in a box that rides with the camera.

    Type comes from each cell's actual radial fraction rf: RBCs fill the core and are partly
    cleared from the wall layer (Fahraeus-Lindqvist, a depletion not a vacuum, so some RBCs do sit
    at the wall); WBCs and platelets marginate INTO that layer (Aarts 1988, Firrell & Lipowsky 1989).
    """
    rbc = load_mesh_asset(RBC_OBJ, 8e-6, "RBCsrc", (0.72, 0.11, 0.09, 1), is_obj=True, decimate=0.05)
    wbc = load_mesh_asset(LIB + "/lymphocyte.blend", 12e-6, "WBCsrc", (0.93, 0.95, 1.0, 1), emit=0.25)
    plt = load_mesh_asset(LIB + "/platelet.blend", 4e-6, "PLTsrc", (1.0, 0.66, 0.06, 1), emit=0.5)

    rng = np.random.default_rng(11)
    nx = max(1, int(CELL_BOX[0] / CELL_SPACING))
    ny = max(1, int(CELL_BOX[1] / CELL_SPACING))
    nz = max(1, int(CELL_BOX[2] / CELL_SPACING))
    gx = (np.arange(nx) - (nx - 1) / 2) * CELL_SPACING
    gy = (np.arange(ny) - (ny - 1) / 2) * CELL_SPACING
    gz = (np.arange(nz) - (nz - 1) / 2) * CELL_SPACING
    P = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1).reshape(-1, 3)
    P += rng.uniform(-0.3, 0.3, P.shape) * CELL_SPACING     # break the lattice
    S["cell_u"], S["cell_v"], S["cell_d"] = P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy()
    S["cell_rng"] = rng
    S["cell_types_dirty"] = True
    S["blood_meshes"] = {}
    for key, src in (("RBC", rbc), ("WBC", wbc), ("PLT", plt)):
        me = bpy.data.meshes.new(key + "cloud")
        ob = bpy.data.objects.new(key + "cloud", me)
        bpy.context.collection.objects.link(ob)
        ng = bpy.data.node_groups.new(key + "GN", "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
        iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
        oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
        if "As Instance" in [i.name for i in oi.inputs]:
            oi.inputs["As Instance"].default_value = True
        rv = ng.nodes.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"
        rv.inputs["Min"].default_value = (0, 0, 0)
        rv.inputs["Max"].default_value = (6.2832, 6.2832, 6.2832)
        ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"])
        ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
        ng.links.new(rv.outputs["Value"], iop.inputs["Rotation"])
        ng.links.new(iop.outputs["Instances"], go.inputs["Geometry"])
        ob.modifiers.new(key + "GN", "NODES").node_group = ng
        S["blood_meshes"][key] = (ob, me)
    print(f"[full] blood field: {len(P)} sites at {CELL_SPACING*1e6:.2f}um spacing in a "
          f"{CELL_BOX[0]*1e6:.0f}x{CELL_BOX[1]*1e6:.0f}x{CELL_BOX[2]*1e6:.0f}um box "
          f"(true local density; the full lumen holds ~28M RBC/mm and cannot be meshed)", flush=True)


def update_blood(cl, cam_pos, dt_sim):
    """Advect cells on the Poiseuille profile at their own radius, recycle, rebuild world points."""
    s_anchor = nearest_s(cl, cam_pos)
    C, R, N, B, T = frame_at(cl, s_anchor)
    # Anchor the box on the CAMERA's radial position, not the centreline. The bots are wall-stuck,
    # so the camera rides near the wall; centring on the axis would put the blood in the core and
    # margination would never be visible (and the cells would not be where we are looking).
    rel = np.array(cam_pos) - np.array(C)
    u0 = float(np.dot(rel, np.array(N)))
    v0 = float(np.dot(rel, np.array(B)))
    u, v, d = S["cell_u"] + u0, S["cell_v"] + v0, S["cell_d"]
    rf = np.sqrt(u * u + v * v) / max(R, 1e-9)

    # Cell type is a property of WHERE we are looking: in the core blood is nearly all RBC, at the
    # wall it is platelet/WBC rich. The box rides with the camera, so resample the local composition
    # whenever the camera's radial position changes materially (not every frame, or types flicker).
    rf_anchor = math.sqrt(u0 * u0 + v0 * v0) / max(R, 1e-9)
    if abs(rf_anchor - S.get("rf_anchor_last", -9.0)) > 0.03:
        S["cell_types_dirty"] = True
        S["rf_anchor_last"] = rf_anchor

    if S["cell_types_dirty"]:
        rng = S["cell_rng"]
        # Bulk blood is RBC:WBC:PLT = 714:1:36, so platelets are ~4.8% of cells and WBCs ~0.13%.
        # Margination enriches both at the wall, but WBCs stay RARE because they start 36x rarer
        # than platelets. Platelets become the dominant non-RBC cell in the wall layer.
        wallness = np.clip((rf - 0.80) / 0.20, 0, 1)          # 0 core -> 1 wall
        p_plt = 0.02 + 0.33 * wallness                        # ~4.8% bulk -> ~35% at the wall (~7x)
        p_wbc = 0.0013 + 0.020 * wallness                     # ~0.13% bulk -> ~2.1% at the wall (~16x)
        roll = rng.uniform(0, 1, len(rf))
        ct = np.zeros(len(rf), dtype=np.int8)
        ct[roll < p_plt] = 2
        ct[(roll >= p_plt) & (roll < p_plt + p_wbc)] = 1
        # cell-free layer: clear ~70% of near-wall RBCs, but leave some (a depletion, not a vacuum)
        drop = (ct == 0) & (rf > 0.88) & (rng.uniform(0, 1, len(rf)) < 0.70)
        S["cell_keep"] = (~drop) & (rf <= 1.0)                # nothing outside the vessel wall
        S["cell_type"] = ct
        S["cell_types_dirty"] = False
        n = int(S["cell_keep"].sum())
        print(f"[full] blood @ rf={rf_anchor:.2f} ({'wall' if rf_anchor > 0.8 else 'core'}): "
              f"{int(((ct == 0) & S['cell_keep']).sum())}R / "
              f"{int(((ct == 1) & S['cell_keep']).sum())}W / "
              f"{int(((ct == 2) & S['cell_keep']).sum())}P of {n} kept", flush=True)

    # Poiseuille + pulsatile envelope, at each cell's own radius (labeled slowdown for legibility)
    t = S.get("cell_t", 0.0) + dt_sim * CELL_TIME_SCALE
    S["cell_t"] = t
    vz = V_CENTER * (1.0 - np.clip(rf, 0, 1) ** 2) * (1.0 + 0.25 * math.sin(2 * math.pi * HR * t))
    d += vz * dt_sim * CELL_TIME_SCALE
    half = CELL_BOX[2] / 2.0
    d[d > half] -= CELL_BOX[2]                                 # recycle through the window
    d[d < -half] += CELL_BOX[2]
    S["cell_d"] = d

    Cn, Nn, Bn, Tn = np.array(C), np.array(N), np.array(B), np.array(T)
    world = Cn + u[:, None] * Nn + v[:, None] * Bn + d[:, None] * Tn
    keep, ct = S["cell_keep"], S["cell_type"]
    for key, code in (("RBC", 0), ("WBC", 1), ("PLT", 2)):
        ob, me = S["blood_meshes"][key]
        pts = world[keep & (ct == code)].astype(np.float32)
        me.clear_geometry()
        me.vertices.add(len(pts))
        me.vertices.foreach_set("co", pts.ravel())
        me.update_tag()


# ------------------------------------------------------------------ cameras
CAM_NAMES = {1: "Overview", 2: "InLumenFollow", 3: "HeroFollow", 4: "TopDownMap"}


def build_cameras(cl):
    cams = {}
    for idx, name in CAM_NAMES.items():
        cd = bpy.data.cameras.new(name)
        cam = bpy.data.objects.new(name, cd)
        bpy.context.collection.objects.link(cam)
        cd.clip_start, cd.clip_end = 1e-6, 100.0
        cams[idx] = cam
    C, R, N, B, T = frame_at(cl, 0.12)
    cams[1].data.lens = 38
    cams[1].location = C + N * 0.16 + B * 0.10 + T * 0.02
    cams[4].data.type = "ORTHO"; cams[4].data.ortho_scale = 0.28
    cams[4].location = C + Vector((0, 0, 0.30))
    cams[4].rotation_euler = (0, 0, 0)
    tgt = bpy.data.objects.new("CamTarget", None); tgt.location = C
    bpy.context.collection.objects.link(tgt)
    for i in (1,):
        c = cams[i].constraints.new("TRACK_TO"); c.target = tgt
        c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    S["cams"], S["cam_target"] = cams, tgt
    return cams


def anls_cam(n):
    """Switch camera. 1 overview, 2 in-lumen follow, 3 hero follow, 4 top-down map."""
    n = int(n)
    if n not in CAM_NAMES:
        print(f"[full] camera {n} unknown; use 1-4"); return
    sc = bpy.context.scene
    sc.camera = S["cams"][n]
    S["cam_mode"] = n
    # Blood only in the hero view. It is a true-density box sized to that camera's frustum; in the
    # wider views it would read as a floating cube of cells, which is worse than showing none.
    close_up = (n == 3)
    for key in ("RBC", "WBC", "PLT"):
        ob, _ = S["blood_meshes"][key]
        ob.hide_viewport = ob.hide_render = not close_up
    S["mod_bots"].show_viewport = S["mod_bots"].show_render = (n != 4)
    S["mod_marks"].show_viewport = S["mod_marks"].show_render = (n == 4)
    # Hide the artery in the hero view. The camera sits inside a 150um blood box, while the LOD
    # artery is a 0.08-ratio decimation whose local surface error is millimetre-scale: at this zoom
    # it can cut through the view and occlude the subject (measured at s=14mm, not at s=50mm, so it
    # depends on where along the vessel we are). The blood itself is the environment here.
    S["artery"].hide_viewport = S["artery"].hide_render = (n == 3)
    for scr in bpy.data.screens:
        for ar in scr.areas:
            if ar.type == "VIEW_3D":
                for sp in ar.spaces:
                    if sp.type == "VIEW_3D":
                        sp.clip_start, sp.clip_end = 1e-6, 100.0
                        sp.shading.type = "RENDERED"
                        sp.region_3d.view_perspective = "CAMERA"
    print(f"[full] camera -> {n} {CAM_NAMES[n]}"
          f"{' (blood visible)' if close_up else ''}", flush=True)


def update_cameras(cl, xyz, ids):
    """Follow cameras track the live swarm."""
    if len(xyz) == 0:
        return
    centre = Vector(tuple(xyz.mean(axis=0)))
    prev = S.get("prev_centre")
    dirv = (centre - prev) if prev is not None else Vector((1, 0, 0))
    if dirv.length < 1e-9:
        dirv = Vector((1, 0, 0))
    dirv.normalize()
    S["prev_centre"] = centre.copy()
    up = Vector((0, 0, 1))
    side = dirv.cross(up)
    side = side.normalized() if side.length > 1e-9 else Vector((0, 1, 0))

    cam2 = S["cams"][2]
    cam2.data.lens = 40
    cam2.location = centre - dirv * CAM_BACK + side * CAM_LIFT
    cam2.rotation_euler = (centre - cam2.location).to_track_quat("-Z", "Y").to_euler()

    # hero: the single lowest-id active bot, watched from close by
    hero_i = int(np.argmin(ids))
    hp = Vector(tuple(xyz[hero_i]))
    S["hero_pos"] = np.array(hp)          # blood is anchored HERE, not on the camera
    # Place the hero camera in the VESSEL frame (along -T), not along the bolus velocity. The blood
    # box is built on (N, B, T); offsetting along the bolus velocity can land the camera INSIDE the
    # box, where a single 8um RBC fills the whole frame. Standing off by half the box depth plus a
    # margin guarantees we are outside it and looking down the vessel.
    _, _, Nv, Bv, Tv = frame_at(cl, nearest_s(cl, np.array(hp)))
    stand_off = CELL_BOX[2] / 2.0 + HERO_BACK * 0.30
    cam3 = S["cams"][3]
    cam3.data.lens = HERO_LENS
    cam3.location = hp - Tv * stand_off + Nv * (CELL_BOX[0] * 0.12) + Bv * (CELL_BOX[1] * 0.08)
    cam3.rotation_euler = (hp - cam3.location).to_track_quat("-Z", "Y").to_euler()

    cam4 = S["cams"][4]
    cam4.location = Vector((centre.x, centre.y, centre.z + 0.30))
    cam4.rotation_euler = (0, 0, 0)

    S["head_lamp"].location = cam2.location if S.get("cam_mode", 2) == 2 else cam3.location
    S["cam_target"].location = centre


# ------------------------------------------------------------------ frame push
_prev_pos = None
def headings(ids, xyz):
    """Each bot's own velocity direction, differenced against that same bot by id."""
    global _prev_pos
    need = int(ids.max()) + 1 if len(ids) else 1
    if _prev_pos is None or len(_prev_pos) < need:
        grown = np.full((need, 3), np.nan, dtype=np.float32)
        if _prev_pos is not None:
            grown[:len(_prev_pos)] = _prev_pos
        _prev_pos = grown
    d = xyz - _prev_pos[ids]
    n = np.linalg.norm(d, axis=1, keepdims=True)
    ok = np.isfinite(n) & (n > 1e-12)
    h = np.where(ok, d / np.maximum(n, 1e-12), np.array([1.0, 0.0, 0.0], dtype=np.float32))
    _prev_pos[ids] = xyz
    return h.astype(np.float32)


def push_frame(cl, frame_idx, arr):
    xyz = np.ascontiguousarray(arr[:, 0:3], dtype=np.float32)
    ids = arr[:, 5].astype(np.int64)
    state = np.ascontiguousarray(arr[:, 4], dtype=np.float32)
    h = headings(ids, xyz)
    t_sim = float(frame_idx) * SIM_DT
    phase = np.float32((OMEGA * t_sim) % (2 * math.pi)) + np.zeros(len(xyz), dtype=np.float32)

    me = S["swarm_mesh"]
    me.clear_geometry()
    me.vertices.add(len(xyz))
    me.vertices.foreach_set("co", xyz.ravel())
    for nm, tp in (("head", "FLOAT_VECTOR"), ("state", "FLOAT"), ("phase", "FLOAT")):
        if nm not in me.attributes:
            me.attributes.new(nm, tp, "POINT")
    me.attributes["head"].data.foreach_set("vector", (-h).ravel())   # +X -> -heading puts nose first
    me.attributes["state"].data.foreach_set("value", state.ravel())
    me.attributes["phase"].data.foreach_set("value", phase.ravel())
    me.update_tag()

    update_cameras(cl, xyz, ids)
    # Blood is anchored on the HERO BOT (what the hero camera looks at), never on the camera:
    # anchoring on the camera puts half the box behind it, and the swarm centroid sits on the
    # vessel axis (bots ring the wall) which would place the blood in the core instead.
    if S.get("cam_mode") == 3 and S.get("hero_pos") is not None:
        update_blood(cl, S["hero_pos"], SIM_DT * 25)
    return len(xyz), int(state.sum())


# ------------------------------------------------------------------ keymap
def register_keys():
    class ANLS_OT_cam(bpy.types.Operator):
        bl_idname = "anls.cam"
        bl_label = "ANLS camera"
        n: bpy.props.IntProperty(default=1)
        def execute(self, ctx):
            anls_cam(self.n)
            return {"FINISHED"}
    bpy.utils.register_class(ANLS_OT_cam)
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:
        print("[full] no addon keyconfig; use anls_cam(n) in the console"); return
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    for n, key in ((1, "ONE"), (2, "TWO"), (3, "THREE"), (4, "FOUR")):
        it = km.keymap_items.new("anls.cam", key, "PRESS")
        it.properties.n = n
    print("[full] keys 1-4 switch cameras (or call anls_cam(n) in the console)", flush=True)


# ------------------------------------------------------------------ run
def run():
    cl = load_centerline()
    build_stage(cl)
    botsrc = build_bot_source()
    marksrc = build_marker_source()
    build_swarm(botsrc, marksrc)
    build_blood(cl)
    build_cameras(cl)
    bpy.types.Scene.anls_cam = staticmethod(anls_cam)
    import builtins
    builtins.anls_cam = anls_cam                    # callable from Blender's Python console
    anls_cam(START_CAM)

    if SELFTEST:
        # synthetic bolus placed on the REAL centerline (never invent coordinates)
        n = 400
        s0 = 0.050
        C, R, N, B, T = frame_at(cl, s0)
        rng = np.random.default_rng(5)
        rf = 0.90 + 0.06 * rng.uniform(-1, 1, n)     # wall-hugging, like the real swarm
        th = rng.uniform(0, 2 * math.pi, n)
        along = rng.uniform(-6e-4, 6e-4, n)
        pts = (np.array(C) + (rf * R * np.cos(th))[:, None] * np.array(N)
               + (rf * R * np.sin(th))[:, None] * np.array(B) + along[:, None] * np.array(T))
        arr = np.zeros((n, 6), dtype=np.float32)
        arr[:, 0:3] = pts
        arr[:, 4] = (rng.uniform(0, 1, n) < 0.35).astype(np.float32)
        arr[:, 5] = np.arange(n)
        push_frame(cl, 0, arr)
        arr[:, 0:3] += np.array(T, dtype=np.float32) * 2e-5
        nb, nc = push_frame(cl, 25, arr)
        dg = bpy.context.evaluated_depsgraph_get()
        inst = sum(1 for i in dg.object_instances if i.is_instance)
        print(f"[full] SELFTEST: {nb} bots ({nc} in cap), {inst} total instances realised", flush=True)
        sc = bpy.context.scene
        sc.render.image_settings.file_format = "PNG"
        for cam_i in (1, 2, 3, 4):
            anls_cam(cam_i)
            if cam_i == 3:
                update_blood(cl, S["hero_pos"], SIM_DT * 25)
            out = f"{REPO}/blender_demo/output/live_full_cam{cam_i}_{CAM_NAMES[cam_i]}.png"
            sc.render.filepath = out
            bpy.ops.render.render(write_still=True)
            print(f"[full] rendered cam{cam_i} {CAM_NAMES[cam_i]} -> {out}", flush=True)
        return

    import zmq
    from stream import parse_frame
    sock = zmq.Context.instance().socket(zmq.SUB)
    sock.setsockopt(zmq.SUBSCRIBE, b"")
    sock.setsockopt(zmq.CONFLATE, 1)
    sock.connect(f"tcp://127.0.0.1:{PORT}")
    print(f"[full] SUB on {PORT}. Start the sim with stream_port={PORT}.", flush=True)
    stats = {"f": 0}

    if "--live-capture" in ARGS:      # headless end-to-end proof against a REAL running sim
        import time
        want = int(ARGS[ARGS.index("--live-capture") + 1])
        got, last, lastf, t0 = 0, None, 0, time.time()
        while got < want and time.time() - t0 < 240:
            try:
                msg = sock.recv(flags=zmq.NOBLOCK)
            except Exception:
                time.sleep(0.004); continue
            p = parse_frame(msg)
            if p:
                lastf, last = p
                push_frame(cl, lastf, last)
                got += 1
        if last is None:
            print("[full] LIVE CAPTURE FAILED: no frames from the sim", flush=True); return
        ids = last[:, 5].astype(int)
        print(f"[full] LIVE CAPTURE: {got} real frames | frame {lastf} -> {last.shape[0]} bots, "
              f"{int(last[:, 4].sum())} in capillaries, bot_id [{ids.min()},{ids.max()}]", flush=True)
        hp = S["hero_pos"]; c3 = np.array(S["cams"][3].location)
        for label, p in (("hero", hp), ("cam3", c3)):
            sa = nearest_s(cl, p)
            Cc, Rr, _, _, _ = frame_at(cl, sa)
            rr = float(np.linalg.norm(p - np.array(Cc)))
            print(f"[full] DIAG {label}: s={sa*1e3:.1f}mm  radial={rr*1e6:.0f}um  R={Rr*1e6:.0f}um  "
                  f"rf={rr/Rr:.2f}  {'INSIDE lumen' if rr < Rr else 'OUTSIDE WALL'}", flush=True)
        print(f"[full] DIAG cam3->hero distance = {np.linalg.norm(c3-hp)*1e6:.0f}um "
              f"(HERO_BACK={HERO_BACK*1e6:.0f}um)", flush=True)
        sc = bpy.context.scene
        sc.render.image_settings.file_format = "PNG"
        for cam_i in (1, 2, 3, 4):
            anls_cam(cam_i)
            if cam_i == 3:
                update_blood(cl, S["hero_pos"], SIM_DT * 25)
            sc.render.filepath = f"{REPO}/blender_demo/output/live_real_cam{cam_i}_{CAM_NAMES[cam_i]}.png"
            bpy.ops.render.render(write_still=True)
            print(f"[full] LIVE render cam{cam_i} {CAM_NAMES[cam_i]}", flush=True)
        return

    def tick():
        try:
            msg = sock.recv(flags=zmq.NOBLOCK)
        except Exception:
            return 0.03
        p = parse_frame(msg)
        if p:
            fidx, arr = p
            nb, nc = push_frame(cl, fidx, arr)
            stats["f"] += 1
            if stats["f"] % 50 == 0:
                print(f"[full] {stats['f']} frames | {nb} bots, {nc} in capillaries | "
                      f"cam {S.get('cam_mode')} {CAM_NAMES[S.get('cam_mode', 2)]}", flush=True)
        return 0.03

    bpy.app.timers.register(tick, persistent=True)
    if not bpy.app.background:
        register_keys()
    print("[full] live.", flush=True)


def start():
    run()
    return None


if bpy.app.background:
    run()
else:
    bpy.app.timers.register(start, first_interval=0.5)
