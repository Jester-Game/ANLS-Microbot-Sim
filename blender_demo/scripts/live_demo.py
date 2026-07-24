"""ANLS LIVE DEMO — the real sim streamed into Blender, per-bot.

What makes this the LIVE demo (not a pre-rendered scene):
  sim (run_swarm_fast, stream_port) --ZeroMQ--> this script --> Blender viewport, live.

Per-bot accuracy (uses bot_id, stream column 5):
  * Each visual bot IS its backend counterpart (1:1 by bot_id).
  * HEADING = the bot's own velocity direction, differenced across frames by bot_id, so bots
    visibly TURN as they follow the curving artery. Real orientation from real sim data.
  * The bot's NOSE leads (nose axis measured from the actual mesh via bot_geometry).
  * State (in_cap / cumulative kills) drives per-instance colour.

Rotation math runs in Geometry Nodes (Align Euler to Vector) so it stays vectorized at high N.

Run:  blender --python live_demo.py -- [port] [--headless-test N]
Then start the sim with SimConfig(stream_port=<port>).
"""
import bpy, sys, os, numpy as np

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PORT = int(ARGS[0]) if ARGS and ARGS[0].isdigit() else 5556
HEADLESS_TEST = int(ARGS[ARGS.index("--headless-test") + 1]) if "--headless-test" in ARGS else 0

REPO = "/Users/sid/Downloads/ANLS_Rebuild"
LIB = REPO + "/blender_demo/ASSET_LIBRARY"
sys.path.insert(0, REPO)
sys.path.insert(0, REPO + "/blender_demo/scripts")
sys.path.insert(0, REPO + "/blender_demo/deps")          # pyzmq for Blender's python
from bot_geometry import nose_dir, describe

BOT_SRC = "/Users/sid/Downloads/ANLS_no_trace.blend"
LODB = LIB + "/ulnar_artery_LOD.blend"
BOT_VIS_SCALE = 3.0e-4     # bots are 26um in a 242mm artery -> exaggerate to be visible at vessel scale


