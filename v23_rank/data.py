"""Validate exchange records and extract point-in-time explanatory variables."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from v21_factors.store import exchange,require,hashfile,BASE
from v22_ev.study import HASH
from .collect import paths

SECTORS=['Nifty '+s for s in 'Auto Bank Energy FMCG IT Metal Pharma Realty'.split()]
BENCH=['Nifty 50']+SECTORS
FIELDS='symbol o h l c vol trades delivered pct lakhs vwap prev'.split()


def cash(p,d,i):
    a=pd.read_csv(p,skipinitialspace=True,keep_default_na=False)
    require(pd.to_datetime(a.DATE1.str.strip(),format='%d-%b-%Y').eq(d).all(),'date')
    a=a[a.SERIES.str.strip()=='EQ']
    b=a['SYMBOL OPEN_PRICE HIGH_PRICE LOW_PRICE CLOSE_PRICE TTL_TRD_QNTY NO_OF_TRADES DELIV_QTY DELIV_PER TURNOVER_LACS AVG_PRICE PREV_CLOSE'.split()].copy()
    b.columns=FIELDS
    b.symbol=b.symbol.str.strip()
    for key in FIELDS[1:]:
        b[key]=pd.to_numeric(b[key],errors='coerce')
    require(b.symbol.is_unique,'duplicate symbol')
    valid=(b.symbol.ne('')&(b.l>0)&b.o.between(b.l,b.h)&b.c.between(b.l,b.h)&
           (b.vol>=b.trades)&(b.trades>0)&(b.lakhs>0)&(b.prev>0)&
           b.vwap.between(b.l-.01,b.h+.01)&b.delivered.between(0,b.vol)&
           ((100*b.delivered/b.vol-b.pct).abs()<=.011))
    return b[valid].assign(d=d,session=i)


def indices(p,d):
    b=pd.read_csv(p,index_col=0)
    require(b.index.is_unique and pd.to_datetime(b['Index Date'],format='%d-%m-%Y').eq(d).all(),'index')
    x=b.loc[BENCH]
    o,h,l,c=[pd.to_numeric(x[k+' Index Value']) for k in ['Open','High','Low','Closing']]
    require(((l>0)&o.between(l,h)&c.between(l,h)).all(),'index OHLC')
    v=float(b.loc['India VIX','Closing Index Value'])
    require(0<v<200,'VIX')
    return dict(d=d,vix=v,**(c/o-1).to_dict())


def positioning(root,d):
    a=exchange(root,'FO',d)
    a=a[a.FinInstrmTp.isin(['STF','STO'])].copy()
    a['expiry']=pd.to_datetime(a.XpryDt)
    bad=a.XpryDt.ne(a.FininstrmActlXpryDt)|a.expiry.lt(d)|a.duplicated(
        ['TckrSymb','expiry','OptnTp','StrkPric'],keep=False)
    future=a.FinInstrmTp.eq('STF')
    valid=(future&a.OptnTp.isna()&a.StrkPric.fillna(0).eq(0))|(~future&a.OptnTp.isin(['CE','PE'])&a.StrkPric.gt(0))
    exclude=a.loc[bad|~valid,'TckrSymb'].unique()
    if len(exclude):
        print(d.date(),'excluded contract groups',len(exclude),flush=True)
    a=a[~a.TckrSymb.isin(exclude)&a.expiry.gt(d)].copy()
    ok=(a.NewBrdLotQty>0)&(a.OpnIntrst>=0)&(a.OpnIntrst%a.NewBrdLotQty==0)
    a['lots']=(a.OpnIntrst/a.NewBrdLotQty).where(ok)
    a['price']=a.ClsPric.where((a.TtlTradgVol>0)&a.ClsPric.between(a.LwPric,a.HghPric)&(a.LwPric>0))
    keys=['TckrSymb','expiry']
    f=a[a.FinInstrmTp.eq('STF')].sort_values('expiry').drop_duplicates('TckrSymb').copy()
    f=f[f.price.notna()&f.lots.gt(0)&f.UndrlygPric.gt(0)]
    opt=a[a.FinInstrmTp.eq('STO')]
    counts=opt.groupby(keys+['OptnTp']).lots.agg(['size','count','sum'])
    totals=counts['sum'].where(counts['size']==counts['count']).unstack()
    f=f.join(totals,on=keys)
    f['pcr']=f.PE/f.CE.where(f.CE>0)
    f['oi_frac']=f.ChngInOpnIntrst/f.OpnIntrst
    f['basis']=f.price/f.UndrlygPric-1
    f['dte']=(f.expiry-d).dt.days
    f['oi_price']=np.sign(f.price-f.PrvsClsgPric)*np.sign(f.oi_frac)
    return f.rename(columns={'TckrSymb':'symbol','FinInstrmId':'contract'}).assign(d=d)[
        'd symbol contract expiry dte oi_frac oi_price basis pcr'.split()]


def build(dest):
    dest.mkdir(exist_ok=False)
    v=json.loads(Path('snap21/manifest.json').read_text())
    p=Path('local_panel16.parquet')
    require(hashfile(p)==HASH,'v16 source')
    past=pd.read_parquet(p)
    days=list(pd.to_datetime(v['sessions']))
    require(days==sorted(set(days)) and min(days)>past.d.max(),'session order')
    later=[]
    audit=[]
    seen=set()
    def record(p,d,url):
        h=hashfile(p)
        if p.parent==Path('work21'):
            require(h==v['files'][p.name]['sha256'],'vintage changed')
        require(h not in seen,'duplicate report')
        seen.add(h)
        audit.append(dict(d=d,url=url,sha256=h,size=p.stat().st_size,new_source=p.parent==Path('raw23')))
    for i,d in enumerate(days):
        name=f'sec_bhavdata_full_{d:%d%m%Y}.csv'
        p=Path('work21',name)
        record(p,d,BASE+'products/content/'+name)
        later.append(cash(p,d,i))
    pd.concat(later,ignore_index=True).to_parquet(dest/'later.parquet',index=False)
    idx=[]
    fo=[]
    for d in sorted(past.d.unique())+days:
        d=pd.Timestamp(d)
        for folder,name in paths(d):
            p=Path('work21',name)
            if not p.exists():
                p=Path('raw23',name)
            if folder=='indices':
                idx.append(indices(p,d))
            else:
                fo.append(positioning(p.parent,d))
            record(p,d,BASE+'content/'+folder+'/'+name)
    pd.DataFrame(idx).to_parquet(dest/'indices.parquet',index=False)
    pd.concat(fo,ignore_index=True).to_parquet(dest/'fo.parquet',index=False)
    pd.DataFrame(audit).to_csv(dest/'manifest.csv',index=False)


if __name__=='__main__':
    import sys
    build(Path(sys.argv[1]))
