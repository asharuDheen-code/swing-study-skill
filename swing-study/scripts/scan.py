"""Swing scan - momentum + pullback-to-20DMA rule (see SKILL.md).
usage: python scan.py <out_dir> [--cached] [--fund N]
  --cached  reuse <out_dir>/prices.pkl instead of downloading
  --fund N  fetch Screener fundamentals for the N best candidates (default 8, 0 = off)
writes: prices.pkl, snapshot.csv (used by scripts/backtest/*), scan.csv, scan.md, regime.json
"""
import io, os, sys, re, time, json, pickle, warnings
import pandas as pd, numpy as np, requests
warnings.filterwarnings("ignore")
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
CACHED = "--cached" in sys.argv
NF = int(sys.argv[sys.argv.index("--fund") + 1]) if "--fund" in sys.argv else 8
RISK, CAP_PER_STOCK = 1000, 20000          # Rs risk per trade, max Rs per position
H = {"User-Agent": "Mozilla/5.0"}


def lst(name):
    r = requests.get(f"https://niftyindices.com/IndexConstituent/{name}.csv", headers=H, timeout=30)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text))


n500 = lst("ind_nifty500list")
large = set(lst("ind_nifty100list")["Symbol"])
mid = set(lst("ind_niftymidcap150list")["Symbol"])
n50 = set(lst("ind_nifty50list")["Symbol"])
n500["cap"] = n500["Symbol"].map(lambda s: "Large" if s in large else "Mid" if s in mid else "Small")
snap = pd.DataFrame({"sym": n500["Symbol"], "industry": n500["Industry"], "cap": n500["cap"]})
snap.to_csv(f"{OUT}/snapshot.csv", index=False)

pk = f"{OUT}/prices.pkl"
if CACHED and os.path.exists(pk):
    data = pickle.load(open(pk, "rb"))
else:
    import yfinance as yf
    data = yf.download([s + ".NS" for s in snap.sym] + ["^NSEI"], period="3y", interval="1d",
                       auto_adjust=True, group_by="ticker", threads=True, progress=False)
    pickle.dump(data, open(pk, "wb"))

cap = dict(zip(snap.sym, snap.cap)); ind = dict(zip(snap.sym, snap.industry))
lvl = data.columns.get_level_values(0)
syms = [s for s in snap.sym if s + ".NS" in lvl and cap.get(s) in ("Large", "Mid")]
f = lambda k: pd.DataFrame({s: data[s + ".NS"][k] for s in syms})
O, Hh, L, C, V = f("Open"), f("High"), f("Low"), f("Close"), f("Volume")
s5, s20, s50, s200 = (C.rolling(n).mean() for n in (5, 20, 50, 200))
tr = np.maximum(Hh - L, np.maximum((Hh - C.shift()).abs(), (L - C.shift()).abs()))
atr = tr.rolling(14).mean()
d = C.diff(); up = d.clip(lower=0).ewm(alpha=1/2).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/2).mean()
rsi2 = 100 - 100 / (1 + up / dn)
mom = (C / C.shift(126) - 1) / (C.pct_change().rolling(126).std() * np.sqrt(252))
adv = (C * V).rolling(20).mean()
rk = mom.where((C > s200) & (adv > 5e7)).rank(axis=1, ascending=False)
pull = (L <= s20 * 1.01) & (C > s20) & (C > O) & (C > C.shift())
nf = data["^NSEI"]["Close"].dropna()
regime = dict(nifty=round(float(nf.iloc[-1]), 1),
              above200=bool(nf.iloc[-1] > nf.rolling(200).mean().iloc[-1]),
              above50=bool(nf.iloc[-1] > nf.rolling(50).mean().iloc[-1]),
              last_date=str(C.index[-1].date()),
              breadth_above50=round(float((C.iloc[-1] > s50.iloc[-1]).mean() * 100), 1))

