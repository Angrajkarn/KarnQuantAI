"""Immutable EOD snapshots. No historical backfill from a later universe."""
from pathlib import Path
import json, hashlib, sys, zipfile
import numpy as np
import pandas as pd
from scipy.special import ndtr
from scipy.optimize import brentq

IST='Asia/Kolkata'
BASE='https://archives.nseindia.com/'
KEY=['symbol','series','isin']


def require(ok,why):
    if not ok:
        raise ValueError(why)


def sources(days):
    for n in [50,100,500]:
        yield f'a{n}.csv',f'content/indices/ind_nifty{n}list.csv'
    for i,d in enumerate(days):
        for prefix in ['products/content/sec_bhavdata_full_','content/indices/ind_close_all_']:
            name=prefix+d.strftime('%d%m%Y')+'.csv'
            yield name.split('/')[-1],name
        for seg,hist in [('CM',2),('FO',3)]:
            if i>=len(days)-hist:
                name=f'BhavCopy_NSE_{seg}_0_0_0_{d:%Y%m%d}_F_0000.csv.zip'
                yield name,'content/'+seg.lower()+'/'+name


def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def snapshot(root,calendar,output):
    days=pd.to_datetime(calendar.read_text().splitlines())
    require(days.is_unique and days.is_monotonic_increasing and len(days)>=81,'session calendar')
    files={name:dict(sha256=hashfile(root/name),url=BASE+url) for name,url in sources(days)}
    require(len(set(x['sha256'] for x in files.values()))==len(files),'duplicate content')
    now=pd.Timestamp.now(tz=IST)
    require(days[-1]==now.tz_localize(None).normalize() and now.hour>=16,'snapshot requires current completed session')
    manifest=dict(known_at=now.isoformat(),sessions=days.strftime('%Y-%m-%d').tolist(),files=files)
    with output.open('x') as f:
        json.dump(manifest,f,indent=2)
    return manifest


def check(manifest,cutoff):
    t=pd.Timestamp(cutoff)
    known=pd.Timestamp(manifest['known_at'])
    require(t.tz is not None and known.tz is not None and known<=t,'input vintage after cutoff')
    days=pd.to_datetime(manifest['sessions'])
    require(days[-1].date()==known.tz_convert(IST).date() and days.is_unique and days.is_monotonic_increasing,'invalid vintage')
    return days


def exchange(root,seg,d):
    p=root/f'BhavCopy_NSE_{seg}_0_0_0_{d:%Y%m%d}_F_0000.csv.zip'
    with zipfile.ZipFile(p) as z:
        require(z.namelist()==[p.stem] and z.testzip() is None,'archive')
    a=pd.read_csv(p,low_memory=False)
    require(a.TradDt.eq(str(d.date())).all() and a.BizDt.eq(str(d.date())).all() and
            a.Sgmt.eq(seg).all() and a.Src.eq('NSE').all() and a.FinInstrmId.is_unique,'identity')
    return a


def members(root):
    groups={}
    for n in [50,100,500]:
        a=pd.read_csv(root/f'a{n}.csv',encoding='utf-8-sig').rename(columns={'Symbol':'symbol','Series':'series','ISIN Code':'isin','Industry':'sector'})
        require(len(a)==n and a.symbol.is_unique and a['isin'].is_unique and a[KEY+['sector']].notna().all().all(),'membership')
        groups[n]=set(map(tuple,a[KEY].values))
    require(groups[50]<=groups[100]<=groups[500],'universe conflict')
    a=a[KEY+['sector']].copy()
    for n,g in groups.items():
        a[f'nifty{n}']=[v in g for v in map(tuple,a[KEY].values)]
    return a.set_index('symbol')


def daily(root,d,m):
    a=pd.read_csv(root/f'sec_bhavdata_full_{d:%d%m%Y}.csv',skipinitialspace=True,keep_default_na=False)
    require(pd.to_datetime(a.DATE1.str.strip(),format='%d-%b-%Y').eq(d).all(),'cash date')
    a=a.rename(columns={'SYMBOL':'symbol','SERIES':'series'})
    a.series=a.series.str.strip()
    a=a.merge(m.reset_index()[['symbol','series']],on=['symbol','series'],validate='many_to_one')
    require(a.symbol.is_unique,'duplicate cash')
    a=a.set_index('symbol').reindex(m.index)
    for col in ['OPEN_PRICE','CLOSE_PRICE','HIGH_PRICE','LOW_PRICE','DELIV_QTY','TTL_TRD_QNTY','TURNOVER_LACS']:
        a[col]=pd.to_numeric(a[col],errors='coerce')
    o,c,h,l,v=a.OPEN_PRICE,a.CLOSE_PRICE,a.HIGH_PRICE,a.LOW_PRICE,a.TTL_TRD_QNTY
    ok=(l>0)&o.between(l,h)&c.between(l,h)&(v>0)
    t=pd.read_csv(root/f'ind_close_all_{d:%d%m%Y}.csv',index_col=0)
    require(t.index.is_unique and pd.to_datetime(t['Index Date'],format='%d-%m-%Y').eq(d).all(),'index date')
    market=float(t.loc['Nifty 50','Closing Index Value'])/float(t.loc['Nifty 50','Open Index Value'])-1
    vix=float(t.loc['India VIX','Closing Index Value'])
    return ((c/o-1).where(ok),(a.DELIV_QTY/v).where(ok&a.DELIV_QTY.between(0,v)),
            a.TURNOVER_LACS.where(ok&(a.TURNOVER_LACS>0)),market,vix)


