import sys, pickle, warnings
import pandas as pd, numpy as np
warnings.filterwarnings("ignore")
D = sys.argv[1]
data = pickle.load(open(D + "/prices.pkl", "rb"))
snap = pd.read_csv(D + "/snapshot.csv")
syms = [s for s in snap.sym if (s + ".NS") in data.columns.get_level_values(0)]
C = pd.DataFrame({s: data[s + ".NS"]["Close"] for s in syms}).ffill(limit=5)
V = pd.DataFrame({s: data[s + ".NS"]["Close"] * data[s + ".NS"]["Volume"] for s in syms})
nf = data["^NSEI"]["Close"].reindex(C.index).ffill()
capmap = dict(zip(snap.sym, snap.cap))
months = C.resample("ME").last().index
reb = [C.index[C.index <= m][-1] for m in months]
reb = [d for d in reb if C.index.get_loc(d) >= 260]

def run(name, top=10, look=126, skip=21, regime=True, cost=0.004, caps=None, liq=5e7, hold_rank=None):
    eq, held, rets, curve = 1.0, [], [], []
    for k in range(len(reb) - 1):
        d0, d1 = reb[k], reb[k + 1]; i0 = C.index.get_loc(d0)
        risk_on = (not regime) or (nf.loc[d0] > nf.iloc[max(0, nf.index.get_loc(d0) - 199):nf.index.get_loc(d0) + 1].mean())
        new = []
        if risk_on:
            p = C.iloc[i0]; mom = C.iloc[i0 - skip] / C.iloc[i0 - look] - 1
            vol = C.pct_change().iloc[i0 - 126:i0].std() * np.sqrt(252)
            s200 = C.iloc[i0 - 199:i0 + 1].mean(); adv = V.iloc[i0 - 20:i0].mean()
            ok = (p > s200) & (adv > liq) & mom.notna() & vol.notna()
            if caps: ok &= pd.Series({s: capmap.get(s) in caps for s in C.columns})
            score = (mom / vol)[ok].sort_values(ascending=False)
            if hold_rank:  # keep current holdings while they stay in top hold_rank (less churn)
                keep = [s for s in held if s in score.index[:hold_rank]]
                new = keep + [s for s in score.index if s not in keep][: top - len(keep)]
            else:
                new = list(score.index[:top])
        turnover = len(set(new) ^ set(held)) / (2 * top) if (new or held) else 0
        r = (C.loc[d1, new] / C.loc[d0, new] - 1).mean() if new else 0.0
        r = (0 if np.isnan(r) else r) - turnover * 2 * cost
        eq *= 1 + r; rets.append(r); curve.append(eq); held = new
    rets = pd.Series(rets, index=reb[1:]); curve = pd.Series(curve, index=reb[1:])
    yrs = (reb[-1] - reb[0]).days / 365.25
    cagr = eq ** (1 / yrs) - 1; dd = (curve / curve.cummax() - 1).min()
    print(f"{name:46s} CAGR {cagr*100:6.1f}%  avg/month {rets.mean()*100:5.2f}%  +ve months {(rets>0).mean()*100:4.0f}%  worst month {rets.min()*100:6.1f}%  maxDD {dd*100:6.1f}%  months {len(rets)}")
    return rets

print("Window:", reb[0].date(), "->", reb[-1].date())
nr = nf.loc[reb].pct_change().dropna()
yrs = (reb[-1] - reb[0]).days / 365.25; ncurve = (1 + nr).cumprod()
print(f"{'Nifty 50 buy & hold':46s} CAGR {(ncurve.iloc[-1]**(1/yrs)-1)*100:6.1f}%  avg/month {nr.mean()*100:5.2f}%  +ve months {(nr>0).mean()*100:4.0f}%  worst month {nr.min()*100:6.1f}%  maxDD {(ncurve/ncurve.cummax()-1).min()*100:6.1f}%")
nfr = nf.loc[reb]; s200 = nf.rolling(200).mean().loc[reb]
tr = [(nfr.iloc[k+1]/nfr.iloc[k]-1) if nfr.iloc[k] > s200.iloc[k] else 0 for k in range(len(reb)-1)]; tr = pd.Series(tr)
tc = (1+tr).cumprod()
print(f"{'Nifty 50 only when above 200DMA else cash':46s} CAGR {(tc.iloc[-1]**(1/yrs)-1)*100:6.1f}%  avg/month {tr.mean()*100:5.2f}%  +ve months {(tr>0).mean()*100:4.0f}%  worst month {tr.min()*100:6.1f}%  maxDD {(tc/tc.cummax()-1).min()*100:6.1f}%")
run("Momentum top10 (6m, vol-adj) + regime")
run("Momentum top10 no regime filter", regime=False)
run("Momentum top10, keep while top20 (low churn)", hold_rank=20)
run("Momentum top15 Large+Mid only + regime", top=15, caps={"Large", "Mid"})
run("Momentum top20 Large+Mid, keep while top40", top=20, caps={"Large", "Mid"}, hold_rank=40)
run("Momentum top10 12m lookback + regime", look=252)
