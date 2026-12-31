"complete weekly flow of the last months: known sets + questions ending Jan 11 - Apr 30 2027 (today's download)"
exec(open('/work/mm/v2_check/tradable/sim.py').read().split("\nif __name__=='__main__':")[0])
sys.path.insert(0,'/work/mm/v2_check'); from client import ts as ts_
O_='/work/mm/v2_check/tradable/'; now0,MM,X,k=pickle.load(open(O_+'cand.pkl','rb')); t0,t1,TN=pickle.load(open(O_+'tapes_now2.pkl','rb')); raw=pickle.load(open(O_+'raw_list.pkl','rb'))[1]; NOW_,DS,SG,Z1,EV=pickle.load(open(O_+'sig.pkl','rb'))
from collections import defaultdict
Z=defaultdict(dict)
for m in raw:
    en,op=ts_(m.get('endDate')),ts_(m.get('acceptingOrdersTimestamp') or m.get('startDate')); e=(m.get('events') or [{}])[0]
    if en and op: Z[int(e.get('id') or -int(m['id'])),int(en//86400)][int(m['id'])]=op
Z={a:sorted(b.values()) for a,b in Z.items()}; Z.update({a:b for a,b in Z1.items() if a[0] in EV})
new=ordr(MM,Z,TN,t0,'up'); U,Tst=pickle.load(open(O_+'prep.pkl','rb')); S['T27']=(MM,Z,TN,t0)
A=sorted(U+[(*o[:6],'T27') for o in new]); done=set(); W=[]; dd=None
for D,ev,cu,i,L,ft,tag in A:
    if D!=dd: dd=D; tried=set()
    if ev in done or ev in tried: continue
    tried.add(ev)
    if ft!=ft: continue
    done.add(ev); m=S[tag][0][i]; W.append((D,ft,ev,tag,m['cat'],L,m['q'],(m['close'] or t0)))
w=pd.DataFrame(W,columns='D ft ev tag cat L q close'.split()); w['wk']=pd.to_datetime(w.D,unit='s').dt.to_period('W'); x=w[w.D>t0-180*86400]; g=x.groupby(['wk','tag']).size().unstack(fill_value=0); g['all']=g.sum(axis=1); print(g.tail(14).to_string()); l=g['all'].iloc[-14:-1]; print('last 13 full weeks: mean',l.mean().round(1),'min',l.min(),'max',l.max())
y=w.groupby('wk').size(); y=y.reindex(pd.period_range(y.index.min(),y.index.max(),freq='W'),fill_value=0).iloc[-53:-1]; print('last 52 weeks: mean',y.mean().round(1),'median',y.median(),'weeks with fewer than 3',int((y<3).sum()),'max',y.max())
n=w[(w.ft<=t0)&(w.close>=t0-1)]; print('a running follower would hold now',len(n),'open bets:',n.tag.value_counts().to_dict(),'of these end tonight',int((n.tag=='T1b').sum()))
n2=n[n.tag=='T27']; print('entered on 2027 questions so far',int((w.tag=='T27').sum()),'mean limit',n2.L.mean().round(3)); pickle.dump(w,open(O_+'allflow.pkl','wb'))
s=stat(run(A,10000,calendar.timegm((2025,1,1,0,0,0)),int(t0//86400)*86400),10000); print('pot 10,000 from 2025-01 with every question:',f'{100*((1+s[0])**.5-1):+.1f}% a year, worst fall {100*s[1]:.1f}%, in use {s[2]:.0%}, open at once {s[3]:.0f}, bets {s[4]}')
v,u,c,B,sk,sm=run(A,10000,calendar.timegm((2025,1,1,0,0,0)),int(t0//86400)*86400); us=pd.Series(u/v,index=pd.to_datetime(np.arange(calendar.timegm((2025,1,1,0,0,0))//86400,calendar.timegm((2025,1,1,0,0,0))//86400+len(u))*86400,unit='s')); cs=pd.Series(c,index=us.index); print('share of money in use by quarter:',{str(k):round(float(z),2) for k,z in us.groupby(us.index.to_period('Q')).mean().items()}); print('open bets by quarter:',{str(k):round(float(z)) for k,z in cs.groupby(cs.index.to_period('Q')).mean().items()})
f=run(A,10000,calendar.timegm((2026,1,5,0,0,0)),int(t0//86400)*86400); us=f[1]/f[0]; print('fresh start on Jan 5 2026: in use after 2/4/8/12 weeks',[round(float(us[z*7]),2) for z in (2,4,8,12)])
for a in ((2025,3,3),(2025,7,7),(2025,10,6),(2026,7,6)):
    f=run(A,10000,calendar.timegm((*a,0,0,0)),int(t0//86400)*86400); us=f[1]/f[0]; print('fresh start',a,'in use after 1/2/4/8/12 weeks',[round(float(us[z*7]),2) for z in (1,2,4,8,12)])