def residual(r,market,sector):
    peers=r.T.groupby(sector)
    ref=(peers.transform('sum').T-r)/(peers.transform('count').T-1).replace(0,np.nan)
    out=[]
    for sym in r:
        hist=pd.concat([r[sym],market,ref[sym]-market],axis=1).iloc[-61:]
        y,x=hist.values[:,0],hist.values[:,1:]
        ok=np.isfinite(hist.values).all(axis=1)
        if ok[:-1].sum()<50 or not ok[-1]:
            out.append([np.nan]*3)
            continue
        design=np.column_stack([np.ones(len(x)),x])
        beta=np.linalg.lstsq(design[:-1][ok[:-1]],y[:-1][ok[:-1]],rcond=None)[0]
        out.append([y[-1]-design[-1]@beta,*beta[1:]])
    return pd.DataFrame(out,index=r.columns,columns=['residual','beta_market','beta_sector_excess'])


def zscore(x):
    base=x.iloc[-21:-1]
    return ((x.iloc[-1]-base.mean())/base.std().replace(0,np.nan)).where(base.count()==20)


def bars(root,days,m):
    rows=[daily(root,d,m) for d in days]
    r,delivery,turn=[pd.DataFrame([a[i] for a in rows],index=days) for i in range(3)]
    market,vix=[pd.Series([a[i] for a in rows],index=days) for i in [3,4]]
    out=m.join(residual(r,market,m.sector))
    out['ret']=r.iloc[-1]
    out['delivery_ratio']=delivery.iloc[-1]
    out['delivery_z']=zscore(delivery)
    out['turnover_z']=zscore(np.log1p(turn))
    out['turnover_multiple']=turn.iloc[-1]/turn.iloc[-21:-1].median().replace(0,np.nan)
    rv=r.rolling(20).std()*np.sqrt(252)
    out['rv20']=rv.iloc[-1]
    out['rv_percentile']=rv.rolling(61).rank(pct=True).iloc[-1]
    out['india_vix']=vix.iloc[-1]
    out['vix_percentile']=vix.rolling(61).rank(pct=True).iloc[-1]
    out['vix_regime']=pd.cut(out.vix_percentile,[0,.25,.75,1],labels=['low','normal','high'])
    for n in (50,100,500):
        x=out.loc[out[f'nifty{n}'],'ret'].dropna()
        out[f'ad_{n}']=((x>0).sum()-(x<0).sum())/len(x)
        out[f'coverage_{n}']=len(x)
    return out


def iv(f,k,t,p,side):
    sign=1 if side=='CE' else -1
    if not (t>0 and min(k,f,p)>0 and p>max(0,sign*(f-k))):
        return np.nan
    def error(s):
        v=s*np.sqrt(t)
        d=np.log(f/k)/v+.5*v
        return sign*(f*ndtr(sign*d)-k*ndtr(sign*(d-v)))-p
    try:
        return brentq(error,1e-5,5)
    except ValueError:
        return np.nan


def state(price,oi):
    if not np.isfinite([price,oi]).all():
        return None
    if not price or not oi:
        return 'flat'
    if price>0:
        return 'long_buildup' if oi>0 else 'short_covering'
    return 'short_buildup' if oi>0 else 'long_unwinding'


def chain(root,d):
    a=exchange(root,'FO',d)
    a=a[a.FinInstrmTp.isin(['STF','STO'])].copy()
    a['expiry']=pd.to_datetime(a.XpryDt)
    require(a.XpryDt.eq(a.FininstrmActlXpryDt).all() and a.expiry.ge(d).all() and
            not a.duplicated(['TckrSymb','expiry','OptnTp','StrkPric']).any(),'contract identity')
    future=a.FinInstrmTp.eq('STF')
    valid=(future&a.OptnTp.isna()&a.StrkPric.fillna(0).eq(0))|(~future&a.OptnTp.isin(['CE','PE'])&a.StrkPric.gt(0))
    require(valid.all(),'option terms')
    ok=(a.NewBrdLotQty>0)&(a.OpnIntrst>=0)&(a.OpnIntrst%a.NewBrdLotQty==0)
    a['lots']=(a.OpnIntrst/a.NewBrdLotQty).where(ok)
    a['price']=a.ClsPric.where((a.TtlTradgVol>0)&a.ClsPric.between(a.LwPric,a.HghPric)&(a.LwPric>0))
    return a[a.expiry>d]


