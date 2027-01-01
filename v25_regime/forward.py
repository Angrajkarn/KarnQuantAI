"""Append-only close snapshots. Each window must be independently calendar-checked."""
import argparse,json
from pathlib import Path
import pandas as pd
from v23_rank.data import cash,indices,require,hashfile
from .core import features,score,choose,settle,RULES

IST='Asia/Kolkata'


def raw(root,calendar):
    days=pd.to_datetime(calendar.read_text().splitlines(),format='%Y-%m-%d')
    require(len(days)==21 and days.is_unique and days.is_monotonic_increasing,'21 verified dates required')
    reports={}
    bars=[]
    idx=[]
    for i,d in enumerate(days):
        p=root/f'sec_bhavdata_full_{d:%d%m%Y}.csv'
        q=root/f'ind_close_all_{d:%d%m%Y}.csv'
        for path in (p,q):
            reports[path.name]=hashfile(path)
        bars.append(cash(p,d,i))
        idx.append(indices(q,d))
    require(len(set(reports.values()))==42,'duplicate source')
    return days,pd.concat(bars,ignore_index=True),pd.DataFrame(idx),reports


def reconcile(prior,days,hashes,model_hash,bars):
    require(prior['model_sha256']==model_hash,'model changed')
    require(prior['sessions'][1:]==days[:-1].strftime('%Y-%m-%d').tolist(),'missed session')
    require(all(hashes[k]==v for k,v in prior['sources'].items() if k in hashes),'revision')
    require(len(set(hashes)&set(prior['sources']))==40,'overlap')
    t=pd.Timestamp(prior['recorded_at'])
    require(t.tz is not None and t.tz_convert(IST).date().isoformat()==prior['sessions'][-1]
            and t<days[-1].tz_localize(IST),'late forecast')
    return {key:settle(v['plan'],bars.get(v['plan']['symbol']) if v['plan'] else None,
                       v['cash'],v['mult']) for key,v in prior['tracks'].items()}


def run(root,calendar,model,out,previous=None):
    d,b,idx,hashes=raw(root,calendar)
    now=pd.Timestamp.now(tz=IST)
    require(now.date()==d[-1].date() and now.hour>=16,'skip stale or incomplete day')
    model_hash=hashfile(model)
    m=json.loads(model.read_text())
    prior=None
    outcomes={}
    if previous:
        prior=json.loads(previous.read_text())
        outcomes=reconcile(prior,d,hashes,model_hash,b[b.d==d[-1]].set_index('symbol').to_dict('index'))
        require(all(v['net'] is not None for v in outcomes.values()),'unresolved prior selection')
    else:
        require(str(d[-1].date())==m['through'],'initial date')
    a,_=features(b,idx)
    live=score(a[a.day.isna()],m)
    require(len(live)>0 and live.signal.eq(d[-1]).all(),'empty session')
    tracks={}
    for rule in RULES:
        for mult in [1,2]:
            key=f'{rule}_{mult}x'
            capital=15000. if prior is None else prior['tracks'][key]['cash']+outcomes[key]['net']
            tracks[key]=dict(cash=capital,mult=mult,plan=choose(live,rule,capital))
    now=pd.Timestamp.now(tz=IST)
    require(now.date()==d[-1].date(),'late record')
    entry=dict(sessions=d.strftime('%Y-%m-%d').tolist(),sources=hashes,model_sha256=model_hash,
        recorded_at=now.isoformat(),valid_for='next NSE EQ session only',tracks=tracks,
        prior_sha256=hashfile(previous) if previous else None,prior_outcomes=outcomes,
        state=live.state.iloc[0],eligible=len(live))
    with (out/f'paper25_{d[-1]:%Y%m%d}.json').open('x') as f:
        json.dump(entry,f,indent=2,allow_nan=False)
    return live


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['root','calendar','model','out']:
        p.add_argument(name,type=Path)
    p.add_argument('--previous',type=Path)
    run(**vars(p.parse_args()))
