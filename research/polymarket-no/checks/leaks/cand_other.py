"which left-out categories could have given stand-alone bets in practice, and are their tapes stored"
exec(open('/work/mm/v2_check/leaks/base.py').read())
D=P+'data/'; Q=pd.concat([pd.read_parquet(D+f+'.parquet') for f in ('metaT_census','metaT_old','metaT_new','metaT_long')]).drop_duplicates('id')
A0=calendar.timegm((2024,1,1,0,0,0)); B0=calendar.timegm((2026,6,15,0,0,0))+86399
U=Q[(Q.end>=A0)&(Q.end<=B0)&(Q.o0=='Yes')&(Q.o1=='No')&(Q.end-Q.open>=14*86400)&(Q.vol>=300)&(~Q.neg.fillna(False).astype(bool))].copy()
h=set(pd.read_pickle(OUT+'localtapes.pkl').mid.unique())
def sib(ev,end,t): return bisect_right(Zp.get((ev,int(end//86400)),[]),t)
U['s120']=[sib(r.ev,r.end,max(r.open,r.end-120*86400)) for r in U.itertuples()]; U['ok']=(U.s120<=1)&(U.open<U.end-30*86400)
U['ev2']=[(r.ev,int(r.end//86400)) in Zp for r in U.itertuples()]
U['h']=U.id.isin(h); print(U.groupby('cat').agg(n=('id','size'),inZ=('ev2','sum'),standalone=('ok','sum')).to_string()); V1=U[U.ok]; print(V1.groupby('cat').h.agg(['size','sum']).to_string())
X=V1[V1.cat.isin(['finance','economy','elections','mentions','weather'])]; X.to_pickle(OUT+'cand_other.pkl'); print('needed',(~X.h).sum()); print(X[~X.h].sample(12,random_state=3)[['q','cat','vol']].to_string())
