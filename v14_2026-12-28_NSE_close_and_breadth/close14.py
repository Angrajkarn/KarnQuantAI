import pandas as pd,numpy as np,hashlib,glob,zipfile
from sklearn.metrics import roc_auc_score,brier_score_loss,balanced_accuracy_score
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
d=pd.Timestamp('2026-12-28')
f=glob.glob('raw/BhavCopy*FO*20261228*zip')[0]
assert sha(f) not in set(pd.read_csv('v3audit.csv').sha256)
with zipfile.ZipFile(f) as z:assert len(z.namelist())==1 and z.testzip() is None and '20261228' in z.namelist()[0]
a=pd.read_csv(f,low_memory=False)
assert a.TradDt.eq('2026-12-28').all() and a.BizDt.eq('2026-12-28').all() and a.Sgmt.eq('FO').all() and a.Src.eq('NSE').all()
assert a.FinInstrmId.is_unique and a.XpryDt.eq(a.FininstrmActlXpryDt).all()
b=a[['TckrSymb','FinInstrmTp','XpryDt','StrkPric','OptnTp','FinInstrmId','NewBrdLotQty','OpnPric','HghPric','LwPric','ClsPric','TtlTradgVol','OpnIntrst','ChngInOpnIntrst']].copy()
b.columns='symbol type expiry strike side id lot open high low close volume oi doi'.split()
b['d']=d;b.strike=b.strike.fillna(0);b.side=b.side.fillna('');b.expiry=pd.to_datetime(b.expiry)
key=['symbol','type','expiry','strike','side']
assert not b.duplicated(key).any() and b.expiry.ge(d).all() and b.lot.gt(0).all()
assert ((b.type.isin(['IDO','STO'])&b.side.isin(['CE','PE'])&b.strike.gt(0))|(b.type.isin(['IDF','STF'])&b.side.eq('')&b.strike.eq(0))).all()
v=b[(b.volume>0)&(b.low>0)&b.open.between(b.low,b.high)&b.close.between(b.low,b.high)&b.oi.ge(0)&b.doi.notna()].copy()
v=v[(v.oi%v.lot==0)&(v.doi%v.lot==0)]
print(len(b),len(v),v.type.value_counts().to_dict())
v.to_parquet('v14/fo_20261228.parquet',compression='zstd',index=False)
f=glob.glob('raw/BhavCopy*CM*20261228*zip')[0]
with zipfile.ZipFile(f) as z:assert len(z.namelist())==1 and z.testzip() is None and '20261228' in z.namelist()[0]
a=pd.read_csv(f,keep_default_na=False)
assert a.TradDt.eq('2026-12-28').all() and a.BizDt.eq('2026-12-28').all() and a.Sgmt.eq('CM').all() and a.Src.eq('NSE').all() and a.FinInstrmId.is_unique
b=a['TradDt TckrSymb SctySrs ISIN FinInstrmId OpnPric HghPric LwPric ClsPric TtlTradgVol TtlNbOfTxsExctd TtlTrfVal'.split()].copy()
b.columns='d symbol series isin id o h l c vol trades value'.split()
b=b[b.series.isin('EQ SM ST BE BZ SZ'.split())]
assert not b.duplicated(['symbol','series']).any()
clean=b[(b.l>0)&b.o.between(b.l,b.h)&b.c.between(b.l,b.h)&(b.vol>=b.trades)&(b.trades>0)&(b.value>0)]
print(len(a),len(b),len(clean))
clean.to_parquet('v14/cash_20261228.parquet',compression='zstd',index=False)
check=pd.DataFrame()
for k,col in [('oi','OpnIntrst'),('vol','TtlTradgVol')]:
 a=pd.read_csv(glob.glob('raw/*_FO_*20261228*zip')[0],low_memory=False)
 product=a.FinInstrmTp.map(dict(IDF='Future Index',STF='Future Stock',IDO='Option Index',STO='Option Stock'))+a.OptnTp.map(dict(CE=' Call',PE=' Put')).fillna('')
 count=a[col]/a.NewBrdLotQty if k=='oi' else a[col]
 check[k]=count.groupby(product).sum()
 t=pd.read_csv('raw/fao_participant_'+k+'_28122026.csv',skiprows=1,index_col=0).iloc[-1]
 check[k+'_total']=[t[c+' Long'] for c in check.index]
print(check)
check.to_csv('v14/crosscheck.csv')
