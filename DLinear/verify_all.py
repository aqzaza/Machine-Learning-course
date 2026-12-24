from analysis_ext import *
from check import groups
count=sum(map(len,groups))
for folder in ('short','short_high','center','repeat','extended'):
    for d in (['ETTh1','ETTh2'] if folder in ('center','extended') else ['ETTh2']):
        rows=read(folder+'/'+d+'.csv')
        horizons=[96,192] if folder.startswith('short') else [192] if folder=='repeat' else [336,720]
        models=['Short'] if folder.startswith('short') else names[1:] if folder=='extended' else ['DLinear','AMS']
        seeds=range(2026,2033) if folder=='repeat' else [2023,2024,2025]
        expected={(h,m,s) for h in horizons for m in models for s in seeds}
        if folder=='extended':expected.update((h,'Daily',2023) for h in horizons)
        assert len(rows)==len(expected)
        for r in rows:
            h,m,s=int(r.get('h',r.get('horizon'))),r['model'],int(r['seed'])
            expected.remove((h,m,s))
            assert r.get('ds',r.get('dataset'))==d
            assert float(r['mae'])**2<=float(r['mse'])<float('inf')
            if m=='AMS':
                assert abs(sum(float(r[k]) for k in ['w7','w25','w49'])-1)<1e-5
                assert 0<float(r['fixed_mse'])<float('inf')
            if s==2023 and folder in ('center','extended'):
                with np.load(folder+'/%s_%d_%s.npz'%(d,h,m)) as z:
                    for k in ('channel','mse'):assert abs(z[k].mean()-float(r['mse']))<1e-6
                    assert abs(z['mse'][:24].mean()-float(r['first24']))<1e-6
                    assert abs(z['mse'][-24:].mean()-float(r['last24']))<1e-6
                    assert z['channel'].size==7 and z['pred'].size==h
            count+=int(m!='Daily')
        assert not expected
assert count==210
print('Verified 210 trained configurations and four daily baselines.')
for ds,h in keys:
    r=[v for v in read('center/'+ds+'.csv') if int(v['h'])==h]
    print(ds,h,[(m,round(np.mean([float(v['mse']) for v in r if v['model']==m]),6)) for m in ['DLinear','AMS']])
