"""ANLS LIVE DEMO (SIMPLE) — camera INSIDE the artery, following the bolus, bots at TRUE scale.

Why this exists: the overview live view put the camera ~200mm from a 242mm vessel, so a 26um bot
was sub-pixel and nothing read. Scale math: to make a 26um bot ~6% of frame width you need the
camera ~400um away, which is INSIDE the lumen (vessel radius 1330um). So "see inside the artery"
and "see bots at true scale" are the same fix: an in-lumen camera that follows the swarm.

  sim (stream_port) --ZeroMQ--> this script --> Blender, live, from inside the vessel.

Bots are at TRUE 26um (no exaggeration). Per-bot heading from each bot's own velocity (by bot_id),
nose leading (axis measured from the mesh). Camera rides ~400um behind the bolus, looking at it.

Run:  blender --python live_demo_simple.py -- [port]
Then: run the sim with SimConfig(stream_port=<port>)
Self-test (no sim): add --selftest
"""
import bpy, sys, numpy as np

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PORT = int(ARGS[0]) if ARGS and ARGS[0].isdigit() else 5556
SELFTEST = "--selftest" in ARGS

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
sys.path.insert(0, REPO)
sys.path.insert(0, REPO + "/blender_demo/scripts")
sys.path.insert(0, REPO + "/blender_demo/deps")
from bot_geometry import nose_dir, describe

