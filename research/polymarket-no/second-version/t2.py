exec(open('/work/mm/v_poly/r2.py').read())
from collections import defaultdict
B=calendar.timegm((2026,12,15,0,0,0))+86399; now=NOW; f=V+'set_T2.pkl'
if not os.path.exists(f):
    F=[f_ for f_ in glob.glob(P+'cache/final/*.npz') if calendar.timegm((2026,12,31,1,21,30))<=os.path.getmtime(f_)<=calendar.timegm((2026,12,31,1,27,40))]; print('files',len(F)); R=np.concatenate([np.load(x)['a'] for x in F]); MK,EV=pickle.load(open(V+'side_markets.pkl','rb')); M={}
    for i,m in MK.items():
        r=g['row1'](m,B)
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
    T={k:v for k,v in T.items() if k in M}; pickle.dump((M,Z,T,now),open(f,'wb'),protocol=4)
M,Z,T,now=pickle.load(open(f,'rb')); assert len(bets(M,Z,T,.97,.995,14,60,now=now))==150
W=readout(M,Z,T,now,'T2 (never looked at)',60,120); print(W[W.pay<.5][['q','p','pay']].to_string()); t=pd.to_datetime(W.close,unit='s').dt.strftime('%Y-%m'); print(W.assign(x=W.pay-W.c).groupby(t).agg(n=('x','size'),lost=('pay',lambda x:int((x<.5).sum())),implied=('p',lambda x:round((1-x).sum(),1)),c=('x',lambda x:round(100*x.mean(),2))).to_string())
readout(M,Z,T,now,'seen before',30,60); readout(M,Z,T,now,'whole rule, Jul 1 - Dec 15',30,120)
