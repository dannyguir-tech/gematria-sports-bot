import sys,pickle,collections,json
R='/work/mm/v2_check/rebuild/'
F=pickle.load(open(R+'c5_facts.pkl','rb')); rows=pickle.load(open(R+'c2_pick.pkl','rb'))['rows']; RATE=dict(geo=0.,politics=.01,culture=.01,tech=.05,other=.05)
c=collections.Counter(); d=0; cost=[]
for r in rows:
    m=F[r['id']]; fs=m['feeSchedule'] or {}; c[(r['cat'],m['feeType'],m['feesEnabled'],fs.get('rate'),fs.get('exponent'),fs.get('takerOnly'))]+=1
    x=(fs.get('rate') or 0.) if m['feesEnabled'] else 0.; cost.append((r['set'],(x-RATE[r['cat']])*r['limit']*(1-r['limit'])))
for k,v in sorted(c.items(),key=lambda z:-z[1]): print(v,k)
for s in ('practice','T1','T1b','T2_30_60','T2_60_120'): z=[b for a,b in cost if a==s]; print(s,'fee charged by the server minus fee assumed, cents per share: mean',round(100*sum(z)/len(z),4),'worst',round(100*max(z),3),'bets with a higher real fee',sum(b>1e-9 for b in z))
