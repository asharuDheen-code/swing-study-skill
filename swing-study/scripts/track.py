"""Track active swing setups vs latest daily data.
usage: python track.py <active.json> [prices.pkl]
active.json: list of {"sym","zone_lo","zone_hi","sl","t1","t2","added":"YYYY-MM-DD","entered":null | {"date","price","qty"}}
Without prices.pkl it downloads 6 months via yfinance.
"""
import sys, json, pickle, warnings
import pandas as pd
warnings.filterwarnings("ignore")
act = json.load(open(sys.argv[1], encoding="utf-8"))
if len(sys.argv) > 2:
    data = pickle.load(open(sys.argv[2], "rb"))
else:
    import yfinance as yf
    data = yf.download([a["sym"] + ".NS" for a in act], period="6mo", interval="1d", auto_adjust=True,
                       group_by="ticker", progress=False)
out = []
for a in act:
    d = data[a["sym"] + ".NS"].dropna()
    c = d.Close; s20 = c.rolling(20).mean()
    since = d[d.index > a.get("added", "2000-01-01")]
    last = d.iloc[-1]
    ev = []
    ent = a.get("entered")
    track_from = since[since.index >= ent["date"]] if ent else pd.DataFrame()
    for t, r in track_from.iterrows():
        if r.Low <= a["sl"]:
            ev.append(f"{t.date()} SL"); break
        if r.High >= a["t2"]:
            ev.append(f"{t.date()} T2"); break
        if r.High >= a["t1"] and not any("T1" in x for x in ev):
            ev.append(f"{t.date()} T1")
    bounce = bool(last.Close > s20.iloc[-1] and last.Low <= s20.iloc[-1] * 1.01 and last.Close > last.Open)
    out.append(dict(sym=a["sym"], date=str(d.index[-1].date()), close=round(last.Close, 2),
                    zone=f'{a["zone_lo"]}-{a["zone_hi"]}', sl=a["sl"], t1=a["t1"], t2=a["t2"],
                    s20_now=round(s20.iloc[-1], 2),
                    touched_zone_since_added=bool((since.Low <= a["zone_hi"]).any()) if len(since) else False,
                    bounce_signal_today=bounce, sl_broken_close=bool(last.Close < a["sl"]),
                    vs_zone_hi_pct=round((last.Close / a["zone_hi"] - 1) * 100, 1),
                    entered=bool(ent), events=" ".join(ev) or "-",
                    pnl_pct=round((last.Close / ent["price"] - 1) * 100, 1) if ent else None,
                    pnl_rs=round((last.Close - ent["price"]) * ent["qty"]) if ent else None))
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(pd.DataFrame(out).to_string(index=False))
