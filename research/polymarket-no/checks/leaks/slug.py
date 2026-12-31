"was the date in the question or the stored end changed after creation? the slug is made when the question is created"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import re,datetime as dt,collections
src=open(V+'clean.py').read(); a=src.index('MO={'); b=src.index('opn={}'); exec(src[a:b])
A=pd.read_pickle(OUT+'allbets2.pkl'); RAW=pickle.load(open(OUT+'raw_bets.pkl','rb'))
def sl(r): x=RAW.get(r.market); return (x or {}).get('slug') or ''
A['slug']=[sl(r) for r in A.itertuples()]; A['sd']=[qdate(x.replace('-',' '),o if o==o else D) if x else None for x,o,D in zip(A.slug,A.opn,A.D)]
A['created']=[ts((RAW.get(i) or {}).get('createdAt')) for i in A.market]; A['upd']=[ts((RAW.get(i) or {}).get('updatedAt')) for i in A.market]
A['dq']=(A.qd.astype(float)-A.sd.astype(float))/86400; A['de']=(A.end-A.sd.astype(float))/86400
for t in SETS:
    W=A[A.set==t]; h=W[W.sd.notna()]; print('==',t,'bets with a date in the slug',len(h),'of',len(W),'slug known',(W.slug!='').sum()); print('   stored end agrees with the slug date (2 days)',s(h[h.de.abs()<=2])); print('   stored end LATER than the slug date         ',s(h[h.de>2])); print('   stored end EARLIER than the slug date       ',s(h[h.de<-2]))
    z=h[(h.de.abs()>2)]
    for r in z.head(14).itertuples(): print('       ',time.strftime('%F',time.gmtime(r.end)),'|',r.q[:70],'|',r.slug[:70],'|',round(r.p,3),round(r.pay,2))
