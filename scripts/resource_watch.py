"""scripts/resource_watch.py: the machine's black box and a brake for the desk. Plain code, no AI.

The machine froze hard on 2026-12-26 at 18:19 PT: no OOM kill, no kernel message, nothing in the journal. Next
time there must be a record. Every SAMPLE seconds this appends one JSON line to logs/resources/<UTC date>.jsonl and
fsyncs it, so the last samples before a freeze survive it: free memory, swap, pressure stalls (PSI), load, GPU
temperature / power / use, the hottest thermal zone, the biggest processes, running containers.

The brake (the desk only; vLLM, rustish and everything else are never touched):
  - free memory under HOLD_GB, memory stalls over PSI_HOLD, or a temperature at TEMP_HOLD: it writes
    logs/RESOURCE_HOLD (the desk manager then starts no agent and no scoring) and tells the human on the board;
  - under KILL_GB it also stops the desk's running agent runs (SIGTERM to scripts/local_agent.sh: the manager
    does not count a stopped run as a try);
  - the hold clears by itself after CLEAR_SAMPLES healthy samples with more than CLEAR_GB free.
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
HOLD_GB = 12           # free (MemAvailable) below this: hold the desk
CLEAR_GB = 20          # ... and above this for CLEAR_SAMPLES samples in a row: release it
KILL_GB = 6            # below this: also stop the desk's running agents
PSI_HOLD = 10.0        # memory 'full' stall, % of the last 10 s
TEMP_HOLD = 95         # degrees C, GPU or any thermal zone (a first guess: the log shows what is normal here)
DISK_HOLD_GB = 50      # free on / (repo, /tmp sandboxes, Docker) below this: hold the desk
CLEAR_SAMPLES = 6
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


def sample(k=0):
    m = meminfo(read("/proc/meminfo"))
    s = {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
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
    """(hold reason or None, kill the desk's agents?, new state). Pure. state: {"held": reason, "healthy": n}."""
    reasons = []
    if s["avail_gb"] < HOLD_GB:
        reasons.append(f"only {s['avail_gb']:.1f} GB memory free (hold under {HOLD_GB})")
    if (s.get("psi_mem") or {}).get("full", 0) > PSI_HOLD:
        reasons.append(f"memory stalls {s['psi_mem']['full']:.0f}% of the last 10 s")
    temps = [t for t in ((s.get("gpu") or {}).get("temp"), s.get("thermal_max")) if t is not None]
    if temps and max(temps) >= TEMP_HOLD:
        reasons.append(f"{max(temps):.0f} C (hold at {TEMP_HOLD})")
    if s.get("disk_free_gb") is not None and s["disk_free_gb"] < DISK_HOLD_GB:
        reasons.append(f"only {s['disk_free_gb']:.0f} GB disk free (hold under {DISK_HOLD_GB})")
    held, healthy = state.get("held"), state.get("healthy", 0)
    if reasons:
        return "; ".join(reasons), s["avail_gb"] < KILL_GB, {"held": "; ".join(reasons), "healthy": 0}
    if held:
        healthy = healthy + 1 if s["avail_gb"] > CLEAR_GB else 0
        if healthy < CLEAR_SAMPLES:
            return held, False, {"held": held, "healthy": healthy}
    return None, False, {"held": None, "healthy": 0}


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
    k, last_kill = 0, 0.0
    while not stop:
        s = sample(k)
        write(s)
        reason, kill, new = decide(s, state)
        if reason and not state.get("held"):
            with open(HOLD, "w") as f:
                f.write(f"{reason}\n")
            post(f"RESOURCE HOLD: {reason}. The desk starts no agent and no scoring until it clears by itself "
                 f"({CLEAR_SAMPLES} samples with more than {CLEAR_GB} GB free). Now: {summary(s)}")
        elif not reason and state.get("held"):
            try:
                os.remove(HOLD)
            except OSError:
                pass
            post(f"Resource hold cleared: {summary(s)}")
        if kill and time.time() - last_kill > 60:
            pids = agent_pids()
            for p in pids:
                try:
                    os.kill(p, signal.SIGTERM)
                except OSError:
                    pass
            last_kill = time.time()
            if pids:
                post(f"Stopped {len(pids)} desk agent run(s) (SIGTERM): only {s['avail_gb']} GB memory free. "
                     f"They are not counted as tries.")
        state = new
        if k % 360 == 0:
            prune(dt.datetime.now(dt.timezone.utc))
        k += 1
        time.sleep(SAMPLE)


if __name__ == "__main__":
    main()
