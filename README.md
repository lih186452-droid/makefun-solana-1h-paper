![make.fun bounty](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d.svg)
![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d/lih186452-droid/makefun-solana-1h-paper/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-1071b92d/lih186452-droid/makefun-solana-1h-paper/reward.svg)

[make.fun bounty](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-1071b92d)

# Solana hourly rotation

The bot starts with up to 10% of equity in first-bar leaders. It scales up when at least five of seven symbols show positive momentum above their short EMA for three consecutive closes. With all seven participating, target exposure reaches 95%.

## Trading rules

- Blend 3-, 6- and 12-hour returns with weights of 40%, 35% and 25%. Short histories start at the first available open. Divide by hourly root mean square returns, stabilized with three initial observations at 0.6%.
- Rank up to four symbols above a five-period EMA with scores over one. The opening probe accepts any positive score. Allocate by square root of score, capped at 24.5% each. Unallocated capital stays in cash.
- Rebalance at confirmation and every four hours. Ignore routine changes within four percentage points of equity. Check exits hourly for nonpositive momentum, a close at or below the EMA, or a loss over 5.5% from cost.
- At 10% portfolio drawdown, reduce the exposure budget to 35% of normal. At 16%, seek to exit all positions. Gaps and rejected orders can delay exits.
- From hour 48, if fewer than eight fills have arrived, allow small 5 USDC orders in unheld symbols. Stop buying in the last six bars. Fills depend on execution.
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
| **0–135** | **-3.258** | **-8.906** | **+5.648** | **24** | **3.258** |
| 0–71 | -3.258 | -7.085 | +3.827 | 24 | 3.258 |
| 8–79 | -0.588 | -2.891 | +2.303 | 27 | 3.386 |
| 16–87 | -1.338 | -6.629 | +5.290 | 10 | 1.338 |
| 24–95 | -2.384 | +1.874 | -4.257 | 20 | 2.384 |
| 32–103 | -1.406 | +0.017 | -1.423 | 18 | 1.406 |
| 40–111 | -0.845 | -0.605 | -0.239 | 18 | 1.160 |
| 48–119 | -0.088 | -4.870 | +4.782 | 8 | 0.088 |
| 56–127 | -0.954 | -4.347 | +3.392 | 10 | 0.954 |
| 64–135 | -0.045 | -3.039 | +2.993 | 8 | 0.052 |

Across nine rolling windows, the bot beat buy-and-hold **6/9 times (66.7%)**. Mean returns were -1.212% versus -3.064%. Mean excess was +1.852 percentage points and median excess was +2.993. Fills averaged 15.9 and ranged from 8 to 27. Worst drawdown was 3.386%.

Before breadth confirmation, the baseline averaged 62.3 fills and -0.357 points of excess per window. The revised strategy reduced turnover and losses. All nine bot returns remained negative. The windows overlap and informed the revision, so they provide limited evidence about future performance. The bot missed both positive benchmark windows. In a synthetic test with every symbol rising 0.3% hourly, frequent changes among nearly tied leaders contributed to 64 fills and the bot gained 13.39% versus 23.70% for buy-and-hold.
