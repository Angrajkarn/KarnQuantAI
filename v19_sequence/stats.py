"""Inference on session series. Include no-trade dates as zeros."""
import math
import numpy as np


def hac(x, lag=5):
    x = np.asarray(x,dtype=float)
    n = len(x)
    if n <= lag:
        raise ValueError("too few sessions")
    z = x-x.mean()
    variance = z@z
    for j in range(1,lag+1):
        variance += 2*(1-j/(lag+1))*(z[j:]@z[:-j])
    se = math.sqrt(max(0.,variance))/n
    return dict(mean=float(x.mean()),se=se,
                p_two_sided=math.erfc(abs(x.mean())/(math.sqrt(2)*se)) if se else None)


def holm(p):
    order = np.argsort(p)
    adj = np.empty(len(p))
    adj[order] = np.minimum(1,np.maximum.accumulate(np.asarray(p)[order]*np.arange(len(p),0,-1)))
    return adj.tolist()


def blocks(x, length=5):
    n = len(x)
    rng = np.random.default_rng(19)
    start = rng.integers(n,size=(2000,math.ceil(n/length),1))
    idx = ((start+np.arange(length))%n).reshape(2000,-1)[:,:n]
    return np.quantile(np.asarray(x)[idx].mean(1),[.025,.975]).tolist()


def paper(df, take, multiple=1):
    cash = 15000.
    pnl, trades = [], []
    for row,flag in zip(df.itertuples(),take,strict=True):
        gain = 0.
        q = row.qty
        if flag and q>0 and q*row.o + multiple*(20+.002*q*row.o) <= cash:
            gain = q*(row.c-row.o) - multiple*(20+.001*q*(row.o+row.c))
            trades.append(gain)
        cash += gain
        pnl.append(gain)
    t = np.asarray(trades)
    path = 15000+np.cumsum([0]+pnl)
    ret = np.array(pnl)/path[:-1]
    loss = -t[t<0].sum()
    worst = np.sort(ret)[:math.ceil(.05*len(ret))]
    return dict(trades=len(t),wins=int((t>0).sum()),win_rate=float((t>0).mean()) if len(t) else None,
                net=round(cash-15000,2),expectancy=float(t.mean()) if len(t) else None,
                profit_factor=float(t[t>0].sum()/loss) if loss else None,
                drawdown=float((1-path/np.maximum.accumulate(path)).max()),
                es95_loss=float(-worst.mean()),mean_daily_inr_ci=blocks(pnl),daily_hac=hac(pnl))
