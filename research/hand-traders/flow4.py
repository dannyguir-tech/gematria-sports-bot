import pandas as pd,numpy as np,glob,sys
O=sys.argv[1]+'/people'; c=pd.concat([pd.read_pickle(f) for f in glob.glob(O+'/flowd_*.pkl')]); print(len(c),'coins with every curve trade')
def share(c,nm):
    E=c.E.values; lo=np.clip(E-c.LI,0,None); hi=np.minimum(E,c.LT); lo=np.minimum(lo,hi); pr=E*c.LT/np.maximum(c.LI+c.LT,1); safe=np.maximum(E,1); left=-(c.cash+c.fee).sum(); fee=c.fee.sum(); out=[]
    for lab,f in (('as few as possible from traders',lo/safe),('in proportion',np.minimum(pr/safe,1)),('as many as possible from traders',hi/safe)):
        T=(c.CT+c.CX+c.PE*f).sum(); I=(c.CI+c.PE*(1-f)).sum(); out.append((lab,T,I)); print(f'{nm:<22} coins handed over: {lab:<34} traders {T:12,.0f} | insiders {I:12,.0f} | fees {fee:10,.0f} | stuck {left:9,.0f} | of 100 SOL lost by traders: insiders {100*I/-T:5.1f}, fees {100*fee/-T:5.1f}, stuck {100*left/-T:5.1f}')
    return out
share(c,'all coins'); share(c[~c.grad.astype(bool)],'stayed on the curve'); share(c[c.grad.astype(bool)],'went to the pool')
# without the few biggest coins (fake volume, scams with millions)
b=c.assign(v=c.CT.abs()+c.CI.abs()+c.PE).sort_values('v',ascending=False); share(b.iloc[200:],'without 200 biggest'); share(b.iloc[2000:],'without 2,000 biggest')
g=c[c.grad.astype(bool)]; print('coins where traders together made money:',round(100*((c.CT+c.CX)>0).mean(),1),'% | that went to the pool',round(100*((g.CT+g.CX)>0).mean(),1),'%')
