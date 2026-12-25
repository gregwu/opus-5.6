"""scripts/import_rustish.py: turn rustish strategy ideas into idea cards. Reads rustish, never writes to it.

    python scripts/import_rustish.py --list          # what can be imported, and why the rest can't
    python scripts/import_rustish.py --next          # write ONE card (the desk manager calls this when its queue is empty)

Source: $RUSTISH_STRATEGIES (default /home/greg/git/rustish/trading-platform/strategies), files in buy/, hourly/,
scanner/ and lab/. A strategy is importable only when it runs on DAILY bars and every input translates to plain
OHLCV (the glossary below, from rustish's crates/features/src/mtf_band.rs and the indicator names). Strategies
that need rustish-only inputs (net, the direction and pivot models, market cap, earnings dates, intraday bars)
are skipped and listed with the reason.
Each card is tested on the S&P 500 daily panel (data/sp500_daily.csv). EXAM-CLEAN: a strategy whose file was last
changed in rustish on or after 2026-11-01 may have been tuned on exam data; its card says 'Exam-clean: no' and the
desk manager will not spend its exam run without you.

INTRADAY (engine) ideas: every strategies/lab spec that is not a daily rule (mtf, ha_reversal, regime_switch, rules)
becomes an 'engine' card: the desk copies the spec to backtests/engine_specs/<name>.json (a frozen copy, so later
rustish edits can't change what was scored) and runs it through rustish's own simulator (desk_export) on minute bars,
then scores the trade list itself (scripts/score_trades.py). Universe: gappers when the spec talks about gappers,
SOXL when it came from the SOXL pivot search, liquid otherwise. Engine cards come first: no agent is needed for them.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.environ.get("RUSTISH_STRATEGIES", "/home/greg/git/rustish/trading-platform/strategies")
EXAM = "2026-11-01"
GLOSSARY = {
    "price": "the daily close",
    "volume": "daily volume",
    "rsi_14": "Wilder RSI(14) of daily closes", "rsi_7": "Wilder RSI(7) of daily closes",
    "d_pctb": "Bollinger %B (20 bars, 2 sd) of daily closes",
    "w_pctb": "Bollinger %B (20 buckets, 2 sd) of 5-day bucket closes ('weekly' = every 5th daily bar)",
    "m_pctb": "Bollinger %B (20 buckets, 2 sd) of 21-day bucket closes ('monthly' = every 21st daily bar)",
    "w_mid_slope": "change of the weekly band's middle line over one 5-day bucket (above 0 = rising)",
    "m_mid_slope": "change of the monthly band's middle line over one 21-day bucket (above 0 = rising)",
    "price_to_ema_20_pct": "percent the close is above its 20-day EMA", "price_to_ema_50_pct": "percent the close is above its 50-day EMA",
    "price_to_ema_200_pct": "percent the close is above its 200-day EMA",
    "sma_20_slope_pct": "percent change of the 20-day SMA over the last day", "sma_50_slope_pct": "percent change of the 50-day SMA over the last day",
    "pct_off_high_14d": "close / highest high of the last 14 days - 1 (a fraction: -0.15 = 15% below)",
    "macd": "MACD line (12, 26) of daily closes", "macd_signal": "MACD signal line (9)", "macd_hist": "MACD histogram",
    "adx_14": "ADX(14)",
}
CMP = {"lt": "<", "lte": "<=", "gt": ">", "gte": ">=", "eq": "=="}
ENGINE_STRATEGIES = ("mtf", "ha_reversal", "regime_switch", "rules")
GAPPER = re.compile(r"\b(gapp?ers?|gap[- ]and[- ]go|gap up|small[- ]cap|ross)\b|\bup \d+%\+", re.I)
INTRADAY = re.compile(r"\b(1m|5m|15m|30m|4h|1h|intraday|gapper|premarket|09:3\d.*minute|minute)\b", re.I)


def last_changed(path):
    """YYYY-MM-DD the file last changed in rustish's git history ('' if unknown)."""
    try:
        out = subprocess.run(["git", "-C", os.path.dirname(path), "log", "-1", "--format=%cs", "--", path],
                             capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        out = ""
    return out


def indicators(node, out):
    if isinstance(node, dict):
        if "indicator" in node:
            out.add(node["indicator"])
        for v in node.values():
            indicators(v, out)
    elif isinstance(node, list):
        for v in node:
            indicators(v, out)
    return out


def sentence(node):
    """A rule tree as plain words; raises KeyError on an unknown indicator or op."""
    op = node["op"]
    if op in ("and", "or"):
        parts = [sentence(c) for c in node["children"]]
        return "(" + f" {op.upper()} ".join(parts) + ")" if len(parts) > 1 else parts[0]
    if op == "not":
        return "NOT " + sentence(node["child"] if "child" in node else node["children"][0])
    if op == "compare":
        GLOSSARY[node["indicator"]]
        return f"{node['indicator']} {CMP[node['cmp']]} {node['value']}"
    if op == "compare_to_previous":
        GLOSSARY[node["indicator"]]
        return f"{node['indicator']} {CMP[node['cmp']]} its value on the previous day"
    raise KeyError(op)


def candidates(src=SRC):
    """([card dicts], [(file, reason skipped)])."""
    ok, skipped = [], []
    for sub in ("buy", "hourly", "scanner", "lab"):
        d = os.path.join(src, sub)
        for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not fn.endswith(".json"):
                continue
            path = os.path.join(d, fn)
            rel = f"strategies/{sub}/{fn}"
            try:
                with open(path) as fh:
                    s = json.load(fh)
            except Exception as e:
                skipped.append((rel, f"unreadable: {e}"))
                continue
            name = "rustish_" + re.sub(r"[^a-z0-9_]", "_", (s.get("name") or fn[:-5]).lower())[:32].strip("_")
            desc = (s.get("description") or "").strip()
            changed = last_changed(path) or (s.get("created_at") or "")[:10]
            clean = bool(changed) and changed < EXAM
            if sub == "lab" and s.get("strategy") in ENGINE_STRATEGIES:
                note = (s.get("origin") or {}).get("note") or ""
                text = f"{desc} {note}"
                universe = "gappers" if GAPPER.search(text) else "SOXL" if re.search(r"\bsoxl\b", text, re.I) else "liquid"
                ename = "lab_" + re.sub(r"[^a-z0-9_]", "_", (s.get("name") or fn[:-5]).lower())[:36].strip("_")
                model = s["strategy"] == "rules"   # decodes a trained rustish model: its training dates are not checked
                # a regime_switch spec runs other lab specs by name (strategies/lab/<name>.json): they are frozen with
                # it, and it is only as exam-clean as they are
                refs = sorted({r.get("lab") for r in ((s.get("settings") or {}).get("regimes") or {}).values()
                               if isinstance(r, dict) and r.get("lab")})
                ref_paths = [os.path.join(d, f"{r}.json") for r in refs]
                if any(not os.path.exists(p) for p in ref_paths):
                    skipped.append((rel, "regime spec names a lab spec that is missing: " + ", ".join(refs)))
                    continue
                def changed_of(p):   # as for the spec itself: git history, else the spec's created_at
                    with open(p) as fh:
                        return last_changed(p) or (json.load(fh).get("created_at") or "")[:10]
                ref_changed = [changed_of(p) for p in ref_paths]
                if any(not c or c >= EXAM for c in ref_changed):
                    clean = False
                live = s.get("settings") is None      # rustish fills null settings from the live trader's CURRENT config
                ok.append({"name": ename, "file": rel, "engine": True, "universe": universe, "src": path, "refs": ref_paths,
                           "unclean_why": ("uses a trained rustish model whose training data is not checked" if model else
                                           "no settings of its own: rustish uses the live trader's current settings, "
                                           "which may be tuned after the exam date" if live else ""),
                           "rule": f"{desc or 'not described in rustish'} (rustish {s['strategy']} strategy, settings in "
                                   f"backtests/engine_specs/{ename}.json)",
                           "caveat": ("Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; "
                                      "the desk then charges 0.1% per side on every trade and scores the trade list. "
                                      f"Universe {universe}. Minute bars start 2024-04, so practice is 2024-04 to 2026-10."),
                           "changed": changed, "clean": clean and not model and not live,
                           "why": (note or desc or "not stated in rustish")[:300]})
                continue
            if "rule" in s:
                tf = s.get("timeframe")
                if tf and tf != "1d":
                    skipped.append((rel, f"timeframe {tf}, not daily"))
                    continue
                if sub == "hourly" or INTRADAY.search(desc):
                    skipped.append((rel, "intraday legs"))
                    continue
                unknown = sorted(i for i in indicators(s["rule"], set()) if i not in GLOSSARY)
                if unknown:
                    skipped.append((rel, "rustish-only inputs: " + ", ".join(unknown)))
                    continue
                try:
                    cond = sentence(s["rule"])
                except KeyError as e:
                    skipped.append((rel, f"unknown rule op {e}"))
                    continue
                used = sorted(indicators(s["rule"], set()))
                rule = f"Hold an S&P 500 stock while {cond} on its daily bars (checked at each close), flat otherwise."
                caveat = ("Translated from a rustish rule tree; it has no exit of its own, so the position is held while "
                          "the condition is true. Glossary: " + "; ".join(f"{i} = {GLOSSARY[i]}" for i in used) + ".")
            elif s.get("strategy") == "dip_bounce" or (sub == "lab" and "hold_days" in (s.get("settings") or {})
                                                      and not INTRADAY.search(desc)):
                rule = (desc.replace(" Universe: every such stock in the market each day (its own, from ohlcv_daily).", "")
                        + " Universe here: the S&P 500 members on that day.")
                caveat = "Settings from rustish: " + json.dumps(s.get("settings", {}))
            else:
                skipped.append((rel, "no daily rule tree or daily settings"))
                continue
            caveat += (" Desk fills: decided at a daily close, held from that close to the next, 0.1% per side;"
                       " rustish entries at the next open are approximated by the next close.")
            if desc and re.search(r"total return|win rate", desc, re.I):
                caveat += f" rustish's own note ({desc[:120]}) is an in-sample backtest, not evidence."
            ok.append({"name": name, "file": rel, "rule": rule, "caveat": caveat, "changed": changed, "clean": clean,
                       "why": ((s.get("origin") or {}).get("note") or desc or "not stated in rustish")[:300]})
    ok.sort(key=lambda c: (not c.get("engine"), not c["clean"], c["name"]))   # intraday first, then exam-clean first
    return ok, skipped


def card_text(c):
    return "\n".join([
        "# Idea card", "",
        f"- **Rule (ONE sentence):** {c['rule']}",
        f"- **Rule name:** {c['name']}",
        "- **Shape:** not stated (imported)",
        f"- **Who is forced to trade:** not stated in rustish; its note: {c['why']}",
        ("- **Data that tests it:** rustish engine: backtests/engine_specs/" + c["name"] + ".json, universe " + c["universe"]
         if c.get("engine") else "- **Data that tests it:** S&P 500 daily panel, data/sp500_daily.csv"),
        f"- **Sources:** rustish trading-platform/{c['file']} (last changed {c['changed'] or 'unknown'})",
        f"- **Caveats:** {c['caveat']}",
        f"- **Exam-clean:** {'yes' if c['clean'] else 'no: ' + (c.get('unclean_why') or 'changed on or after ' + EXAM + ', may be tuned on exam data')}",
        "- **Trial #:** not tested", "- **Practice:** not tested", "- **Exam (after 2026-11-01):** not tested",
        "- **Skeptic verdict:** not tested", ""])


def write_next(ideas_dir=os.path.join(ROOT, "ideas"), src=SRC):
    """Write the first importable card that is not in ideas/ yet. Returns its name or None."""
    ok, _ = candidates(src)
    spec_dir = os.path.join(os.path.dirname(os.path.abspath(ideas_dir)), "backtests", "engine_specs")
    def read(f):
        with open(f, "rb") as fh:
            return fh.read()
    frozen = {read(f) for f in glob.glob(os.path.join(spec_dir, "*.json"))}
    for c in ok:
        path = os.path.join(ideas_dir, c["name"] + ".md")
        if c.get("engine") and read(c["src"]) in frozen:
            continue   # already on the desk under another name (e.g. ha_reversal = lab/ha_15m): one idea, one trial
        if not os.path.exists(path):
            if c.get("engine"):   # the frozen copy first: a card without its spec would be scored on nothing
                os.makedirs(spec_dir, exist_ok=True)
                lab_dir = os.path.join(os.path.dirname(spec_dir), "engine_config", "lab")
                for ref in c.get("refs", []):   # named sub-specs, where desk_export looks: <strategies mount>/lab/
                    os.makedirs(lab_dir, exist_ok=True)
                    dst = os.path.join(lab_dir, os.path.basename(ref))
                    if not os.path.exists(dst):   # frozen: an existing copy is never replaced
                        shutil.copyfile(ref, dst)
                shutil.copyfile(c["src"], os.path.join(spec_dir, c["name"] + ".json"))
            with open(path, "x", encoding="utf-8") as f:
                f.write(card_text(c))
            return c["name"]
    return None


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true")
    g.add_argument("--next", action="store_true")
    a = ap.parse_args()
    if a.list:
        ok, skipped = candidates()
        print(f"importable ({len(ok)}):")
        for c in ok:
            print(f"  {c['name']:40} {c['file']:52} {c.get('universe', 'sp500'):8} exam-clean={'yes' if c['clean'] else 'NO'}")
        print(f"skipped ({len(skipped)}):")
        for f, why in skipped:
            print(f"  {f:45} {why}")
    else:
        print(write_next() or "nothing left to import")


if __name__ == "__main__":
    main()
