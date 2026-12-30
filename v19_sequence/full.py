"""Separate full PyTorch Forecasting TFT run using the same historical inputs."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import torch
from pytorch_forecasting import TemporalFusionTransformer
from pytorch_forecasting.metrics import QuantileLoss
from .data import load, windows


def identity(data):
    return data["prediction"]


def batch(x):
    n, t = x.shape
    history = torch.stack((x, x.abs(), torch.arange(t).expand(n,t)/t),-1)
    # Decoder knows only relative position. It receives no market observation.
    future = torch.zeros(n,1,3)
    future[:,:,2] = 1.
    return dict(encoder_lengths=torch.full((n,),t),decoder_lengths=torch.ones(n,dtype=torch.long),
                encoder_cont=history,decoder_cont=future,
                encoder_cat=torch.empty(n,t,0,dtype=torch.long),
                decoder_cat=torch.empty(n,1,0,dtype=torch.long),
                target_scale=torch.tensor([0.,1.]).repeat(n,1))


def extend(root, previous):
    x, df = windows(load(root))
    train = df.index.year <= 2023
    frame = pd.read_csv(previous,index_col=0,parse_dates=True)
    pd.testing.assert_frame_equal(frame[['o','c','qty','y']],df.loc[~train],check_exact=False)
    x = torch.from_numpy(x)
    y = torch.tensor(df.y.values*100,dtype=torch.float32)
    torch.manual_seed(19)
    torch.set_num_threads(2)
    model = TemporalFusionTransformer(hidden_size=16,attention_head_size=2,lstm_layers=1,
        max_encoder_length=32,hidden_continuous_size=8,output_size=3,dropout=.1,
        time_varying_reals_encoder=['ret','absolute','position'],time_varying_reals_decoder=['position'],
        x_reals=['ret','absolute','position'],loss=QuantileLoss(quantiles=[.1,.5,.9]),
        output_transformer=identity,log_interval=-1)
    opt = torch.optim.AdamW(model.parameters(),lr=.002)
    tau = torch.tensor([.1,.5,.9])
    examples = torch.where(torch.as_tensor(train))[0]
    for epoch in range(5):
        for b in examples[torch.randperm(len(examples))].split(64):
            pred = model(batch(x[b])).prediction[:,0,:]
            e = y[b,None] - pred
            loss = torch.maximum(e*tau,e*(tau-1)).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
        print('epoch',epoch+1,flush=True)
    model.eval()
    with torch.inference_mode():
        pred = torch.cat([model(batch(b)).prediction[:,0,:] for b in x[~train].split(64)])
    frame[['tft_low','tft','tft_high']] = pred.numpy()
    return frame


if __name__ == '__main__':
    extend(Path(sys.argv[1]),sys.argv[2]).to_csv(sys.argv[3],mode='x')
