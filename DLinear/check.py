from pathlib import Path
import csv,hashlib,os
import numpy as np
os.chdir(Path(__file__).resolve().parent)
hashes=['f18de3ad269cef59bb07b5438d79bb3042d3be49bdeecf01c1cd6d29695ee066','a3dc2c597b9218c7ce1cd55eb77b283fd459a1d09d753063f944967dd6b9218b','34ee981d07313e51da2a50bb600072c8ae4a69cb4b0651f4cb93a069d7a2ba63']
datasets=['ETTh1','ETTh2','weather']
for d,sha in zip(datasets,hashes):
    assert hashlib.sha256(Path('data',d+'.csv').read_bytes()).hexdigest()==sha
def load(folder,d):
    rows=list(csv.DictReader(open(Path(folder,d+'.csv'))))
    a={}
    for r in rows:
        key=(int(r['horizon']),r['model'],int(r['seed']))
        assert r['dataset']==d and key not in a
        h,m,s=key
        a[key]=[float(r[k]) for k in ('mse','mae','seconds')]
        assert np.isfinite(a[key]).all() and a[key][0]>=a[key][1]**2
        if m=='AMS':assert abs(sum(float(r[k]) for k in ('w7','w25','w49'))-1)<1e-5
        if s==2023 and m in ('AMS','DLinear'):
            z=np.load(str(Path(folder,'%s_%d_%s.npz'%(d,h,m))))
            assert z['errors'].size==((10539 if d=='weather' else 2880)-h+1)
            assert abs(z['errors'].mean()-a[key][0])<1e-5
    assert set(a)=={(h,m,s) for h in [96,192] for m in ['Linear','NLinear','DLinear','Equal','AMS'] for s in ([2023] if d=='weather' else [2023,2024,2025])}
    return a
groups=[load('results',d) for d in datasets]+[load('sensitivity','ETTh2')]
if __name__=='__main__':
    print('Verified',sum(map(len,groups)),'runs')
    for i,a in enumerate(groups):
        for h in [96,192]:
            for m in ['Linear','NLinear','DLinear','Equal','AMS']:
                b=np.array([v for (k,l,s),v in a.items() if k==h and l==m])
                print(i,h,m,b.mean(0).round(5),b[:,0].round(5))
