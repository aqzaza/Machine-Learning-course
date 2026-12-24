"""Recompute the extended tables from per-run CSV and seed-2023 forecasts."""
import csv,os
from pathlib import Path
import numpy as np
os.chdir(Path(__file__).resolve().parent)
def read(path):
    with open(path,newline='',encoding='utf8') as f:return list(csv.DictReader(f))
names=['Daily','NLinear','DLinear','Short','Equal','AMS']
keys=[('ETTh1',336),('ETTh1',720),('ETTh2',336),('ETTh2',720)]
data={}
for ds in ['ETTh1','ETTh2']:
    rows=read('extended/'+ds+'.csv')
    assert len(rows)==32
    for r in rows:
        key=(ds,int(r['h']),r['model'],int(r['seed']))
        assert r['ds']==ds and key not in data
        assert float(r['mae'])**2<=float(r['mse'])<float('inf')
        if r['model']=='AMS':assert abs(sum(float(r[k]) for k in ('w7','w25','w49'))-1)<.00001
        data[key]=r
def values(k,m,q='mse'):
    return np.array([float(data[k+(m,s)][q]) for s in ([2023] if m=='Daily' else [2023,2024,2025])])
def mean(k,m,q='mse'):return values(k,m,q).mean()
def paired(k,m='DLinear'):return values(k,'AMS')-values(k,m)
def saved(k,m):
    with np.load('extended/%s_%s_%s.npz'%(*k,m)) as z:
        assert abs(z['mse'].mean()-values(k,m)[0])<1e-6
        assert abs(z['channel'].mean()-values(k,m)[0])<1e-6
        assert z['mse'].shape==(k[1],)
        return dict(z)
def repeat_data():
    old=read('results/ETTh2.csv')
    new=read('repeat/ETTh2.csv')
    assert len(new)==14
    a={(int(r['seed']),r['model']):r for r in old+new if int(r.get('h',r.get('horizon')))==192 and r['model'] in ('DLinear','AMS')}
    assert len(a)==20
    return np.array([[float(a[s,m][q]) for q in ('mse','epoch','mae') for m in ('DLinear','AMS')] for s in range(2023,2033)])
if __name__=='__main__':
    for k in keys:
        for m in names:
            saved(k,m)
            print(k,m, ' '.join('%.5f'%mean(k,m,q) for q in ['mse','mae','first24','last24','OT','HUFL']))
        print('gate', [round(mean(k,'AMS',q),6) for q in ['w7','w25','w49','sd7','within7','fixed_mse']])
        print('paired',paired(k).round(5),'short',paired(k,'Short').round(5))
        print('channel', (saved(k,'AMS')['channel']-saved(k,'DLinear')['channel']).round(4))
    z=repeat_data()
    print(z[:,:4].round(5))
    for g in (z[:3],z[3:],z,z[1:]):
        v=g[:,1]-g[:,0]
        print(len(v),g[:,:2].mean(0).round(6),v.mean(),np.median(v),v.std(ddof=1),sum(v<0))