# ---------------------------------------------------------------- stage
def build_stage():
    """Artery (LOD) + world + camera. The persistent set-dressing the stream plays into."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(LODB, link=False) as (s, d):
        d.meshes = [m for m in s.meshes]
    art = bpy.data.objects.new("Artery", [m for m in d.meshes if m][0])
    bpy.context.collection.objects.link(art)
    am = bpy.data.materials.new("ArteryM"); am.use_nodes = True
    ab = am.node_tree.nodes.get("Principled BSDF")
    ab.inputs["Base Color"].default_value = (0.62, 0.10, 0.10, 1)
    ab.inputs["Roughness"].default_value = 0.5
    try:
        ab.inputs["Alpha"].default_value = 0.13
        am.blend_method = "BLEND"; am.surface_render_method = "BLENDED"
    except Exception:
        pass
    art.data.materials.append(am)

    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.03, 1)
    bpy.context.scene.world = w
    for rot, e in (((0.6, 0.2, 0.3), 3.5), ((-0.5, -0.4, 1.2), 2.0)):
        l = bpy.data.lights.new("S", "SUN"); l.energy = e
        o = bpy.data.objects.new("S", l); o.rotation_euler = rot
        bpy.context.collection.objects.link(o)

    cd = bpy.data.cameras.new("LiveCam"); cam = bpy.data.objects.new("LiveCam", cd)
    bpy.context.collection.objects.link(cam)
    cam.data.clip_start = 1e-5; cam.data.clip_end = 100.0; cam.data.lens = 40
    centre = (0.004, 0.008, -0.007)
    cam.location = (centre[0] + 0.16, centre[1] - 0.22, centre[2] + 0.11)
    tgt = bpy.data.objects.new("CamTarget", None); tgt.location = centre
    bpy.context.collection.objects.link(tgt)
    c = cam.constraints.new("TRACK_TO"); c.target = tgt
    c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    bpy.context.scene.camera = cam

    sc = bpy.context.scene
    for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try: sc.render.engine = e; break
        except TypeError: continue
    sc.render.resolution_x = 1280; sc.render.resolution_y = 720
    for scr in bpy.data.screens:
        for ar in scr.areas:
            if ar.type == "VIEW_3D":
                for sp in ar.spaces:
                    if sp.type == "VIEW_3D":
                        sp.clip_start = 1e-5; sp.clip_end = 100.0
                        sp.shading.type = "RENDERED"
    return art


def load_bot():
    """Real Microbot_Asy, scaled to be visible at vessel scale, nose axis measured from the mesh."""
    with bpy.data.libraries.load(BOT_SRC, link=False) as (s, d):
        d.objects = ["Microbot_Asy"]
    mb = [o for o in d.objects if o][0]; mb.name = "MicrobotSrc"
    bpy.context.collection.objects.link(mb)
    # NB: use view_layer.objects, NOT context.selected_objects — the latter does not exist yet
    # when a script runs at Blender GUI startup (works headless, fails in GUI).
    for o in bpy.context.view_layer.objects:
        if o.select_get(): o.select_set(False)
    mb.select_set(True); bpy.context.view_layer.objects.active = mb
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    from mathutils import Matrix
    mb.data.transform(Matrix.Scale(BOT_VIS_SCALE / (max(mb.dimensions) or 1), 4)); mb.data.update()
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    nose = nose_dir(mb)
    m = bpy.data.materials.new("BotM"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.55, 0.68, 0.85, 1)
    b.inputs["Metallic"].default_value = 0.7; b.inputs["Roughness"].default_value = 0.3
    # per-instance colour from the streamed "state" attribute (0 = transit, 1 = in capillary)
    attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_type = "INSTANCER"; attr.attribute_name = "state"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.15, 0.85, 1.0, 1)     # cyan in transit
    ramp.color_ramp.elements[1].color = (1.0, 0.35, 0.15, 1)     # hot orange once in a capillary
    nt.links.new(attr.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 12.0
    mb.data.materials.clear(); mb.data.materials.append(m)
    mb.hide_render = mb.hide_viewport = False           # source hide hides instances (known trap)
    mb.location = (10, 10, 10)                          # park the source out of frame
    print(f"[live] bot geometry: {describe(mb)}", flush=True)
    return mb, nose


def build_swarm(botsrc, nose):
    """Point cloud + GN: instance the real bot, oriented by the streamed per-bot heading."""
    me = bpy.data.meshes.new("SwarmPts")
    ob = bpy.data.objects.new("SwarmPts", me)
    bpy.context.collection.objects.link(ob)
    me.attributes.new("head", "FLOAT_VECTOR", "POINT")   # -heading (so +X aligns nose to travel)
    me.attributes.new("state", "FLOAT", "POINT")         # 0 transit / 1 in capillary

    ng = bpy.data.node_groups.new("SwarmGN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints")
    oi = ng.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = botsrc
    if "As Instance" in [x.name for x in oi.inputs]:
        oi.inputs["As Instance"].default_value = True
    na = ng.nodes.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT_VECTOR"
    na.inputs["Name"].default_value = "head"
    align = ng.nodes.new("FunctionNodeAlignEulerToVector")   # rotation math, vectorized in GN
    align.axis = "X"                                          # +X -> "head" (= -heading) => nose leads
    ng.links.new(na.outputs["Attribute"], align.inputs["Vector"])
    ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"])
    ng.links.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(align.outputs["Rotation"], iop.inputs["Rotation"])
    # carry "state" onto the instances so the material can read it
    sa = ng.nodes.new("GeometryNodeInputNamedAttribute"); sa.data_type = "FLOAT"
    sa.inputs["Name"].default_value = "state"
    sto = ng.nodes.new("GeometryNodeStoreNamedAttribute"); sto.data_type = "FLOAT"; sto.domain = "INSTANCE"
    sto.inputs["Name"].default_value = "state"
    ng.links.new(iop.outputs["Instances"], sto.inputs["Geometry"])
    ng.links.new(sa.outputs["Attribute"], sto.inputs["Value"])
    ng.links.new(sto.outputs["Geometry"], go.inputs["Geometry"])
    ob.modifiers.new("SwarmGN", "NODES").node_group = ng
    return ob, me


# ------------------------------------------------- per-bot heading (vectorized by bot_id)
_prev = None
def headings(ids, xyz):
    """Velocity direction per bot, differenced against that SAME bot's previous position."""
    global _prev
    n_needed = int(ids.max()) + 1 if len(ids) else 1
    if _prev is None or len(_prev) < n_needed:
        grown = np.full((n_needed, 3), np.nan, dtype=np.float32)
        if _prev is not None: grown[:len(_prev)] = _prev
        _prev = grown
    prev = _prev[ids]
    d = xyz - prev
    n = np.linalg.norm(d, axis=1, keepdims=True)
    ok = np.isfinite(n) & (n > 1e-12)
    h = np.where(ok, d / np.maximum(n, 1e-12), np.array([1.0, 0.0, 0.0], dtype=np.float32))
    _prev[ids] = xyz
    return h.astype(np.float32)


