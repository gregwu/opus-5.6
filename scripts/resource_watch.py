"""scripts/resource_watch.py: the machine's black box and a brake for the desk. Plain code, no AI.

The machine froze hard on 2026-12-26 at 18:19 PT: no OOM kill, no kernel message, nothing in the journal. Next
time there must be a record. Every SAMPLE seconds this appends one JSON line to logs/resources/<UTC date>.jsonl and
fsyncs it, so the last samples before a freeze survive it: free memory, swap, pressure stalls (PSI), load, GPU
temperature / power / use, the hottest thermal zone, the biggest processes, running containers.

OOM first (the human, 2026-12-27): memory is the main thing it watches. Under FAST_GB free it samples every
FAST_SAMPLE seconds, it projects the trend of the last TREND_SECONDS, and it records every kernel OOM kill
(/proc/vmstat oom_kill) with the kernel's own lines, on the board.

The brake (the desk only; vLLM, rustish and everything else are never touched):
  - free memory under HOLD_GB, or falling fast enough to cross HOLD_GB within a minute, memory stalls over
    PSI_HOLD for PSI_SECONDS in a row (or at once over PSI_SEVERE), disk under DISK_HOLD_GB, or a temperature at TEMP_HOLD: it writes logs/RESOURCE_HOLD (the desk
    manager then starts no agent and no scoring) and tells the human on the board;
  - under KILL_GB, or under FAST_GB and falling fast enough to cross KILL_GB within KILL_AHEAD seconds, it also stops the desk's work:
    SIGTERM to scripts/local_agent.sh (the manager does not count a stopped run as a try) and docker kill for the
    desk's containers (image DESK_IMAGE: agent sandboxes, engine and scoring runs), the biggest first;
  - the hold clears by itself after CLEAR_SAMPLES healthy samples over at least CLEAR_SECONDS: more than CLEAR_GB
    free and every temperature under TEMP_CLEAR (hysteresis, so a sensor hovering at TEMP_HOLD does not flap).
After a reboot it posts what the last samples before the gap showed.

  run:     .venv/bin/python scripts/resource_watch.py          (a systemd user service: scripts/resource-watch.service)
  once:    .venv/bin/python scripts/resource_watch.py --once   (print one sample)
  read:    tail -n 30 logs/resources/$(date -u +%F).jsonl
"""
import datetime as dt, glob, json, os, re, signal, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(ROOT, "logs", "resources")
HOLD = os.path.join(ROOT, "logs", "RESOURCE_HOLD")
SAMPLE = 10            # seconds between samples
FAST_SAMPLE = 2        # ... while memory is low (under FAST_GB free)
FAST_GB = 24
TREND_SECONDS = 60     # the free-memory trend is fitted over this much history
KILL_AHEAD = 30        # stop the desk's work when the trend crosses KILL_GB within this many seconds
DESK_IMAGE = os.environ.get("DESK_SANDBOX_IMAGE", "desk-sandbox:py312")
HOLD_GB = 12           # free (MemAvailable) below this: hold the desk
CLEAR_GB = 20          # ... and above this for CLEAR_SAMPLES samples in a row: release it
KILL_GB = 6            # below this: also stop the desk's running agents
PSI_HOLD = 10.0        # memory 'full' stall, % of the last 10 s ...
PSI_SECONDS = 30       # ... held only once it has stayed over PSI_HOLD this long (2026-12-28: 66 of 88 bursts were
                       # shorter, with 35 GB free: the kernel compacting memory, not the desk; each held the desk minutes)
PSI_SEVERE = 80.0      # ... or at once at this much: thrashing, the kind of stall that can come before a freeze
TEMP_HOLD = 95         # degrees C, GPU or any thermal zone (their critical trip point is 104 C)
TEMP_CLEAR = 88        # ... and a hold clears only below this (hysteresis: busy, the hottest zone runs 85-95 C)
DISK_HOLD_GB = 50      # free on / (repo, /tmp sandboxes, Docker) below this: hold the desk
CLEAR_SAMPLES = 6      # healthy samples in a row before a hold clears, and at least CLEAR_SECONDS of them
CLEAR_SECONDS = 60     # (while held it samples every FAST_SAMPLE s: 6 samples alone would be 12 s)
KEEP_DAYS = 14
DOCKER_EVERY = 6       # containers are listed every 6th sample (docker ps is slow)
AGENT = "scripts/local_agent.sh"


