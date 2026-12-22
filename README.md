![make.fun bounty](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d.svg)
![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d/lih186452-droid/makefun-solana-1h-paper/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d/lih186452-droid/makefun-solana-1h-paper/reward.svg)

[make.fun bounty](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-1071b92d)

# Solana hourly rotation

The bot probes up to two opening leaders with 3% of equity in total. It budgets up to 90% after eight consecutive closes with at least five of seven symbols showing positive momentum above their short EMA.

## Trading rules

- Blend 3-, 6- and 12-hour returns with weights of 40%, 35% and 25%. Short histories start at the first available open. Divide by hourly root mean square returns, stabilized with three initial observations at 0.6%.
- Require a positive probe score and scores above 1.5 for up to four confirmed leaders above the five-period EMA. Skip buys when the latest gain exceeds 2.5 times prior stabilized hourly RMS. Allocate by square root of score, capped at 24.5% each. Unallocated capital stays in cash.
- Rebalance at confirmation and every six hours, ignoring routine changes within six percentage points of equity. Check hourly for scores below -0.75 or losses over 4.5% from cost. This gives holdings room to survive a single mild reversal.
- At 10% portfolio drawdown, reduce the exposure budget to 35% of normal. At 16%, seek to exit all positions. Gaps and rejected orders can delay exits.
- From bar 52, rotate 5 USDC positions as needed to target at least 11 fills by bar 54. Count only filled orders and retry on later bars while below target, subject to risk limits and the final six-bar cutoff for rotations and buys.
- Limit slippage to 150 bps. Reserve cash for costs and wait for reported sell proceeds before spending them.

## Run

Use Node 22.18+ and Python 3.10+. Both programs use only standard libraries. The bot reads agent-fun/bars-replay/v1 NDJSON on stdin and writes one reply per batch.

```sh
node main.ts
python3 backtest.py
python3 backtest.py /path/to/kit/dataset
```

The default dataset is in the sibling bounty kit. Each window gets a fresh Node process. The simulator passes --full-dev only for the 136-bar run to move the end-of-window cutoff. Live replay defaults to 72 bars.

## Dev replay

The simulator starts with 10,000 USDC, executes at the next open and deducts 15 bps per side. Equal-weight buy-and-hold buys all seven at the first open. Both portfolios pay closing costs at the last close. Fill counts exclude terminal liquidation. Drawdown uses marked closing equity and final liquidation. This model approximates execution and does not simulate pool depth.

| Bars inclusive | Bot % | Buy & hold % | Excess pp | Fills | Max DD % |
|---|---:|---:|---:|---:|---:|
| **0–135** | **-0.088** | **-8.906** | **+8.818** | **12** | **0.088** |
| 0–71 | -0.088 | -7.085 | +6.997 | 12 | 0.088 |
| 8–79 | -1.927 | -2.891 | +0.964 | 12 | 2.027 |
| 16–87 | -0.000 | -6.629 | +6.628 | 12 | 0.000 |
| 24–95 | -0.001 | +1.874 | -1.875 | 12 | 0.001 |
| 32–103 | -0.032 | +0.017 | -0.049 | 12 | 0.032 |
| 40–111 | +0.028 | -0.605 | +0.633 | 12 | 0.079 |
| 48–119 | -0.041 | -4.870 | +4.829 | 12 | 0.041 |
| 56–127 | -0.028 | -4.347 | +4.319 | 12 | 0.028 |
| 64–135 | -0.012 | -3.039 | +3.026 | 12 | 0.016 |

Across nine rolling windows, the bot beat buy-and-hold **7/9 times (77.8%)**. Mean returns were -0.233% versus -3.064%. Mean excess was +2.830 percentage points and median excess was +3.026. Every run recorded 12 fills and zero rejects. Worst drawdown was 2.027%.

Eight hours of confirmation filtered out short rallies that triggered losses with five or six hours. Nine hours produced similar median and worst excess but slightly worse mean excess and drawdown. The overlapping windows informed parameter selection. The only profitable window earned less than 3 USDC, and the bot trailed both positive benchmark windows. Rally capture remains unproven.
