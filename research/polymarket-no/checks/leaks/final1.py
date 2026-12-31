"new evidence with the tick correction and at the bid; how many bets of one theme are open at once in the pot"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
x=open(OUT+'pooled.py').read(); exec(x[x.index('import re'):x.index("P0=run('practice')")])
SETS['G0']=(*pickle.load(open(OUT+'set_G0.pkl','rb')),30,120); rule96=lambda i,m,p0,q,pn: .001 if p0>=.96 else .01
B=pickle.load(open(OUT+'books.pkl','rb')); MA={}
for t in SETS: MA.update(SETS[t][0])
def atbid2(w):
    w=w.copy(); o=[]
    for i,p in zip(w.market,w.pay):
        if not MA[i]['close'] and i in B and 'error' not in B[i][1]: p=max([float(a['price']) for a in B[i][1].get('bids',[])] or [0.])
        o.append(p)
    w['pay']=o; return w
def tk(t,**k): return w2(t,tickf=rule96,roundup=True,**k)
for nm,k in (('tick .01 below 96c, rounded up',{}),('   and two later prints',dict(need=2)),('   and entry 24 h later',dict(late=24.))):
    print(nm); [rep('     '+t,atbid2(tk(t,**k))) for t in ('practice','seen30-60','T2','G0','T1b')]; rep('     NEW: G0+T1+T1b',atbid2(pd.concat([tk(t,**k) for t in ('G0','T1','T1b')]).sort_values('D').drop_duplicates('ev')))
exec(open(V+'bank.py').read().split("if __name__=='__main__':")[0].split('\n',1)[1])
M={};Z={};T={}
for m,z,t in [(Mp,Zp,Tp)]+[S[t][:3] for t in ('T2','T1','T1b')]+[SETS['G0'][:3]]: M.update(m); T.update(t); [Z.__setitem__(k,sorted(set(Z.get(k,[]))|set(v))) for k,v in z.items()]
A=calendar.timegm((2024,1,1,0,0,0)); B1=calendar.timegm((2027,1,1,0,0,0))+86399; now=S['T1b'][3]; R,r,d,o,dep=bank(orders2(M,Z,T,now),M,T,A,B1,.01,now=now)
R['th']=[th(q,e) for q,e in zip(R.question,R.event)]; R['a']=[ts(x) for x in R.filled]; R['b']=[ts(x) for x in R.settled]; days=np.arange(A,now,86400*3); best=[]
for t0 in days:
    z=R[(R.a<=t0)&(R.b>t0)]; c=z.th.value_counts(); best.append((t0,len(z),c.index[0] if len(c) else '',int(c.iloc[0]) if len(c) else 0))
b=pd.DataFrame(best,columns='t n th k'.split()); print('open bets at once: median',b.n.median(),'max',b.n.max()); y=b.sort_values('k',ascending=False).drop_duplicates('th').head(6); print([(time.strftime('%F',time.gmtime(r.t)),r.th,r.k,'of',r.n) for r in y.itertuples()])
print('money in use by half-year',pd.Series(dep,index=pd.DatetimeIndex(d)).resample('QE').mean().round(2).tolist())
