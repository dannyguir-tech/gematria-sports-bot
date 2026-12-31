exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
S=loadall(); now=S['T1b'][3]; M,Z,T=merge([S[t][:3] for t in ('practice','G0','T2','T1','T1b')])
def careful(O):
    "buy at once: the next real purchase of No stands in for the offer, never below the limit (real step); no later purchase ever: limit + 1c"
    R=[]
    for D,ev,u,i,LM,f,pp,p in O:
        tt,bn,pn=T[i][:3]; q=int(np.searchsorted(tt,D,side='right')); k=np.flatnonzero(bn[q:]); a=pn[q+k[0]] if len(k) else LM+.01; R.append((D,ev,u,i,LM,D,min(max(a,LM),.999),p))
    return R
SETS_={'claimed entry':signals(M,Z,T,now),'real step, resting order':signals(M,Z,T,now,step='proof'),'HARSH (1c step, two later orders, +0.5c)':signals(M,Z,T,now,step='c96',need=2,add=.005),'bought at once at the careful price':careful(signals(M,Z,T,now,step='proof',mode='once'))}
pickle.dump(SETS_,open(C+'osets.pkl','wb'))
for nm,O in SETS_.items():
    P=pot(O,M,T,now,endmark='bid'); show(nm+' (end at bid)',P); 
    if 'careful' in nm: show('   the same, idle dollars earn 4.5%',pot(O,M,T,now,endmark='bid',interest=.045))
    g_=collections.defaultdict(float); n_=collections.Counter(); l_=collections.Counter()
    for i,ev,D,f,c,pay,s,tc,pp,o in P['B']: k=time.strftime('%Y-%m',time.gmtime(M[i]['end']-6*3600)); g_[k]+=s*(pay/c-1); n_[k]+=1; l_[k]+=pay<.5
    tot=sum(g_.values()); top=sorted(g_.items(),key=lambda z:-z[1])[:4]; bad=sorted(g_.items(),key=lambda z:z[1])[:3]; print('     total gain',round(100*tot,1),'points; best end months',[(k,f'{100*v:+.1f}',n_[k],int(l_[k])) for k,v in top],'worst',[(k,f'{100*v:+.1f}',n_[k],int(l_[k])) for k,v in bad],'| without the best month',f"{100*(1+tot-top[0][1])**(1/ (len(P['v'])/365))-100:.1f}% a year")
    m=[]; 
    for y in (2024,2025,2026):
        for mo in range(1,13):
            a=calendar.timegm((y,mo,1,0,0,0)); 
            if a<calendar.timegm((2024,7,1,0,0,0)) or a+365*86400>now+DAY: continue
            Q=pot([o for o in O if o[0]<a+365*DAY],M,T,now,start=a,endmark='bid',j_from=int(a//DAY)); v=Q['v'][:366]; m.append((f'{y%100}-{mo:02d}',100*(v[-1]-1),100*(v/np.maximum.accumulate(v)-1).min(),(Q['dep'][:366]/v).mean()))
    x=np.array([z[1] for z in m]); print('     new start on the 1st of each month Jul 2024 - Dec 2025, value after 12 months: lowest %.1f%%, middle %.1f%%, highest %.1f%%; worst fall %.1f%%; in use %.0f%%'%(x.min(),np.median(x),x.max(),min(z[2] for z in m),100*np.mean([z[3] for z in m])),'|',' '.join(f'{z[0]}:{z[1]:+.0f}' for z in m),flush=True)
# seasons of supply: first signals per month for someone who starts with nothing, by year; share of year-end questions
O=SETS_['real step, resting order']; W=first(O,M,T,now); W['m']=pd.to_datetime(W.ft,unit='s').dt.to_period('Q').astype(str); W['ye']=pd.to_datetime(W.end-6*3600,unit='s').dt.strftime('%m-%d').isin(['12-30','12-31']); print(W.groupby('m').agg(bets=('ye','size'),year_end=('ye','sum')).T.to_string())
