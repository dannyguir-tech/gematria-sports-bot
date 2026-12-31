"how many bets a week, how many open at once, how long, per calendar week of the decision; all sets together, one bet per event ever"
exec(open('/work/mm/v_poly/vb.py').read())
R=pd.read_pickle('/work/mm/v2_check/tradable/cap.pkl'); f=R[R.filled].sort_values('D').drop_duplicates('ev'); print('all sets, one bet per event ever:',len(f))
now=1798681372.95
f['closeT']=np.where(f.close>0,f.close,np.nan); w=pd.to_datetime(f.D,unit='s'); 
q=f.groupby(w.dt.to_period('Q')).agg(bets=('p' if 'p' in f else 'L','size'),geo=('cat',lambda x:(x=='geo').sum()),pol=('cat',lambda x:(x=='politics').sum()),cul=('cat',lambda x:(x=='culture').sum()),tech=('cat',lambda x:(x=='tech').sum()),oth=('cat',lambda x:(x=='other').sum())); q['a_week']=(q.bets/13).round(1); print(q.to_string())
m=f.groupby(w.dt.to_period('M')).size(); print('per month',dict((str(k),int(v)) for k,v in m.items() if str(k)>='2025-10'))
d0=int(f.D.min()//86400); d1=int(now//86400); n=d1-d0+1; op=np.zeros(n)
for x in f.itertuples():
    a=int(x.ft//86400)-d0; b=int((x.close or now)//86400)-d0+1; op[a:b+1]+=1
s=pd.Series(op,index=pd.to_datetime(np.arange(d0,d1+1)*86400,unit='s')); print('open positions at once (mean per half year):'); print(s.groupby([s.index.year,(s.index.month>6)+1]).agg(['mean','max','min']).round(0).to_string())
h=(np.where(f.close>0,f.close,now)-f.ft)/86400; print('held days: median',np.median(h).round(0),'mean',h.mean().round(0),'10%',np.quantile(h,.1).round(0),'90%',np.quantile(h,.9).round(0))
wk=f.groupby((f.D//(7*86400))).size(); wk=wk.reindex(range(int(wk.index.min()),int(wk.index.max())+1),fill_value=0); y=wk.iloc[-57:-5]; print('new bets per week, last 52 full weeks before Dec: median',y.median(),'mean',y.mean().round(1),'min',y.min(),'max',y.max())
