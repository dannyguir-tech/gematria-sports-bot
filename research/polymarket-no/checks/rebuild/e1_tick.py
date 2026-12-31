# was the tick (0.001) that the claimed bets use really in force at the decision? Judge by the prices of the orders before the decision
exec(open('/work/mm/v_poly/vb.py').read())
R='/work/mm/v2_check/rebuild/'
d=pickle.load(open(R+'c2_pick.pkl','rb')); rows=d['rows']
S={'practice':practice()[2]}
for t in ('T1','T1b','T2'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))[2]
import collections
def frac(p): return abs(p*100-round(p*100))
o=collections.defaultdict(list)
for r in rows:
    t,bn,pn=S[r['src']][r['id']][:3]; q=np.searchsorted(t,r['D'],side='right'); a=pn[:q]
    # an order filled at one price level shows a price on the tick; 0.001 is proven when a price is on the 0.001 grid but not on the 0.01 grid
    on1=np.abs(a*1000-np.round(a*1000))<1e-6; off2=np.abs(a*100-np.round(a*100))>1e-6; fine=(on1&off2); last=r['limit']-r['tick']
    o[r['set']].append((r['tick'],bool(fine.any()),bool(fine[-20:].any()),last,int(q)))
for k,v in o.items():
    v=np.array(v,float); print(k,'bets',len(v),'tick .001 in the data',int((v[:,0]<.005).sum()),'| of these no .001 price seen before the decision',int(((v[:,0]<.005)&(v[:,1]==0)).sum()),'| last No price below .96',int((v[:,3]<.96).sum()),'and with .001 tick unproven',int(((v[:,3]<.96)&(v[:,0]<.005)&(v[:,1]==0)).sum()))