BOT_LEN = 26e-6        # TRUE microbot length. No exaggeration.
CAM_BACK = 4.0e-4      # 400um behind the bolus -> bot ~6% of frame width
CAM_LIFT = 1.2e-4      # slight offset so we look along the swarm, not straight down its axis


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    # --- artery, SOLID so it reads as a tube interior from inside (translucent vanishes in-lumen)
    with bpy.data.libraries.load(REPO + "/blender_demo/ASSET_LIBRARY/ulnar_artery_LOD.blend",
                                 link=False) as (s, d):
        d.meshes = [m for m in s.meshes]
    art = bpy.data.objects.new("Artery", [m for m in d.meshes if m][0])
    bpy.context.collection.objects.link(art)
    am = bpy.data.materials.new("ArteryM"); am.use_nodes = True
    ab = am.node_tree.nodes.get("Principled BSDF")
    ab.inputs["Base Color"].default_value = (0.45, 0.06, 0.06, 1)
    ab.inputs["Roughness"].default_value = 0.65
    am.use_backface_culling = False          # we are INSIDE, we need the inner surface drawn
    art.data.materials.append(am)

    # --- real microbot at TRUE size, nose measured from the mesh
    with bpy.data.libraries.load("/Users/sid/Downloads/ANLS_no_trace.blend", link=False) as (s, d):
        d.objects = ["Microbot_Asy"]
    mb = [o for o in d.objects if o][0]; mb.name = "MicrobotSrc"
    bpy.context.collection.objects.link(mb)
    for o in bpy.context.view_layer.objects:
        if o.select_get(): o.select_set(False)
    mb.select_set(True); bpy.context.view_layer.objects.active = mb
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    from mathutils import Matrix
    mb.data.transform(Matrix.Scale(BOT_LEN / (max(mb.dimensions) or 1), 4)); mb.data.update()
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    bm = bpy.data.materials.new("BotM"); bm.use_nodes = True
    nt = bm.node_tree; bb = nt.nodes.get("Principled BSDF")
    bb.inputs["Base Color"].default_value = (0.62, 0.72, 0.88, 1)
    bb.inputs["Metallic"].default_value = 0.75; bb.inputs["Roughness"].default_value = 0.28
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = "INSTANCER"; a.attribute_name = "state"
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.2, 0.9, 1.0, 1)      # cyan: in transit
    r.color_ramp.elements[1].color = (1.0, 0.35, 0.1, 1)     # orange: in a capillary
    nt.links.new(a.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], bb.inputs["Emission Color"])
    bb.inputs["Emission Strength"].default_value = 3.0
    mb.data.materials.clear(); mb.data.materials.append(bm)
    mb.hide_render = mb.hide_viewport = False
    mb.location = (5, 5, 5)                                  # park source out of the lumen
    print(f"[simple] bot: {describe(mb)}  (TRUE scale {BOT_LEN*1e6:.0f}um)", flush=True)

    # --- swarm points + GN (instance bot, orient by streamed heading)
    me = bpy.data.meshes.new("SwarmPts"); ob = bpy.data.objects.new("SwarmPts", me)
    bpy.context.collection.objects.link(ob)
    me.attributes.new("head", "FLOAT_VECTOR", "POINT")
    me.attributes.new("state", "FLOAT", "POINT")
    ng = bpy.data.node_groups.new("GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = mb
    if "As Instance" in [x.name for x in oi.inputs]: oi.inputs["As Instance"].default_value = True
    na = ng.nodes.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT_VECTOR"
    na.inputs["Name"].default_value = "head"
    al = ng.nodes.new("FunctionNodeAlignEulerToVector"); al.axis = "X"
    sa = ng.nodes.new("GeometryNodeInputNamedAttribute"); sa.data_type = "FLOAT"
    sa.inputs["Name"].default_value = "state"
    st = ng.nodes.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT"; st.domain = "INSTANCE"
    st.inputs["Name"].default_value = "state"
    ng.links.new(na.outputs["Attribute"], al.inputs["Vector"])
    ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"])
    ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(al.outputs["Rotation"], iop.inputs["Rotation"])
    ng.links.new(iop.outputs["Instances"], st.inputs["Geometry"])
    ng.links.new(sa.outputs["Attribute"], st.inputs["Value"])
    ng.links.new(st.outputs["Geometry"], go.inputs["Geometry"])
    ob.modifiers.new("GN", "NODES").node_group = ng

    # --- camera INSIDE the lumen + a lamp riding with it (endoscope-style)
    cd = bpy.data.cameras.new("InCam"); cam = bpy.data.objects.new("InCam", cd)
    bpy.context.collection.objects.link(cam)
    cam.data.clip_start = 1e-6; cam.data.clip_end = 0.5; cam.data.lens = 40
    sc.camera = cam
    # Lighting at micro scale: a POINT light falls off as 1/r^2, so lighting a wall ~1.8mm away
    # needs far more power than intuition suggests. Pair it with SUNs, which are directional and
    # scale-independent, so the lumen is lit regardless of how close the camera sits.
    ld = bpy.data.lights.new("Head", "POINT"); ld.energy = 1.0e-3; ld.shadow_soft_size = 5e-5
    lamp = bpy.data.objects.new("Head", ld); bpy.context.collection.objects.link(lamp)
    for rot, e in (((0.7, 0.2, 0.4), 3.0), ((-0.6, -0.3, 1.1), 1.8)):
        sl = bpy.data.lights.new("Fill", "SUN"); sl.energy = e
        so = bpy.data.objects.new("Fill", sl); so.rotation_euler = rot
        bpy.context.collection.objects.link(so)
    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.035, 0.009, 0.009, 1)
    sc.world = w

    for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try: sc.render.engine = e; break
        except TypeError: continue
    sc.render.resolution_x = 1280; sc.render.resolution_y = 720
    for scr in bpy.data.screens:
        for ar in scr.areas:
            if ar.type == "VIEW_3D":
                for sp in ar.spaces:
                    if sp.type == "VIEW_3D":
                        sp.clip_start = 1e-6; sp.clip_end = 0.5
                        sp.shading.type = "RENDERED"
                        sp.region_3d.view_perspective = "CAMERA"   # open IN the camera
    return me, cam, lamp


_prev = None
def headings(ids, xyz):
    global _prev
    need = int(ids.max()) + 1 if len(ids) else 1
    if _prev is None or len(_prev) < need:
        g = np.full((need, 3), np.nan, np.float32)
        if _prev is not None: g[:len(_prev)] = _prev
        _prev = g
    d = xyz - _prev[ids]
    n = np.linalg.norm(d, axis=1, keepdims=True)
    ok = np.isfinite(n) & (n > 1e-12)
    h = np.where(ok, d / np.maximum(n, 1e-12), np.array([1.0, 0.0, 0.0], np.float32))
    _prev[ids] = xyz
    return h.astype(np.float32)