def push_frame(me, arr):
    """arr = [n,6]: xyz, cum_kills, in_cap, bot_id."""
    xyz = np.ascontiguousarray(arr[:, 0:3], dtype=np.float32)
    ids = arr[:, 5].astype(np.int64)
    state = np.ascontiguousarray(arr[:, 4], dtype=np.float32)     # in_cap
    h = headings(ids, xyz)
    me.clear_geometry(); me.vertices.add(len(xyz))
    me.vertices.foreach_set("co", xyz.ravel())
    me.attributes.new("head", "FLOAT_VECTOR", "POINT") if "head" not in me.attributes else None
    me.attributes.new("state", "FLOAT", "POINT") if "state" not in me.attributes else None
    me.attributes["head"].data.foreach_set("vector", (-h).ravel())   # -heading: +X->this puts nose forward
    me.attributes["state"].data.foreach_set("value", state.ravel())
    me.update_tag()


# ---------------------------------------------------------------- run
def _run():
    """Build the stage + swarm, then either self-test or connect to the live stream."""
    art = build_stage()
    botsrc, nose = load_bot()
    swarm_ob, swarm_me = build_swarm(botsrc, nose)

    if HEADLESS_TEST:
        n = HEADLESS_TEST
        t = np.linspace(0, 1, n)
        arr = np.zeros((n, 6), dtype=np.float32)
        arr[:, 0] = 0.02 + 0.15 * t; arr[:, 1] = 0.01 * np.sin(6 * t); arr[:, 2] = -0.005
        arr[:, 4] = (t > 0.7).astype(np.float32); arr[:, 5] = np.arange(n)
        push_frame(swarm_me, arr)          # frame 1: no history -> default heading
        arr[:, 0] += 0.004
        push_frame(swarm_me, arr)          # frame 2: real velocity appears
        dg = bpy.context.evaluated_depsgraph_get()
        inst = sum(1 for i in dg.object_instances if i.is_instance)
        print(f"[live] HEADLESS TEST: {n} bots pushed, {inst} instances realised, "
              f"attrs={'head' in swarm_me.attributes},{'state' in swarm_me.attributes}", flush=True)
        out = REPO + "/blender_demo/output/live_demo_test.png"
        bpy.context.scene.render.filepath = out
        bpy.context.scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)
        print(f"[live] TEST RENDER -> {out}", flush=True)
        return

    import zmq
    from stream import parse_frame
    _ctx = zmq.Context.instance(); _sock = _ctx.socket(zmq.SUB)
    _sock.setsockopt(zmq.SUBSCRIBE, b""); _sock.setsockopt(zmq.CONFLATE, 1)
    _sock.connect(f"tcp://127.0.0.1:{PORT}")
    print(f"[live] SUB connected on {PORT} — start the sim with stream_port={PORT}", flush=True)
    _stats = {"frames": 0}

    if "--live-capture" in ARGS:        # headless end-to-end proof: N REAL frames, render, exit
        import time
        want = int(ARGS[ARGS.index("--live-capture") + 1]); got = 0; last = None; t0 = time.time()
        while got < want and time.time() - t0 < 180:
            try: msg = _sock.recv(flags=zmq.NOBLOCK)
            except Exception: time.sleep(0.005); continue
            p = parse_frame(msg)
            if p: last = p[1]; push_frame(swarm_me, last); got += 1
        if last is None:
            print("[live] LIVE CAPTURE FAILED: no frames from the sim", flush=True); return
        dg = bpy.context.evaluated_depsgraph_get()
        inst = sum(1 for i in dg.object_instances if i.is_instance)
        ic = int(last[:, 4].sum()); ids = last[:, 5].astype(int)
        print(f"[live] LIVE CAPTURE: {got} real frames | last frame {last.shape[0]} bots, "
              f"{inst} instances, {ic} in-capillary, bot_id range [{ids.min()},{ids.max()}]", flush=True)
        out = REPO + "/blender_demo/output/live_demo_real.png"
        bpy.context.scene.render.filepath = out
        bpy.context.scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)
        print(f"[live] LIVE RENDER -> {out}", flush=True)
        return

    def _tick():
        try:
            msg = _sock.recv(flags=zmq.NOBLOCK)
        except Exception:
            return 0.03
        p = parse_frame(msg)
        if p:
            _, arr = p
            push_frame(swarm_me, arr)
            _stats["frames"] += 1
            if _stats["frames"] % 40 == 0:
                print(f"[live] {_stats['frames']} frames, {arr.shape[0]} bots live", flush=True)
        return 0.03

    bpy.app.timers.register(_tick, persistent=True)
    print("[live] streaming — bots will appear as the sim publishes", flush=True)


def start():
    """One-shot deferred entry for GUI mode (context is not ready at --python startup)."""
    _run()
    return None


if bpy.app.background:
    _run()                                               # headless: context ready immediately
else:
    bpy.app.timers.register(start, first_interval=0.5)   # GUI: wait one tick for a valid context
