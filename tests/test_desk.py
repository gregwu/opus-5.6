"""Desk tests: run with  python -m unittest discover -s tests -v"""
import os, sys, tempfile, unittest
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from backtests.run import backtest, luck_bar, rule_trend50, rule_trend50_funding, tstat  # noqa: E402
from backtests import trials as T  # noqa: E402
from coach.promote import gate, max_drawdown  # noqa: E402
from coach.next_focus import AREAS, pick, update  # noqa: E402
from risk.gate import brake, pre_trade, kill_switches  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from fetch_funding import to_hourly  # noqa: E402


def series(n=500, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-01-01", periods=n, freq="h")
    return pd.DataFrame({"close": 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))}, index=idx)


class TestBacktest(unittest.TestCase):
    def test_trades_on_next_bar(self):
        df = series()
        sig = pd.Series(0, index=df.index)
        sig.iloc[10] = 1  # signal at bar 10 must not earn bar 10's return
        pnl, pos = backtest(df, sig, fee_bps=0)
        self.assertEqual(pos.iloc[10], 0)
        self.assertEqual(pos.iloc[11], 1)
        self.assertAlmostEqual(pnl.iloc[10], 0.0)

    def test_costs_charged_on_every_change(self):
        df = series()
        sig = pd.Series(1, index=df.index)
        gross, _ = backtest(df, sig, fee_bps=0)
        net, pos = backtest(df, sig, fee_bps=10)
        self.assertAlmostEqual(gross.sum() - net.sum(), 0.001, places=9)

    def test_luck_bar_rises_with_trials(self):
        self.assertEqual(luck_bar(1), 0.0)
        bars = [luck_bar(n) for n in (2, 10, 45, 100, 1000, 10000)]
        self.assertEqual(bars, sorted(bars))
        self.assertAlmostEqual(luck_bar(10000), 3.86, places=1)

    def test_random_prices_rejected_trend_passes(self):
        rnd = os.path.join(ROOT, "data", "demo_ETHUSDT_1h_random.csv")
        tr = os.path.join(ROOT, "data", "demo_ETHUSDT_1h_trend.csv")
        if not (os.path.exists(rnd) and os.path.exists(tr)):
            self.skipTest("demo data missing: run python data/make_demo_data.py")
        exam = pd.Timestamp("2026-11-01")
        for path, expect in [(rnd, False), (tr, True)]:
            df = pd.read_csv(path, index_col=0, parse_dates=True)
            for part in (df[df.index < exam], df[df.index >= exam]):
                pnl, pos = backtest(part, rule_trend50(part))
                ok = tstat(pnl) > max(3.0, luck_bar(1)) and int((pos.diff().abs() > 0).sum()) >= 100
                self.assertEqual(bool(ok), expect, path)

    def test_funding_filter_uses_past_only(self):
        df = series(2000)
        df["funding"] = 0.0001
        df.iloc[1500, df.columns.get_loc("funding")] = 0.01
        base = rule_trend50_funding(df)
        df2 = df.copy()
        df2.iloc[1500:, df2.columns.get_loc("funding")] = 0.01  # future change
        alt = rule_trend50_funding(df2)
        pd.testing.assert_series_equal(base.iloc[:1501], alt.iloc[:1501])


class TestPromotion(unittest.TestCase):
    def test_identical_challenger_not_promoted(self):
        df = series(3000)
        pnl, _ = backtest(df, rule_trend50(df))
        g = gate(pnl, pnl, 3)
        self.assertFalse(g["promoted"])

    def test_drawdown(self):
        pnl = pd.Series([0.1, -0.5, 0.2])
        self.assertAlmostEqual(max_drawdown(pnl), 0.5)


class TestBandit(unittest.TestCase):
    def test_pick_and_update(self):
        stats = {a: {"wins": 0, "losses": 0} for a in AREAS}
        self.assertIn(pick(stats), AREAS)
        update(stats, "exits", True)
        update(stats, "costs", False)
        self.assertEqual(stats["exits"]["wins"], 1)
        self.assertEqual(stats["costs"]["losses"], 1)


class TestRisk(unittest.TestCase):
    def test_article_sizing(self):
        size, why = pre_trade(10_000, 10_000, 44_000, 41_000, 2.0, 100)
        self.assertIsNone(why)
        self.assertAlmostEqual(size, 50 / 3000)

    def test_brake(self):
        self.assertEqual([brake(x) for x in (0.03, 0.07, 0.12, 0.16)], [1.0, 0.5, 0.25, 0.0])
        size, _ = pre_trade(9_300, 10_000, 44_000, 41_000, 2.0, 100)
        self.assertAlmostEqual(size, 9_300 * 0.005 * 0.5 / 3000)
        self.assertEqual(pre_trade(8_400, 10_000, 44_000, 41_000, 2.0, 100), (0.0, "Flat"))

    def test_safety(self):
        self.assertEqual(pre_trade(10_000, 10_000, 44_000, 41_000, 2.0, 9000)[1], "StaleData")
        self.assertEqual(pre_trade(10_000, 10_000, 44_000, 41_000, 40.0, 100)[1], "SpreadTooWide")
        self.assertEqual(pre_trade(10_000, 10_000, 44_000, 44_000, 2.0, 100)[1], "BadStop")

    def test_kill_switches(self):
        self.assertEqual(kill_switches(-0.01, 10, 1, 1, 1), [])
        self.assertEqual(len(kill_switches(-0.025, 130, 4, 1, 2)), 4)


class TestTrials(unittest.TestCase):
    def test_append_only_count(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "trials.csv")
            self.assertEqual(T.count(p), 0)
            T.add("idea a", path=p)
            T.add("idea b", path=p, verdict="REJECT")
            self.assertEqual(T.count(p), 2)


class TestFunding(unittest.TestCase):
    def test_rate_appears_only_from_settlement_hour(self):
        idx = pd.date_range("2026-01-01 00:00", periods=30, freq="h")
        f = pd.DataFrame({"calc_time": [pd.Timestamp("2026-01-01 08:00:00.004").value // 10**6,
                                        pd.Timestamp("2026-01-01 16:00:00").value // 10**6],
                          "funding_interval_hours": [8, 8], "last_funding_rate": [0.0001, 0.0005]})
        r = to_hourly(f, idx)
        self.assertEqual(r.index[0], pd.Timestamp("2026-01-01 08:00"))  # nothing before the first settlement
        self.assertEqual(r.index[-1], pd.Timestamp("2026-01-01 23:00"))  # stops when the last interval ends
        self.assertEqual(r[pd.Timestamp("2026-01-01 15:00")], 0.0001)   # old rate until the next settlement
        self.assertEqual(r[pd.Timestamp("2026-01-01 16:00")], 0.0005)


if __name__ == "__main__":
    unittest.main()
