"""FROZEN RULE 2 "short the Binance debut for a week"
usage: final_2.py <perp dir> <spot dir> <from YYYY-MM-DD> <to YYYY-MM-DD> [entry=24] [hold=168] [cost=1] [start=0] [only=even|odd]
(the options are for robustness checks only; the frozen rule is the call without options)

EVENT     a crypto coin gets its first Binance spot market against USDT ever, and there is already (or starts within the next 48 hours) a Binance USDT perpetual on it.
          Names are matched without the prefixes 1000, 1000000 and 1M. Never traded: stocks, funds, metals, currencies, stablecoins, wrapped coins, index products (lists NONCOIN, WRAPPED).
ENTRY     at the open of the hour that is 24 hours after the first hour of the later one of the two markets (spot, perpetual).
          Only condition (and a price in that hour): the median 24-hour volume of the perpetual (24-hour blocks counted back from the entry, up to 30, only since it was listed) is at least 5 million USDT
SIZE      short the perpetual with 10% of the account. All shorts together never more than 60% of the account: a new one gets only what is left (nothing if that is under 0.5%)
HEDGE     at the same moment buy the same USDT amount of the ETHUSDT perpetual. Both sides stay untouched until the exit
EXIT      after 168 hours, at the open, close both sides. Before that only by the buy stop at 1.5 x the entry price (fill = the worse of stop and next open, plus slippage); its ETH side is sold at the same time
COSTS     lib.cost (fee 0.05% + slippage by volume) on every order, funding on both sides, a coin that stops trading is bought back 1% above its last close"""
import sys,os,csv,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE)); import lib
sys.path.insert(0,HERE); from final_1 import NONCOIN
WRAPPED=set('WBTC WBETH WETH STETH BNSOL WBNB BETH BFUSD RLUSD XUSD USDD USDX USDJ SUSD UST USTC PAX PYUSD USDF USDSB HUSD GUSD BKRW IDRT BIDR BVND NGN RUB UAH ZAR AEUR PLN RON ARS COP CZK'.split())
ENTRY,HOLD,MAXAGE,MINVOL,STOP,SIZE,MAXSHORT=24,168,72,5e6,.5,.10,.60
def base(s):
    b=s[:-4] if s.endswith('USDT') else s
    for p in ('1000000','1000','1M'):
        if b.startswith(p) and len(b)>len(p)+1: return b[len(p):]
    return b
def events(P,Q,entry):
    "list of (hour of entry, perp column): known at the entry hour, nothing later is used"
    per={}; out=[]; seen={}
    for j in range(P.N): per.setdefault(base(P.sym[j]),[]).append(j)
    for j in range(Q.N): b=base(Q.sym[j]); seen[b]=min(seen.get(b,10**9),int(Q.first[j]))
    for b,f in seen.items():
        if f<72 or b in NONCOIN or b in WRAPPED: continue
        c=[]
        for q in per.get(b,[]):
            t=max(f,int(P.first[q]))+entry
            if t-f<=MAXAGE and P.last[q]>=t: c.append((t,P.sym[q],q))
        if c: out.append(min(c))
    return [(t,q) for t,_,q in sorted(out)]      # same hour: alphabetical, so the column order of the panel cannot matter
