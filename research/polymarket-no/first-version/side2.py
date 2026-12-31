import sys,glob,os,pickle,runpy,calendar
P='/work/mm/poly/'; V='/work/mm/v_poly/'
sys.argv=['final_1.py']; g=runpy.run_path(P+'final_1.py',run_name='lib'); np=g['np']; pd=g['pd']; row1=g['row1']; ts=g['ts']
from collections import defaultdict
A=calendar.timegm((2026,7,1,0,0,0)); B=calendar.timegm((2026,12,15,0,0,0))+86399; now=calendar.timegm((2026,12,31,1,27,0))
F=[f for f in glob.glob(P+'cache/final/*.npz') if os.path.getmtime(f)>=calendar.timegm((2026,12,31,1,21,30))]; R=np.concatenate([np.load(f)['a'] for f in F])
MK,EV=pickle.load(open(V+'side_markets.pkl','rb')); M={}
for i,m in MK.items():
    r=row1(m,B)
    if r and r[4]: M[i]=r[4]
Z=defaultdict(dict)
for e,L in EV.items():
    for k,en,op in L:
        en,op=ts(en),ts(op)
        if en and op: Z[e,int(en//86400)][k]=op
for m in M.values(): Z[m['ev'],int(m['end']//86400)].setdefault(m['id'],0)
Z={k:sorted(v.values()) for k,v in Z.items()}
a=R[(R[:,0]>=0)&(R[:,2]<=1)&(R[:,4]>0)&(R[:,4]<1)][::-1]; a=a[np.lexsort((a[:,1],a[:,0]))]; T={}; st=np.searchsorted(a[:,0],np.unique(a[:,0])); en=np.r_[st[1:],len(a)]
for s,e in zip(st,en):
    z=a[s:e]; bn=((z[:,3]>0)&(z[:,2]==1))|((z[:,3]<0)&(z[:,2]==0)); pn=np.where(z[:,2]==1,z[:,4],1-z[:,4]); T[int(z[0,0])]=(z[:,1],bn,pn,z[:,4]*z[:,5],np.where(bn,pn,1-pn)*z[:,5])
T={k:v for k,v in T.items() if k in M}; print('usable markets',len(M),'with trades',len(T))
O=g['orders'](M,Z,T,now); R0=g['book'](O,M,T,A,B,now); print('check: bets with my rebuild of the lists',len(R0),'lost',int((R0.payout<.5).sum()),'| frozen run 134, 3'); X=pd.read_csv(P+'final_1_2026-07-01_2026-12-15_trades.csv'); print('   same markets',len(set(X.market)&set(R0.market)),'only frozen',sorted(set(X.market)-set(R0.market))[:9],'only mine',sorted(set(R0.market)-set(X.market))[:9])
def alle(O,add=0.):
    "every qualifying bet: first fill per event, money never a limit"
    done=set(); W=[]; day=None
    for D,ev,_,i,L,ft,fp in O:
        if D!=day: day=D; tried=set()
        if ev in done or ev in tried: continue
        tried.add(ev)
        if ft!=ft: continue
        done.add(ev); m=M[i]; p=min(fp+add,.9999); c=p+g['RATE'][m['cat']]*p*(1-p); pay=m['no'] if m['close'] else T[i][2][-1]-.01; W.append((i,ev,m['cat'],m['q'],ft,p,c,pay,m['end'],m['close'] or now))
    return pd.DataFrame(W,columns='market ev cat q ft p c pay end close'.split())
for add in (0,.005,.01):
    W=alle(O,add); x=W.pay-W.c; print(f'every qualifying bet, price {100*add:.1f}c worse: n {len(W)} lost {int((W.pay<.5).sum())} ({100*(W.pay<.5).mean():.2f}%), prices implied {100*(1-(W.p-add).mean()):.2f}%, per share {100*x.mean():+.2f}+-{100*x.std()/len(W)**.5:.2f}c, per bet {100*(W.pay/W.c-1).mean():+.2f}%')
W=alle(O); print(W[W.pay<.97][['q','cat','p','pay']].to_string()); W.to_csv(V+'unseen_all_qualifying.csv',index=False)
g2=dict(g); import itertools
def band(lo,hi,a_,b_,same=1):
    f=g['orders'].__globals__; old=(f['PLO'],f['PHI'],f['DMIN'],f['DMAX'],f['MAXSAME']); f['PLO'],f['PHI'],f['DMIN'],f['DMAX'],f['MAXSAME']=lo,hi,a_,b_,same; o=g['orders'](M,Z,T,now); f['PLO'],f['PHI'],f['DMIN'],f['DMAX'],f['MAXSAME']=old; W=alle(o); x=W.pay-W.c; return f'n {len(W):4d} lost {int((W.pay<.5).sum()):3d}, implied {(1-W.p).sum():5.1f}, per share {100*x.mean():+.2f}+-{100*x.std()/max(len(W),1)**.5:.2f}c'
for lo,hi in ((.8,.9),(.9,.95),(.95,.97),(.97,.985),(.985,.995),(.97,.995),(.9,.985),(.95,.985)): print('No',lo,hi,'14-60 d:',band(lo,hi,14,60),'| 14-30 d:',band(lo,hi,14,30),'| 30-60 d:',band(lo,hi,30,60))
print('lists included (any number of markets with the same end), 97-99.5:',band(.97,.995,14,60,999))
