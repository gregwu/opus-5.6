"""soxs_crowded_short_ratio

Rule (one sentence): Buy SOXL at the open of the next RTH session when the
prior session's SOXS share volume was at least 50% of that session's SOXL
share volume; sell at the close of the same RTH session in which the position
was entered.

Decided at the close of each bar using only rows up to that bar. A signal of
1 at bar i means the backtester goes long during session i+1 (entry at its
open) and the rule closes at that session's close (flat again from i+2).

The ratio needs daily SOXS and SOXL share volumes. data/SOXL_SOXX_1d.csv has
only date/close/open/soxx and NO volume (the idea card says a new SOXS volume
history file is required), so on this data the ratio cannot be computed and
the signal stays flat 0. If the volume columns ('soxs_vol', 'soxl_vol') ever
appear in the frame, the rule computes exactly the card's ratio.
"""

import math

import numpy as np
import pandas as pd


def rule_soxs_crowded_short_ratio(d):
    out = pd.Series(0, index=d.index, dtype=int)

    # The trigger needs prior-session SOXS and SOXL share volumes.
    if "soxs_vol" not in d.columns or "soxl_vol" not in d.columns:
        return out  # not computable on this data: flat, never fires

    soxs_prev = d["soxs_vol"].shift(1)   # prior session's SOXS volume
    soxl_prev = d["soxl_vol"].shift(1)   # that (prior) session's SOXL volume

    # Only use rows that exist: first bar has no prior session.
    valid = soxl_prev.notna() & (soxl_prev > 0)
    trig = valid & (soxs_prev >= 0.5 * soxl_prev)

    out[trig] = 1  # long during the next session, exited at that close
    return out


RULES = {"soxs_crowded_short_ratio": rule_soxs_crowded_short_ratio}