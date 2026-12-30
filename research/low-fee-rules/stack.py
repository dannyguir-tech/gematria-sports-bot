# several rules side by side in one account, each at full size (returns add up); practice years and 2026
import numpy as np,pandas as pd,itertools
S='/work/mm/'; F={'revert':'2020-02-01','trend':'2020-09-01','newlist':'2020-06-01'}
def ser(l,n): a=pd.read_csv(f'{S}{l}/final_{n}_{F[l]}_2025-12-31.csv',parse_dates=['date']).set_index('date').ret; b=pd.read_csv(f'{S}out26/coin/{l}_{n}.csv',parse_dates=['date']).set_index('date').ret; return pd.concat([a,b])
def rep(r,t): 
    e=(1+r).cumprod(); m=(1+r).groupby(r.index.to_period('M')).prod()-1; print(f"{t:34s} {100*(e.iloc[-1]**(365/len(r))-1):+6.1f}%/yr Sharpe {r.mean()/r.std()*365**.5:5.2f} worst fall {100*(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min():5.1f}% months up {100*(m>0).mean():3.0f}% worst month {100*m.min():+5.1f}% typical month {100*m.median():+4.1f}% worst day {100*r.min():+5.1f}%")
A={'crash bids bot':ser('revert',1),'strong/weak bot':ser('trend',1),'crash bids hand':ser('revert',2),'strong/weak hand':ser('trend',2),'young shorts':ser('newlist',1)}
A['bot: both, full size']=(A['crash bids bot']+A['strong/weak bot']).dropna(); A['bot: both, half size']=A['bot: both, full size']/2; A['hand: both, full size']=(A['crash bids hand']+A['strong/weak hand']).dropna(); A['bot: three']=(A['bot: both, full size']+A['young shorts']).dropna()
for k,r in A.items():
    print('==',k); rep(r['2022':'2025'],'  2022-2025 (rules made on it)'); rep(r['2024':'2025'],'  2024-2025'); rep(r['2026':],'  2026 (unseen)')
