"""Exploratory unoptimised rules, day-block bootstrap, cost and drift diagnostics."""
from replay import *
def run():
    df=pd.read_csv(OUT/'scores.csv',index_col='bar',parse_dates=['bar'])
    X=pd.read_parquet(OUT/'features.parquet')
    x=X.loc[df.index]
    b=pd.read_parquet(OUT/'bars.parquet')
    g=b.groupby(b.index.normalize())
    ema=lambda n:g.close.transform(lambda v:v.ewm(span=n,adjust=False).mean()).loc[x.index]
    c=b.close.loc[x.index]
    prev=lambda n:g.high.transform(lambda v:v.shift(1).rolling(n).max()).loc[x.index]
    opening=g.high.transform(lambda v:v.iloc[:3].max()).loc[x.index]
    a=ema(9);s=ema(21)
    l=x.ret3>0;u=x.ret12>0;v=x.vwap>0;w=x.rvol6>1.5
    rules={'EMA trend':a>s,'Pullback':(a>s)&(c<a)&(x.body>0),'VWAP reversal':(~v)&l,'VWAP continuation':v&u&l,
    'Opening breakout':c>opening,'Range breakout':c>prev(6),'Lower wick':(x.lower>x.range*.6)&(x.pos6<.4),
    'Momentum':l,'Mean reversion':~l,'Band reversal':(x.sma12< -2*x.vol12)&(x.body>0),
    'Support bounce':(x.pos12<.25)&(x.body>0),'Volume breakout':w&(c>prev(6)),
    'Trend following':u&(a>s),'Consolidation':(x.width6<.003)&l,
    'Multi horizon':l&u&(x.ret6>0),'Volatility expansion':(x.vol3>x.vol12*1.5)&l,
    'Intraday reversal':(~u)&l,'Relative momentum':x.ret3>x.ret12/4,
    'Score filter':(df.Ensemble>=.30)&l}
    rows=[]
    for name,mask in rules.items():
        h=replay(df,mask)
        rows.append(dict(rule=name,**metrics(h,len(df))))
    pd.DataFrame(rows).to_csv(OUT/'rules.csv',index=False)
    from scipy.stats import ks_2samp
    drift=[]
    for k,part in df.groupby('fold'):
        prior=X.loc[X.index<part.index.min().normalize()]
        for col in ['vol12','ret12','rvol12','range','vwap']:
            drift.append(dict(fold=k,feature=col,KS=ks_2samp(prior[col],x.loc[part.index,col]).statistic))
    pd.DataFrame(drift).to_csv(OUT/'drift.csv',index=False)
    rng=np.random.default_rng(7)
    j=pd.read_csv(OUT/'journal.csv')
    rows=[]
    for name,h in j.groupby('model'):
        sums=h.groupby(h.bar.str[:10]).net.agg(['sum','size']).values
        samples=sums[rng.integers(0,len(sums),(2000,len(sums)))].sum(axis=1)
        lo,hi=np.percentile(samples[:,0]/samples[:,1],[2.5,97.5])
        rows.append(dict(model=name,active_days=len(sums),low=lo,high=hi))
    pd.DataFrame(rows).to_csv(OUT/'bootstrap.csv',index=False)
if __name__=='__main__':run()
