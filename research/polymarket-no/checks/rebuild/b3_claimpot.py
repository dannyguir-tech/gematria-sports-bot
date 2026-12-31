# the project's own pot (RULE, 1%) next to mine, on the same merged data; which bets differ and why
exec(open('/work/mm/v_poly/r2.py').read())
exec(open('/work/mm/v_poly/bank.py').read().split("if __name__=='__main__':")[0].split('\n',1)[1])
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}; Mp,Zp,Tp=practice(); M={};Z={};T={}
for m,z,t in [(Mp,Zp,Tp)]+[S[t][:3] for t in ('T2','T1','T1b')]: M.update(m); T.update(t); [Z.__setitem__(k,sorted(set(Z.get(k,[]))|set(v))) for k,v in z.items()]
now=S['T1b'][3]; A=calendar.timegm((2024,1,1,0,0,0)); B=calendar.timegm((2027,1,1,0,0,0))+86399
O=orders_(M,Z,T,.9,.985,30,120,now=now); RR,r,d,o,dep=bank(O,M,T,A,B,.01,now=now)
def per(a,b): m=(d>=np.datetime64(a))&(d<=np.datetime64(b)); return 100*(np.prod(1+r[m])-1)
print('claimed code: bets',len(RR),'lost',int((RR.payout<.5).sum()),'total',round(100*(np.prod(1+r)-1),2),'cagr',round(100*o['cagr'],2),'maxdd',round(100*o['maxdd'],2),'first day',d[0],'last',d[-1],'in use',round(100*dep.mean()))
print(' '.join(f'{k}:{per(i,j):+.1f}' for k,i,j in (('24H1','2024-01-01','2024-06-30'),('24H2','2024-07-01','2024-12-31'),('25H1','2025-01-01','2025-06-30'),('25H2','2025-07-01','2025-12-31'),('26H1','2026-01-01','2026-06-30'),('26H2','2026-07-01','2026-12-31'))))
RR['f']=pd.to_datetime(RR.filled); print(RR.groupby(RR.f.dt.to_period('Q')).agg(n=('pnl','size'),lost=('payout',lambda x:int((x<.5).sum())),pnl=('pnl','sum')).T.round(3).to_string())
RR.to_pickle('/work/mm/v2_check/rebuild/b3_claimed_pot.pkl')
