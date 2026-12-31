"""Conditional risk, filtered regimes, adaptive intervals and pairs."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.stattools import coint, adfuller
from statsmodels.stats.diagnostic import breaks_cusumolsresid
from statsmodels.stats.multitest import multipletests
from arch import arch_model
from hmmlearn.hmm import GaussianHMM
from scipy.special import softmax
from sklearn.linear_model import LogisticRegression


def filter_states(x, mu, var, transition, initial):
    # Output is the prior for t. Incorporate x[t] only after recording it.
    prior = initial.copy()
    out = []
    for r in x:
        out.append(prior.copy())
        loglik = -.5*(np.log(var)+(r-mu)**2/var)
        prior = softmax(np.log(prior.clip(1e-300))+loglik) @ transition
    return np.array(out)


def kalman(x,y):
    beta, uncertainty = 1.,1.
    pred = []
    for market, stock in zip(x,y,strict=True):
        pred.append(beta)
        uncertainty += .001
        gain = uncertainty*market/(1+market**2*uncertainty)
        beta += gain*(stock-market*beta)
        uncertainty *= 1-gain*market
    return np.asarray(pred)


def risk(df):
    s = df.INFY*100
    x = s.to_numpy()
    n = int((s.index.year<2025).sum())
    cut = int((s.index.year<2026).sum())
    g = arch_model(x[:n],mean="Zero",p=1,q=1).fit(disp="off")
    w,a,b = g.params
    if g.convergence_flag or min(w,a,b)<0 or w<=0 or a+b>=1:
        raise ValueError("unstable GARCH")
    h = np.zeros(len(x))
    h[n-1] = g.conditional_volatility[-1]**2
    for i in range(n,len(x)):
        h[i] = w+a*x[i-1]**2+b*h[i-1]
    hmm = GaussianHMM(2,random_state=20,n_iter=2000,tol=.0001).fit(x[:n,None])
    if not hmm.monitor_.converged or hmm.monitor_.iter>=2000:
        raise ValueError("HMM failed to converge")
    mu,var = hmm.means_.ravel(),hmm.covars_.ravel()
    probs = filter_states(x,mu,var,hmm.transmat_,hmm.startprob_)
    high = probs[:,var.argmax()]>=.5
    def qlike(v):
        v = np.asarray(v)[cut:]
        return float(np.mean(np.log(v)+x[cut:]**2/v))
    forecasts = dict(rolling=(s*s).shift().rolling(20).mean(),ewma=(s*s).shift().ewm(alpha=.06,adjust=False).mean(),
                     garch=h,hmm=probs@(var+mu**2))
    # 100 settled, volatility-standardized absolute residuals, nominal 90%.
    err = np.abs(x[n:])/np.sqrt(h[n:])
    width = np.array([np.sort(err[i-100:i])[90] for i in range(cut-n,len(err))])*np.sqrt(h[cut:])
    covered = np.abs(x[cut:])<=width
    hit = x>0
    features = np.column_stack([probs[:,var.argmax()],np.sqrt(h)])
    model = LogisticRegression().fit(features[n:cut],hit[n:cut])
    p = model.predict_proba(features[cut:])[:,1]
    def segment(mask):
        if not mask.any():
            return dict(days=0)
        bins = []
        for j in range(10):
            ok = mask & (np.minimum((p*10).astype(int),9)==j)
            if ok.any():
                bins.append(dict(n=int(ok.sum()),predicted=p[ok].mean(),observed=hit[cut:][ok].mean()))
        return dict(days=int(mask.sum()),coverage=covered[mask].mean(),mean_width_pct=2*width[mask].mean(),bins=bins)
    beta = kalman(df.NIFTYBEES*100,s)
    return dict(hmm_iterations=hmm.monitor_.iter,qlike={k:qlike(v) for k,v in forecasts.items()},garch=[w,a,b],persistence=a+b,
                state_variances=var.tolist(),filtered_high_days=int(high[cut:].sum()),
                kalman_beta_range=[beta[cut:].min(),beta[cut:].max()],
                all=segment(np.ones(len(covered),bool)),high=segment(high[cut:]),low=segment(~high[cut:]),
                rolling50_min_coverage=pd.Series(covered).rolling(50).mean().min(),
                below80_windows=int((pd.Series(covered).rolling(50).mean()<.8).sum()))


def pairs(close):
    results = {}
    for left,right in [('INFY','TCS'),('SBIN','ICICIBANK'),('ONGC','GAIL')]:
        a = np.log(close[[left,right]].loc[:'2024'])
        large = int((a.diff().abs()>.20).any(axis=1).sum())
        fit = sm.OLS(a[left],sm.add_constant(a[right])).fit()
        z = fit.resid
        phi = float(np.polyfit(z.values[:-1],z.values[1:],1)[0])
        results[left+'-'+right] = dict(beta=fit.params.iloc[1],large_moves=large,
            eg_p=coint(a[left],a[right],maxlag=5,autolag=None)[1],
            adf_diagnostic=adfuller(z,maxlag=5,autolag=None)[1],
            cusum_p=breaks_cusumolsresid(z,ddof=2)[1],
            half_life=float(-np.log(2)/np.log(phi)) if 0<phi<1 else None)
    for row,p in zip(results.values(),multipletests([r['eg_p'] for r in results.values()],method='holm')[1]):
        row['holm_p'] = p
    return results


def pair_cost(qty,prices,days,annual_borrow):
    # Two legs, two executions per leg. Second leg is short.
    if len(qty)!=2 or min(*qty,*prices,days,annual_borrow)<0:
        raise ValueError("invalid hedge")
    return 40+.002*np.dot(qty,prices)+qty[1]*prices[1]*annual_borrow*days/365
