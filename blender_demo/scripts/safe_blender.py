"""
safe_blender.py — run Blender HEADLESS with continuous RAM monitoring + auto-kill.
Usage: python safe_blender.py <blender_script.py> [args...]
Polls the Blender process RSS + system available RAM every 1.5s; kills Blender if
RSS > RSS_KILL_GB or available < AVAIL_MIN_GB (protects the 16GB machine).
"""
import subprocess, sys, time, signal

BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
RSS_KILL_GB = 9.0      # kill Blender if its resident set exceeds this (16GB machine
                       #   handles ~6GB fine per Activity Monitor 2026-07-08; 9 leaves headroom)
AVAIL_MIN_GB = 0.8     # kill if system available RAM drops below this (macOS compresses/swaps
                       #   gracefully; 1.5 was too preemptive and killed a valid render)
PAGE = 16384


def avail_gb():
    vm = subprocess.check_output(["vm_stat"]).decode()
    d = {}
    for line in vm.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            d[k.strip()] = v.strip().rstrip(".")
    pages = (int(d.get("Pages free", 0)) + int(d.get("Pages inactive", 0))
             + int(d.get("Pages speculative", 0)))
    return pages * PAGE / 1e9


def rss_gb(pid):
    try:
        out = subprocess.check_output(["ps", "-o", "rss=", "-p", str(pid)]).decode().strip()
        return int(out) / 1048576 if out else 0.0
    except Exception:
        return 0.0


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: safe_blender.py <script.py> [args]")
    script = sys.argv[1]
    extra = sys.argv[2:]
    a0 = avail_gb()
    print(f"[safe] baseline available RAM {a0:.1f} GB — limits: RSS<{RSS_KILL_GB}GB avail>{AVAIL_MIN_GB}GB", flush=True)
    if a0 < AVAIL_MIN_GB + 0.5:
        sys.exit(f"[safe] REFUSING to launch: only {a0:.1f} GB available (too tight)")
    cmd = [BLENDER, "--background", "--factory-startup", "--python", script]
    if extra:
        cmd += ["--"] + extra          # args after '--' reach the script via sys.argv
    p = subprocess.Popen(cmd)
    peak = 0.0
    while p.poll() is None:
        r = rss_gb(p.pid); a = avail_gb(); peak = max(peak, r)
        if r > RSS_KILL_GB or a < AVAIL_MIN_GB:
            print(f"[safe] !!! ABORT: Blender RSS {r:.1f}GB / avail {a:.1f}GB exceeded limits — KILLING", flush=True)
            try:
                p.send_signal(signal.SIGKILL); p.wait(timeout=10)
            except Exception:
                pass
            sys.exit(2)
        time.sleep(1.5)
    print(f"[safe] Blender exited code {p.returncode} | peak RSS {peak:.1f} GB | avail now {avail_gb():.1f} GB", flush=True)
    sys.exit(p.returncode or 0)


if __name__ == "__main__":
    main()