def pcr(a):
    opt=a[a.FinInstrmTp=='STO']
    if opt.lots.isna().any():
        return np.nan
    total=opt.groupby('OptnTp').lots.sum()
    return total.get('PE',np.nan)/total.CE if total.get('CE',0)>0 else np.nan


def smile(a,f,t):
    opts=a[a.price.notna()&a.OptnTp.notna()&(a.StrkPric/f-1).abs().le(.12)]
    def point(side,target):
        x=opts[opts.OptnTp==side]
        dist=(x.StrkPric/f-target).abs()
        if x.empty or dist.min()>.02:
            return np.nan
        row=x.loc[dist.idxmin()]
        return iv(f,row.StrkPric,t,row.price,side)
    atm=(point('PE',1)+point('CE',1))/2
    return atm,point('PE',.95)-point('CE',1.05)


def derivatives(root,days,m):
    d=days[-1]
    prev,now=[chain(root,k) for k in days[-2:]]
    prior=dict(tuple(prev.groupby(['TckrSymb','expiry'])))
    rows=[]
    for symbol,a in now.groupby('TckrSymb'):
        if symbol not in m.index:
            continue
        fut=a[a.FinInstrmTp=='STF'].sort_values('expiry')
        if fut.empty:
            continue
        front=fut.iloc[0]
        exp=front.expiry
        near=a[a.expiry==exp]
        old=prior.get((symbol,exp),a.iloc[:0])
        matched=old[(old.FinInstrmId==front.FinInstrmId)&(old.NewBrdLotQty==front.NewBrdLotQty)]
        change=price=np.nan
        if len(matched)==1:
            b=matched.iloc[0]
            change=front.lots-b.lots
            if change*front.NewBrdLotQty!=front.ChngInOpnIntrst:
                change=np.nan
            price=front.price-b.price
        days_left=(exp-d).days
        atm,skew=smile(near,front.price,days_left/365)
        far=np.nan
        if len(fut)>1:
            second=fut.iloc[1]
            far,_=smile(a[a.expiry==second.expiry],second.price,(second.expiry-d).days/365)
        ratio=pcr(near)
        rows.append(dict(symbol=symbol,expiry=exp,days_to_expiry=days_left,
                         futures_id=front.FinInstrmId,oi_lots=front.lots,oi_delta=change,
                         oi_state=state(price,change),pcr=ratio,pcr_change=ratio-pcr(old),
                         basis=front.price/m.at[symbol,'spot']-1,atm_iv=atm,iv_skew=skew,
                         next_iv=far,iv_term=far-atm))
    return pd.DataFrame(rows).set_index('symbol')


def build(root,manifest,cutoff):
    days=check(manifest,cutoff)
    for name,url in sources(days):
        require(hashfile(root/name)==manifest['files'][name]['sha256'],name)
    m=members(root)
    cash=exchange(root,'CM',days[-1]).rename(columns={'TckrSymb':'symbol','SctySrs':'series','ISIN':'isin','ClsPric':'spot'})
    joined=m.reset_index().merge(cash[KEY+['spot','OpnPric']],on=KEY,validate='one_to_one').set_index('symbol')
    require(len(joined)==len(m),'cash identity mismatch')
    out=bars(root,days,m).join(joined[['spot']])
    require(np.allclose(out.ret,(joined.spot/joined.OpnPric-1).reindex(out.index),atol=1e-8),'cash price mismatch')
    out=out.join(derivatives(root,days,out))
    for col in ['residual','delivery_z','turnover_z','basis','pcr_change','iv_skew','iv_term']:
        for n in [50,100,500]:
            out[f'{col}_rank{n}']=out[col].where(out[f'nifty{n}']).rank(pct=True)
    out['oi_state']=out.oi_state.astype('string')
    out['session']=days[-1]
    out['known_at']=pd.Timestamp(manifest['known_at']).tz_convert(IST)
    out['vintage']=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    require(not np.isinf(out.select_dtypes('number').values).any(),'infinite value')
    return out.reset_index()


if __name__=='__main__':
    root,calendar,dest=map(Path,sys.argv[1:])
    dest.mkdir(exist_ok=False)
    meta=snapshot(root,calendar,dest/'manifest.json')
    x=build(root,meta,meta['known_at'])
    x.to_parquet(dest/'factors.parquet',index=False,compression='zstd')
    x.count().to_csv(dest/'coverage.csv')
    x[['residual','delivery_z','turnover_z','basis','pcr_change','iv_skew','iv_term']].corr(method='spearman',min_periods=30).to_csv(dest/'correlation.csv')
    print(x.count().to_string())
