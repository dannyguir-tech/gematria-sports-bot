# cut a panel to its last full day with data, so that coins that still trade are not marked as ended
import sys,json,numpy as np,os
d=sys.argv[1]; T=int(sys.argv[2]) if len(sys.argv)>2 else 0; i=json.load(open(d+'/info.json')); L=np.array([c['last'] for c in i['coins']]); u,n=np.unique(L,return_counts=True); print('last hours',[(str(np.datetime64('2020-01-01T00')+int(a)),int(b)) for a,b in zip(u[-4:],n[-4:])])
if not T: T=int((np.sort(L)[::-1][50]+1)//24*24)
print('new end',np.datetime64('2020-01-01T00')+T)
for k in ('o','h','l','c','qv','tb','fr'):
    f=f'{d}/{k}.npy'
    if os.path.exists(f):
        a=np.load(f,mmap_mode='r')
        if a.shape[0]>T: np.save(f+'.n.npy',np.asarray(a[:T])); del a; os.replace(f+'.n.npy',f)
for c in i['coins']: c['last']=min(c['last'],T-1); c['ended']=bool(c['last']<T-30)
i['hours']=T; json.dump(i,open(d+'/info.json','w')); print(d,'hours',T,'coins',len(i['coins']),'ended',sum(c['ended'] for c in i['coins']))
