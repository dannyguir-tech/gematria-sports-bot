"(d) questions of an earlier, separate download that are missing from the practice set: why, and what would they have given"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
import collections
D=P+'data/'; Q=pd.concat([pd.read_parquet(D+f+'.parquet') for f in ('metaT_census','metaT_old','metaT_new','metaT_long')]).drop_duplicates('id')
A0=calendar.timegm((2024,1,1,0,0,0)); B0=calendar.timegm((2026,6,15,0,0,0))+86399
U=Q[(Q.end>=A0)&(Q.end<=B0)&(Q.o0=='Yes')&(Q.o1=='No')&(Q.end-Q.open>=14*86400)&(Q.vol>=300)&(~Q.neg.fillna(False).astype(bool))&Q.cat.isin(['geo','politics','culture','tech','other'])]
m=U[~U.id.isin(set(Mp))].copy(); inlist={}
for f in glob.glob(P+'cache/final/list_*_14.pkl'):
    for i,ev,day,opn,r,l in pickle.load(open(f,'rb')): inlist[i]=(r is not None,l)
m['inlist']=[inlist.get(i) for i in m.id]; m['why']=['settled late' if (c>=G['SEAL'] or c!=c) else ('in the list but not used' if il else 'not in the list') for c,il in zip(m.close,m.inlist)]
print('in the earlier download but not in practice',len(m),m.why.value_counts().to_dict()); print(m[['id','q','cat','end','close','vol','p1','why','src']].assign(end=pd.to_datetime(m.end,unit='s').dt.date,close=pd.to_datetime(m.close,unit='s').dt.date).head(25).to_string())
bad=U[(U.p1>.02)&(U.p1<.98)]; print('neither 0 nor 1:',len(bad)); u=U[U.p1.isna()|U.close.isna()]; print('no readable result or no settlement time',len(u))
T=pd.read_pickle(OUT+'localtapes.pkl'); X=T[T.mid.isin(set(m.id))]; print('with a stored tape',X.mid.nunique())
X=X.sort_values(['mid','ts'],kind='stable'); X=X[X.px*X.sz>=99.99]; Tm={}
for k,z in X.groupby('mid'):
    bn=(((z.sd>0)&(z.oi==1))|((z.sd<0)&(z.oi==0))).values; pn=np.where(z.oi==1,z.px,1-z.px); Tm[int(k)]=(z.ts.values.astype(float),bn,pn,(z.px*z.sz).values,np.where(bn,pn,1-pn)*z.sz.values)
Mm={int(r.id):dict(id=int(r.id),cid=r.cid,q=r.q,cat=r.cat,end=r.end,close=r.close if r.close==r.close else None,no=r.p1,tick=.001,vol=r.vol,ev=int(r.ev)) for r in m.itertuples() if int(r.id) in Tm}
W=alle(orders2(Mm,Zp,Tm,NOW),Mm,Tm); print('bets they would have given',s(W)); print(W[['q','p','pay']].to_string() if len(W) else '')
