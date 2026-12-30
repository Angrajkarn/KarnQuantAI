"""Build monthly active NSE derivatives bars from signed-off local archives. No network."""
import hashlib,io,zipfile,re,json,sys
from pathlib import Path
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
import pandas as pd,numpy as np
from pyarrow import csv
out=Path('months');out.mkdir(exist_ok=True)
def key(name):
    n=Path(name).name
    if n.startswith('BhavCopy_NSE_FO'):return n.split('_')[6]
    if n.startswith('fo'):return datetime.strptime(n[2:11],'%d%b%Y').strftime('%Y%m%d')
    return Path(n).stem
old='INSTRUMENT SYMBOL EXPIRY_DT STRIKE_PR OPTION_TYP OPEN HIGH LOW CLOSE CONTRACTS OPEN_INT CHG_IN_OI'.split()
new='FinInstrmTp TckrSymb XpryDt StrkPric OptnTp OpnPric HghPric LwPric ClsPric TtlTradgVol OpnIntrst ChngInOpnIntrst NewBrdLotQty'.split()
fields='type symbol expiry strike side open high low close volume oi doi lot'.split()
def parse(content,day):
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        raw=archive.read(next(s for s in archive.namelist() if s.lower().endswith('.csv')))
    modern=b'FinInstrmTp' in raw[:900]
    cols=new+['TradDt','Sgmt'] if modern else old+['TIMESTAMP']
    frame=csv.read_csv(io.BytesIO(raw),read_options=csv.ReadOptions(use_threads=False),convert_options=csv.ConvertOptions(include_columns=cols)).to_pandas()
    if modern:
        assert (frame.pop('Sgmt')=='FO').all()
    dates=frame.pop('TradDt' if modern else 'TIMESTAMP').unique()
    assert len(dates)==1 and pd.Timestamp(dates[0]).strftime('%Y%m%d')==day
    n=len(frame)
    frame.columns=fields if modern else fields[:-1]
    frame=frame[frame.volume>0].copy()
    if not modern:
        frame['lot']=np.nan
        frame['type']=frame.type.map({'FUTIDX':'IDF','OPTIDX':'IDO','FUTSTK':'STF','OPTSTK':'STO'})
    frame['expiry']=pd.to_datetime(frame.expiry,format='%Y-%m-%d' if modern else '%d-%b-%Y')
    frame['d']=pd.Timestamp(day)
    frame['side']=frame.side.fillna('XX')
    frame['strike']=frame.strike.fillna(0)
    keep=frame.type.isin(['IDF','STF','STO','IDO']) & (frame.expiry>=frame.d) & (frame.low>0) & (frame.high>=frame.low) & (frame.open>0) & (frame.close>0)
    frame=frame.loc[keep].drop_duplicates(['type','symbol','expiry','strike','side'],keep=False)
    return frame,n
def build(item):
    month,inputs=item;frames=[];audit=[]
    arc=zipfile.ZipFile('mirror.zip') if any(not f.startswith('source/') for f in inputs.values()) else None
    for day,name in sorted(inputs.items()):
        try:
            buf=Path(name).read_bytes() if name.startswith('source/') else arc.read(name)
            a,n=parse(buf,day)
            frames.append(a)
            audit.append([day,name,hashlib.sha256(buf).hexdigest(),n,len(a)])
        except Exception as e:print('REJECT',day,repr(e)[:170],flush=True)
    if arc:arc.close()
    if frames:
        data=pd.concat(frames,ignore_index=True)
        data.to_parquet(out/(month+'.parquet'),compression='zstd',index=False)
        print(month,len(frames),len(data),flush=True)
    return audit
if __name__=='__main__':
    index={}
    if Path('mirror.zip').exists() and '--direct' not in sys.argv:
        with zipfile.ZipFile('mirror.zip') as z:
            for f in z.namelist():
                if '/data/' in f and f.endswith('.zip') and key(f)>='20200901':index[key(f)]=f
    for p in Path('source').glob('*.zip'):index[p.stem]=str(p)
    groups={}
    for k,v in index.items():groups.setdefault(k[:6],{})[k]=v
    with ProcessPoolExecutor(3) as pool:
        audit=sum(pool.map(build,sorted(groups.items(),reverse=True)),[])
    pd.DataFrame(audit,columns=['day','source','sha256','source_rows','accepted']).sort_values('day').to_csv('audit.csv',index=False)
