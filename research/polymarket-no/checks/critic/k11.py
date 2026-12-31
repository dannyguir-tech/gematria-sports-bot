exec(open('/work/mm/v2_check/critic/k6_pot.py').read())
sys.path.insert(0,CH+'luck'); from themes import fine
U=pd.read_pickle(C+'U_signals.pkl'); F=pd.read_pickle(C+'U_clean.pkl')
def q(i,o,p):
    if not o: return p,p
    m=Rf.get(int(i)); 
    if m is None: return p,p
    if m['closed']: x=float(json.loads(m['outcomePrices'])[1]); return x,x
    yb=float(m['bestBid'] or 0); ya=float(m['bestAsk'] if m['bestAsk'] is not None else 1.); return 1-ya,1-(ya+yb)/2
z=[q(i,o,p) for i,o,p in zip(U.market,U.open,U.pay)]; U['bid']=[a for a,_ in z]; U['mid']=[b for _,b in z]; U['theme']=[fine(a,b) for a,b in zip(U.q,U.ev)]; U['filled']=U.ev.isin(set(F.ev)); U['imp']=1-U['last']; print('prices read',time.strftime('%F %T',time.gmtime(tq)))
rng=np.random.default_rng(3)
def rep(nm,w):
    n=len(w); lost=(w.pay<.5).sum(); ex=(1-w.mid[w.open]).sum(); im=w.imp.sum(); sd=math.sqrt((w.imp*(1-w.imp)).sum()); fair=(rng.random((20000,n))<w.imp.values).sum(1); fin=lost+((rng.random((20000,int(w.open.sum())))>w.mid[w.open].values).sum(1) if w.open.any() else 0); pv=np.mean(fair<=fin)
    o=[]
    for k,c in (('bid','last'),('mid','last'),('bid','c'),('mid','c')): x=(w[k]-w[c]).values; e=x.std(ddof=1)/n**.5; ec=se(x,w.theme.values); o.append(f'{100*x.mean():+.2f} +-{196*e:.2f} (themes +-{196*ec:.2f})')
    print(f'{nm:40s} n {n} lost {lost}+{ex:.1f} implied by last price {im:.1f} ratio {(lost+ex)/im:.2f}, chance under fair prices {pv:.4f}\n       vs last price: bid {o[0]} | middle {o[1]}   vs last price + real step + fee: bid {o[2]} | middle {o[3]}')
rep('all unseen first signals',U); rep('  filled in the test',U[U.filled]); rep('  never filled in the test',U[~U.filled]); rep('  T1b only',U[U.end>=calendar.timegm((2027,1,1,0,0,0))])
d=(U.end-U.D)/DAY; rep('  30-60 days ahead',U[d<60]); rep('  60-120 days ahead',U[d>=60])
for a in (.005,.01,.015): x=(U.bid-U.c-a); y=(U.mid-U.c-a); print(f'   bought at once at limit + {100*a:.1f}c: at bid {100*x.mean():+.2f} +-{196*x.std()/len(U)**.5:.2f}, at middle {100*y.mean():+.2f}')
U.to_pickle(C+'U_signals_v.pkl')
nq=U[U.open&(U.bid<.5)]; print('open ones the market now sees as lost or in doubt:'); print(U[U.open&(U.mid<.93)][['q','last','bid','mid','filled']].sort_values('mid').round(3).to_string())
