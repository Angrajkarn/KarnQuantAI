import pandas as pd,numpy as np,hashlib,glob,zipfile
from sklearn.metrics import roc_auc_score,brier_score_loss,balanced_accuracy_score
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
d=pd.Timestamp('2026-12-29')
f=glob.glob('raw15/BhavCopy*CM*20261229*zip')[0]
with zipfile.ZipFile(f) as z:assert len(z.namelist())==1 and z.testzip() is None and '20261229' in z.namelist()[0]
a=pd.read_csv(f,keep_default_na=False)
assert a.TradDt.eq('2026-12-29').all() and a.BizDt.eq('2026-12-29').all() and a.Sgmt.eq('CM').all() and a.Src.eq('NSE').all() and a.FinInstrmId.is_unique
b=a['TradDt TckrSymb SctySrs ISIN FinInstrmId OpnPric HghPric LwPric ClsPric TtlTradgVol TtlNbOfTxsExctd TtlTrfVal'.split()].copy()
b.columns='d symbol series isin id o h l c vol trades value'.split()
b=b[b.series.isin('EQ SM ST BE BZ SZ'.split())]
assert not b.duplicated(['symbol','series']).any()
clean=b[(b.l>0)&b.o.between(b.l,b.h)&b.c.between(b.l,b.h)&(b.vol>=b.trades)&(b.trades>0)&(b.value>0)]
print(len(a),len(b),len(clean))
clean.to_parquet('v15/cash_20261229.parquet',compression='zstd',index=False)
