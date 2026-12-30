"""Local forward simulation from a user-supplied one-minute OHLCV file and Groww snapshots."""
from candles import history
from stream import *
import pandas as pd,numpy as np
from learn import transform,PatchEncoder,torch,joblib
class Scorer:
    def __init__(self):
        ck=torch.load('results/equity.pt',weights_only=True)
        self.net=PatchEncoder();self.net.load_state_dict(ck['state']);self.net.eval()
        self.mu=ck['mean'];self.sd=ck['std']
        self.tree=joblib.load('results/equity.joblib')
    def __call__(self,bars,t):
        cut=t.replace(second=0,microsecond=0,tzinfo=None)-pd.Timedelta(minutes=1)
        required=pd.date_range(end=cut-pd.Timedelta(minutes=1),periods=60,freq='min')
        b=bars.loc[bars.index.isin(required)].sort_index()
        if not b.index.equals(required):raise ValueError('Incomplete window')
        arr=b[['open','high','low','close','volume']].to_numpy(dtype=float)
        if not np.isfinite(arr).all() or arr.min()<=0 or (arr[:,1]<np.maximum(arr[:,0],arr[:,3])).any() or (arr[:,2]>np.minimum(arr[:,0],arr[:,3])).any():raise ValueError('Invalid OHLCV')
        z=pd.DataFrame({k:[col] for k,col in zip('ohlcv',arr.T)})
        x=((torch.tensor(transform(z))-self.mu)/self.sd).clip(-8,8)
        a=x.numpy()
        f=pd.DataFrame(np.hstack([a.mean(1),a.std(1),a[:,-5:].mean(1)]))
        with torch.no_grad():return .5*(self.net(x).sigmoid().item()+self.tree.predict_proba(f)[0,1])
def run(sym):
    if sym not in json.load(open('results/equity.json'))['symbols']:raise ValueError('Unsupported symbol')
    token=os.getenv('GROWW_ACCESS_TOKEN')
    if not token:raise SystemExit('Missing token. Stopped offline.')
    db=sqlite3.connect('virtual.db');init(db)
    model=Scorer();errors=0
    while not Path('HALT').exists():
        now=datetime.now(IST)
        if now.weekday()>4 or not 555<=now.hour*60+now.minute<930:
            time.sleep(30);continue
        try:
            p=quote('CASH',sym,token)
            dt=datetime.fromtimestamp(int(p['last_trade_time'])/1000,IST)
            score=None
            if dt.hour in [10,12,14] and dt.minute==16 and dt.second<15:
                key=int(dt.replace(second=0,microsecond=0).timestamp()*1000)
                if not db.execute('select 1 from signals where stamp>=?',(key,)).fetchone():
                    try:score=model(history(sym,dt,token),dt)
                    except (OSError,ValueError,KeyError):print('Missing/incomplete bars. Skipping signal.')
            with db:state=step(db,'CASH:'+sym,p,int(time.time()*1000),score)
            if state=='GAP_HALT':raise SystemExit('Gap in monitoring. Virtual position unresolved.')
            print(now,state,score,flush=True);errors=0
        except (ValueError,KeyError,httpx.HTTPError,TypeError):
            errors+=1
            if errors>=3:raise SystemExit('Quote feed unavailable.')
        time.sleep(5)
if __name__=='__main__':run(sys.argv[1])
