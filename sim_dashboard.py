"""ANLS live sim dashboard — barebones foundational interface.
Subscribes to run_swarm_fast's ZeroMQ position stream and shows live swarm stats.
Run the sim with stream_port set, then run this in another terminal:

    python sim_dashboard.py [port] [--duration SECONDS]

Stats are derived from the stream payload (x,y,z,cum_kills,in_cap per active bot):
  active bots, bots in capillary, cumulative kills, peak active, frame, wall time.
Cancer/healthy split + selectivity are in the final TrialResult, not the live stream.
"""
import sys, time
import numpy as np
import zmq
sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild")
from stream import parse_frame

def main():
    port = 5556
    duration = None
    args = sys.argv[1:]
    i = 0
    while i < len(args):                        # skip the --duration value so it can't be read as a port
        a = args[i]
        if a == "--duration" and i + 1 < len(args):
            duration = float(args[i + 1]); i += 2; continue
        if a.isdigit():
            port = int(a)
        i += 1

    ctx = zmq.Context.instance()
    sock = ctx.socket(zmq.SUB)
    sock.setsockopt(zmq.SUBSCRIBE, b"")
    sock.setsockopt(zmq.RCVHWM, 200000)       # keep the queue; we drain to the latest each cycle
    sock.connect(f"tcp://127.0.0.1:{port}")

    is_tty = sys.stdout.isatty()
    t0 = time.time()
    last_print = 0.0
    peak_active = 0
    last_frame = -1
    got_any = False
    print(f"ANLS dashboard: subscribed on {port}. Waiting for the sim to stream...", flush=True)

    while True:
        now = time.time()
        if duration is not None and now - t0 > duration:
            break
        latest = None
        while True:                            # drain to the most recent frame (live view)
            try:
                latest = sock.recv(flags=zmq.NOBLOCK)
            except zmq.Again:
                break
        if latest is None:
            if not got_any and now - t0 > 90:
                print("no frames in 90s, exiting.", flush=True); break
            time.sleep(0.02); continue
        p = parse_frame(latest)
        if not p:
            continue
        got_any = True
        frame_idx, arr = p
        n = arr.shape[0]
        peak_active = max(peak_active, n)
        in_cap = int(arr[:, 4].sum())
        cum_kills = float(arr[:, 3].sum())
        last_frame = frame_idx

        if now - last_print >= 0.5:            # refresh ~2 Hz
            last_print = now
            block = (f"  ANLS LIVE   wall {now - t0:5.1f}s   frame {frame_idx:>6}\n"
                     f"  active bots : {n:>6}   (peak {peak_active})\n"
                     f"  in capillary: {in_cap:>6}\n"
                     f"  cum kills   : {cum_kills:>10.0f}")
            if is_tty:
                sys.stdout.write("\033[H\033[J" + block + "\n")   # clear + home
            else:
                print(block.replace("\n", " | "), flush=True)     # one line for logs
    print(f"dashboard done. peak active={peak_active}, last frame={last_frame}", flush=True)

if __name__ == "__main__":
    main()
