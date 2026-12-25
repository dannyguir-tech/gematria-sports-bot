# all systems x all ways to sell x price limits. usage: x.py <scratch> <stretch> <first day> <last day> <worker> <workers>
import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; import pickle
st,a,b,k,n=sys.argv[2],day(sys.argv[3]),day(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]); X=Data(S,st,threads=1,mem='3500MB'); c=X.c
nod=lambda x:x[(x.dumps<=.10)&(x.fast<.5)]
def ranks(d):
    P={}; top=lambda y,q:y.sort_values(q,ascending=False).w.to_numpy()[:300]
    for L in (1,7,14):
        if d-L<X.first: continue
        x=X.look(d,L); x=x[x.tr<.2].copy(); x['sk']=x.k3/(x.n+20)
        r=c.sql(f"select w, sum(case when d={d-1} then nb else n end) rn, sum(case when d={d-1} then rb else r end) rs from '{X.S}/wd2_{st}.parquet' where d between {d-L} and {d-1} group by w").fetchdf(); x=x.merge(r,on='w',how='left'); x['rk']=x.rs.fillna(0)/(x.rn.fillna(0)+20)
        for v,y in (('',x),(' / no dumpers',nod(x))):
            if L==1: P['D1 yesterday own profit'+v]=top(y[y.own>0],'own'); P['D2 yesterday own profit, won 60%+'+v]=top(y[(y.own>0)&(y.wr>=.6)],'own'); P['D3 yesterday copier result'+v]=top(y[y.cop>0],'cop'); P['D4 yesterday, Runner behind it'+v]=top(y,'rk')
            if L==7: P['C1 7d own profit, 6+ green'+v]=top(y[(y.own>0)&(y.ogreen>=6)],'own'); P['C2 7d copier result, 5+ green'+v]=top(y[(y.cop>0)&(y.cgreen>=5)],'cop'); P['C5 7d copier average (careful)'+v]=top(y,'sk'); P['C6 7d, Runner behind it'+v]=top(y,'rk')
            if L==14: P['C3 14d own profit, 11+ green'+v]=top(y[(y.own>0)&(y.ogreen>=11)],'own'); P['C4 14d copier result, 9+ green'+v]=top(y[(y.cop>0)&(y.cgreen>=9)],'cop'); P['C7 14d copier average (careful)'+v]=top(y,'sk')
        if L==7: P['any active wallet 7d']=x.w.sample(300,random_state=int(d)).to_numpy()
    return P
EX=['ms3','ms10','ms30','run3','run10','run30','std3','std10','std30','quick3','let3','f3','f10']; GP={'3':'gap3','10':'gap10','30':'gap30'}; res={}
import re
for d in list(range(a,b+1))[k::n]:
    P=ranks(d); U=np.unique(np.concatenate(list(P.values()))); c.register('u',pd.DataFrame({'w':U}))
    s=c.sql(f"""select x.w,x.id,x.t,x.ms3,x.ms10,x.ms30,y.* exclude(id,w,t) from (select w,id,t,ms3,ms10,ms30 from '{X.S}/sig/{st}_*.parquet' semi join u using(w) where t>={d*86400} and t<{(d+1)*86400} and (flags&2)=0 and {X.gap}) x
      join (select * from '{X.S}/sig2/{st}_*.parquet' semi join u using(w) where t>={d*86400} and t<{(d+1)*86400}) y on x.id=y.id and x.w=y.w order by x.t,x.w""").fetchdf()
    for nm,o in P.items():
        for N in (10,30,100,300):
            if N==300 and not nm.startswith(('C5','C6','C7','any')): continue
            q=s[s.w.isin(o[:N])]
            for lim in (9,.2,.1,.05):
                for dl,g in GP.items():
                    y=q if lim==9 else q[q[g]<=lim]; y=y.drop_duplicates('id')
                    for e in EX:
                        if re.sub(r'\D','',e)==dl: v=y[e].to_numpy(); res.setdefault((nm,N,e,lim,1),[]).append((d,v))
        for N in (100,300):       # several of them in the same coin within 10 minutes
            q=s[s.w.isin(o[:N])]
            if not len(q): continue
            q=q.sort_values(['id','t'],kind='stable'); i=q.id.to_numpy(); t=q.t.to_numpy()
            for K in (2,3,5):
                ok=np.zeros(len(q),bool); ok[K-1:]=(i[K-1:]==i[:len(i)-K+1])&(t[K-1:]-t[:len(t)-K+1]<=600); y=q[ok].drop_duplicates('id')
                for e in EX[3:11]: res.setdefault((nm,N,e,9,K),[]).append((d,y[e].to_numpy()))
    print(name(d),len(s),flush=True)
pickle.dump(res,open(f'{X.S}/x_{st}_{k}.pkl','wb'))