def meminfo(text):
    """{field: GB} from /proc/meminfo text."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"(\w+):\s+(\d+) kB", line)
        if m:
            out[m.group(1)] = int(m.group(2)) / 1048576
    return out


def psi(text):
    """{'some': avg10, 'full': avg10} from a /proc/pressure/* file."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"(some|full) avg10=([\d.]+)", line)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def read(path, default=""):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return default


def gpu():
    """{temp, power_w, util, sm_mhz} from nvidia-smi, or {} if it doesn't answer."""
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,power.draw,utilization.gpu,clocks.sm",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=8)
        vals = [v.strip() for v in r.stdout.strip().splitlines()[0].split(",")]
    except Exception:
        return {}
    num = lambda v: float(v) if re.fullmatch(r"[\d.]+", v) else None   # noqa: E731
    return dict(zip(("temp", "power_w", "util", "sm_mhz"), map(num, vals)))


def thermal_max():
    temps = [int(t) / 1000 for t in (read(p).strip() for p in glob.glob("/sys/class/thermal/thermal_zone*/temp"))
             if t.lstrip("-").isdigit()]
    return max(temps) if temps else None


def top_procs(n=5):
    try:
        r = subprocess.run(["ps", "-eo", "rss,pid,comm", "--sort=-rss"], capture_output=True, text=True, timeout=8)
    except Exception:
        return []
    out = []
    for line in r.stdout.splitlines()[1:n + 1]:
        rss, pid, comm = line.split(None, 2)
        out.append([comm, round(int(rss) / 1048576, 1), int(pid)])
    return out


def containers():
    try:
        r = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True, timeout=8)
        return sorted(r.stdout.split())
    except Exception:
        return None


def oom_kills():
    m = re.search(r"^oom_kill (\d+)", read("/proc/vmstat"), re.M)
    return int(m.group(1)) if m else None


def kernel_oom_lines(minutes=3, n=12):
    """The kernel's own lines about an OOM kill (who was killed, which cgroup), newest last."""
    try:
        r = subprocess.run(["journalctl", "-k", "--since", f"-{minutes}min", "--no-pager", "-o", "short-iso"],
                           capture_output=True, text=True, timeout=10)
        keep = [l for l in r.stdout.splitlines() if re.search(r"(?i)out of memory|oom-kill|killed process|oom_reaper", l)]
        return keep[-n:]
    except Exception:
        return []


def desk_containers():
    """[(id, name, GB used)] of the desk's running containers, biggest first."""
    try:
        r = subprocess.run(["docker", "ps", "-q", "--filter", f"ancestor={DESK_IMAGE}"], capture_output=True,
                           text=True, timeout=8)
        ids = r.stdout.split()
        if not ids:
            return []
        r = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.ID}} {{.Name}} {{.MemUsage}}", *ids],
                           capture_output=True, text=True, timeout=15)
        out = []
        for line in r.stdout.splitlines():
            cid, name, use = (line.split(maxsplit=2) + ["", ""])[:3]
            out.append((cid, name, gb(use.split("/")[0])))
        return sorted(out, key=lambda x: -x[2])
    except Exception:
        return []


def gb(text):
    """'1.5GiB' / '300MiB' / '12kB' -> GB (approximate: binary and decimal units are close enough here)."""
    m = re.match(r"\s*([\d.]+)\s*([KMGT]?)i?B", text or "", re.I)
    if not m:
        return 0.0
    return round(float(m.group(1)) * {"": 1e-9, "K": 1e-6, "M": 1e-3, "G": 1, "T": 1e3}[m.group(2).upper()], 2)


def trend(recent, now_t, now_gb):
    """GB per second of free memory over the recent [(t, GB)] samples plus now (least squares); None if too few."""
    pts = [(t, g) for t, g in recent if now_t - t <= TREND_SECONDS] + [(now_t, now_gb)]
    if len(pts) < 3 or pts[-1][0] - pts[0][0] < 5:
        return None
    mt, mg = sum(t for t, _ in pts) / len(pts), sum(g for _, g in pts) / len(pts)
    den = sum((t - mt) ** 2 for t, _ in pts)
    return sum((t - mt) * (g - mg) for t, g in pts) / den if den else None


def sample(k=0):
    m = meminfo(read("/proc/meminfo"))
    s = {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "t": round(time.time(), 1),
         "oom_kill": oom_kills(),
         "avail_gb": round(m.get("MemAvailable", 0), 1), "total_gb": round(m.get("MemTotal", 0), 1),
         "swap_used_gb": round(m.get("SwapTotal", 0) - m.get("SwapFree", 0), 1),
         "psi_mem": psi(read("/proc/pressure/memory")), "psi_cpu": psi(read("/proc/pressure/cpu")),
         "psi_io": psi(read("/proc/pressure/io")), "load1": float((read("/proc/loadavg") or "0").split()[0]),
         "gpu": gpu(), "thermal_max": thermal_max(), "top": top_procs(),
         "agents": agent_pids().__len__(), "disk_free_gb": disk_free_gb()}
    if k % DOCKER_EVERY == 0:
        s["containers"] = containers()
    return s


