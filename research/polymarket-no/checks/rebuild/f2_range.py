# yearly range and worst fall: pot with the real price step, June gap added; months redrawn; unseen part alone
import sys
R='/work/mm/v2_check/rebuild/'
exec(open(R+'b4_sens.py').read().split("\nif __name__=='__main__':")[0])
F=pickle.load(open(R+'c5_facts.pkl','rb'))
M,Z,T,now=merged(True); rng=np.random.default_rng(3)
def monthly(curve):
    d=pd.Series([x[1] for x in curve],index=pd.to_datetime([x[0] for x in curve],unit='s')); m=d.groupby(d.index.to_period('M')).last(); return (m/m.shift(1).fillna(1.)-1)
for tick in ('final','rule'):
    W=pd.read_pickle(R+f'b4_gap_{tick}.pkl'); L=aslist(W,M); TT=tl(T,{b['id'] for b in L}); c,n,s=pot(L,TT,A,B); u=summary(c); r=monthly(c).values
    print(tick,'months',len(r),'up',int((r>0).sum()),'worst month',round(100*r.min(),2),'per year',round(100*u['per_year'],1)); r24=r[6:]
    Y=[];D=[]
    for _ in range(5000):
        x=np.concatenate([r24[(k+np.arange(3))%len(r24)] for k in rng.integers(0,len(r24),4)]); e=np.cumprod(1+x); Y.append(e[-1]-1)
        x3=np.concatenate([r24[(k+np.arange(3))%len(r24)] for k in rng.integers(0,len(r24),12)]); e=np.cumprod(1+x3); D.append((e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min())
    print('   quarters redrawn (from Jul 2024): one year 5/50/95%',np.round(100*np.percentile(Y,[5,50,95]),1),'below 4.5%:',round(np.mean(np.array(Y)<.045),3),'worst month-end fall in 3 years 5/50%',np.round(100*np.percentile(D,[5,50]),1))
    # how many bets are open at the same time, and the largest share of the pot that hangs on one end day
    k=[x[3] for x in c]; print('   open bets at the same time: average',round(np.mean(k[180:])),'most',max(k))
    big=W.assign(e=pd.to_datetime(W.end,unit='s').dt.date).groupby('e').size().sort_values(ascending=False).head(4); print('   most bets with one end day',big.to_dict())
# unseen sets only, T1b at the best bid of now
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}
for tick in ('final','rule'):
    a=eng(*S['T1'],30,120,tick,1); b=eng(*S['T1b'],30,120,tick,1); c=eng(*S['T2'],60,120,tick,1); U=pd.concat([a,b,c]).sort_values('D').drop_duplicates('ev'); print(tick,'unseen T1+T1b+T2(60-120), one per event:',ln(U)); 
    def now_(x):
        m=F.get(int(x.market)); 
        if m is None: return x.pay+.01
        if m['closed']: return float(json.loads(m['outcomePrices'])[1])
        return 1-float(m['ask'])
    U['pay']=[now_(x) for x in U.itertuples()]; print('     same, open ones at the best bid of 02:03 UTC today:',ln(U)); op=[1-x for x in U.pay if 0.5<x<1]; print('     open',len(op),'losses the book still expects',round(sum(op),1))
