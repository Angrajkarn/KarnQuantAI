from pathlib import Path
import torch,sys,numpy as np,pandas as pd,json
from torch import nn
from sklearn.metrics import roc_auc_score,balanced_accuracy_score,accuracy_score,log_loss
from lightgbm import LGBMClassifier
import joblib
torch.set_num_threads(3)
out=Path('results');out.mkdir(exist_ok=True)
class PatchEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.proj=nn.Linear(25,32)
        self.pos=nn.Parameter(torch.randn(1,12,32)*.02)
        self.net=nn.TransformerEncoder(nn.TransformerEncoderLayer(32,4,64,.1,batch_first=True,activation='gelu'),2)
        self.head=nn.Linear(32,1)
    def forward(self,X):
        return self.head(self.net(self.proj(X.reshape(-1,12,25))+self.pos).mean(1)).squeeze(-1)
def transform(z):
    o,h,l,c,v=[np.stack(z[k]).astype('float32') for k in 'ohlcv']
    prev=np.column_stack([o[:,0],c[:,:-1]])
    return np.stack([np.log(c/prev),np.log(h/l),np.log(c/o),np.log(o/prev),np.log1p(v)-np.log1p(v).mean(axis=1,keepdims=True)],-1)
def load(opt):
    xs=[];ms=[]
    for p in sorted(Path('windows').glob('*.parquet')):
        if ('_' in p.stem)!=opt:continue
        z=pd.read_parquet(p)
        if z.empty:continue
        if opt:z=z[z.c.map(lambda a:20<=a[-1]<=500)]
        if z.empty:continue
        xs.append(transform(z))
        ms.append(z.drop(columns=list('ohlcv')))
    m=pd.concat(ms,ignore_index=True)
    m.d=pd.to_datetime(m.d)
    assert not m.duplicated(['symbol','expiry','strike','side','d','slot']).any()
    return np.concatenate(xs),m
def train(kind):
    torch.manual_seed(32);rng=np.random.default_rng(32)
    X,m=load(kind=='options')
    print('samples',X.shape,flush=True)
    days=np.sort(m.d.unique())
    tr=np.flatnonzero(m.d<days[int(.70*len(days))])
    val=np.flatnonzero((m.d>=days[int(.70*len(days))])&(m.d<days[int(.85*len(days))]))
    test=np.flatnonzero(m.d>=days[int(.85*len(days))])
    mu=X[tr].mean((0,1));sd=X[tr].std((0,1)).clip(1e-6)
    X=torch.tensor(((X-mu)/sd).clip(-8,8))
    assert torch.isfinite(X).all()
    y=torch.tensor((m.exit_price>m.entry).to_numpy(),dtype=torch.float32)
    net=PatchEncoder()
    opt=torch.optim.AdamW(net.parameters(),lr=.001)
    loss=nn.BCEWithLogitsLoss()
    def predict(ix):
        net.eval()
        with torch.no_grad():return torch.cat([net(X[b]).sigmoid() for b in np.array_split(ix,1+len(ix)//512)]).numpy()
    best=1e9
    for epoch in range(3):
        net.train()
        for b in np.array_split(rng.permutation(tr),1+len(tr)//384):
            opt.zero_grad();err=loss(net(X[b]),y[b]);err.backward();opt.step()
        score=log_loss(y[val].numpy(),predict(val))
        print(epoch,score,flush=True)
        if score<best:
            best=score;torch.save(dict(state=net.state_dict(),mean=torch.tensor(mu),std=torch.tensor(sd)),out/(kind+'.pt'))
    net.load_state_dict(torch.load(out/(kind+'.pt'),weights_only=True)['state'])
    p=predict(test)
    F=np.hstack([X.numpy().mean(1),X.numpy().std(1),X.numpy()[:,-5:].mean(1)])
    gb=LGBMClassifier(n_estimators=75,learning_rate=.05,num_leaves=12,n_jobs=2,verbosity=-1,random_state=32)
    gb.fit(pd.DataFrame(F[tr]),y[tr].numpy())
    joblib.dump(gb,out/(kind+'.joblib'))
    q=gb.predict_proba(pd.DataFrame(F[test]))[:,1]
    hold=m.iloc[test].copy()
    hold['up']=y[test].numpy()
    ans=dict(symbols=sorted(m.symbol.unique().tolist()),train=len(tr),validation=len(val),test=len(test),first=str(m.d.min().date()),test_from=str(hold.d.min().date()),end=str(m.d.max().date()),models={})
    for name,s in [('constant',np.repeat(y[tr].mean().item(),len(test))),('patch',p),('boost',q),('mean',(p+q)/2)]:
        hold[name]=s
        ans['models'][name]=dict(auc=float(roc_auc_score(hold.up,s)),accuracy=float(accuracy_score(hold.up,s>=.5)),balanced=float(balanced_accuracy_score(hold.up,s>=.5)),logloss=float(log_loss(hold.up,s)),high_count=int((s>=.8).sum()))
    hold.sort_values(['d','slot','symbol']).to_csv(out/(kind+'.csv'),index=False)
    (out/(kind+'.json')).write_text(json.dumps(ans,indent=2))
    print(ans,flush=True)
if __name__=='__main__':train(sys.argv[1])
