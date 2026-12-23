#!/usr/bin/env python3
"""Steady Meridian Equities: a deliberately boring stocks-week bot.

Long-only and tiny: SPY 2 + QQQ 2 as the core, AAPL 1 + NVDA 1 as a
tilt, plus even-leg SPY round trips for tagged fills, flattened before
the final close. Orders carry client_order_id mf1.<commit8>.<n> where
commit8 comes from COMMIT8 and n from ORDER_COUNTER_START, so every
fill is attributable to the frozen repo commit. The API key is read
from PREDICTED_API_KEY and is never printed or stored in the repo.
"""
import json
import os
import sys
import time
import urllib.request

API = "https://api.predicted.gg/v1"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
CORE = [("SPY", 2), ("QQQ", 2)]
TILT = [("AAPL", 1), ("NVDA", 1)]
MAX_GROSS_SHARES = 8       # hard ceiling across all names
MAX_PER_NAME = 3           # no single name may exceed this
DAILY_LOSS_LIMIT_USD = 25.0  # past this day loss, no new buys


class Bot:
    def __init__(self):
        self.key = os.environ["PREDICTED_API_KEY"]
        self.commit8 = os.environ["COMMIT8"]
        if len(self.commit8) != 8:
            raise SystemExit("COMMIT8 must be 8 chars")
        self.n = int(os.environ.get("ORDER_COUNTER_START", "1"))

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            API + path, data=data, method=method,
            headers={"Authorization": "Bearer " + self.key,
                     "User-Agent": UA,
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())

    def next_tag(self):
        tag = "mf1.%s.%d" % (self.commit8, self.n)
        self.n += 1
        return tag

    def guard(self, symbol, side, qty):
        """Pre-trade checks for buys: caps plus the daily loss guard."""
        if side != "buy":
            return
        held = {p["symbol"]: float(p.get("qty", 0)) for p in self.positions()}
        if sum(held.values()) + qty > MAX_GROSS_SHARES:
            raise SystemExit("gross cap %d would be breached" % MAX_GROSS_SHARES)
        if held.get(symbol, 0) + qty > MAX_PER_NAME:
            raise SystemExit("per-name cap %d for %s" % (MAX_PER_NAME, symbol))
        account = self.call("GET", "/account")
        day_pl = float(account.get("day_pl", account.get("daily_pl", 0)) or 0)
        if day_pl <= -DAILY_LOSS_LIMIT_USD:
            raise SystemExit("daily loss guard tripped: %.2f" % day_pl)

    def order(self, symbol, side, qty):
        self.guard(symbol, side, qty)
        body = {"symbol": symbol, "asset_class": "stock", "side": side,
                "qty": str(qty), "type": "market", "time_in_force": "day",
                "client_order_id": self.next_tag()}
        out = self.call("POST", "/orders", body)
        print(symbol, side, qty, out.get("id"), out.get("status"))
        return out

    def positions(self):
        return self.call("GET", "/positions").get("positions", [])

    def status(self):
        print(json.dumps(self.call("GET", "/account"), indent=2))
        print(json.dumps(self.positions(), indent=2))


def main(argv):
    bot = Bot()
    cmd = argv[1] if len(argv) > 1 else "status"
    if cmd == "status":
        bot.status()
    elif cmd == "core":
        for symbol, qty in CORE + TILT:
            bot.order(symbol, "buy", qty)
    elif cmd == "round-trips":
        legs = int(argv[2]) if len(argv) > 2 else 6
        wait = float(argv[3]) if len(argv) > 3 else 20
        # Even legs only, 2..12: each buy pairs with a sell, so a round
        # trip always ends flat instead of stranding one share.
        if legs % 2 or not 2 <= legs <= 12:
            print("legs must be even and within 2..12", file=sys.stderr)
            return 2
        for i in range(legs):
            bot.order("SPY", "buy" if i % 2 == 0 else "sell", 1)
            time.sleep(wait)
    elif cmd == "flatten":
        # Final-session exit: sell every long before the close so the
        # week ends flat. Sells intentionally skip the buy-side guard.
        for pos in bot.positions():
            qty = int(float(pos.get("qty", 0)))
            if qty > 0:
                bot.order(pos["symbol"], "sell", qty)
    else:
        print(__doc__)
        return 2
    print("next counter:", bot.n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
