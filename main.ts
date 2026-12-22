import { createInterface } from 'node:readline'

const history = new Map<string, number[]>()
const scales = new Map<string, bigint>()
const horizon = process.argv.includes('--full-dev') ? 136 : 72
let warmup = 0, peak = 0, trades = 0
let strongBars = 0

function signal(bar: any) {
  const symbol = bar.symbol
  const prices = history.get(symbol) ?? [Number(bar.o)]
  prices.push(Number(bar.c))
  if (prices.length > 13) prices.shift()
  history.set(symbol, prices)
  const last = prices.length - 1
  const price = prices[last]
  const change = (hours: number) => price / prices[Math.max(0, last - hours)] - 1
  const momentum = .4 * change(3) + .35 * change(6) + .25 * change(12)
  let ema = prices[0], squares = 0
  for (let i = 1; i <= last; i++) {
    ema += (prices[i] - ema) / 3
    squares += (prices[i] / prices[i - 1] - 1) ** 2
  }
  const risk = Math.sqrt((squares + 3 * .006 ** 2) / (last + 3))
  const priorRisk = Math.sqrt((squares - change(1) ** 2 + 3 * .006 ** 2) / (last + 2))
  return {symbol, close: BigInt(bar.c), score: momentum / risk, above: price > ema,
          spike: change(1) > 2.5 * priorRisk}
}

function decide(batch: any) {
  const rows = batch.bars.map(signal).sort((a, b) => b.score - a.score)
  const breadth = rows.filter(r => r.score > 0 && r.above).length / scales.size
  strongBars = breadth >= .6 ? strongBars + 1 : 0
  const age = batch.seq - warmup
  if (age < 0) return []
  trades += batch.fills.filter(f => f.status === 'filled').length
  const account = batch.account
  const equity = Number(account.equity_quote_units)
  let cash = Number(account.cash_quote_units)
  peak = Math.max(peak, equity)
  const dd = 1 - equity / peak
  const confirmation = 8
  const confirmed = strongBars >= confirmation
  const budget = (confirmed ? .90 : .03) * (dd >= .16 ? 0 : dd >= .10 ? .35 : 1)
  const leaders = rows.filter(r => r.score > (confirmed ? 1.5 : 0) && r.above && !r.spike)
    .slice(0, confirmed ? 4 : 2)
  const total = leaders.reduce((s, r) => s + Math.sqrt(r.score), 0)
  const orders: any[] = []
  const rebalance = age % 6 === 0 || strongBars === confirmation
  const remaining = 11 - trades
  const reserve = age >= 52 && remaining > 0 && age < horizon - 6
  for (const row of rows) {
    const {symbol, close, score} = row
    const pos = account.positions.find(p => p.symbol === symbol)
    const qty = BigInt(pos?.qty ?? 0)
    const value = Number(qty * close / scales.get(symbol)!)
    const base = {symbol, client_id: batch.seq + '-' + symbol, max_slippage_bps: 150}
    const exit = score < -.75 || dd >= .16 || value < .955 * Number(pos?.cost_quote_units ?? 0)
    const target = leaders.includes(row)
      ? equity * Math.min(.245, budget * Math.sqrt(score) / total) : 0
    const delta = target - value
    const rotate = reserve && age >= 53 && value < 10e6 && orders.length < remaining
    if (qty && (exit || rotate || ((rebalance || dd >= .10) && delta < -.06 * equity))) {
      const sell = exit || rotate || !target ? qty : qty * BigInt(Math.floor(-delta)) / BigInt(value)
      orders.push({...base, side: 'sell', qty: String(sell)})
    } else if (age < horizon - 6 && dd < .16) {
      // Size for two legs per rotation. Only confirmed fills reduce remaining.
      const normal = rebalance && !exit && (confirmed || age === 0)
        && delta > (age === 0 ? .005 : .06) * equity
      const small = reserve && !qty && !row.spike && orders.length < Math.ceil(remaining / 2)
      if (!normal && !small) continue
      const amount = Math.floor(Math.min(normal ? delta : 5e6, cash / 1.002, .245 * equity - value))
      if (amount < 2e6) continue
      orders.push({...base, side: 'buy', notional_quote_units: String(amount)})
      cash -= Math.ceil(amount * 1.002)
    }
  }
  return orders
}

for await (const line of createInterface({input: process.stdin})) {
  const msg = JSON.parse(line)
  if (msg.type === 'hello') {
    warmup = msg.warmup_bars ?? 0
    peak = Number(msg.capital.quote_units)
    for (const s of msg.symbols)
      scales.set(s.symbol, 10n ** BigInt(s.qty_scale + s.price_scale - msg.capital.quote_scale))
  } else if (msg.type === 'batch') {
    console.log(JSON.stringify({type: 'reply', seq: msg.seq, orders: decide(msg)}))
  } else if (msg.type === 'done') {
    process.stdin.unref?.()
    break
  }
}