def run(P,Q,t1,entry=None,hold=None,cost=1.,start=0.,only='',hedge='ETHUSDT'):
    entry=ENTRY if entry is None else entry; hold=HOLD if hold is None else hold; T0=24*30; eth=P.idx[hedge]; ev=[x for x in events(P,Q,entry) if T0<=x[0]<t1]
    if only: ev=[x for x in ev if sum(map(ord,P.sym[x[1]]))%2==(only=='odd')]
    ex=os.path.join(HERE,'exclude.txt'); drop=set(open(ex).read().split()) if os.path.exists(ex) else set(); ev=[x for x in ev if P.sym[x[1]] not in drop]
    eo,eh,el,ec,ef=[np.asarray(getattr(P,k)[:t1,eth],dtype=float) for k in ('o','h','l','c','fr')]; ef=np.nan_to_num(ef)
    for t in range(1,t1):
        if ec[t]!=ec[t]: ec[t]=ec[t-1]
        if eo[t]!=eo[t]: eo[t]=eh[t]=el[t]=ec[t-1]
    def dv(j,t):
        x=np.nan_to_num(np.asarray(P.qv[max(int(P.first[j]),t-720):t,j],dtype=float)); nb=len(x)//24; return float(np.median(x[len(x)-24*nb:].reshape(nb,24).sum(1))) if nb else float(x.sum())
    eq=1.; B=[]; days=[]; rets=[]; e0=1.; log=[]; npos=[]; gross=[]; worst=9.; orders=[]; dead=False; skipped=0; n=0; lastE=eo[T0]
    for t in range(T0,t1):
        ob=eo[t]; keep=[]
        for b in B:
            j=b['j']; k=t-b['t0']; x=b['e']*(ob-lastE)-b['e']*ob*ef[t]; out=None
            if t>P.last[j]: out=(b['p']*1.01,'stopped trading')
            else:
                o=b['o'][k] if k<len(b['o']) else float(P.o[t,j])
                if o==o:
                    x+=b['q']*(b['p']-o)+b['q']*o*(b['f'][k] if k<len(b['f']) else 0.); b['p']=o
                    if b['s']: out=(max(b['a']*(1+STOP),o),'stop')
                    elif k>=hold: out=(o,'time')
            if out: p,why=out; c=(b['q']*p*float(lib.cost(b['dv']))+b['e']*ob*float(lib.cost(P.liq(t,eth))))*cost; x+=b['q']*(b['p']-p)-c; orders+=[t,t]
            eq+=x; b['pnl']+=x
            if out: log.append((P.names[j],str(P.time[b['t0']]),str(P.time[min(t,P.T-1)]),k,b['a'],out[0],b['w'],b['pnl']/b['eq0'],why))
            else: keep.append(b)
        B=keep; lastE=ob
        while n<len(ev) and ev[n][0]<=t:
            j=ev[n][1]; n+=1; o=np.asarray(P.o[t:min(t+hold+97,P.last[j]+1,t1),j],dtype=float); v=dv(j,t)
            if dead or not len(o) or o[0]!=o[0] or v<MINVOL: skipped+=1; continue
            w=min(SIZE,MAXSHORT-sum(b['q']*b['p'] for b in B)/eq)
            if w<.005 or (start and w*eq*start<20): skipped+=1; continue
            m=w*eq; cst=m*(float(lib.cost(v))+float(lib.cost(P.liq(t,eth))))*cost; s=slice(t,t+len(o)); B.append(dict(j=j,t0=t,q=m/o[0],e=m/ob,a=o[0],p=o[0],w=w,eq0=eq,pnl=-cst,dv=v,s=False,o=o,h=np.asarray(P.h[s,j],dtype=float),c=np.asarray(P.c[s,j],dtype=float),f=np.nan_to_num(np.asarray(P.fr[s,j],dtype=float)))); eq-=cst; orders+=[t,t]
        # inside the hour: stop touched? worst moment: all shorts at their high while ETH is at its low
        low=eq; g=0.
        for b in B:
            k=t-b['t0']; h=b['h'][k] if k<len(b['h']) else np.nan; low+=b['e']*(el[t]-ob); g+=b['e']*ob+b['q']*b['p']
            if h==h:
                low-=b['q']*(h-b['p'])
                if h>=b['a']*(1+STOP): b['s']=True
                c=b['c'][k]
                if c==c: d=b['q']*(b['p']-c); eq+=d; b['pnl']+=d; b['p']=c
            d=b['e']*(ec[t]-ob); eq+=d; b['pnl']+=d
        lastE=ec[t]
        if g>0:
            worst=min(worst,low/g)
            if low<.05*g: dead=True; eq=1e-9; B=[]
        npos.append(len(B)); gross.append(g/max(eq,1e-9))
        if t%24==23: days.append(P.time[t].astype('datetime64[D]')); rets.append(eq/e0-1); e0=eq
    return np.array(days),np.array(rets),dict(log=log,npos=np.array(npos),gross=np.array(gross),worst=worst,orders=np.array(orders),T0=T0,dead=dead,skipped=skipped,events=len(ev))
if __name__=='__main__':
    perp,spot,frm,to=sys.argv[1:5]; opt=dict(a.split('=') for a in sys.argv[5:]); kw={k:(v if k in('only','hedge') else int(v) if k in ('entry','hold') else float(v)) for k,v in opt.items()}
    P=lib.Panel(perp); Q=lib.Panel(spot); t1=min(P.T,P.at(to)+24); d,r,x=run(P,Q,t1,**kw); a,b=np.datetime64(frm),np.datetime64(to); m=(d>=a)&(d<=b); d,r=d[m],r[m]
    lib.report(r,d,f'rule 2 debuts {" ".join(sys.argv[5:])}'.strip()); h=np.arange(x['T0'],t1); hm=(h>=P.at(frm)); L=[z for z in x['log'] if frm<=z[2][:10]<=to]; o=x['orders']; mon=len(d)/30.4
    if L: p=np.array([z[7] for z in L]); q=np.array([z[7]/z[6] for z in L]); print(f"closed pairs {len(L)} ({len(L)/mon:.1f} a month), won {100*(p>0).mean():.0f}%, average {100*p.mean():.2f}% of the account = {100*q.mean():.1f}% of the position (t {q.mean()/q.std()*len(q)**.5:.1f}), best {100*p.max():.1f}%, worst {100*p.min():.1f}% of the account, stops {sum(z[8]=='stop' for z in L)}, stopped trading {sum(z[8]=='stopped trading' for z in L)}, average size {100*np.mean([z[6] for z in L]):.1f}%")
    print(f"open pairs {x['npos'][hm].mean():.1f} on average (max {x['npos'][hm].max()}), gross exposure {x['gross'][hm].mean():.2f} (max {x['gross'][hm].max():.2f}) x account, smallest margin ratio {x['worst']:.2f}, liquidated {x['dead']}, events in the panel {x['events']}, skipped {x['skipped']}")
    if not opt:
        with open(f'{HERE}/final_2_{frm}_{to}.csv','w',encoding='utf-8') as f: f.write('date,ret\n'); f.writelines(f'{q},{y:.8f}\n' for q,y in zip(d,r))
        with open(f'{HERE}/final_2_trades_{frm}_{to}.csv','w',newline='',encoding='utf-8') as f: w=csv.writer(f); w.writerow('coin,opened,closed,hours,entry,exit,weight,result_on_account,reason'.split(',')); w.writerows(L)
        print('written',f'{HERE}/final_2_{frm}_{to}.csv')
