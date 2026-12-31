# which questions could hide a lost bet if their end date had been changed afterwards: price signal at some 14:00 UTC, any number of days before the end
exec(open('/work/mm/v2_check/critic/k0.py').read())
import re,datetime as dt
src=open(V+'clean.py').read(); a=src.index('MO={'); b=src.index('opn={}'); exec(src[a:b])
S=loadall(); R=[]
for s in ('practice','G0','T2','T1','T1b'):
    M,Z,T,now=S[s]
    for i,(t,bn,pn,_,usd) in T.items():
        m=M[i]
        if len(t)<3: continue
        cu=np.cumsum(usd); kb=np.flatnonzero(bn)
        if not len(kb): continue
        D=np.floor((t[0]-14*3600)/86400)*86400+14*3600; D+=86400*(D<t[0]); H=m['close'] or now; g_=[]
        while D<H:
            q=np.searchsorted(t,D,side='right')
            if q>=3 and cu[q-1]>=300:
                j=np.searchsorted(kb,q)-1
                if j>=0 and D-t[kb[j]]<=48*3600 and .9<=pn[kb[j]]<.985: g_.append((m['end']-D)/86400)
            D+=86400
        if g_:
            g_=np.array(g_); z=Z.get((m['ev'],int(m['end']//86400)),[]); op=min([x for x in z if x>0] or [t[0]]); qd=qdate(m['q'],op)
            R.append((s,i,m['cid'],m['cat'],m['q'],m['end'],m['close'],m['no'],len(z),int(((g_>=30)&(g_<120)).sum()),len(g_),g_.max(),g_.min(),qd))
X=pd.DataFrame(R,columns='set market cid cat q end close no nsame inwin days maxleft minleft qd'.split()); X['yes']=X.no<.5; X['gapq']=(X.end-X.qd.astype(float))/86400; X.to_pickle(C+'cand.pkl')
print(X.groupby(['set','yes']).agg(n=('market','size'),alone=('nsame',lambda v:int((v==1).sum())),inwin=('inwin',lambda v:int((v>0).sum())),off_text=('gapq',lambda v:int((v.abs()>2).sum())),notext=('gapq',lambda v:int(v.isna().sum()))).to_string())
