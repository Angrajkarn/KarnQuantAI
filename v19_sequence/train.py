import sys
from pathlib import Path
import torch
from sklearn.linear_model import Ridge
from .data import load, windows
from .models import Patch, Fusion, frozen_chronos, fit_predict


def forecast(root, checkpoint):
    torch.set_num_threads(2)
    x, frame = windows(load(root))
    train = frame.index.year <= 2023
    future = ~train
    out = frame[future].copy()
    out['ridge'] = Ridge(alpha=100).fit(x[train],frame.y.values[train]*100).predict(x[future])
    t = torch.from_numpy(x)
    y = torch.tensor(frame.y.values*100,dtype=torch.float32)
    print('Windows',train.sum(),len(out),flush=True)
    out['chronos'] = frozen_chronos(checkpoint,t[future])
    print('Chronos complete',flush=True)
    out['patch'] = fit_predict(Patch,t,y,train,future)
    print('Patch complete',flush=True)
    out[['low','fusion','high']] = fit_predict(Fusion,t,y,train,future)
    print('Fusion complete',flush=True)
    return out


if __name__ == '__main__':
    forecast(Path(sys.argv[1]),Path(sys.argv[2])).to_csv(sys.argv[3],mode='x')