_pc = {"c": None}
def push(me, cam, lamp, arr):
    from mathutils import Vector
    xyz = np.ascontiguousarray(arr[:, 0:3], np.float32)
    ids = arr[:, 5].astype(np.int64)
    state = np.ascontiguousarray(arr[:, 4], np.float32)
    h = headings(ids, xyz)
    me.clear_geometry(); me.vertices.add(len(xyz))
    me.vertices.foreach_set("co", xyz.ravel())
    if "head" not in me.attributes: me.attributes.new("head", "FLOAT_VECTOR", "POINT")
    if "state" not in me.attributes: me.attributes.new("state", "FLOAT", "POINT")
    me.attributes["head"].data.foreach_set("vector", (-h).ravel())
    me.attributes["state"].data.foreach_set("value", state.ravel())
    me.update_tag()

    # follow-cam: ride behind the bolus, inside the lumen, looking at it
    c = Vector(tuple(xyz.mean(axis=0)))
    prev = _pc["c"]
    dirv = (c - prev) if prev is not None else Vector((1, 0, 0))
    if dirv.length < 1e-9: dirv = Vector((1, 0, 0))
    dirv.normalize(); _pc["c"] = c.copy()
    up = Vector((0, 0, 1))
    side = dirv.cross(up)
    if side.length < 1e-9: side = Vector((0, 1, 0))
    side.normalize()
    cam.location = c - dirv * CAM_BACK + side * CAM_LIFT
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    lamp.location = cam.location


def run():
    me, cam, lamp = build()

    if SELFTEST:
        n = 200
        t = np.linspace(0, 1, n)
        arr = np.zeros((n, 6), np.float32)
        # Bolus placed at the REAL centerline position (s=6mm), read from centerline_blender_FULL.csv.
        # (An earlier version used made-up coords ~100mm away, i.e. outside the vessel entirely, so no
        # wall was visible. Verify placement against the real geometry, never invent it.)
        cl = np.genfromtxt(REPO + "/centerline_blender_FULL.csv", delimiter=",", names=True)
        si = int(np.argmin(np.abs(np.asarray(cl["s"]) - 0.006)))
        cx, cy, cz = float(cl["x"][si]), float(cl["y"][si]), float(cl["z"][si])
        tang = np.array([float(cl["x"][si + 5]) - cx, float(cl["y"][si + 5]) - cy,
                         float(cl["z"][si + 5]) - cz]); tang /= (np.linalg.norm(tang) + 1e-30)
        arr[:, 0] = cx + tang[0] * 4e-4 * t; arr[:, 1] = cy + tang[1] * 4e-4 * t
        arr[:, 2] = cz + tang[2] * 4e-4 * t + 1e-4 * np.sin(20 * t)
        arr[:, 4] = (t > 0.85).astype(np.float32); arr[:, 5] = np.arange(n)
        push(me, cam, lamp, arr); arr[:, 0] += 2e-5; push(me, cam, lamp, arr)
        dg = bpy.context.evaluated_depsgraph_get()
        inst = sum(1 for i in dg.object_instances if i.is_instance)
        print(f"[simple] SELFTEST {n} bots -> {inst} instances; cam at {tuple(round(v,5) for v in cam.location)}",
              flush=True)
        bpy.context.scene.render.filepath = REPO + "/blender_demo/output/live_simple_test.png"
        bpy.context.scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)
        print("[simple] SELFTEST RENDER -> output/live_simple_test.png", flush=True)
        return

    import zmq
    from stream import parse_frame
    sock = zmq.Context.instance().socket(zmq.SUB)
    sock.setsockopt(zmq.SUBSCRIBE, b""); sock.setsockopt(zmq.CONFLATE, 1)
    sock.connect(f"tcp://127.0.0.1:{PORT}")
    print(f"[simple] SUB on {PORT}. Start the sim with stream_port={PORT}.", flush=True)
    n = {"f": 0}

    def tick():
        try: msg = sock.recv(flags=zmq.NOBLOCK)
        except Exception: return 0.03
        p = parse_frame(msg)
        if p:
            push(me, cam, lamp, p[1]); n["f"] += 1
            if n["f"] % 50 == 0:
                print(f"[simple] {n['f']} frames, {p[1].shape[0]} bots, "
                      f"{int(p[1][:,4].sum())} in capillaries", flush=True)
        return 0.03

    bpy.app.timers.register(tick, persistent=True)
    print("[simple] live. Camera rides inside the artery with the swarm.", flush=True)


def start():
    run(); return None


if bpy.app.background:
    run()
else:
    bpy.app.timers.register(start, first_interval=0.5)
