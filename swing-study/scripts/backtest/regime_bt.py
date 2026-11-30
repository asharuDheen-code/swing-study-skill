import sys, pickle, warnings
import pandas as pd, numpy as np
warnings.filterwarnings("ignore")
D = sys.argv[1]
data = pickle.load(open(D + "/prices.pkl", "rb"))
snap = pd.read_csv(D + "/snapshot.csv"); capmap = dict(zip(snap.sym, snap.cap)); ind = dict(zip(snap.sym, snap.industry))
lvl = data.columns.get_level_values(0)
syms = [s for s in snap.sym if s + ".NS" in lvl and capmap.get(s) in ("Large", "Mid")]
f = lambda k: pd.DataFrame({s: data[s + ".NS"][k] for s in syms})
O, H, L, C, V = f("Open"), f("High"), f("Low"), f("Close"), f("Volume")
s5, s20, s50, s200 = (C.rolling(n).mean() for n in (5, 20, 50, 200))
tr = np.maximum(H - L, np.maximum((H - C.shift()).abs(), (L - C.shift()).abs())); atr = tr.rolling(14).mean()
d = C.diff(); up = d.clip(lower=0).ewm(alpha=1/2).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/2).mean(); rsi2 = 100 - 100 / (1 + up / dn)
mom = (C / C.shift(126) - 1) / (C.pct_change().rolling(126).std() * np.sqrt(252)); rk = mom.where(C > s200).rank(axis=1, ascending=False)
hi55 = H.rolling(55).max().shift(1); vavg = V.rolling(20).mean().shift(1)
idx = C.index
def run(sig, exitf, since):
    out = []
    start = idx.searchsorted(pd.Timestamp(since))
    for s in syms:
        last = -99
        for i in np.where(sig[s].values)[0]:
            if i < start or i + 31 >= len(idx) or i - last < 5: continue
            last = i; r = exitf(s, i)
            if r is not None: out.append(r)
    a = np.array(out)
    return len(a), (a > 0).mean() * 100 if len(a) else 0, a.mean() * 100 if len(a) else 0
def ex_atr(k_sl=2, k_tp=2, days=30):
    def f(s, i):
        e = O[s].iloc[i + 1]; a = atr[s].iloc[i]
        if not (e > 0 and a > 0): return None
        for j in range(i + 1, i + 1 + days):
            if L[s].iloc[j] <= e - k_sl * a: return -k_sl * a / e
            if H[s].iloc[j] >= e + k_tp * a: return k_tp * a / e
        return C[s].iloc[i + days] / e - 1
    return f
def ex_meanrev(days=10, sl=0.08):
    def f(s, i):
        e = C[s].iloc[i]
        for j in range(i + 1, i + 1 + days):
            if L[s].iloc[j] <= e * (1 - sl): return -sl
            if C[s].iloc[j] > s5[s].iloc[j]: return C[s].iloc[j] / e - 1
        return C[s].iloc[i + days] / e - 1
    return f
S = {
 "Momentum pullback to 20DMA (our swing rule)": ((rk <= 15) & (L <= s20 * 1.01) & (C > s20) & (C > O) & (C > C.shift()), ex_atr(2, 2, 30)),
 "Breakout 55-day high + 1.5x volume": ((C > hi55) & (V >= 1.5 * vavg) & (C > s50) & (s50 > s200), ex_atr(2, 4, 30)),
 "Mean reversion: RSI(2)<10 in uptrend, exit >5DMA": ((rsi2 < 10) & (C > s200), ex_meanrev()),
 "Deep dip: RSI(2)<5 & >200DMA & top-30 momentum": ((rsi2 < 5) & (C > s200) & (rk <= 30), ex_meanrev()),
}
for since, lab in (("2025-11-27", "last 12 months"), ("2026-08-27", "last 3 months")):
    print(f"\n== {lab} (Large+Mid, trades must finish by today) ==")
    for name, (sig, ex) in S.items():
        n, w, a = run(sig.fillna(False), ex, since)
        print(f"  {name:50s} n={n:4d}  win {w:5.1f}%  avg/trade {a:+.2f}%")
# sector leadership (3m RS vs Nifty, median of members)
nf = data["^NSEI"]["Close"].reindex(idx).ffill()
r3 = C.iloc[-1] / C.iloc[-64] - 1 - (nf.iloc[-1] / nf.iloc[-64] - 1); r1 = C.iloc[-1] / C.iloc[-22] - 1 - (nf.iloc[-1] / nf.iloc[-22] - 1)
above = (C.iloc[-1] > s50.iloc[-1])
sec = pd.DataFrame({"ind": pd.Series(ind), "r3": r3, "r1": r1, "above50": above}).dropna()
g = sec.groupby("ind").agg(n=("r3", "size"), rs3m=("r3", "median"), rs1m=("r1", "median"), pct_above_50dma=("above50", "mean"))
g = g[g.n >= 4].sort_values("rs3m", ascending=False)
g[["rs3m", "rs1m"]] *= 100; g["pct_above_50dma"] *= 100
print("\n== Sector strength vs Nifty (median, Large+Mid) =="); print(g.round(1).to_string())
print("\nNifty 3m:", round((nf.iloc[-1]/nf.iloc[-64]-1)*100,1), "% | 1m:", round((nf.iloc[-1]/nf.iloc[-22]-1)*100,1), "% | breadth >50DMA:", round(above.mean()*100,1), "%")
