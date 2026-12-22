"""Cold-start protocol replay with integer accounting."""
import gzip
import json
from pathlib import Path
from statistics import mean, median
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    ROOT.parent / "u-bryanphan-solana-1h-bar-paper-1071b92d-kit" / "dataset")
INITIAL = 10_000_000_000
symbols = json.loads((DATA / "manifest.json").read_text())["symbols"]
scale = {}
series = {}
for meta in symbols:
    name = meta["symbol"]
    scale[name] = 10 ** (meta["price_scale"] + meta["qty_scale"] - 6)
    with gzip.open(DATA / meta["file"], "rt") as stream:
        series[name] = [dict(json.loads(line), symbol=name) for line in stream]
frames = [dict(zip(series, group)) for group in zip(*series.values(), strict=True)]
assert all(len({bar["t"] for bar in frame.values()}) == 1 for frame in frames)


def net(gross):
    return gross * 9985 // 10000


def replay(window):
    cash = peak = INITIAL
    dd = trades = rejected = 0
    qty = dict.fromkeys(series, 0)
    cost = qty.copy()
    pending = []
    seen = set()
    args = ["node", str(ROOT / "main.ts")]
    if len(window) == 136:
        args.append("--full-dev")
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as bot:
        def send(**msg):
            print(json.dumps(msg), file=bot.stdin, flush=True)

        send(type="hello", protocol="agent-fun/bars-replay/v1", seed="0",
             symbols=symbols, capital=dict(quote="USDC", quote_scale=6,
                                         quote_units=str(INITIAL)),
             bar_interval="1h", first_close_ms=next(iter(window[0].values()))["t"],
             caps=dict(max_weight_bps=2500, max_orders_per_bar=16,
                       max_open_positions=10, min_notional_quote_units="1000000"),
             fees=dict(fee_bps=10, slippage_bps=5), latency_bars=1, warmup_bars=0)
        for i, bars in enumerate(window):
            fills = []
            for order in pending:
                s = order["symbol"]
                price = int(bars[s]["o"])
                prior = int(window[i-1][s]["c"])
                buy = order["side"] == "buy"
                gap = price - prior if buy else prior - price
                gross = (int(order["notional_quote_units"]) if buy else
                         int(order["qty"]) * price // scale[s])
                amount = net(gross) * scale[s] // price if buy else int(order["qty"])
                ok = gross >= 1_000_000 and gap * 10000 <= prior * (order["max_slippage_bps"] - 5)
                if buy:
                    assert gross <= cash
                    opening = cash + sum(qty[k] * int(bars[k]["o"]) // scale[k] for k in qty)
                    ok &= (qty[s] * price // scale[s] + gross) * 4 <= opening
                else:
                    assert order["side"] == "sell" and 0 < amount <= qty[s]
                fills.append(dict(client_id=order["client_id"], symbol=s, side=order["side"],
                                  status="filled" if ok else "rejected", qty=str(amount if ok else 0)))
                if not ok:
                    rejected += 1
                    continue
                trades += 1
                if buy:
                    cash -= gross
                    cost[s] += gross
                    qty[s] += amount
                else:
                    cash += net(gross)
                    cost[s] -= cost[s] * amount // qty[s]
                    qty[s] -= amount
            marks = {s: qty[s] * int(bars[s]["c"]) // scale[s] for s in qty}
            equity = cash + sum(marks.values())
            peak = max(peak, equity)
            dd = max(dd, 100 * (1 - equity / peak))
            account = dict(cash_quote_units=str(cash), equity_quote_units=str(equity),
                           positions=[dict(symbol=s, qty=str(qty[s]), cost_quote_units=str(cost[s]))
                                      for s in qty if qty[s]])
            send(type="batch", seq=i, t=next(iter(bars.values()))["t"],
                 bars=list(bars.values()), fills=fills, account=account)
            reply = json.loads(bot.stdout.readline())
            assert reply["type"] == "reply" and reply["seq"] == i
            pending = reply["orders"]
            assert len(pending) <= 16
            assert sum(int(o.get("notional_quote_units", 0)) for o in pending) <= cash
            for order in pending:
                assert order["client_id"] not in seen
                seen.add(order["client_id"])
        send(type="done", seq=len(window), reason="end", account=account)
        bot.stdin.close()
        assert bot.wait(timeout=5) == 0
    final = cash + sum(map(net, marks.values()))
    dd = max(dd, 100 * (1 - final / peak))
    benchmark = INITIAL % len(series)
    for s in series:
        units = net(INITIAL // len(series)) * scale[s] // int(window[0][s]["o"])
        benchmark += net(units * int(window[-1][s]["c"]) // scale[s])
    return (100 * (final / INITIAL - 1), 100 * (benchmark / INITIAL - 1),
            100 * (final - benchmark) / INITIAL, trades, dd, rejected)


print("bars       bot%     B&H%   excess_pp  fills   DD%  rejects")
results = []
for start, size in [(0, len(frames))] + [(j, 72) for j in range(0, len(frames)-71, 8)]:
    row = replay(frames[start:start+size])
    print(f"{start:02}-{start+size-1:<3} {row[0]:8.3f} {row[1]:8.3f} {row[2]:9.3f}"
          f" {row[3]:6} {row[4]:7.3f} {row[5]:5}")
    if size == 72:
        results.append(row)
pnl, hold, excess, counts, drawdowns, rejects = zip(*results)
print(f"Rolling means {mean(pnl):.3f}% vs {mean(hold):.3f}%, excess {mean(excess):.3f} pp,"
      f" wins {mean(x > 0 for x in excess):.1%}, median excess {median(excess):.3f} pp,"
      f" fills {mean(counts):.1f} ({min(counts)}-{max(counts)}), worst DD {max(drawdowns):.3f}%")
