"""Generate a download queue only. Do not count remote data until verified."""
import pandas as pd,json
sha='78b0166ece8a536b7e14788bcede475a3201338e'
rows=[]
for i,x in enumerate(json.load(open('tree9.json'))):
 rows.append(dict(shard=i,source='https://huggingface.co/datasets/xxparthparekhxx/indian-stock-market-minute-data/resolve/'+sha+'/'+x['path'],bytes_remote=x['size'],sha256=x['lfs']['oid'],state='filtered' if i==0 else 'pending'))
pd.DataFrame(rows).to_csv('v9/Queue.csv',index=False)
