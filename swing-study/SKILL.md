---
name: swing-study
description: Swing-trading STUDY assistant for NSE stocks (1 week – 1.5 month holds). Uses a tested rule (Nifty regime + top-15 momentum + pullback to 20DMA, SL 2 ATR, T1 1R, T2 2R, fixed ₹ risk per trade) with Screener.in fundamentals. Scans Nifty 500 for setups, tracks a watch list, explains the reasons and re-runs the backtests. Use when the user types /swing-study or asks for swing stocks, a swing scan, swing setups, a status check or trade reasons. Study only, never places orders.
---

# Swing Study (educational)

**Always say:** this is study / paper trading only, not investment advice. The author is not SEBI registered.
Be honest about win rates and never promise returns.

## Safety rules (never break)
- Never place, modify or cancel orders. This skill only reads public price data.
- No personalised "buy this much" advice. Give the rule-based list, the math and the reasons; the user decides.
- Paper trade first. Use real money only after you understand the rule and its losing streaks.

## Setup (once)
```
pip install pandas numpy yfinance requests beautifulsoup4 tabulate
```
Work folder: any folder, e.g. `~/swing-study-work/`. Keep the watch list there as `swing_active.json`.

## The rule (v2, see reference/evidence.md)
1. **Regime:** Nifty close > 200DMA. If OFF, say so and suggest waiting / cash.
2. **Universe:** Nifty 500, Large + Mid caps only (Nifty 100 + Midcap 150), price > 200DMA, 20-day avg turnover > ₹5 Cr.
3. **Momentum rank:** 6-month return ÷ annualised volatility. Take the **top 15** (top 25 = watch list).
4. **Entry:** pullback to the 20DMA. Buy zone = 20DMA … 20DMA × 1.01. Trigger = the day's low touches the zone and the day closes **green above the 20DMA**. Never chase extended stocks.
5. **Exits:** entry ≈ 20DMA × 1.005. SL = entry − 2 × ATR(14). T1 = +1R (book half / trail SL to cost). T2 = +2R. Time stop ≈ 30 sessions.
6. **Size:** qty = min(₹1,000 ÷ R, ₹20,000 ÷ entry), at least 1 (edit `RISK` / `CAP_PER_STOCK` in scan.py). Max ~2 stocks per sector.
7. **Fundamental sanity (Screener):** flag ⚠️ PE > 100, ROCE/ROE < 10, negative operating cash flow, promoter < 25%, high D/E (not banks/NBFCs). Skip negative-CFO loss makers.
8. **Secondary:** RSI(2) < 10 on a top-25 stock above its 200DMA = mean-reversion bounce. High win rate, tiny edge; mention, don't push.

## Tasks
### 1. New scan
```
PYTHONIOENCODING=utf-8 python <skill>/scripts/scan.py <work>/swing_<YYYY-MM-DD> --fund 8
```
`--cached` reuses that day's prices.pkl. yfinance data is end-of-day; before 15:30 IST the last row is partial, so say so.
Show: Stock | Buy zone | SL | T1 | T2 | SL% / T1% / T2% | Qty | Status (SIGNAL / near zone / wait dip / wait reclaim),
then one fundamentals line per stock with ⚠️ flags, sector overlap and the honest odds. Offer to add new setups to `swing_active.json`.

### 2. Status
`python <skill>/scripts/track.py <work>/swing_active.json`
Per stock: % away from the zone, bounce signal today, and for entered trades P&L, T1 hit (trail SL to cost), SL hit, time stop.
`swing_active.json` = list of `{"sym","zone_lo","zone_hi","sl","t1","t2","added":"YYYY-MM-DD","entered":null | {"date","price","qty"}}`.

### 3. Reasons
Explain regime → momentum → trend filter → pullback entry → ATR exits with the evidence, then each stock's rank, 6-month return,
distance to 20DMA, ATR%, RSI(2) and Screener data. End with the honest odds (≈5/10 hit T1, ≈3/10 hit T2, 3–4 hit SL) and "don't chase".

### 4. Re-validate
After a scan: `python scripts/backtest/winrate_bt.py <OUT>` and `python scripts/backtest/regime_bt.py <OUT>`.
`momentum_bt.py` needs ~10 years of data: re-download with `period="10y"` into a separate folder first.