rows = []
for s in syms:
    r = rk[s].iloc[-1]
    if not (r <= 25):
        continue
    c = C[s].iloc[-1]; a = atr[s].iloc[-1]; m20 = s20[s].iloc[-1]
    e = m20 * 1.005; sl = e - 2 * a; R = e - sl
    q = max(1, int(min(RISK // R, CAP_PER_STOCK // e)))
    sig = [str(C.index[j].date()) for j in range(-5, 0) if pull[s].iloc[j] and rk[s].iloc[j] <= 15]
    dist = (c / m20 - 1) * 100
    if sig and sig[-1] == regime["last_date"]:
        status = "SIGNAL"
    elif -1 <= dist <= 2:
        status = "in/near zone"
    elif dist < -1:
        status = "below 20DMA (wait reclaim)"
    else:
        status = "extended (wait dip)"
    rows.append(dict(sym=s, nifty50=s in n50, cap=cap[s], industry=ind[s], rank=int(r), close=round(c, 2),
                     zone_lo=round(m20, 2), zone_hi=round(m20 * 1.01, 2), entry=round(e, 2), sl=round(sl, 2),
                     t1=round(e + R, 2), t2=round(e + 2 * R, 2),
                     sl_pct=round(-R / e * 100, 1), t1_pct=round(R / e * 100, 1), t2_pct=round(2 * R / e * 100, 1),
                     qty=q, risk_rs=round(q * R), dist20_pct=round(dist, 1), atr_pct=round(a / c * 100, 1),
                     rsi2=round(rsi2[s].iloc[-1]), ret1m=round((c / C[s].iloc[-22] - 1) * 100, 1),
                     ret6m=round((c / C[s].iloc[-127] - 1) * 100, 1), signal_days=",".join(sig), status=status,
                     meanrev=bool(rsi2[s].iloc[-1] < 10)))
df = pd.DataFrame(rows).sort_values("rank")


# ---- fundamentals (Screener.in) ----
def num(x):
    try:
        return float(re.sub(r"[^0-9.\-]", "", x))
    except Exception:
        return None


Ss = requests.Session(); Ss.headers["User-Agent"] = "Mozilla/5.0"


def screener(sym):
    from bs4 import BeautifulSoup
    for path in (f"https://www.screener.in/company/{sym}/consolidated/", f"https://www.screener.in/company/{sym}/"):
        r = Ss.get(path, timeout=30)
        if r.status_code != 200:
            continue
        soup = BeautifulSoup(r.text, "html.parser"); top = {}
        for li in soup.select("#top-ratios li"):
            top[li.select_one(".name").get_text(strip=True)] = li.select_one(".value").get_text(" ", strip=True)

        def row(section, label):
            sec = soup.select_one(f"section#{section}")
            if not sec:
                return None
            for t in sec.select("tr"):
                td = t.find("td")
                if td and td.get_text(strip=True).replace("+", "").strip().startswith(label):
                    return [v for v in (num(x.get_text()) for x in t.find_all("td")[1:]) if v is not None]

        def growth(title):
            for t in soup.select("table.ranges-table"):
                if title in t.get_text():
                    for tr_ in t.select("tr"):
                        tds = tr_.find_all("td")
                        if len(tds) == 2 and "3 Years" in tds[0].get_text():
                            return tds[1].get_text(strip=True)

        sh = {k: (row("shareholding", k) or [None])[-1] for k in ("Promoters", "FIIs", "DIIs")}
        b, eq, rs = row("balance-sheet", "Borrowings"), row("balance-sheet", "Equity Capital"), row("balance-sheet", "Reserves")
        cfo = row("cash-flow", "Cash from Operating Activity")
        return dict(pe=num(top.get("Stock P/E", "")), roce=num(top.get("ROCE", "")), roe=num(top.get("ROE", "")),
                    book=num(top.get("Book Value", "")), mcap=top.get("Market Cap"),
                    de=round(b[-1] / (eq[-1] + rs[-1]), 2) if b and eq and rs and (eq[-1] + rs[-1]) else None,
                    cfo=cfo[-1] if cfo else None, profit_cagr3=growth("Compounded Profit Growth"),
                    sales_cagr3=growth("Compounded Sales Growth"),
                    promoter=sh["Promoters"], fii=sh["FIIs"], dii=sh["DIIs"],
                    cons="; ".join(p.get_text(strip=True) for p in soup.select(".cons li")[:3]))
    return {}


if NF:
    order = {"SIGNAL": 0, "in/near zone": 1, "below 20DMA (wait reclaim)": 2, "extended (wait dip)": 3}
    pick = df[df["rank"] <= 15].assign(_o=lambda x: x.status.map(order)).sort_values(["_o", "rank"]).head(NF)
    fund = {}
    for s in pick.sym:
        try:
            fund[s] = screener(s)
        except Exception as ex:
            fund[s] = {"cons": f"screener error {ex}"}
        time.sleep(1.2)
    if fund:
        df = df.merge(pd.DataFrame.from_dict(fund, orient="index").rename_axis("sym").reset_index(), on="sym", how="left")

df.to_csv(f"{OUT}/scan.csv", index=False)
json.dump(regime, open(f"{OUT}/regime.json", "w"))
cols = [c for c in ["sym", "nifty50", "rank", "status", "close", "zone_lo", "zone_hi", "sl", "t1", "t2", "sl_pct", "t2_pct",
                    "qty", "dist20_pct", "atr_pct", "rsi2", "ret6m", "pe", "roce", "roe", "de", "cfo", "promoter"] if c in df.columns]
with open(f"{OUT}/scan.md", "w", encoding="utf-8") as fh:
    fh.write(f"# Swing scan {regime['last_date']}\n\nRegime: {regime}\n\n" + df[cols].to_string(index=False) + "\n")
print("REGIME", regime)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print(df[cols].to_string(index=False))
print("\nMean-reversion (RSI2<10, in top-25):", list(df[df.meanrev].sym))
if "cons" in df.columns:
    for _, r in df[df.cons.notna()].iterrows():
        print(f"{r.sym} CONS: {r.cons}")
