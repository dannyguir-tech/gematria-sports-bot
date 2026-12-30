# months of 2026 for every frozen rule and the two portfolios fixed beforehand (put back to equal parts every month)
import sys,numpy as np,pandas as pd,glob,os
S='/work/mm'; R={}
for f in sorted(glob.glob(S+'/out26/coin/*.csv')): d=pd.read_csv(f,parse_dates=['date']).set_index('date').ret; R[os.path.basename(f)[:-4]]=d
R=pd.DataFrame(R); sys.path.insert(0,S); import lib; P=lib.Panel(S+'/full/perp'); j=P.names.index('BTCUSDT'); c=pd.Series(np.asarray(P.c[:,j]),index=pd.to_datetime(P.time)); b=c.resample('D').last().pct_change(); R['BTC']=b.reindex(R.index)
def port(cols):
    out=[]
    for m,g in R[cols].groupby(R.index.to_period('M')): e=(1+g).cumprod().mean(axis=1); out.append(e.div(e.shift(1).fillna(1))-1)
    return pd.concat(out)
R['A bot']=port(['revert_1','newlist_1','carry_1','trend_1']); R['B hand']=port(['revert_2','newlist_2','trend_2'])
M=(1+R).groupby(R.index.to_period('M')).prod()-1; print((100*M.T).round(1).to_string())
for k in R: r=R[k]; e=(1+r).cumprod(); print(f"{k:10s} total {100*(e.iloc[-1]-1):+6.1f}%  Sharpe {r.mean()/(r.std()+1e-12)*365**.5:+5.2f}  worst fall {100*(e/np.maximum.accumulate(np.r_[1,e])[1:]-1).min():5.1f}%  months up {(M[k]>0).sum()} of {len(M)}  worst month {100*M[k].min():+.1f}%")
print((R.drop(columns=['carry_2']).corr()).round(2).to_string())