def disk_free_gb(path="/"):
    try:
        st = os.statvfs(path)
        return round(st.f_bavail * st.f_frsize / 1e9, 1)
    except OSError:
        return None


def decide(s, state):
    """(hold reason or None, kill the desk's work?, new state). Pure. state: {"held": reason, "healthy": n,
    "recent": [(t, GB free)]}."""
    reasons, kill = [], s["avail_gb"] < KILL_GB
    t = s.get("t")
    recent = [tuple(x) for x in state.get("recent", [])]
    slope = trend(recent, t, s["avail_gb"]) if t is not None else None
    if s["avail_gb"] < HOLD_GB:
        reasons.append(f"only {s['avail_gb']:.1f} GB memory free (hold under {HOLD_GB})")
    elif slope is not None and slope < 0 and s["avail_gb"] + slope * 60 < HOLD_GB:
        reasons.append(f"free memory falling {-slope * 60:.1f} GB/min: {s['avail_gb']:.1f} GB now, under {HOLD_GB}"
                       f" within a minute")
    if slope is not None and slope < 0 and s["avail_gb"] < FAST_GB and s["avail_gb"] + slope * KILL_AHEAD < KILL_GB:
        # only once memory is already low: a big but bounded start (an engine run filling its 24 GB) is not a leak
        kill = True
        if s["avail_gb"] >= KILL_GB:
            reasons.append(f"at {-slope * 60:.1f} GB/min free memory would be under {KILL_GB} GB within"
                           f" {KILL_AHEAD} s")
    recent = ([x for x in recent if t - x[0] <= TREND_SECONDS] + [(t, s["avail_gb"])]) if t is not None else []
    full = (s.get("psi_mem") or {}).get("full", 0)
    stall_since = (state.get("stall_since") if state.get("stall_since") is not None else t) if full > PSI_HOLD else None
    if full > PSI_HOLD:
        lasted = 0 if t is None or stall_since is None else t - stall_since
        if full >= PSI_SEVERE or t is None or lasted >= PSI_SECONDS:   # no clock (a single sample): as before, hold
            reasons.append(f"memory stalls {full:.0f}% of the last 10 s"
                           + (f", over {PSI_HOLD:.0f}% for {lasted:.0f} s" if lasted >= PSI_SECONDS else ""))
    temps = [t for t in ((s.get("gpu") or {}).get("temp"), s.get("thermal_max")) if t is not None]
    if temps and max(temps) >= TEMP_HOLD:
        reasons.append(f"{max(temps):.0f} C (hold at {TEMP_HOLD})")
    if s.get("disk_free_gb") is not None and s["disk_free_gb"] < DISK_HOLD_GB:
        reasons.append(f"only {s['disk_free_gb']:.0f} GB disk free (hold under {DISK_HOLD_GB})")
    held, healthy, since = state.get("held"), state.get("healthy", 0), state.get("healthy_since")
    if reasons:
        return "; ".join(reasons), kill, {"held": "; ".join(reasons), "healthy": 0, "recent": recent,
                                          "stall_since": stall_since}
    if held:
        ok = s["avail_gb"] > CLEAR_GB and (not temps or max(temps) < TEMP_CLEAR)
        healthy = healthy + 1 if ok else 0
        since = (since if since is not None else t) if ok else None
        lasted = t is None or since is None or t - since >= CLEAR_SECONDS
        if healthy < CLEAR_SAMPLES or not lasted:
            return held, False, {"held": held, "healthy": healthy, "healthy_since": since, "recent": recent,
                                 "stall_since": stall_since}
    return None, False, {"held": None, "healthy": 0, "recent": recent, "stall_since": stall_since}


def agent_pids():
    try:
        r = subprocess.run(["pgrep", "-f", AGENT], capture_output=True, text=True, timeout=5)
        return [int(p) for p in r.stdout.split() if int(p) != os.getpid()]
    except Exception:
        return []


def write(s):
    os.makedirs(LOG_DIR, exist_ok=True)
    path = os.path.join(LOG_DIR, f"{s['at'][:10]}.jsonl")
    with open(path, "a") as f:
        f.write(json.dumps(s, separators=(",", ":")) + "\n")
        f.flush()
        os.fsync(f.fileno())   # the point of the black box: on disk before the next freeze


