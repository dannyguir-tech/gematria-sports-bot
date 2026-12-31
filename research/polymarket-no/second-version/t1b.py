exec(open('/work/mm/v_poly/r2.py').read())
exec(open('/work/mm/v_poly/bank.py').read().split("if __name__=='__main__':")[0].split('\n',1)[1])
def rd(tag,W,M):
    n=len(W); x=(W.pay-W.c).values; e=x.std(ddof=1)/math.sqrt(n); ec=se(x,(W.close//(7*86400)).values); op=~W.market.map(lambda i: bool(M[i]['close']))
    print(f'{tag}: bets {n}, lost {int((W.pay<.5).sum())}, implied {(1-W.p).sum():.1f}, per share {100*x.mean():+.2f}c, 95% range {100*(x.mean()-1.96*e):+.2f}..{100*(x.mean()+1.96*e):+.2f} (weeks counted together {100*(x.mean()-1.96*ec):+.2f}..{100*(x.mean()+1.96*ec):+.2f}), per bet {100*(W.pay/W.c-1).mean():+.2f}%, held {((W.close-W.ft)/86400).mean():.0f} d, open {int(op.sum())}')
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}
M1,Z1,T1_,n1=S['T1b']; W1b=bets(M1,Z1,T1_,.9,.985,30,120,now=n1); W1b['set']='T1b'; rd('T1b, frozen rule 30-120 days (opened once)',W1b,M1)
W1b['open']=~W1b.market.map(lambda i: bool(M1[i]['close'])); print('   open ones, last No price less 1c:',W1b[W1b.open].pay.describe(percentiles=[.01,.05,.1,.25,.5]).round(3).to_dict())
print(W1b[W1b.pay<.93][['q','cat','p','pay','open']].round(3).to_string()); u=W1b[~W1b.open]; rd('   settled ones only',u,M1)
print(W1b.groupby('cat').apply(lambda w: pd.Series(dict(n=len(w),lost=int((w.pay<.5).sum()),implied=round((1-w.p).sum(),1),c=round(100*(w.pay-w.c).mean(),2)))).to_string())
W1b.to_csv(V+'T1b_bets.csv',index=False)
M0,Z0,T0,n0=S['T1']; W1=bets(M0,Z0,T0,.9,.985,30,120,now=n0); W1['set']='T1'; M2,Z2,T2_,n2=S['T2']; W2=bets(M2,Z2,T2_,.9,.985,60,120,now=n2); W2['set']='T2'
MA={**M0,**M1,**M2}; a=pd.concat([W1,W1b]).sort_values('D').drop_duplicates('ev'); rd('T1 + T1b',a,MA); A=pd.concat([W1,W1b,W2]).sort_values('D').drop_duplicates('ev'); rd('ALL UNOPENED (T1+T1b+T2), one per event',A,MA); A.to_csv(V+'r2_unopened_bets.csv',index=False)
