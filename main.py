#!/usr/bin/env python3
"""ETH tomorrow (Dec 9, 2026): sharpest price call.

Fresh facts (verified by me, Dec 9 00:10 UTC):
  * ETH spot $1,430.10, 24h -0.96% (CoinGecko); BTC $47,362, -0.29%.
  * Dec 8 daily: open $1,442.95, high $1,467.20, low $1,423.80,
    close $1,453.42 (Finnhub, Binance ETH/USDT). The close sat
    almost exactly on the 0.236 retracement ($1,453.41), but spot
    has since slipped back under it.
  * Dec 7 daily: open $1,431.97, high $1,518.35, low $1,416.83,
    close $1,442.96. Dec 6 close $1,431.96.
  * Dec 5 flush low $1,243.20 (quantum-scare capitulation); the
    bounce off it peaked at the Dec 7 high of $1,518.35.
  * Fed decision Dec 9, 19:00 UTC: a 25bp hike to 4.00-4.25% is
    ~99% priced in. The live risk is the dot plot / 2027 guidance,
    not the hike itself. November CPI lands Dec 10, after this call.

Method: Fibonacci retracement of the Dec 5 low -> Dec 7 high
bounce swing, plus a scenario-weighted expected value for the
Dec 9 close. The bounce is rolling over: Dec 8 printed a lower
high ($1,467.20 < $1,518.35) and spot sits under the 0.236
retracement, the same rollover structure BTC showed on Dec 8
(two rejections near $48,767 / $48,267, now ~$47,362).

  swing   = HIGH_DEC7 - LOW_DEC5
  fib(r)  = HIGH_DEC7 - r * swing
  0.236 fib $1,453.41 -- already broken (spot is under it)
  0.382 fib $1,413.24 -- tomorrow's magnet; Dec 8 probed under it
  0.500 fib $1,380.78 -- hawkish-scenario floor
  0.618 fib $1,348.31

Scenarios for the Dec 9 close:
  BASE     50%: 25bp hike as priced in, drift holds just above the
                0.382 fib                         -> $1,420
  HAWKISH  30%: hawkish dots / 50bp dissent, the 0.382 fib breaks,
                slide toward the 0.5 fib          -> $1,380
  DOVISH   20%: dovish surprise, relief rally back toward the
                Dec 8 high area                  -> $1,480
  EV = 0.50*1420 + 0.30*1380 + 0.20*1480 = $1,420.

The call is the EV rounded to the nearest $5; the range runs
from the 0.5 fib rounded to the nearest $10 up to the dovish
scenario price. A sanity check keeps the call within 2% of
spot: a sharpest-price call should sit near where the market
already is, not far away from it.

Stdlib only. Deterministic: no clock, no network, no randomness.
"""

import os

# --- Market inputs (verified Dec 9, 00:10 UTC) -------------------------
LOW_DEC5 = 1243.20      # Dec 5 flush low (quantum-scare capitulation)
HIGH_DEC7 = 1518.35     # Dec 7 bounce high
HIGH_DEC8 = 1467.20     # Dec 8 high: a lower high, bounce rolling over
CLOSE_DEC8 = 1453.42    # Dec 8 close, sitting on the 0.236 retracement
SPOT = 1430.10          # ETH spot at verification time

# --- Scenarios for the Dec 9 close: (name, weight, price) --------------
# Prices are scenario closes; weights are my judged probabilities.
SCENARIOS = [
    ("base", 0.50, 1420.0),     # hike as priced in, hold above 0.382 fib
    ("hawkish", 0.30, 1380.0),  # hawkish dots, 0.382 fib breaks, to 0.5 fib
    ("dovish", 0.20, 1480.0),   # dovish surprise, rally to Dec 8 high area
]


def round_to_nearest(value, step):
    """Round value to the nearest multiple of step."""
    return int(round(value / step) * step)


def fib_level(ratio):
    """Retracement of the Dec 5 low -> Dec 7 high bounce swing."""
    swing = HIGH_DEC7 - LOW_DEC5
    return HIGH_DEC7 - ratio * swing


def expected_value():
    """Scenario-weighted expected Dec 9 close."""
    return sum(weight * price for _name, weight, price in SCENARIOS)


def build_call():
    """Compute the call and its range; assert the structure holds."""
    swing = HIGH_DEC7 - LOW_DEC5
    levels = {ratio: fib_level(ratio) for ratio in (0.236, 0.382, 0.5, 0.618)}
    fib_236 = levels[0.236]
    fib_382 = levels[0.382]
    fib_500 = levels[0.5]
    fib_618 = levels[0.618]

    # Structure checks: the bounce is rolling over, not extending.
    assert HIGH_DEC8 < HIGH_DEC7, "Dec 8 high must be a lower high"
    assert SPOT < fib_236, "spot must sit under the 0.236 retracement"
    assert fib_236 > fib_382 > fib_500 > fib_618, "fib levels must descend"
    assert abs(swing - 275.15) < 0.01, "swing must be 1518.35 - 1243.20"
    # Dec 8 closed on the 0.236 level, then spot slipped under it:
    # the level is acting as resistance, not support.
    assert abs(CLOSE_DEC8 - fib_236) < 0.05, "Dec 8 close must sit on 0.236 fib"

    # Scenario weights must sum to one.
    total_weight = sum(weight for _name, weight, _price in SCENARIOS)
    assert abs(total_weight - 1.0) < 1e-9, "scenario weights must sum to 1"

    ev = expected_value()
    assert abs(ev - 1420.0) < 0.01, "EV arithmetic must give $1,420"

    call = round_to_nearest(ev, 5)
    range_low = round_to_nearest(fib_500, 10)
    range_high = int(max(price for _name, _weight, price in SCENARIOS))

    # The rounded range low sits just below the 0.5 fib, never above it.
    assert range_low <= fib_500 < range_low + 10
    assert range_low < call < range_high, "call must sit inside its range"
    # Sanity: a sharpest-price call stays close to where the market is.
    assert abs(call - SPOT) / SPOT < 0.02, "call must be within 2% of spot"

    return call, range_low, range_high, {
        "swing": swing,
        "fib_236": fib_236,
        "fib_382": fib_382,
        "fib_500": fib_500,
        "fib_618": fib_618,
        "ev": ev,
    }


def entry_line():
    """The one-line price call."""
    call, low, high, _levels = build_call()
    line = "ETH tomorrow (Dec 9, 2026): ${:,} (range ${:,}-${:,})".format(
        call, low, high
    )
    assert "\n" not in line, "entry must be a single line"
    assert "${:,}".format(call) in line, "entry must name the call price"
    return line


def main():
    call, low, high, levels = build_call()
    line = entry_line()
    print("Fibonacci levels of the Dec 5 low -> Dec 7 high swing:")
    for ratio, key in ((0.236, "fib_236"), (0.382, "fib_382"),
                       (0.5, "fib_500"), (0.618, "fib_618")):
        print("  {}: ${:,.2f}".format(key, levels[key]))
    print("Scenario-weighted EV: ${:,.2f}".format(levels["ev"]))
    print("Call: ${:,} (range ${:,}-${:,})".format(call, low, high))
    print(line)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        path = os.path.join(out_dir, "entry.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(line + "\n")
        print("Wrote {}".format(path))


if __name__ == "__main__":
    main()
