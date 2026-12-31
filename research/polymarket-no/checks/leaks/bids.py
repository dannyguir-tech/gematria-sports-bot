"(g) open bets valued at the best bid of No in the book now, after the fee for selling / as what you would get, and with the book mid"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import json,collections
A=pd.read_pickle(OUT+'allbets2.pkl'); B=pickle.load(open(OUT+'books.pkl','rb'))
def bk(i):
    x=B.get(i); 
    if not x or 'error' in x[1]: return (np.nan,)*6
    b=x[1]; bi=sorted(((float(o['price']),float(o['size'])) for o in b.get('bids',[])),reverse=True); s_=sorted((float(o['price']),float(o['size'])) for o in b.get('asks',[]))
    bb=bi[0][0] if bi else np.nan; ba=s_[0][0] if s_ else np.nan; d1=sum(p*q for p,q in bi if p>=bb-.0101) if bi else 0; return bb,ba,bi[0][1] if bi else 0,d1,x[0],float(b.get('last_trade_price') or np.nan)
Q=pd.DataFrame([bk(i) for i in A.market],index=A.index,columns='bid ask bsz bdep at last'.split()); A=pd.concat([A,Q],axis=1); A.to_pickle(OUT+'allbets3.pkl')
print('book tick sizes',collections.Counter(b[1].get('tick_size') for b in B.values()).most_common(4)); print('books read',time.strftime('%T',time.gmtime(min(b[0] for b in B.values()))),time.strftime('%T',time.gmtime(max(b[0] for b in B.values()))))
for t in SETS:
    W=A[A.set==t].copy(); o=W.open
    if not o.any(): continue
    print('==',t,'open',int(o.sum()),'with a bid',int(W[o].bid.notna().sum()),'without',int(W[o].bid.isna().sum())); print('   claimed: last trade less 1c   ',s(W)); 
    V1=W.copy(); V1.loc[o,'pay']=W[o].bid.fillna(0.); print('   best bid of No (no bid = 0)   ',s(V1)); V2=W.copy(); V2.loc[o,'pay']=W[o].bid.fillna(W[o].pay); print('   best bid (no bid = last - 1c) ',s(V2))
    V3=V1.copy(); rt=W.cat.map(RATE); V3.loc[o,'pay']=(V1.pay-rt*V1.pay*(1-V1.pay))[o]; print('   best bid less the taker fee   ',s(V3)); mid=(W.bid+W.ask)/2; V4=W.copy(); V4.loc[o,'pay']=mid[o].fillna(W[o].pay); print('   middle of bid and ask         ',s(V4)); V5=W.copy(); V5.loc[o,'pay']=1.; V5.loc[o&(W.bid.fillna(0)<.5)&(W.pay<.5),'pay']=0.; print('   if every open one above 50c ends No',s(V5))
    d=(W[o].pay-W[o].bid); print('   claimed value minus bid, cents:',(100*d).describe(percentiles=[.05,.25,.5,.75,.95]).round(2).to_dict()); z=W[o].assign(d=d); 
    print(z.sort_values('bid',na_position='first')[['q','cat','p','pay','bid','ask','bdep','last']].head(28).round(3).to_string())
    print('   implied Yes by bid/ask mid, sum over open:',round((1-mid[o]).sum(),2),' by claimed value',round((1-W[o].pay).sum(),2),'spread median',round(100*(W.ask-W.bid)[o].median(),2),'c')
