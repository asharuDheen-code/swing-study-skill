# Swing Study – Claude skill (NSE, educational)

A Claude Code skill that scans **Nifty 500** for swing setups with one tested rule:
**Nifty regime + top-15 momentum + pullback to the 20DMA**, SL 2×ATR, targets 1R / 2R, fixed ₹ risk per trade,
plus Screener.in fundamentals checks. It also tracks your watch list and re-runs the backtests.

> ⚠️ **Educational / paper trading only. Not investment advice. Not SEBI registered.**
> It never places orders. Backtests have survivorship bias and no charges; past results don't guarantee future results.

## Malayalam: എങ്ങനെ ഉപയോഗിക്കാം
1. Claude Code install ചെയ്യുക (https://claude.com/claude-code).
2. ഈ repo download ചെയ്യുക (Code → Download ZIP), `swing-study` folder `~/.claude/skills/` ഉള്ളിൽ ഇടുക.
3. Python packages: `pip install pandas numpy yfinance requests beautifulsoup4 tabulate`
4. Claude Code-ൽ `/swing-study` type ചെയ്യുക → "New scan" ചോദിക്കുക.
5. ആദ്യം paper trade ചെയ്യുക (Google Sheet / Excel-ൽ എഴുതി വെക്കുക). Rule പാലിക്കുക, chase ചെയ്യരുത്.

## English: install
```
git clone https://github.com/asharuDheen-code/swing-study-skill
cp -r swing-study-skill/swing-study ~/.claude/skills/
pip install pandas numpy yfinance requests beautifulsoup4 tabulate
```
Then in Claude Code: `/swing-study` → "New scan". You can also run the scripts directly:
```
python ~/.claude/skills/swing-study/scripts/scan.py ./swing_today --fund 8
```

## What's inside
- `swing-study/SKILL.md` – the rule and the workflow Claude follows
- `swing-study/scripts/scan.py` – scan + levels (entry zone, SL, T1, T2, qty) + fundamentals
- `swing-study/scripts/track.py` – status of your watch list
- `swing-study/scripts/backtest/` – the backtests behind the rule
- `swing-study/reference/evidence.md` – results and honest odds (≈5/10 reach T1, 3–4 hit SL)

Data: free public sources (yfinance, niftyindices.com, screener.in). Made by [Orbynex](https://www.instagram.com/orbynex.io/). MIT License.