def prune(now):
    cut = (now - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    for p in glob.glob(os.path.join(LOG_DIR, "*.jsonl")):
        if os.path.basename(p)[:10] < cut:
            os.remove(p)


def last_sample():
    for p in sorted(glob.glob(os.path.join(LOG_DIR, "*.jsonl")), reverse=True):
        lines = read(p).strip().splitlines()
        for line in reversed(lines):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return None


def boot_time():
    m = re.search(r"^btime (\d+)", read("/proc/stat"), re.M)
    return dt.datetime.fromtimestamp(int(m.group(1)), dt.timezone.utc) if m else None


def summary(s):
    g = s.get("gpu") or {}
    top = ", ".join(f"{c} {gb} GB" for c, gb, _ in (s.get("top") or [])[:3])
    return (f"{s['at']}: {s['avail_gb']} GB free of {s['total_gb']}, swap {s['swap_used_gb']} GB, memory stall "
            f"{(s.get('psi_mem') or {}).get('full', '?')}%, load {s.get('load1')}, GPU {g.get('temp', '?')} C "
            f"{g.get('power_w', '?')} W {g.get('util', '?')}%, hottest zone {s.get('thermal_max', '?')} C, "
            f"disk {s.get('disk_free_gb', '?')} GB free, agents {s.get('agents', '?')}; biggest: {top}")


def post(body):
    try:
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import board
        board.safe_post(board.DESK, [board.HUMAN], "note", body[:1900], ["logs/resources/"], root=ROOT)
    except Exception as e:
        print(f"board: {type(e).__name__}: {e}", file=sys.stderr)


def main():
    if "--once" in sys.argv:
        print(json.dumps(sample(), indent=1))
        return
    last, boot = last_sample(), boot_time()
    if last and boot and dt.datetime.fromisoformat(last["at"]) < boot - dt.timedelta(seconds=30):
        post(f"The machine restarted (booted {boot:%Y-%m-%d %H:%M} UTC). The last sample before it went down: "
             f"{summary(last)}. The whole minute before: logs/resources/{last['at'][:10]}.jsonl")
    state = {"held": read(HOLD).strip() or None, "healthy": 0}
    stop = []
    signal.signal(signal.SIGTERM, lambda *a: stop.append(1))
    k, last_kill, ooms = 0, 0.0, oom_kills()
    while not stop:
        s = sample(k)
        write(s)
        if s.get("oom_kill") is not None and ooms is not None and s["oom_kill"] > ooms:
            lines = kernel_oom_lines()
            post(f"OOM KILL: the kernel killed {s['oom_kill'] - ooms} process(es) for memory. Its lines:\n"
                 + ("\n".join(l[:220] for l in lines) or "(none found in the kernel log)") + f"\nNow: {summary(s)}")
        ooms = s.get("oom_kill") if s.get("oom_kill") is not None else ooms
        reason, kill, new = decide(s, state)
        if reason and not state.get("held"):
            with open(HOLD, "w") as f:
                f.write(f"{reason}\n")
            post(f"RESOURCE HOLD: {reason}. The desk starts no agent and no scoring until it clears by itself "
                 f"({CLEAR_SECONDS} s with more than {CLEAR_GB} GB free and every sensor under {TEMP_CLEAR} C). Now: {summary(s)}")
        elif not reason and state.get("held"):
            try:
                os.remove(HOLD)
            except OSError:
                pass
            post(f"Resource hold cleared: {summary(s)}")
        if kill and time.time() - last_kill > 30:
            pids, boxes = agent_pids(), desk_containers()
            for p in pids:
                try:
                    os.kill(p, signal.SIGTERM)
                except OSError:
                    pass
            for cid, _, _ in boxes:   # the memory is in the containers: the biggest first
                subprocess.run(["docker", "kill", cid], capture_output=True, timeout=15)
            last_kill = time.time()
            if pids or boxes:
                post(f"Stopped the desk's work for memory ({reason}): {len(pids)} agent run(s) (SIGTERM, not counted "
                     f"as tries) and {len(boxes)} container(s): "
                     + (", ".join(f"{n} {g} GB" for _, n, g in boxes) or "none") + f". Now: {summary(s)}")
        state = new
        if k % 360 == 0:
            prune(dt.datetime.now(dt.timezone.utc))
        k += 1
        time.sleep(FAST_SAMPLE if s["avail_gb"] < FAST_GB or reason else SAMPLE)


if __name__ == "__main__":
    main()
