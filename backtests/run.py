"""backtests/run.py: one rule, real costs, an exam on data the model has never seen,
and a bar that rises with every idea.

Usage:
    python backtests/run.py <csv with 'close' column, datetime index> <trials so far> <exam date>
    python backtests/run.py data/demo_ETHUSDT_1h.csv 1 2026-11-01

The core (luck_bar, backtest, verdict) is Roan's listing from the article. The CLI adds
optional --rule / --log flags; defaults reproduce the article's 50-hour trend rule.
"""
import math, sys
import pandas as pd
from scipy.stats import norm


def luck_bar(trials):
    """Best t-stat you'd expect from `trials` worthless ideas (Bailey, Borwein, Lopez de Prado & Zhu, 2014)."""
    if trials < 2:
        return 0.0
    g = 0.5772156649  # Euler-Mascheroni constant
    return (1 - g) * norm.ppf(1 - 1 / trials) + g * norm.ppf(1 - 1 / (trials * math.e))


def backtest(df, signal, fee_bps=0):   # no cost in testing (greg, 2026-12-28); was 10
    pos = signal.shift(1).fillna(0)  # trade on the NEXT bar: no peeking
    ret = df["close"].pct_change().fillna(0)
    cost = pos.diff().abs().fillna(pos.abs()) * fee_bps / 1e4
    return pos * ret - cost, pos


def tstat(pnl):
    sd = pnl.std()
    if not sd or math.isnan(sd):
        return 0.0
    return pnl.mean() / sd * math.sqrt(len(pnl))


def verdict(pnl, pos, label, trials):
    t = tstat(pnl)
    trades = pos.attrs.get("changes", int((pos.diff().abs() > 0).sum()))
    bar = max(3.0, luck_bar(trials))
    ok = t > bar and trades >= 100
    print(f"{label}: trades={trades} t={t:.2f} bar={bar:.2f} -> {'PASS' if ok else 'REJECT'}")
    return ok


# ---- rule library: each rule is ONE plain, testable idea -------------------------
def rule_trend50(d):
    """Buy when close is above its 50-hour average (the article's example rule)."""
    return (d["close"] > d["close"].rolling(50).mean()).astype(int)


def rule_snapback(d, window=24, z=1.5):
    """Snap-back: buy after a sharp drop below the rolling mean (mean reversion)."""
    m = d["close"].rolling(window).mean()
    s = d["close"].rolling(window).std()
    return ((d["close"] - m) / s < -z).astype(int)


def rule_trend50_funding(d, pct=0.98, window=720, cool=12):
    """Trend rule that steps aside when funding is extreme (the Coach's funding lesson):
    stay flat while funding is in its top 2% or was there within the last `cool` hours.
    The percentile uses only past funding (shift(1))."""
    base = rule_trend50(d)
    if "funding" not in d:
        return base
    thr = d["funding"].rolling(window, min_periods=48).quantile(pct).shift(1)
    hot = (d["funding"] >= thr).astype(float)
    recent = hot.rolling(cool, min_periods=1).max().fillna(0)
    return (base * (1 - recent)).astype(int)


def rule_soxx200(d):
    """Hold SOXL (the 'close' column) while SOXX closed above its 200-day simple average.
    Needs a 'soxx' column (daily SOXX close). Decided at close t; backtest() holds it from bar t+1."""
    if "soxx" not in d:
        raise KeyError("rule soxx200 needs a 'soxx' column (daily SOXX close), e.g. data/SOXL_SOXX_1d.csv")
    return (d["soxx"] > d["soxx"].rolling(200).mean()).astype(int)


RULES = {"trend50": rule_trend50, "snapback": rule_snapback, "trend50_funding": rule_trend50_funding,
         "soxx200": rule_soxx200}


def split_backtest(df, fn, exam):
    """Run the rule over the FULL history, then cut the results at the exam date.

    The signal at bar t only uses bars <= t (every rule is causal, and backtest() shifts it a bar),
    so computing it on the full history does not peek. What it fixes: computing it on the exam rows
    alone threw away the warm-up, so any rule with a lookback longer than the exam sat in cash.
    A position decided on the last practice bar is held into the exam and its cost lands there,
    as it would live. Returns {"practice": (pnl, pos), "exam": (pnl, pos)}.
    """
    exam = pd.Timestamp(exam)
    pnl, pos = backtest(df, fn(df))
    pre, post = df.index < exam, df.index >= exam
    changes = pos.diff().abs().fillna(pos.abs())  # a change is counted on the bar where it happens
    out = {}
    for name, m in (("practice", pre), ("exam", post)):
        p = pos[m].copy()
        p.attrs["changes"] = int((changes[m] > 0).sum())
        out[name] = (pnl[m], p)
    return out


def run(csv, trials, exam, rule="trend50"):
    df = pd.read_csv(csv, index_col=0, parse_dates=True)
    parts = split_backtest(df, RULES[rule], exam)
    return {label: verdict(*parts[k], label, trials)
            for k, label in (("practice", "PRACTICE (before cutoff)"), ("exam", "EXAM (after cutoff)"))}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rule = "trend50"
    if "--rule" in sys.argv:
        rule = sys.argv[sys.argv.index("--rule") + 1]
        args = [a for a in args if a != rule]
    df = pd.read_csv(args[0], index_col=0, parse_dates=True)
    trials = int(args[1])  # every idea tested so far, failures included
    exam = pd.Timestamp(args[2])  # first day AFTER the model's knowledge cutoff
    parts = split_backtest(df, RULES[rule], exam)
    for k, label in (("practice", "PRACTICE (before cutoff)"), ("exam", "EXAM (after cutoff)")):
        verdict(*parts[k], label, trials)
