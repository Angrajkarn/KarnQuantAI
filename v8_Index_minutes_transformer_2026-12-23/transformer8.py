import pandas as pd,numpy as np,torch,torch.nn as nn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss,balanced_accuracy_score,roc_auc_score
torch.manual_seed(71);torch.set_num_threads(2)
def make(k):
 a=pd.read_parquet('panels/'+k+'.parquet').set_index('date')
 assert a.index.is_monotonic_increasing and a.index.is_unique
 g=a.groupby(a.index.floor('5min'));b=g.agg({'open':'first','close':'last','high':'max','low':'min'})
 b=b[g.size()==5]
 return pd.DataFrame({k+'_ret':np.log(b.close/b.open),k+'_range':np.log(b.high/b.low),k+'_loc':(b.close-b.low)/(b.high-b.low+.00001)},index=b.index)
a=make('NIFTY_50');p=pd.concat([a,make('NIFTY_BANK'),make('INDIA_VIX')],axis=1,join='inner').sort_index()
end=p.index[11:];nxt=end+pd.Timedelta(minutes=5)
target=a.NIFTY_50_ret.reindex(nxt)
good=(end-p.index[:-11]==pd.Timedelta(minutes=55))&target.notna().values
X=np.lib.stride_tricks.sliding_window_view(p.to_numpy(dtype='float32'),12,axis=0).transpose(0,2,1)[good].copy()
Y=(target.values[good]>0).astype('float32')
dates=nxt[good]
train=dates.year<=2021;valid=(dates.year==2022)|(dates.year==2023);test=dates.year>=2024
assert max(dates[train])<min(dates[valid])<max(dates[valid])<min(dates[test])
mu=X[train].mean(axis=(0,1),dtype=np.float64);std=X[train].std(axis=(0,1),dtype=np.float64)
X=np.clip((X-mu)/std,-8,8).astype('float32')
print('coverage',dates.min(),dates.max(),train.sum(),valid.sum(),test.sum(),flush=True)
class Net(nn.Module):
 def __init__(self):
  super().__init__();self.proj=nn.Linear(9,32);self.pos=nn.Parameter(.02*torch.randn(1,12,32))
  self.enc=nn.TransformerEncoder(nn.TransformerEncoderLayer(32,4,64,dropout=.1,batch_first=True),2)
  self.out=nn.Linear(32,1)
 def forward(self,x):return self.out(self.enc(self.proj(x)+self.pos)[:,-1]).flatten()
net=Net();opt=torch.optim.AdamW(net.parameters(),lr=.0007);loss=nn.BCEWithLogitsLoss()
x=torch.from_numpy(X);y=torch.from_numpy(Y)
def pred(mask):
 net.eval()
 with torch.no_grad():return torch.cat([net(b).sigmoid() for b in x[mask].split(512)]).numpy().astype(float)
best=100
for epoch in range(1,5):
 net.train()
 for idx in torch.randperm(int(train.sum())).split(512):
  opt.zero_grad();cost=loss(net(x[idx]),y[idx]);cost.backward();opt.step()
 val=log_loss(Y[valid],pred(valid));print('epoch',epoch,val,flush=True)
 if val<best:
  best=val;torch.save({'model':net.state_dict(),'epoch':epoch,'mu':torch.tensor(mu),'std':torch.tensor(std),'columns':list(p.columns)},'index.pt')
net.load_state_dict(torch.load('index.pt',weights_only=True)['model'])
Z=X.reshape(len(X),-1)
lr=LogisticRegression(max_iter=400).fit(Z[train],Y[train])
scores={'majority':np.repeat(float(Y[train].mean()),test.sum()),'logistic':lr.predict_proba(Z[test])[:,1],'transformer':pred(test)}
truth=Y[test];df=pd.DataFrame(scores,index=dates[test]);df['up']=truth
df.to_csv('holdout.csv',index_label='target_start_IST')
for k,s in scores.items():
 print(k,np.mean((s>=.5)==truth),balanced_accuracy_score(truth,s>=.5),roc_auc_score(truth,s),log_loss(truth,s),flush=True)
v=((df.transformer>=.5)==df.up).astype(int)-((df.majority>=.5)==df.up).astype(int)
g=v.groupby(v.index.normalize()).agg(['sum','size'])
ix=np.random.default_rng(33).integers(0,len(g),size=(3000,len(g)))
print('days and 95% interval vs majority',len(g),np.quantile(g['sum'].values[ix].sum(1)/g['size'].values[ix].sum(1),[.025,.975]))
