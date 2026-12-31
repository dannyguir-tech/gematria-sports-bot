"writes the bets of the whole-pot simulation (1% a bet) and of every qualifying bet, so that the open ones can be read again after they settle"
src=open('/work/mm/v_poly/markd.py').read().split("for tag,(M,Z,T) in")[0]; exec(src)
for tag,(M,Z,T) in (('since-july',new),('since-2024',allm)):
    O=orders_(M,Z,T,.9,.985,30,120,now=now); R,r,d,o,dep=bank(O,M,T,A,B,.01,now=now); R['condition_id']=[M[i]['cid'] for i in R.market]; R.drop(columns=['final_volume']).to_csv(V+f'pot_{tag}.csv',index=False)
    pd.DataFrame(dict(date=d.astype(str),pot=np.cumprod(1+r).round(6),in_use=dep.round(4))).to_csv(V+f'pot_{tag}_daily.csv',index=False)
    print(tag,len(R),'open',int(R.result.str.startswith('open').sum()),'end value',round(float(np.prod(1+r)),4))
    if tag=='since-2024': W=bets(M,Z,T,.9,.985,30,120,now=now); W['open']=[not M[i]['close'] for i in W.market]; W['condition_id']=[M[i]['cid'] for i in W.market]; W.to_csv(V+'all_bets_v2.csv',index=False); print('every qualifying bet',len(W),'lost',int((W.pay<.5).sum()),'implied',round((1-W.p).sum(),1),'per share',round(100*(W.pay-W.c).mean(),2))
