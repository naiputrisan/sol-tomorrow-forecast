#!/usr/bin/env python3
"""SOL Tomorrow: The Sharpest Call Wins -- make.fun entry.

Reads the market snapshot shipped in data.json (captured at build time,
2026-12-05 03:35 UTC), applies a small rule-based mean-reversion model,
and writes the one-to-two sentence price call to /output/entry.txt.

The sandbox has no network, so everything the program runs is in this
repository: the snapshot is the input, the model is the code, and the
call is the output. Fully deterministic: same files, same text.
"""

import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUTPUT_PATH = Path(os.environ.get("OUTPUT_DIR", "/output")) / "entry.txt"

# Fraction of the flush range the model expects to retrace by tomorrow.
RETRACE_FRACTION = 0.25
# Width of the forecast band above the retracement centre, in dollars.
BAND_WIDTH_USD = 2


def load_snapshot():
    with open(HERE / "data.json", encoding="utf-8") as fh:
        return json.load(fh)


def forecast(snapshot):
    """Return (low, high, invalidation) for tomorrow's SOL close."""
    sol = snapshot["sol"]
    prior_close = sol["prior_daily_close_usd"]
    flush_low = sol["flush_low_usd"]

    # After a waterfall flush, the model expects a partial retracement:
    # the price recovers a quarter of the flush range, then stalls while
    # the wider market stays risk-off. A full V-recovery needs a BTC
    # reversal first, and none is in the snapshot.
    centre = flush_low + RETRACE_FRACTION * (prior_close - flush_low)
    low = round(centre)
    high = low + BAND_WIDTH_USD

    # The call is wrong if tomorrow's close breaks the flush low.
    invalidation = int(flush_low)
    return low, high, invalidation


def build_call(snapshot, low, high, invalidation):
    sol = snapshot["sol"]
    btc = snapshot["btc"]
    sol_drop = abs(sol["change_24h_pct"])
    btc_drop = abs(btc["change_24h_pct"])
    return (
        f"SOL closes tomorrow at ${low}\u2013${high}: after a {sol_drop:.1f}% "
        f"market-wide flush to a ${invalidation} low, forced selling looks "
        f"exhausted and SOL is already reclaiming ground, but with BTC still "
        f"down {btc_drop:.1f}% there is no fuel for a V-shaped recovery. "
        f"Invalidated by a daily close below ${invalidation}."
    )


def main():
    snapshot = load_snapshot()
    low, high, invalidation = forecast(snapshot)
    text = build_call(snapshot, low, high, invalidation)

    # The gate: 1-300 UTF-8 characters, not only whitespace, one or two
    # sentences. Count sentence ends, not decimal points: strip the
    # numbers first so "17.6%" does not inflate the count.
    assert 1 <= len(text) <= 300, f"entry is {len(text)} chars"
    assert text.strip(), "entry is blank"
    import re

    sentences = [s for s in re.split(r"[.!?]\s+", text.strip()) if s]
    assert 1 <= len(sentences) <= 2, f"entry has {len(sentences)} sentences"

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
