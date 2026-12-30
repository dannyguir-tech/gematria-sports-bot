# hourly panel (time x coin) as memory-mapped arrays. python panel.py <scratch> <out dir> <kind fk|sk> <parts: search or search,sealed>
import sys,os,json,numpy as np,pyarrow.parquet as pq,glob,time
S,OUT,kind,parts=sys.argv[1:5]; t0=time.time(); H=3600000; T0=1577836800000; END={'search':1767225600000,'search,sealed':1798761600000}[parts]; T=(END-T0)//H; os.makedirs(OUT,exist_ok=True)
tag=kind+'_1h'; D={}
for p in parts.split(','):
    for f in sorted(glob.glob(f'{S}/bin/{p}/{tag}/*.parquet')):
        t=pq.read_table(f); s=t['sym'].combine_chunks(); s=s.dictionary_encode() if hasattr(s,'dictionary_encode') else s; code=s.indices.to_numpy(); names=s.dictionary.to_pylist(); A={k:t[k].to_numpy() for k in 't o h l c qv tbq'.split()}
        cut=np.flatnonzero(np.diff(code))+1; b=np.r_[0,cut,len(code)]
        for i in range(len(b)-1): D.setdefault(names[code[b[i]]],[]).append({k:v[b[i]:b[i+1]] for k,v in A.items()})
fr={}
if kind=='fk':
    for p in parts.split(','):
        for f in sorted(glob.glob(f'{S}/bin/{p}/ff/*.parquet')):
            t=pq.read_table(f); s=t['sym'].combine_chunks().dictionary_encode(); code=s.indices.to_numpy(); names=s.dictionary.to_pylist(); tt=t['t'].to_numpy(); r=t['fr'].to_numpy(); b=np.r_[0,np.flatnonzero(np.diff(code))+1,len(code)]
            for i in range(len(b)-1): fr.setdefault(names[code[b[i]]],[]).append((tt[b[i]:b[i+1]],r[b[i]:b[i+1]]))
# one instrument per continuous life: a symbol is split when it was away for 100+ hours, or 8+ hours with a price jump (renamed or re-based coin)
I=[]; 
for s in sorted(D):
    a={k:np.concatenate([x[k] for x in D[s]]) for k in D[s][0]}; o=np.argsort(a['t'],kind='stable'); a={k:v[o] for k,v in a.items()}; h=((a['t']-T0)//H).astype(int); g=np.diff(h); j=a['o'][1:]/a['c'][:-1]; cut=np.flatnonzero((g>=100)|((g>=8)&((j>1.4)|(j<1/1.4))))+1; b=np.r_[0,cut,len(h)]
    for i in range(len(b)-1):
        q=slice(b[i],b[i+1]); dead=(a['qv'][q]==0)&(a['h'][q]==a['l'][q]); n=len(dead); e=n
        while e>0 and dead[e-1]: e-=1
        if n-e<24: e=n        # a short quiet end is not a delisting
        if e<24: continue
        I.append((s if i==0 else f'{s}#{i+1}',s,h[q][:e],{k:v[q][:e] for k,v in a.items()},n-e))
N=len(I); print('instruments',N,'hours',T,round(time.time()-t0),'s')
M={k:np.lib.format.open_memmap(f'{OUT}/{k}.npy',mode='w+',dtype='f4',shape=(T,N)) for k in ['o','h','l','c','qv','tb']+(['fr'] if kind=='fk' else [])}
for k in M: M[k][:]=np.nan
info=[]
for j,(nm,s,h,a,dd) in enumerate(I):
    for k,kk in (('o','o'),('h','h'),('l','l'),('c','c'),('qv','qv'),('tb','tbq')): M[k][h,j]=a[kk]
    if kind=='fk' and s in fr:
        tt=np.concatenate([x[0] for x in fr[s]]); r=np.concatenate([x[1] for x in fr[s]]); hh=np.round((tt-T0)/H).astype(int); m=(hh>=h[0])&(hh<=h[-1])&(hh<T); z=np.zeros(T); np.add.at(z,hh[m],r[m]); M['fr'][h[0]:h[-1]+1,j]=z[h[0]:h[-1]+1]
    info.append({'name':nm,'sym':s,'first':int(h[0]),'last':int(h[-1]),'first_time':str(np.datetime64(int(T0+h[0]*H),'ms'))[:13],'last_time':str(np.datetime64(int(T0+h[-1]*H),'ms'))[:13],'ended':bool(h[-1]<T-30),'missing':int(h[-1]-h[0]+1-len(h))})
for k in M: M[k].flush()
json.dump({'t0':'2020-01-01T00','hours':int(T),'coins':info},open(f'{OUT}/info.json','w')); print(OUT,'ended',sum(x['ended'] for x in info),'missing hours',sum(x['missing'] for x in info),round(time.time()-t0),'s')
