"""32 intraday log returns, scaled to percent. All models forecast one session."""
import torch
from torch import nn
from transformers import PatchTSTConfig, PatchTSTForPrediction, T5ForConditionalGeneration
from chronos import ChronosConfig
from .data import verify


@torch.inference_mode()
def frozen_chronos(folder, x):
    verify(folder/'config.json','b107d9011b8cf4557d2cae9d2ab5be07af8ff102d2d4ff19b452f44c3af76552')
    verify(folder/'model.safetensors','eed458758bd8165d80f496a90bcd2cfed9f1bf7d7b08677acd64e0f7d72bdcf2')
    net = T5ForConditionalGeneration.from_pretrained(folder, local_files_only=True,
                                                     use_safetensors=True).eval()
    tokenizer = ChronosConfig(**net.config.chronos_config).create_tokenizer()
    forecasts = []
    for batch in x.split(32):
        ids, mask, scale = tokenizer.context_input_transform(batch)
        start = torch.zeros((len(batch),1),dtype=torch.long)
        logits = net(input_ids=ids, attention_mask=mask, decoder_input_ids=start).logits[:,0]
        # Exact one-step mean over numeric tokens without sampling or top-k truncation.
        probs = logits[:,2:].softmax(-1)
        values = tokenizer.output_transform(torch.arange(2,4096)[None,None,:],scale)
        forecasts.append((probs * values[:,0]).sum(-1))
    return torch.cat(forecasts).numpy()


class Patch(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = PatchTSTForPrediction(PatchTSTConfig(
            context_length=32, patch_length=8, patch_stride=4, num_input_channels=1,
            prediction_length=1, d_model=16, num_attention_heads=2, num_hidden_layers=1,
            ffn_dim=32, scaling='std', norm_type='layernorm', attention_dropout=.1))

    def forward(self, x):
        return self.net(past_values=x.unsqueeze(-1)).prediction_outputs[:,0,0]


class Gate(nn.Module):
    def __init__(self):
        super().__init__()
        self.gate = nn.Sequential(nn.Linear(16,32),nn.GLU())
        self.norm = nn.LayerNorm(16)

    def forward(self, x, skip):
        return self.norm(skip + self.gate(x))


class Fusion(nn.Module):
    """TFT-inspired univariate ablation without static or future covariates."""
    def __init__(self):
        super().__init__()
        self.selector = nn.Sequential(nn.Linear(3,16),nn.ELU(),nn.Linear(16,3),nn.Softmax(-1))
        self.proj = nn.ModuleList([nn.Linear(1,16) for _ in range(3)])
        self.lstm = nn.LSTM(16,16,batch_first=True)
        self.local = Gate()
        self.attn = nn.MultiheadAttention(16,2,batch_first=True)
        self.global_gate = Gate()
        self.head = nn.Linear(16,3)

    def forward(self,x):
        z = torch.stack([x,x.abs(),x.sign()],-1)
        weights = self.selector(z)
        h = sum(p(z[:,:,i:i+1])*weights[:,:,i:i+1] for i,p in enumerate(self.proj))
        state = self.local(self.lstm(h)[0],h)
        last = state[:,-1:]
        mixed = self.attn(last,state,state,need_weights=False)[0]
        low,mid,high = self.head(self.global_gate(mixed,last)[:,0]).unbind(-1)
        return torch.stack([mid-nn.functional.softplus(low),mid,mid+nn.functional.softplus(high)],1)


def fit_predict(cls, x, y, train, future):
    torch.manual_seed(19)
    net = cls()
    opt = torch.optim.AdamW(net.parameters(),lr=.002)
    examples = torch.where(torch.as_tensor(train))[0]
    for _ in range(5):
        for b in examples[torch.randperm(len(examples))].split(64):
            pred = net(x[b])
            if cls is Fusion:
                e = y[b,None] - pred
                tau = torch.tensor([.1,.5,.9])
                loss = torch.maximum(e*tau,e*(tau-1)).mean()
            else:
                loss = (y[b]-pred).square().mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
    net.eval()
    with torch.inference_mode():
        return net(x[future]).numpy()
