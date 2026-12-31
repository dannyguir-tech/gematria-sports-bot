import sys,pickle,json,time,numpy as np,pandas as pd
sys.path.insert(0,'/work/mm/v2_check')
from client import iso
now0,M,X,k=pickle.load(open('cand.pkl','rb')); NOW,DS,S,Z,EV=pickle.load(open('sig.pkl','rb')); tb,B=pickle.load(open(sys.argv[1] if len(sys.argv)>1 else 'books1.pkl','rb'))
RATE=dict(geo=0.,politics=.01,culture=.01,tech=.05,other=.05)
def walk(asks,usd):
    "average price for spending usd, or nan if the book is too thin"
    left=usd; sh=0.
    for p,s in asks:
        c=min(left,p*s); sh+=c/p; left-=c
        if left<1e-9: return usd/sh
    return np.nan
rows=[]
for i,kind,t,b in B:
    m=M[i]; x=X[i]
    if 'error' in b: continue
    asks=sorted((float(a['price']),float(a['size'])) for a in b['asks']); bids=sorted(((float(a['price']),float(a['size'])) for a in b['bids']),reverse=True)
    s=S[(S.market==i)&S.good] if kind!='near' else S[(S.market==i)&(S.D==NOW)]; s=s.iloc[-1]; tick=float(b.get('tick_size') or x['orderPriceMinTickSize']); p=s.p; L=min(p+tick,.999)
    a1=asks[0][0] if asks else np.nan; b1=bids[0][0] if bids else np.nan
    dep=lambda lim: sum(q*z for q,z in asks if q<=lim+1e-9)
    fs=x.get('feeSchedule') or {}
    rows.append(dict(market=i,ev=m['ev'],kind=kind,cat=m['cat'],q=m['q'],D=s.D,p=p,age_h=s.age,tick=tick,L=L,bid=b1,ask=a1,spread=a1-b1,at_L=dep(L),in_1c=dep(p+.01),**{f'a{u}':walk(asks,u) for u in (10,50,200,1000,5000)},end=m['end'],vol=m['vol'],minsize=b.get('min_order_size',x.get('orderMinSize')),fee_cat=RATE[m['cat']],fee_now=fs.get('rate') if x.get('feesEnabled') else 0.,feeType=x.get('feeType'),hold=bool(x.get('holdingRewardsEnabled')),ver=x.get('version')))
F=pd.DataFrame(rows); F['end_date']=[iso(e)[:10] for e in F.end]; F.to_pickle('bk.pkl')
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',70)
print('books read',time.strftime('%F %T',time.gmtime(min(b[2] for b in B))),'to',time.strftime('%T',time.gmtime(max(b[2] for b in B)))); print('min order size',F.minsize.value_counts().to_dict(),'| tick',F.groupby('kind').tick.value_counts().to_dict()); print('category fee of the rule vs fee field today: differ in',int((abs(F.fee_cat-F.fee_now)>1e-9).sum()),'of',len(F),F[abs(F.fee_cat-F.fee_now)>1e-9].groupby(['cat','fee_cat','fee_now']).size().to_dict()); print('holding reward flag',F.groupby('kind').hold.sum().to_dict())
def tab(f,nm):
    print(f'\n== {nm}: {len(f)} questions'); q=lambda x: ' / '.join(f'{v:.2f}' for v in np.nanquantile(x,[.1,.25,.5,.75,.9]))
    print('spread cents 10/25/50/75/90%:',q(100*f.spread),'| best ask minus last price:',q(100*(f.ask-f.p)),'| best ask at or below limit:',f'{(f.ask<=f.L+1e-9).mean():.0%}')
    print('dollars at or below last+1 tick 10/25/50/75/90%:',' / '.join(f'{v:.0f}' for v in np.quantile(f.at_L,[.1,.25,.5,.75,.9])),'| within 1 cent of last:',' / '.join(f'{v:.0f}' for v in np.quantile(f.in_1c,[.1,.25,.5,.75,.9])))
    for u in (10,50,200,1000,5000):
        d=100*(f[f'a{u}']-f.L); print(f'  ${u:5d}: at the limit now {(f.at_L>=u).mean():.0%}, within 1 cent {(f.in_1c>=u).mean():.0%}, book too thin {f[f"a{u}"].isna().mean():.0%}; price paid minus limit, cents: mean {np.nanmean(d):+.2f} median {np.nanmedian(d):+.2f} 75% {np.nanquantile(d,.75):+.2f} 90% {np.nanquantile(d,.9):+.2f}')
tab(F[F.kind=='now'],'qualify right now'); tab(F[F.kind=='last7'],'qualified in the last 7 days, not now'); tab(F[F.kind=='near'],'near misses'); tab(F[(F.kind=='now')&(F.p<.95)],'now, below 95c'); tab(F[(F.kind=='now')&(F.p>=.95)],'now, 95c and more')
