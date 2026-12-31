exec(open('/work/mm/v_poly/r2.py').read())
import json
R={}
for tag,name in (('T1','T1 (scheduled end Dec 16-31, 2026)'),('T3','T3 (scheduled end in 2023)')):
    if not os.path.exists(V+f'set_{tag}.pkl'): print(tag,'not loaded yet'); continue
    M,Z,T,now=pickle.load(open(V+f'set_{tag}.pkl','rb')); W=readout(M,Z,T,now,name); W['open']=~W.market.map(lambda i: bool(M[i]['close'])); W['set']=tag; R[tag]=W
    print('   not settled, by last No price:',W[W.open].pay.round(2).describe()[['count','min','25%','50%']].to_dict()); print(W[W.pay<.9][['q','cat','p','pay','open']].round(3).to_string())
    u=W[~W.open]; 
    if len(u)>5: x=u.pay-u.c; print(f'   settled ones only: n {len(u)}, lost {int((u.pay<.5).sum())}, implied {(1-u.p).sum():.1f}, per share {100*x.mean():+.2f}c')
    for a,b in ((14,30),(30,60),(60,120)): readout(M,Z,T,now,'   by window',a,b)
M,Z,T,now=pickle.load(open(V+'set_T2.pkl','rb')); W2=bets(M,Z,T,.9,.985,60,120,now=now); W2['set']='T2'; R['T2']=W2
A=pd.concat(R.values()); A=A.drop_duplicates('ev'); x=(A.pay-A.c).values; n=len(x); e=x.std(ddof=1)/math.sqrt(n); print(f'\nPOOLED {sorted(R)}: bets {n}, lost {int((A.pay<.5).sum())}, implied {(1-A.p).sum():.1f}, per share {100*x.mean():+.2f}c, 95% range {100*(x.mean()-1.96*e):+.2f} to {100*(x.mean()+1.96*e):+.2f}, per bet {100*(A.pay/A.c-1).mean():+.2f}%'); A.to_csv(V+'r2_unopened_bets.csv',index=False)
