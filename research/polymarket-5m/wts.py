# weights of model odds next to the book's own price for the whole round, per block of seconds; days of one parity get weights from the other parity
import sys; R=sys.argv[1]; coin=sys.argv[2]; sys.path.insert(0,R+'/src'); import pw; from pw import *
pw.S0,pw.S1=3,300; BB=[(3,30),(30,60),(60,90),(90,120),(120,150),(150,180),(180,205),(205,225),(225,240),(240,250),(250,260),(260,268),(268,276),(276,283),(283,290),(290,300)]
c=duckdb.connect(); hs=[f"'{p}'" for p in sorted(glob.glob(R+'/b/snap/*.parquet')) if p.split('/')[-1]<'2026-12-14']; d=c.execute(f"select slug,s,bb,ba from read_parquet([{','.join(hs)}]) where s<300 and slug like '{coin}-%' order by slug,s").fetchnumpy(); sl=np.array(d['slug'],dtype='U40')[::300]
bb,ba=[np.nan_to_num(np.asarray(np.ma.filled(d[x].astype(float),np.nan)).reshape(-1,300)) for x in ('bb','ba')]; res=json.load(open(R+'/b/res.json')); st=np.array([int(x.rsplit('-',1)[1]) for x in sl]); w=np.array([float(res[x][1][0]) if x in res else np.nan for x in sl]); z,f,bad=pw.fairz(coin,st); k=~np.isnan(w)&~bad; bb,ba,st,w,z=bb[k],ba[k],st[k],w[k],np.clip(np.nan_to_num(z[k]),-8,8)
mid=((np.where(bb>0,bb,0)+np.where((ba<1000)&(ba>0),ba,1000))/2000)[:,3:]; two=((bb>0)&(ba<1000)&(ba>bb))[:,3:]; par=(st//86400)%2; out=np.zeros((2,300,3),'f4'); sc=np.zeros((2,300),'f4'); rows=[]
for p in (0,1):
    tr=par!=p; te=par==p
    for a,b in BB:
        s_=slice(a-3,b-3); u=two[tr][:,s_].ravel(); m=L(mid[tr][:,s_]).ravel()[u]; zz=z[tr][:,s_].ravel()[u]; y=np.repeat(w[tr],b-a)[u]; ll=lambda y,q:-(y*np.log(np.clip(q,.0015,.9985))+(1-y)*np.log(np.clip(1-q,.0015,.9985))).mean(); s=min(np.arange(.3,1.6,.05),key=lambda s:ll(y,Phi_(zz*s))); kk,_=fit(np.c_[np.ones(len(y)),m,L(Phi_(zz*s))],y); out[p,a:b]=kk; sc[p,a:b]=s
        ut=two[te][:,s_].ravel(); mt=L(mid[te][:,s_]).ravel()[ut]; zt=z[te][:,s_].ravel()[ut]; yt=np.repeat(w[te],b-a)[ut]; q=1/(1+np.exp(-(kk[0]+kk[1]*mt+kk[2]*L(Phi_(zt*s))))); rows.append((p,a,b,round(s,2),*kk.round(2),round(ll(yt,1/(1+np.exp(-mt))),4),round(ll(yt,Phi_(zt*s)),4),round(ll(yt,q),4)))
out[:,:3]=out[:,3:4]; sc[:,:3]=sc[:,3:4]
for p in (0,1): out[p].tofile(f'{R}/k/w_{coin}_{p}.bin'); np.save(f'{R}/k/sc_{coin}_{p}.npy',sc[p])
print(coin,'rounds',len(w)); print(pd.DataFrame(rows,columns='parity from to scale k0 price feed err_price err_feed err_mix'.split()).to_string())
