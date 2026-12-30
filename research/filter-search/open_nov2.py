# the November test: every frozen recipe once. python open_nov.py
import sys; sys.path.insert(0,'/work/flt'); from lib3 import *
import ctypes
BL=ctypes.CDLL(S+'/flt/cbeam.so'); BL.hits.restype=ctypes.c_int64; XS=['h120','h300','h600','run','tp50']; OFF=.007
nm=list(np.load(S+'/flt/rules2/meta.npz',allow_pickle=False)['names']); KS=('XX','id','k','slot','t','y3','y10','pk','gin','kind')
def flags(d):
    "coins whose rebuilt price path is impossibly low somewhere (a fake profit would be possible)"
    t=pq.read_table(f'{S}/T/b4/{d}.tr.parquet',columns=['id','amm','fake','v']); i,a,f,v=[t[k].to_numpy() for k in ('id','amm','fake','v')]; m=(a==0)&(f==0); i,v=i[m],v[m]; o=np.zeros(i.max()+1,bool); o[np.unique(i[v<225e12])]=True; return o
DRY=len(sys.argv)>1 and sys.argv[1]=='dry'
def sortit(D):
    o=np.lexsort((D['slot'],D['id'],D['k'])); 
    for k in KS: D[k]=D[k][o]
    D['ord']=o; D['coin']=(np.cumsum(np.r_[True,(D['id'][1:]!=D['id'][:-1])|(D['k'][1:]!=D['k'][:-1])])-1).astype('i4'); return D
def nov():
    P_=[]; nd=[f'2026-11-0{i}' for i in range(1,9)]
    for i,d in enumerate(nd): N=load([d],0,where=S+'/flt/nrows4'); M=mood(N); z=np.load(f'{S}/flt/nrows4/{d}.npz'); m=z['r']['x'][:,X.index('ntot')]>=np.log1p(30)-1e-6; N['XX']=np.concatenate([N['XX'],M,z['dh'][m]],1).astype('f4'); N['k'][:]=i; fl=flags(d); N['bad']=fl[np.minimum(N['id'],len(fl)-1)]; P_.append(N)
    D={k:np.concatenate([p[k] for p in P_]) for k in KS+('bad',)}; D['days']=nd
    if DRY: D['y3'][:]=0; D['y10'][:]=0
    return D
def binned(D,q): X_=D['XX']; B=np.full((len(nm),len(X_)),255,'u1'); [B.__setitem__(j,np.where(np.isfinite(X_[:,j]),np.searchsorted(q[str(j)],X_[:,j],'right'),255)) for j in range(X_.shape[1])]; return np.ascontiguousarray(B)
def hits(B,D,c,agemin): 
    c=np.ascontiguousarray(np.array(c,'i4')); o=np.empty(len(D['coin'])+1,'i8'); n=BL.hits(I(len(D['coin'])),P(B),P(np.ascontiguousarray(D['coin'])),int((c[::3]>=0).sum()),P(c),P(o)); return o[:n]
def txt(c,q): return ' & '.join(f"{nm[c[j]]}{'<' if c[j+1] else '>='}{q[str(c[j])][min(c[j+2]-(0 if c[j+1] else 1),len(q[str(c[j])])-1)]:.4g}" for j in range(0,len(c),3) if c[j]>=0)
def stat(D,o,ex,lbl,rs=np.random.default_rng(1)):
    nd=len(D['days']); y=np.nan_to_num(D['y3'][o,EX.index(ex)])-OFF; z=np.nan_to_num(D['y10'][o,EX.index(ex)])-OFF; k=D['k'][o]
    if len(o)<5: print(f'{lbl}: {len(o)} trades'); return
    s=np.bincount(k,y,nd); c=np.bincount(k,minlength=nd); b=rs.integers(0,nd,(4000,nd)); l,u=np.quantile(s[b].sum(1)/np.maximum(1,c[b].sum(1)),[.025,.975]); r=np.sort(y); h=max(1,round(.01*len(y))); a=c>0
    print(f"{lbl}: {len(o)} trades ({len(o)/nd:.1f}/day) {ex} 3 s {100*y.mean():+.1f}% [{100*l:+.1f},{100*u:+.1f}] 10 s {100*z.mean():+.1f}% won {100*(y>0).mean():.0f}% lost half {100*(y<=-.5).mean():.0f}% without best 1% {100*r[:-h].mean():+.1f}% green days {int((s[a]>0).sum())}/{int(a.sum())}",flush=True)
