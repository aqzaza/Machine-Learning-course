"""Additional CPU runs: python extended.py ETTh1 ETTh2"""
from run import Forecast, features, smooth, L, t, np, Path, csv, sys, time
import copy
repeat='--repeat' in sys.argv
center='--center' in sys.argv
outdir=Path('center' if center else ('repeat' if repeat else 'extended'))
outdir.mkdir(exist_ok=True)

def experiment(ds):
    raw=np.loadtxt('data/'+ds+'.csv',skiprows=1,delimiter=',',usecols=range(1,8))
    assert raw.shape==(17420,7)
    z=t.tensor((raw[:14400]-raw[:8640].mean(0))/raw[:8640].std(0),dtype=t.float32).T.contiguous()
    with (outdir/(ds+'.csv')).open('w',newline='') as file:
        w=csv.writer(file)
        w.writerow('ds h seed model mse mae val epoch w7 w25 w49 sd7 within7 fixed_mse first24 last24 OT HUFL params seconds'.split())
        for h in ([192] if repeat else [336,720]):
            starts=t.cat([t.arange(left,right-h+1) for left,right in [(L,8640),(8640,11520),(11520,14400)]])
            n=8640-L-h+1
            b=n+2880-h+1
            assert starts[n]==8640 and starts[b]==11520 and starts[-1]+h==14400
            x=z.unfold(1,L,1).transpose(0,1)[starts-L]
            y=z.unfold(1,h,1).transpose(0,1)[starts]
            f=features(x)
            m=t.stack([smooth(x,k) for k in (7,25,49)],2)
            def write(seed,name,p,val='',epoch='',details=None,params=0,sec=0):
                e=(p-y[b:]).double()
                sq=e.square()
                row=[ds,h,seed,name,sq.mean().item(),e.abs().mean().item(),val,epoch]+(details or ['']*6)+[sq[:,:,:24].mean().item(),sq[:,:,-24:].mean().item(),sq[:,-1].mean().item(),sq[:,0].mean().item(),params,sec]
                w.writerow(row)
                file.flush()
                print(*row[:6],flush=True)
                if seed==2023:
                    np.savez_compressed(outdir/('%s_%s_%s.npz'%(ds,h,name)),mse=sq.mean((0,1)).numpy(),channel=sq.mean((0,2)).numpy(),true=y[b,-1].numpy(),pred=p[0,-1].numpy())
            if not repeat and not center:write(2023,'Daily',x[b:,:,-24:].repeat(1,1,h//24))
            for seed in (range(2026,2033) if repeat else [2023,2024,2025]):
                for name in (['DLinear','AMS'] if repeat or center else ['NLinear','DLinear','Short','Equal','AMS']):
                    start=time.perf_counter()
                    t.manual_seed(seed)
                    net=Forecast(name,h)
                    opt=t.optim.Adam(net.parameters(),lr=.005)
                    rng=t.Generator().manual_seed(seed)
                    def forward(ix):
                        if not center:return net(x[ix],m[ix],f[ix])
                        last=x[ix,:,-1:]
                        return net(x[ix]-last,m[ix]-last.unsqueeze(-2),f[ix])+last
                    @t.no_grad()
                    def predict(lo,hi):
                        ps,ws=[],[]
                        for j in range(lo,hi,256):
                            ix=slice(j,min(hi,j+256))
                            ps.append(forward(ix))
                            if name=='AMS':ws.append(net.weights)
                        return t.cat(ps),t.cat(ws) if ws else None
                    best=float('inf')
                    for epoch in range(1,11):
                        for i in t.randperm(n,generator=rng).split(32):
                            if len(i)<32:continue
                            opt.zero_grad()
                            loss=(forward(i)-y[i]).square().mean()
                            loss.backward()
                            opt.step()
                        val=(predict(n,b)[0]-y[n:b]).square().mean().item()
                        if val<best:
                            best,be,state=val,epoch,copy.deepcopy(net.state_dict())
                        if epoch-be>=3:break
                        for g in opt.param_groups:g['lr']*=.5
                    net.load_state_dict(state)
                    elapsed=time.perf_counter()-start
                    p,weights=predict(b,len(x))
                    details=None
                    if name=='AMS':
                        with t.no_grad():
                            # Estimate a per-channel constant gate using validation inputs only.
                            frozen=predict(n,b)[1].mean(0,keepdim=True)
                            trend=(m[b:]*frozen.unsqueeze(-1)).sum(2)
                            last=x[b:,:,-1:] if center else 0
                            static=net.a(x[b:]-trend)+net.b(trend-last)+last
                            details=weights.mean((0,1)).tolist()+[weights[:,:,0].std().item(),weights[:,:,0].std(0).mean().item(),(static-y[b:]).double().square().mean().item()]
                    write(seed,name,p,best,be,details,sum(u.numel() for u in net.parameters()),elapsed)
            del x,m,y,f

if __name__=='__main__':
    for ds in (['ETTh2'] if repeat else [v for v in sys.argv[1:] if not v.startswith('--')] or ['ETTh1','ETTh2']):experiment(ds)
