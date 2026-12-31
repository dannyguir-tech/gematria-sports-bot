# side check: what tick did the bets really face? (tick in the data is read after the fact, 0.001 for every bet)
exec(open('/work/mm/v2_check/luck/common.py').read())
A=pd.read_pickle(HERE+'tab.pkl'); Mp,Zp,Tp=practice(); S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}
def tapes(s): return Tp if s=='practice' else S['T2' if s in('T2','seen','R2') else s][2]
def ms(s): return Mp if s=='practice' else S['T2' if s in('T2','seen','R2') else s][0]
print('ticks stored for all markets of the practice set',pd.Series([m['tick'] for m in Mp.values()]).value_counts().to_dict(),'| of T1b',pd.Series([m['tick'] for m in S['T1b'][0].values()]).value_counts().to_dict())
for s in ('practice','T2','seen','T1b'):
    w=A[A.set==s].copy(); T=tapes(s); frac=[]; w['lastp']=w.p-w.tick; real=[]; fillp=[]
    for r in w.itertuples():
        t,bn,pn=T[r.market][:3]; k=np.searchsorted(t,r.D,side='right'); z=pn[max(0,k-30):k]; whole=np.abs(z*100-np.round(z*100))<1e-6; half=np.abs(z*1000-np.round(z*1000))<1e-6; fine_=(half&~whole)          # prices in tenths of a cent that are not whole cents = tick was 0.001
        frac.append((fine_.mean(),whole.mean())); real.append(.001 if fine_.mean()>.15 else .01); j=np.searchsorted(t,r.ft); fillp.append(pn[j] if bn[j] else pn[j])
    w['real']=real; w['fillp']=fillp; f=np.array(frac); print(s,'bets',len(w),'| last 30 trades in whole cents',round(f[:,1].mean(),2),'| in tenths of a cent',round(f[:,0].mean(),2),'| guessed real tick 1 cent for',round((w.real==.01).mean(),2),'of the bets; by price',w.groupby(pd.cut(w.lastp,[0,.93,.96,1])).real.apply(lambda x:round((x==.01).mean(),2)).to_dict())
    L1=w.lastp+w.real; L1=np.where(w.real==.01,np.ceil(np.round(w.lastp*100,6))/100+np.where(np.abs(w.lastp*100-np.round(w.lastp*100))<1e-6,.01,0),L1); rate=w.cat.map(RATE); c1=L1+rate*L1*(1-L1); x1=w.pay-c1; print('   price paid with the real tick (one whole cent up): c a share',round(100*x1.mean(),2),'against',round(100*w.x.mean(),2),'| price of the trade that filled minus our limit, cents: mean',round(100*(w.fillp-w.p).mean(),2),'share of fills by a buyer at exactly the last price or lower',round(float(((w.fillp<=w.lastp+1e-9)).mean()),2))