def lists(D,B,folder,tag,q,agemin):
    r=np.load(f'{S}/flt/{folder}/r_{tag}.npz'); c=r['c'][:100]; e=r['s'][:100,1].astype(int); R=[]
    for i in range(len(c)):
        o=hits(B,D,c[i],agemin); y=np.nan_to_num(D['y3'][o,EX.index(XS[e[i]])])-OFF; z=np.nan_to_num(D['y10'][o,EX.index(XS[e[i]])])-OFF; R.append((len(o),y.sum(),z.sum()))
        if i<3: stat(D,o,XS[e[i]],f'  {folder} {tag} #{i+1}'); print('        ',txt(c[i],q))
    R=np.array(R); m=R[:,0]>=5; print(f"  {folder} {tag} best 100 together: {R[:,0].mean()/len(D['days']):.1f}/day 3 s {100*R[:,1].sum()/R[:,0].sum():+.1f}% 10 s {100*R[:,2].sum()/R[:,0].sum():+.1f}%, lists above zero {100*np.mean(R[m,1]>0):.0f}%",flush=True)
MODEL=len(sys.argv)>2 and sys.argv[2]=='3'
def lists2(D,B,folder,tag,q,agemin,top=1):
    "one line per reading: without coins whose path is impossible somewhere (too gloomy: big winners show errors more often) and with them (too rosy)"
    r=np.load(f'{S}/flt/{folder}/r_{tag}.npz'); c=r['c'][:100]; e=r['s'][:100,1].astype(int); R=[]
    for i in range(len(c)):
        o=hits(B,D,c[i],agemin); b=D['bad'][o]; y=np.nan_to_num(D['y3'][o,EX.index(XS[e[i]])])-OFF; z=np.nan_to_num(D['y10'][o,EX.index(XS[e[i]])])-OFF; R.append((len(o),y.sum(),z.sum(),(~b).sum(),y[~b].sum(),z[~b].sum()))
        if i<top:
            print('   ',folder,tag,f'#{i+1}',txt(c[i],q),'| picks with an impossible path',int(b.sum()),'of',len(o)); stat(D,o,XS[e[i]],'      all'); stat(D,o[~b],XS[e[i]],'      without them')
    R=np.array(R); m=R[:,0]>=5; print(f"      best 100 lists together: all {R[:,0].mean()/len(D['days']):.1f}/day 3 s {100*R[:,1].sum()/R[:,0].sum():+.1f}% 10 s {100*R[:,2].sum()/R[:,0].sum():+.1f}% | without {100*R[:,4].sum()/R[:,3].sum():+.1f}% / {100*R[:,5].sum()/R[:,3].sum():+.1f}% | lists above zero {100*np.mean(R[m,1]>0):.0f}% / {100*np.mean(R[m,4]>0):.0f}%",flush=True)
