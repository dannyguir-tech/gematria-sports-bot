# all unseen bets together, open ones at today's prices; which definition gives 278, 279, 315, 318 bets
exec(open('/work/mm/v2_check/critic/k2.py').read())
sys.path.insert(0,CH+'luck'); from themes import fine
tq,Rf=pickle.load(open(C+'refresh.pkl','rb')); print('prices read',time.strftime('%F %T',time.gmtime(tq)))
W={t:pd.read_pickle(C+f'w_{t}.pkl') for t in WIN}; W['T2']=pd.read_pickle(C+'t2_flag.pkl')
def val(w):
    w=w.copy(); b=[];mi=[]
    for i,o,p in zip(w.market,w.open,w.pay):
        m=Rf.get(int(i))
        if not o or m is None: b.append(p); mi.append(p); continue
        if m['closed']: x=float(json.loads(m['outcomePrices'])[1]); b.append(x); mi.append(x); continue
        yb=float(m['bestBid'] or 0); ya=float(m['bestAsk'] if m['bestAsk'] is not None else 1.); b.append(1-ya); mi.append(1-(ya+yb)/2)
    w['bid']=b; w['mid']=mi; w['no_']=np.where(w.open,1.,w.pay); w['theme']=[fine(q,e) for q,e in zip(w.q,w.ev)]; return w
W={t:val(w) for t,w in W.items()}
def big(nm,w):
    n=len(w); o=w.open; exp_=(1-w.mid[o]).sum(); s=[]
    for k in ('pay','bid','mid','no_'):
        x=(w[k]-w.c).values; e=x.std(ddof=1)/math.sqrt(n); ec=se(x,w.theme.values); s.append(f'{100*x.mean():+.2f} ({100*(x.mean()-1.96*e):+.2f}..{100*(x.mean()+1.96*e):+.2f}; themes {100*(x.mean()-1.96*ec):+.2f}..{100*(x.mean()+1.96*ec):+.2f})')
    print(f'{nm:46s} bets {n} lost {int((w.pay<.5).sum())}+{exp_:.1f} implied {(1-w.p).sum():.1f} open {int(o.sum())}\n      last-1c {s[0]} | bid {s[1]}\n      middle {s[2]} | all open end No {s[3]}')
def one(*L_): return pd.concat(L_).sort_values('D',kind='stable').drop_duplicates('ev')
for t in ('G0','T1','T1b','T2','seen'): big(t,W[t])
t2=W['T2']; nq=t2[t2.newq]; ne=t2[t2.newe]
big('claim: T1+T1b+T2 (315)',one(W['T1'],W['T1b'],t2)); big('luck: T1+T1b+16 T2 questions in no table (279)',one(W['T1'],W['T1b'],nq)); V1=set(bets(*S_[:3],.97,.995,14,60,now=S_[3]).ev) if (S_:=pickle.load(open(V+'set_T2.pkl','rb'))) else 0
ne2=t2[~t2.ev.isin(V1|set(W['seen'].ev))]; big('rebuild: T1+T1b+T2 events in neither set (278)',one(W['T1'],W['T1b'],ne2)); big('T1+T1b',one(W['T1'],W['T1b']))
U=one(W['G0'],W['T1'],W['T1b']); big('CLEAN: June 16-30 + T1 + T1b (318)',U); U.to_pickle(C+'U_clean.pkl')
P0=set(W['practice'].ev)|set(W['seen'].ev)|set(t2.ev); big('   only events never bet on in any earlier set',U[~U.ev.isin(P0)]); big('   events that were bet on before',U[U.ev.isin(P0)])
big('June 16-30 + T1 + T1b + 16 new T2',one(W['G0'],W['T1'],W['T1b'],nq))
x=t2[~t2.newq]; print('T1b by days ahead'); w=W['T1b']; d=(w.end-w.ft)/DAY
for a,b in ((0,60),(60,121)): big(f'   {a}-{b} days',w[(d>=a)&(d<b)])
