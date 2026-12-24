"""CPU experiment. Run python run.py ETTh1 ETTh2 weather."""
import csv, sys, time, os, hashlib
from pathlib import Path
import torch as t
from torch import nn
import numpy as np
os.chdir(Path(__file__).resolve().parent)
t.set_num_threads(2)
L=336
models=['Linear','NLinear','DLinear','Equal','AMS']
out=Path('sensitivity' if '--official' in sys.argv else 'results')
if '--short' in sys.argv:
    out=Path('short_high' if '--official' in sys.argv else 'short')
out.mkdir(exist_ok=True)

def smooth(x,k):
    p=k//2
    return nn.functional.avg_pool1d(nn.functional.pad(x,(p,p),'replicate'),k,1)

def features(x):
    scale=x.std(-1,unbiased=False)+1e-5
    return t.stack([((x[...,d:]-x[...,:-d]).abs().mean(-1)/scale) for d in (1,24)],-1)

class Forecast(nn.Module):
    def __init__(self,kind,h):
        super().__init__()
        self.kind=kind
        self.a=nn.Linear(L,h)
        if kind in models[2:]+['Short']:
            self.b=nn.Linear(L,h)
        if kind=='AMS':
            self.g=nn.Linear(2,3)
            nn.init.zeros_(self.g.weight)
            nn.init.zeros_(self.g.bias)

    def forward(self,x,m,f):
        if self.kind=='Linear':
            return self.a(x)
        if self.kind=='NLinear':
            z=x[...,-1:]
            return self.a(x-z)+z
        if self.kind=='AMS':
            self.weights=self.g(f).softmax(-1)
            trend=(m*self.weights.unsqueeze(-1)).sum(-2)
        elif self.kind=='Equal':
            trend=m.mean(-2)
        else:
            trend=m[:,:,0 if self.kind=='Short' else 1,:]
        return self.a(x-trend)+self.b(trend)

def run(ds):
    path=Path('data',ds+'.csv')
    raw=np.loadtxt(str(path),encoding='latin1',skiprows=1,delimiter=',',usecols=range(1,22 if ds=='weather' else 8))
    assert np.isfinite(raw).all()
    n=len(raw)
    tr,va,end=(int(n*.7),n-int(n*.2),n) if ds=='weather' else (8640,11520,14400)
    assert n>=end and (ds!='weather' or n==52696)
    print(ds,raw.shape,tr,va,end,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
    z=t.tensor((raw[:end]-raw[:tr].mean(0))/raw[:tr].std(0),dtype=t.float32).T.contiguous()
    # Cache the window-local transforms. Limit weather memory by using a deterministic training subset.
    with open(out/(ds+'.csv'),'w',newline='') as file:
        w=csv.writer(file)
        w.writerow('dataset horizon seed model mse mae seconds params epoch val w7 w25 w49'.split())
        for h in [96,192]:
            step=12 if ds=='weather' else 1
            ids=[t.arange(a,b-h+1,step if a==L else 1) for a,b in [(L,tr),(tr,va),(va,end)]]
            assert ids[0][-1]+h<=tr and ids[1][-1]+h<=va
            s=t.cat(ids)
            x=z.unfold(1,L,1).transpose(0,1)[s-L]
            y=z.unfold(1,h,1).transpose(0,1)[s]
            f=features(x)
            m=t.stack([smooth(x,k) for k in [7,25,49]],2)
            assert t.allclose(x,(x-m[:,:,1])+m[:,:,1],atol=1e-6)
            nt,nv=len(ids[0]),len(ids[1])
            for seed in ([2023] if ds=='weather' else [2023,2024,2025]):
                for name in (['Short'] if '--short' in sys.argv else models):
                    start=time.perf_counter()
                    t.manual_seed(seed)
                    net=Forecast(name,h)
                    opt=t.optim.Adam(net.parameters(),lr=.05 if '--official' in sys.argv and ds=='ETTh2' else .005)
                    rng=t.Generator().manual_seed(seed)
                    @t.no_grad()
                    def evaluate(a,b):
                        preds,weights=[],[]
                        for j in range(a,b,256):
                            i=slice(j,min(j+256,b))
                            preds.append(net(x[i],m[i],f[i]))
                            if name=='AMS':
                                weights.append(net.weights)
                        p=t.cat(preds)
                        e=p-y[a:b]
                        return e.square().mean().item(),e.abs().mean().item(),p,weights
                    best=float('inf')
                    for epoch in range(1,11):
                        for i in t.randperm(nt,generator=rng).split(32):
                            if len(i)<32:continue
                            opt.zero_grad()
                            loss=(net(x[i],m[i] if name in models[2:]+['Short'] else None,f[i])-y[i]).square().mean()
                            loss.backward()
                            opt.step()
                        val=evaluate(nt,nt+nv)[0]
                        if val<best:
                            best,be=val,epoch
                            state={k:v.clone() for k,v in net.state_dict().items()}
                        if epoch-be>=3:break
                        for group in opt.param_groups:group['lr']*=.5
                    net.load_state_dict(state)
                    mse,mae,p,weights=evaluate(nt+nv,len(x))
                    avg=t.cat(weights).mean((0,1)).tolist() if weights else ['']*3
                    row=[ds,h,seed,name,mse,mae,time.perf_counter()-start,sum(u.numel() for u in net.parameters()),be,best]+avg
                    print(*row,flush=True)
                    w.writerow(row)
                    file.flush()
                    if seed==2023 and name in ('AMS','DLinear'):
                        np.savez(out/('%s_%s_%s.npz'%(ds,h,name)),true=y[nt+nv,-1].numpy(),pred=p[0,-1].numpy(),errors=(p-y[nt+nv:]).square().mean((1,2)).numpy())
            del x,y,m,f
if __name__=='__main__':
    for ds in [v for v in sys.argv[1:] if not v.startswith('--')] or ['ETTh1','ETTh2','weather']:run(ds)