def sort2(D): D=sortit(D); D['bad']=D['bad'][D['ord']]; return D
def run_model(D,recs):
    Z=dict(np.load(S+'/flt/allp2_meta.npz',allow_pickle=False)); day=np.array(list(Z['days']))[Z['k']]; te=(day>='2026-10-01')&(day<='2026-10-07'); ag=np.asarray(np.load(S+'/flt/allp2.npy',mmap_mode='r')[:,0])[te]>=np.log1p(24/2.37)-1e-4; F4={v:np.load(f'{S}/flt/cv2/{v}_F4.npy')[ag] for v in ('mood','h600','mix6')}; fk,fi=Z['k'][te][ag],Z['id'][te][ag]
    def best(k,i,s,n): v=np.sort(pd.DataFrame({'k':k,'i':i,'s':s}).groupby(['k','i']).s.max().to_numpy())[::-1]; return v[min(n*len(np.unique(k)),len(v))-1]
    for rec in recs:
        z=np.load(f'{S}/flt/cv2/nov4_{rec}.npz'); print(f'--- model, recipe {rec}')
        for n in (20,50):
            sel=[]
            for j in range(8):
                m=D['k']==j; a0=D['XX'][m][:,0]>=np.log1p(24/2.37)-1e-4; ix=np.flatnonzero(m)[a0]
                if j==0: sd={v:F4[v].std() for v in F4}; ps=sum(F4[v]/sd[v] for v in F4)/3; lim=best(fk,fi,ps,n)
                else: pm=D['k']==j-1; pa=D['XX'][pm][:,0]>=np.log1p(24/2.37)-1e-4; pv={v:z[f'{v}_{j-1}'][pa] for v in F4}; sd={v:pv[v].std() for v in F4}; ps=sum(pv[v]/sd[v] for v in F4)/3; lim=best(D['k'][pm][pa],D['id'][pm][pa],ps,n)
                if rec==3 and j<3: continue
                s=sum(z[f'{v}_{j}'][a0]/sd[v] for v in F4)/3; h=ix[s>=lim]; h=h[np.lexsort((D['slot'][h],D['id'][h]))]; u,f_=np.unique(D['id'][h],return_index=True); sel.append(h[f_])
            o=np.concatenate(sel); b=D['bad'][o]; print(f'   model {n} a day | picks with an impossible path',int(b.sum()),'of',len(o),'| per day',np.bincount(D['k'][o],minlength=8).tolist()); [(stat(D,o,e,'      all'),stat(D,o[~b],e,'      without them')) for e in ('h300','h600','run')]
if __name__=='__main__':
    D=nov()
    if MODEL: run_model(D,(3,)); sys.exit()
    KB=KS+('bad',); old=D['XX'][:,0]>=np.log1p(24/2.37)-1e-4; D2=sort2(dict({k:D[k][old] for k in KB},days=D['days'])); D4=sort2(dict({k:D[k].copy() for k in KB},days=D['days'])); print('November days',len(D['days']),'moments',len(old),'coins',D4['coin'][-1]+1,'| coins with an impossible price path',len(np.unique(D['id'][D['bad']].astype('i8')*10+D['k'][D['bad']])))
    f=np.flatnonzero(np.r_[True,D2['coin'][1:]!=D2['coin'][:-1]]); [stat(D2,g,e,'every coin at its first moment'+w) for e in ('h300','h600') for g,w in ((f,', all'),(f[~D2['bad'][f]],', without impossible paths'))]
    q2=np.load(S+'/flt/rules2/q.npz'); q4=np.load(S+'/flt/rules4/q.npz'); B2=binned(D2,q2); B4=binned(D4,q4)
    print('--- 2a (chosen Aug 13 - Oct 7)'); [lists2(D2,B2,'rules2',t,q2,1) for t in ('vis_3_-1_3','vis_3_-1_6','vis_3_-1_15')]; print('--- 2a with wallet history'); lists2(D2,B2,'rules2','all_3_-1_6',q2,1); print('--- 2b (practice and older days together)'); [lists2(D2,B2,'rules3',t,q2,1) for t in ('vis_3_-1_6','vis_3_-1_15')]; print('--- 2c (first seconds allowed)'); [lists2(D4,B4,'rules4',t,q4,0) for t in ('vis_3_-1_6','vis_3_-1_15')]
    run_model(D,(1,))
