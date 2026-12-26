# new engine, Dec 21-23: does the grabbing bot work if its odds rule is learned on the new engine itself? weights from two days, tested on the third; best prices every 50 ms (exchange time), Binance 0.1-0.2 s old
import sys,glob,time,calendar; R=sys.argv[1]; sys.path.insert(0,R+'/src'); import nb,numpy as np,pandas as pd,duckdb; from pw import Phi_,L; from lm import fit
pd.set_option('display.width',230); fee=.05; X=nb.one(); c=duckdb.connect(); M=c.execute(f"select open_ts_ms//1000 st,settlement_outcome::double w from read_parquet('{R}/k/mb/markets/*.parquet') where settlement_outcome is not null order by 1").fetchdf(); have={int(f.split('/')[-1][:-4]) for f in glob.glob(R+'/k/nb/*.npy')}; Zs=[];Ss=[];ST=[];WW=[]
for d in ('2026-12-21','2026-12-22','2026-12-23'):
    q0=calendar.timegm(time.strptime(d,'%Y-%m-%d')); m=M[(M.st>=q0)&(M.st<q0+86400)].reset_index(drop=True); z,bad,_=nb.z100(m.st.values.astype(np.int64),d,X); k=np.array([int(s) in have for s in m.st])&~bad; Zs.append(z[k].reshape(k.sum(),3000).astype('f4')); ST.append(m.st.values[k]); WW.append(m.w.values[k])
Z=np.concatenate(Zs); st=np.concatenate(ST); w=np.concatenate(WW); s=np.stack([np.load(f'{R}/k/nb/{int(x)}.npy') for x in st]).astype('i4'); day=st//86400; print('rounds',len(st),'per day',np.bincount(day-day.min()))
bb,ba=s[:,0],s[:,1]; ok=(bb>0)&(ba<1000)&(ba>bb); mid=(bb+ba)/2000.; BB=[(5,30),(30,60),(60,90),(90,120),(120,150),(150,180),(180,210),(210,235),(235,255),(255,270),(270,280),(280,290)]; dS=np.arange(3000)
def learn(tr,lagms):          # odds from Binance (older or newer) + book price seen now; every half second
    W=np.zeros((3000,3)); sc=np.ones(3000); g=[]
    for a,b in BB:
        t=np.arange(a*10,b*10,5); u=ok[tr][:,t*2].ravel(); m=L(mid[tr][:,t*2]).ravel()[u]; z=Z[tr][:,t].ravel()[u]; y=np.repeat(w[tr],len(t))[u]; ll=lambda q:-(y*np.log(np.clip(q,.0015,.9985))+(1-y)*np.log(np.clip(1-q,.0015,.9985))).mean(); q=min(np.arange(.3,1.6,.1),key=lambda q:ll(Phi_(z*q))); k,_=fit(np.c_[np.ones(len(y)),m,L(Phi_(z*q))],y); W[a*10:b*10]=k; sc[a*10:b*10]=q; g.append((a,b,round(k[1],2),round(k[2],2)))
    return W,sc,g
def trade(te,P,edge,lat):
    out=[]; n=int(lat/50)
    for side in (0,1):
        A=(ba if side==0 else 1000-bb)[te][:,::2]/1000.; F=(ba if side==0 else 1000-bb)[te]/1000.; O=ok[te][:,::2]; p=P if side==0 else 1-P; sig=(p-A-fee*A*(1-A)>=edge)&O&(A>=.01)&(A<=.99); sig[:,:50]=False; sig[:,2900:]=False
        for r in np.where(sig.any(1))[0]:
            last=-10**6; got=0
            for i in np.where(sig[r])[0]:
                if i*100<last+3000+lat or got>=3: continue
                last=i*100; j=i*2+n; q=F[r,j]
                if q<=A[r,i]+1e-9 and 0<q<1: out.append((te[r],i/10,q,w[te[r]] if side==0 else 1-w[te[r]])); got+=1
    return pd.DataFrame(out,columns='r s q w'.split())
rows={}; 
for d in np.unique(day):
    tr=np.where(day!=d)[0]; te=np.where(day==d)[0]; W,sc,g=learn(tr,0); print('test day',d-day.min()+21,'weights (from sec, to sec, book price, own odds):',g); m=mid[te][:,::2]; P=1/(1+np.exp(-(W[None,:,0]+W[None,:,1]*L(m)+W[None,:,2]*L(Phi_(Z[te]*sc[None,:])))))
    for e in (.005,.01,.02,.04):
        for lat in (0,50,100,150,200,300,500): rows.setdefault((e,lat),[]).append(trade(te,P,e,lat))
out=[]
for (e,lat),x in rows.items():
    x=pd.concat(x); 
    if len(x)<10: continue
    x['g']=x.w-x.q-fee*x.q*(1-x.q); r=x.g.sum()/x.q.sum(); h=x.groupby(st[x.r.values]//3600)[['g','q']].sum(); se=np.sqrt(((h.g-r*h.q)**2).sum())/x.q.sum(); L6=x[x.s>=240]; out.append(dict(edge=e*100,late=lat,cell=f"{100*r:+.1f}% (t {r/se:.1f}; {len(x)//3}/d; ${x.g.sum()*100/3:+.0f}/d)",last=f"{100*L6.g.sum()/max(L6.q.sum(),.01):+.1f}% ({len(L6)//3}/d)"))
o=pd.DataFrame(out); print(o.pivot(index='edge',columns='late',values='cell').to_string()); print('only the last minute'); print(o.pivot(index='edge',columns='late',values='last').to_string())
