# Why this rule: backtest evidence

Nov 2026 · yfinance daily data · current Nifty 500 members (so survivorship bias applies) · no charges or slippage.
Scripts are in `scripts/backtest/` (each takes a folder with prices.pkl + snapshot.csv; `scan.py` writes both).

| Test | Result | Takeaway |
|---|---|---|
| 55-day breakout + 1.5× volume, +10/−6% | ~no edge, avg ≈ 0 | Don't buy breakouts / highs |
| Monthly momentum rotation, top-20 Large+Mid, ~9 years (momentum_bt.py) | CAGR 23.6%, maxDD −20% vs Nifty ~12% | Momentum is the real edge |
| Momentum top-15 + pullback to 20DMA, SL 2ATR (winrate_bt.py, 3 years) | T1 = 1R hit 52%, 1.5R 40%, 2R 30%; ≈ +0.1R/trade | Small positive edge; stick to the plan |
| Same rule, last 3 months (regime_bt.py) | 18% win, −3.7%/trade | Weak regimes hurt; be selective |
| RSI(2) < 10 above 200DMA, exit close > 5DMA | 62–65% win, ≈ +0.2%/trade | High win rate, tiny edge; secondary only |
| Nifty regime filter (Nifty > 200DMA) | Cuts drawdowns | Trade longs only when regime is ON |

Honest framing:
- About 5 in 10 reach T1, about 3 reach T2, 3–4 hit SL.
- Expectancy is small. The edge comes from discipline and position sizing, not prediction.
- Past backtests do not guarantee future results. Study only, not investment advice.
