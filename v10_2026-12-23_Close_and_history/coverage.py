import duckdb,pandas as pd
db=duckdb.connect();db.execute("set threads=2;set memory_limit='2GB'")
x=db.execute("""select symbol,ts::date as d,count(*) bars from 'hfstage/*.parquet' group by symbol,ts::date order by symbol,d""").df()
assert x.bars.between(1,375).all()
x.to_parquet('coverage.parquet',index=False,compression='zstd')
print(x.d.nunique(),len(x),x.bars.eq(375).sum(),x.bars.sum())
ref=db.execute("""select symbol,d::date as d from read_parquet(['../v4NSE-cash.parquet','v6addE.parquet']) where d between '2022-01-03' and '2026-11-13'""").df()
rr=ref.merge(x.groupby('symbol').d.agg(['min','max']),left_on='symbol',right_index=True)
rr=rr[rr.d.between(rr['min'],rr['max'])]
g=rr.merge(x,how='left',on=['symbol','d'],validate='one_to_one')
print('reference observed missing_partial_or_filtered',len(g),g.bars.notna().sum(),g.bars.isna().sum())
g[g.bars.isna()][['symbol','d']].to_csv('missing.csv',index=False)
