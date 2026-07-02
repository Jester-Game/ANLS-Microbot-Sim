"""
Blender LIVE subscriber — drives a live microbot swarm from run_swarm_fast's stream.
=====================================================================================
RUN THIS IN THE BLENDER 5.0 GUI (Scripting workspace -> Run) WITH THE SIM STREAMING:
    # terminal:  python -c "from sim_engine import SimConfig, run_swarm_fast; \
    #   run_swarm_fast(SimConfig(..., stream_port=5560, stream_every=25, max_time=300, n_swarm=2000))"
It creates a point mesh + Geometry-Nodes Instance-on-Points (the low-poly bot_proxy),
and a bpy.app.timers callback that drains the latest frame (CONFLATE) and foreach_set's
the positions each tick. Mutating the mesh from python (NOT keyframes/drivers) avoids
the GN re-eval cliff. The data path is validated headless by blender_validate_stream.py.

Design note: the sim currently streams only ACTIVE bots (variable count). This script
resizes the point mesh per frame (proven to work). For maximum smoothness later, add a
'stream all bots + visible flag' mode to the sim so the point count is fixed and GN just
scales invisible bots to 0.
"""
import bpy, sys, os

DEPS = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/deps"
REPO = "/Users/sid/Downloads/ANLS_Rebuild"
ASSETS = REPO + "/blender_demo/assets"
PORT = 5560
for p in (DEPS, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import zmq
from stream import parse_frame

# ---- import the low-poly bot proxy once (instance source) ----
def get_bot_proxy():
    if "BotProxy" in bpy.data.objects:
        return bpy.data.objects["BotProxy"]
    bpy.ops.wm.obj_import(filepath=ASSETS + "/bot_lod_real.obj")   # real-derived bot LOD
    src = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
    src.name = "BotProxy"
    src.hide_set(True)                 # source hidden; only instances render
    return src

# ---- point mesh + Geometry-Nodes Instance-on-Points ----
def build_swarm(bot_proxy):
    me = bpy.data.meshes.new("SwarmPoints")
    ob = bpy.data.objects.new("SwarmPoints", me)
    bpy.context.collection.objects.link(ob)
    ng = bpy.data.node_groups.new("SwarmGN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gin = ng.nodes.new("NodeGroupInput"); gin.location = (-300, 0)
    gout = ng.nodes.new("NodeGroupOutput"); gout.location = (400, 0)
    iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); iop.location = (100, 0)
    oinfo = ng.nodes.new("GeometryNodeObjectInfo"); oinfo.location = (-100, -200)
    oinfo.inputs["Object"].default_value = bot_proxy
    ng.links.new(gin.outputs["Geometry"], iop.inputs["Points"])
    ng.links.new(oinfo.outputs["Geometry"], iop.inputs["Instance"])
    ng.links.new(iop.outputs["Instances"], gout.inputs["Geometry"])
    mod = ob.modifiers.new("SwarmGN", "NODES")
    mod.node_group = ng
    return me

_bot = get_bot_proxy()
_mesh = build_swarm(_bot)

_ctx = zmq.Context.instance()
_sock = _ctx.socket(zmq.SUB)
_sock.setsockopt(zmq.SUBSCRIBE, b"")
_sock.setsockopt(zmq.CONFLATE, 1)          # only the latest frame — no backlog
_sock.connect(f"tcp://127.0.0.1:{PORT}")
print(f"[live] subscribed on {PORT}; run the sim with stream_port={PORT}")

def _tick():
    try:
        msg = _sock.recv(flags=zmq.NOBLOCK)
    except zmq.Again:
        return 1.0 / 30.0                    # nothing yet; check again
    p = parse_frame(msg)
    if p:
        _idx, arr = p
        n = arr.shape[0]
        xyz = np.ascontiguousarray(arr[:, :3], dtype=np.float32)
        _mesh.clear_geometry()
        _mesh.vertices.add(n)
        _mesh.vertices.foreach_set("co", xyz.ravel())
        _mesh.update_tag()
    return 1.0 / 30.0                         # ~30 fps update

bpy.app.timers.register(_tick, first_interval=0.5)
print("[live] timer registered — press play / watch the viewport as the sim streams")
