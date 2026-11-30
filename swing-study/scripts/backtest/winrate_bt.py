import sys, io, pickle, warnings, requests
import pandas as pd, numpy as np
warnings.filterwarnings("ignore")
D = sys.argv[1]
data = pickle.load(open(D + "/prices.pkl", "rb"))
snap = pd.read_csv(D + "/snapshot.csv"); capmap = dict(zip(snap.sym, snap.cap))
H = {"User-Agent": "Mozilla/5.0"}
n50 = set(pd.read_csv(io.StringIO(requests.get("https://niftyindices.com/IndexConstituent/ind_nifty50list.csv", headers=H, timeout=30).text))["Symbol"])
lvl = data.columns.get_level_values(0)
syms = [s for s in snap.sym if s + ".NS" in lvl and capmap.get(s) in ("Large", "Mid")]
O = pd.DataFrame({s: data[s + ".NS"]["Open"] for s in syms}); Hh = pd.DataFrame({s: data[s + ".NS"]["High"] for s in syms})
L = pd.DataFrame({s: data[s + ".NS"]["Low"] for s in syms}); C = pd.DataFrame({s: data[s + ".NS"]["Close"] for s in syms})
nf = data["^NSEI"]["Close"].reindex(C.index).ffill(); regime = nf > nf.rolling(200).mean()
sma20, sma200 = C.rolling(20).mean(), C.rolling(200).mean()
tr = np.maximum(Hh - L, np.maximum((Hh - C.shift()).abs(), (L - C.shift()).abs())); atr = tr.rolling(14).mean()
mom = (C / C.shift(126) - 1) / (C.pct_change().rolling(126).std() * np.sqrt(252))
elig = (C > sma200)
def ranks(universe):
    m = mom[universe].where(elig[universe]); return m.rank(axis=1, ascending=False)
# entry signal: in top-N momentum, pulled back to 20DMA (low <= sma20*1.01), green close above sma20
pull = (L <= sma20 * 1.01) & (C > sma20) & (C > O) & (C > C.shift())
def bt(name, universe, topn=15, k=2.0, use_regime=True, maxdays=30):
    rk = ranks(universe); sig = (rk <= topn) & pull[universe]
    if use_regime: sig = sig.mul(regime, axis=0).astype(bool)
    res = []; idx = C.index
    for s in universe:
        last = -99; col = sig[s].values
        for i in np.where(col)[0]:
            if i < 260 or i + maxdays + 1 >= len(idx) or i - last < 10: continue
            last = i; e = O[s].iloc[i + 1]; a = atr[s].iloc[i]
            if not (e > 0 and a > 0): continue
            sl, tp = e - 2 * a, e + k * 2 * a; out = None
            for j in range(i + 1, i + 1 + maxdays):
                if L[s].iloc[j] <= sl: out = ("sl", -1.0); break
                if Hh[s].iloc[j] >= tp: out = ("tp", k); break
            if out is None: out = ("time", (C[s].iloc[i + maxdays] - e) / (2 * a))
            res.append((s, idx[i], out[0], out[1], (tp / e - 1) * 100))
    df = pd.DataFrame(res, columns=["sym", "date", "res", "R", "tp_pct"])
    win = (df.R > 0).mean() * 100
    print(f"{name:44s} n={len(df):5d}  TP-hit {(df.res=='tp').mean()*100:5.1f}%  any-profit {win:5.1f}%  SL {(df.res=='sl').mean()*100:5.1f}%  avgR {df.R.mean():+.2f}  avg target {df.tp_pct.mean():4.1f}%")
    return df
U50 = [s for s in syms if s in n50]; ULM = syms
print("10y window, survivorship bias (current members). R = multiples of risk (2 ATR).")
for k in (1.0, 1.5, 2.0):
    bt(f"Nifty50  top10  k={k}", U50, 10, k)
    bt(f"Large+Mid top15 k={k}", ULM, 15, k)
bt("Large+Mid top15 k=1.5 NO regime", ULM, 15, 1.5, False)
bt("Nifty50 top10 k=1.5 NO regime", U50, 10, 1.5, False)
r = bt("Large+Mid top15 k=1.5 last 2y", ULM, 15, 1.5)
r2 = r[r.date >= "2024-12-01"]; print("   last 2y only: n", len(r2), "TP", round((r2.res=='tp').mean()*100,1), "avgR", round(r2.R.mean(),2))
r = bt("Nifty50 top10 k=1.5 (for last-2y split)", U50, 10, 1.5)
r2 = r[r.date >= "2024-12-01"]; print("   last 2y only: n", len(r2), "TP", round((r2.res=='tp').mean()*100,1), "avgR", round(r2.R.mean(),2))
print("Regime today:", bool(regime.iloc[-1]))
