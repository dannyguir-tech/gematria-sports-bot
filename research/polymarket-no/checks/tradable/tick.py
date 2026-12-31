import pickle,json,numpy as np,pandas as pd
now,M,X,k=pickle.load(open('cand.pkl','rb'))
r=[(i,json.loads(X[i]['outcomePrices']),X[i]['orderPriceMinTickSize'],X[i].get('bestBid'),X[i].get('bestAsk'),X[i].get('lastTradePrice'),bool(M[i]['close']),X[i].get('version'),X[i].get('spread'),X[i]['volumeNum']) for i in M]
d=pd.DataFrame(r,columns='id px tick bid ask last closed ver spread vol'.split()); d['no']=[float(x[1]) for x in d.px]; d['b']=pd.cut(d.no,[0,.04,.1,.5,.9,.95,.96,.97,.985,.999,1.001],right=False)
print('OPEN markets: tick by price of No'); print(d[~d.closed].groupby(['b','tick'],observed=True).size().unstack(fill_value=0).to_string())
o=d[~d.closed&(d.no>=.9)&(d.no<.985)]; print('spread (from the market list, cents) of open markets with No at .90-.985:',(100*o.spread).describe(percentiles=[.1,.25,.5,.75,.9]).round(2).to_dict())
