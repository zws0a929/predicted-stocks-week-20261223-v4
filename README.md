# Steady Meridian Equities — predicted stocks week

[![make.fun](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/zws0a929/predicted-stocks-week-20261223-v4/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/zws0a929/predicted-stocks-week-20261223-v4/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)

Join make.fun: https://make.fun/r/81228bnq

A low-risk, long-only week on predicted.gg:

- Core: SPY 2 shares + QQQ 2 shares
- Tilt: AAPL 1 share + NVDA 1 share
- Even-leg SPY round trips (2–12 legs) for tagged fills
- Daily loss guard, gross/per-name caps, flatten before close
- Orders tagged `mf1.<commit8>.<n>` via COMMIT8 + counter env

Risk controls: a $25 daily-loss guard blocks new buys, gross exposure
caps at 8 shares with at most 3 in any name, round trips take an even
2–12 legs so they end flat, and `flatten` exits everything before the
final close. Tags continue across sessions via `ORDER_COUNTER_START`
(the next counter prints after each run). If the daily-loss guard trips,
only flattening sells are allowed for the rest of that session — the
book is never averaged down into a falling tape, and no new core is
added after a guard trip until the next trading day.

`main.py` copies `PREDICTED.json` (bind proof) to `/output` atomically
(staging file, fsync, chmod 0644, `os.replace`, size + sha256 verify);
`bot.py` trades with `PREDICTED_API_KEY` from the environment.
