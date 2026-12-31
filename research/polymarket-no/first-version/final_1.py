#!/usr/bin/env python3
"""final_1.py <from YYYY-MM-DD> <to YYYY-MM-DD>      (range of SCHEDULED END DATES of the markets, both days included)

Rule "near-certain No": on stand-alone Yes/No questions buy No when it trades at 97-99.5 cents, 14-60 days before the scheduled end, hold to settlement, 3% of the money per bet.
Stand-alone = the only market of its event with that end date (lists such as "Who will X talk to in November?" are left out; date ladders "by June 30 / by July 31" stay in).
The script lists the markets (gamma), downloads real trades (data-api v2, taker orders of 100 dollars or more), simulates the orders, settles, and writes
  final_1_<from>_<to>.csv         date,ret      net return per calendar day on the money set aside, booked on the day of settlement
  final_1_<from>_<to>_trades.csv  one line per bet
  final_1_<from>_<to>_marked.csv  the same bets valued every day at the last trade (extra)
No look-ahead: a decision at 14:00 UTC uses trades with a time stamp <= 14:00 UTC; fills need a later trade at or through the limit. A filled order always pays its
full limit price plus the taker fee, even when the trade that filled it was cheaper. The final volume of a market is used only to skip markets that could never reach the
300 dollars of trading that the rule asks for (volume below 300 shares), and to pack downloads. Results settled before the range starts are booked on its first day.
Markets of the range that are not settled yet are valued at the last trade less 1 cent on the day of the run. Needs 10-40 minutes for a year or more (at most 3.6 requests a second); start it in the background."""
import sys,os,json,time,fcntl,hashlib,calendar,pickle,datetime as dt,threading
from bisect import bisect_right
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd,requests
HERE='/work/mm/poly'; sys.path.insert(0,'/work/mm'); import lib
# ---------------------------------------------------------------- settings of the rule (frozen)
PLO,PHI=.97,.995          # last price at which No was bought
DMIN,DMAX=14,60           # days to the scheduled end
HOUR=14                   # daily decision, UTC
FRESH=48*3600             # the last No purchase may be at most 48 h old
WAIT=24*3600              # an order stays 24 h
MINORDERS,MINUSD=3,300.   # at least 3 orders of >=100 dollars and 300 dollars traded before the decision
MINORDER=100              # only taker orders of at least 100 dollars are looked at
MAXSAME=1                 # markets of the same event with the same end date that are listed at the decision (1 = only this one)
STAKE=.03                 # share of the current money per bet
SEAL=1782864000           # 2026-07-01: a run that ends before this day never asks for or uses anything settled on or after it
CATS={'geo','politics','culture','tech','other'}
RATE=dict(geo=0.,politics=.01,culture=.01,tech=.05,other=.05)   # taker fee in force on 2026-12-30: rate*p*(1-p) per share
# ---------------------------------------------------------------- category from the tags / fee type of the market
FT=dict(sports_fees='sports',sports_fees_v2='sports',sports_fees_v3='sports',crypto_fees='crypto',crypto_fees_v2='crypto',crypto_15_min='crypto',crypto_btc_5m_15m_fees='crypto',weather_fees='weather',finance_prices_fees='finance',mentions_fees='mentions',culture_fees='culture',politics_fees='politics',politics_elections_fees='elections',economics_fees='economy',tech_fees='tech',general_fees='other',zero_fees='geo')
ES={'esports','counter-strike-2','league-of-legends','dota-2','valorant','honor-of-kings','cs2','rainbow-six-siege','call-of-duty','rocket-league','mobile-legends-bang-bang','starcraft-2','overwatch'}
def cat(m):
    t={x.get('slug') for x in (m.get('tags') or [])}; f=m.get('feeType'); q=(m.get('question') or '').lower()
    if ('up-or-down' in t or 'up or down' in q) and ('crypto' in t or 'crypto-prices' in t): return 'updown'
    if t&ES: return 'esports'
    if 'sports' in t or 'games' in t and 'crypto' not in t: return 'sports'
    if f in FT: c=FT[f]
    else: c=next((c for k,c in (('mention-markets','mentions'),('weather','weather'),('geopolitics','geo'),('elections','elections'),('politics','politics'),('crypto','crypto'),('crypto-prices','crypto'),('economy','economy'),('pop-culture','culture'),('finance','finance'),('stocks','finance'),('equities','finance'),('tech','tech'),('ai','tech'),('world','geo')) if k in t),'other')
    return 'elections' if c=='politics' and 'elections' in t else c
# ---------------------------------------------------------------- polite client: at most 3.6 requests/s in all, 1.8/s and 2 at a time to the data host, back-off on 429/5xx
GAMMA='https://gamma-api.polymarket.com'; DATA='https://data-api.polymarket.com/v2'; os.makedirs(HERE+'/cache/final',exist_ok=True); _l=threading.local(); _sem=threading.Semaphore(2); _pause=[0.]
def _slot(name,gap):
    with open(HERE+'/cache/'+name,'a+') as f:
        fcntl.flock(f,fcntl.LOCK_EX); f.seek(0); x=f.read().strip(); last=float(x) if x else 0.; now=time.time(); t=max(now,last+gap) if last<now+120 else now; f.seek(0); f.truncate(); f.write(repr(t)); f.flush(); fcntl.flock(f,fcntl.LOCK_UN)
    if t>now: time.sleep(t-now)
def get(url,params,tries=14):
    back=2.
    for k in range(tries):
        while _pause[0]>time.time(): time.sleep(min(5,_pause[0]-time.time())+.05)
        d='data-api' in url
        if d: _sem.acquire()
        try:
            _slot('rate.lock',.278); 
            if d: _slot('rate_data.lock',.55)
            if not hasattr(_l,'s'): _l.s=requests.Session(); _l.s.headers['User-Agent']='research-client/1.0'
            r=_l.s.get(url,params=params,timeout=60)
        except requests.RequestException: r=None; _l.__dict__.pop('s',None)
        finally:
            if d: _sem.release()
        if r is not None and r.status_code==200:
            try: return r.json()
            except ValueError: pass
        if r is not None and r.status_code not in (200,429,500,502,503,504,520,522,524): raise RuntimeError(f'{r.status_code} {r.text[:200]}')
        ra=r.headers.get('Retry-After','') if r is not None else ''; w=max(back,float(ra) if ra.isdigit() else 0); _pause[0]=max(_pause[0],time.time()+min(w,120)); back=min(60,back*2)
    raise RuntimeError('gave up '+url)
def ts(s):
    if not s: return None
    s=s.strip().replace(' ','T').replace('Z','+00:00')
    if s[-3:-2] in '+-' and len(s)>19 and ':' not in s[-3:]: s+=':00'
    try: d=dt.datetime.fromisoformat(s)
    except ValueError: return None
    return (d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).timestamp()
iso=lambda t: dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
# ---------------------------------------------------------------- 1. every independent Yes/No market of the five categories with that end date
SEEN=defaultdict(int)     # what the lists contained, printed at the end of the listing: a changed data format must not go unnoticed
def row(m,B):
    v=m.get('version') or 'v?'; k=v+(' closed' if m.get('closed') else ' open')
    try: r=row1(m,B)
    except (KeyError,ValueError,TypeError,IndexError): SEEN[k+', UNREADABLE']+=1; return None
    SEEN[k+(', usable' if r and r[4] else ', not used')]+=1
    if m.get('closed') and '"Yes"' in str(m.get('outcomes')) and '"No"' in str(m.get('outcomes')):
        try: ok=abs(sum(float(x) for x in json.loads(m.get('outcomePrices') or '[]'))-1)<.01
        except (ValueError,TypeError): ok=False
        if not ok: SEEN[k+', Yes/No market WITHOUT a readable result']+=1
        if not ts(m.get('closedTime')): SEEN[k+', Yes/No market without a settlement time']+=1
    return r
def row1(m,B):
    "one market -> (id, event, end day, time of listing, record or None, 1 if it is left out because it settled after the seal)"
    end=ts(m.get('endDate')); opn=ts(m.get('acceptingOrdersTimestamp') or m.get('startDate')); e=(m.get('events') or [{}])[0]; i=int(m['id']); ev=int(e.get('id') or -i)
    if not end or not opn: return None
    k=(i,ev,int(end//86400),opn); vol=float(m.get('volumeNum') or 0)
    try: oc=json.loads(m.get('outcomes') or '[]'); op=[float(x) for x in json.loads(m.get('outcomePrices') or '[]')]
    except ValueError: return (*k,None,0)
    if oc!=['Yes','No'] or len(op)!=2 or m.get('negRisk') or end-opn<DMIN*86400 or vol<300: return (*k,None,0)
    c=cat(m); clo=ts(m.get('closedTime')) if m.get('closed') else None
    if c not in CATS: return (*k,None,0)
    if B<SEAL and (not clo or clo>=SEAL): return (*k,None,1)
    return (*k,dict(id=i,cid=m['conditionId'],q=m['question'],cat=c,end=end,close=clo,no=op[1] if clo else np.nan,tick=float(m.get('orderPriceMinTickSize') or .01),vol=vol,ev=ev),0)
def listing(a,b,closed,B):
    "all pages of one five-day window; finished practice windows are kept on disk so that a second run is quick"
    out=[]; cur=None; g=f'{HERE}/cache/final/list_{a}_{b}_{DMIN}.pkl'
    if B<SEAL and os.path.exists(g): return pickle.load(open(g,'rb'))
    while True:
        p=[('closed',closed),('end_date_min',iso(a)),('end_date_max',iso(b)),('start_date_max',iso(b-DMIN*86400)),('version','v1'),('version','v2'),('limit',100),('include_tag','true')]+([('after_cursor',cur)] if cur else [])
        d=get(GAMMA+'/markets/keyset',p); out+=[x for x in (row(m,B) for m in d['markets']) if x]; cur=d.get('next_cursor')
        if not cur or not d['markets']: break
    if B<SEAL:
        with open(g+'.tmp','wb') as h: pickle.dump(out,h)
        os.replace(g+'.tmp',g)
    return out
def universe(A,B):
    W=[]; t=A
    while t<=B: W+=[(t,min(t+5*86400-1,B),c,B) for c in (('true',) if B<SEAL else ('true','false'))]; t+=5*86400
    M={}; late=n=0; Z=defaultdict(dict)                                 # Z: every market of an event with the same end day -> time of listing
    with ThreadPoolExecutor(3) as ex:
        for i,o in enumerate(ex.map(lambda w: listing(*w),W)):
            for k,ev,day,opn,r,l in o:
                Z[ev,day][k]=opn; late+=l; n+=1
                if r: M[k]=r
            if i%20==0: print(time.strftime('%H:%M:%S'),'market lists',i+1,'of',len(W),'markets',n,'usable',len(M),flush=True)
    if SEEN: print('contents of the lists read in this run:',dict(sorted(SEEN.items())),flush=True)
    if late: print('left out because settled on or after 2026-07-01:',late)
    return M,{k:sorted(v.values()) for k,v in Z.items()}
# ---------------------------------------------------------------- 2. real trades (taker orders >= 100 dollars), packed by up to 20 markets
def tapes(M):
    L=sorted(M.values(),key=lambda m:m['vol']); P=[]; cur=[]; w=0
    for m in L:
        e=m['vol']/400+2
        if cur and (len(cur)>=20 or w+e>4000): P.append(cur); cur=[]; w=0
        cur.append(m); w+=e
    if cur: P.append(cur)
    def job(b):
        "one batch; when the data host keeps refusing it, wait and ask again for smaller batches (down to one market)"
        try: return load(b,5 if len(b)>1 else 14)
        except RuntimeError as x:
            if len(b)==1 or '429' not in str(x) and 'gave up' not in str(x): raise
            print(time.strftime('%H:%M:%S'),'batch of',len(b),'markets refused, split',flush=True); h=len(b)//2; return np.concatenate([job(b[:h]),job(b[h:])])
    def load(b,tries):
        f=HERE+'/cache/final/'+hashlib.md5((','.join(x['cid'] for x in b)+f'|{MINORDER}|{all(x["close"] for x in b)}').encode()).hexdigest()+'.npz'
        if os.path.exists(f) and all(x['close'] for x in b): z=np.load(f); return z['a']
        c={x['cid']:x['id'] for x in b}; R=[]; cur=None
        for k in range(400):
            p=dict(condition=','.join(c),limit=1000,taker_only='true',filter_type='CASH',filter_amount=MINORDER)
            if cur: p['cursor']=cur
            d=get(DATA+'/trades',p,tries); R+=[(c.get(r['condition_id'],-1),r['timestamp'],r['outcome_index'],1 if r['side']=='BUY' else -1,r['price'],r['size']) for r in d['data']]; cur=d['pagination']['next_cursor']
            if not cur: break
        a=np.array(R,float).reshape(-1,6); np.savez_compressed(f[:-4]+f'.{os.getpid()}.tmp.npz',a=a); os.replace(f[:-4]+f'.{os.getpid()}.tmp.npz',f); return a
    T={}; t0=time.time()
    with ThreadPoolExecutor(2) as ex:
        for i,a in enumerate(ex.map(job,P)):
            a=a[(a[:,0]>=0)&(a[:,2]<=1)&(a[:,4]>0)&(a[:,4]<1)][::-1]; a=a[np.lexsort((a[:,1],a[:,0]))]
            for k in np.unique(a[:,0]):
                z=a[a[:,0]==k]; bn=((z[:,3]>0)&(z[:,2]==1))|((z[:,3]<0)&(z[:,2]==0))     # taker got long No (bought No or sold Yes)
                pn=np.where(z[:,2]==1,z[:,4],1-z[:,4]); T[int(k)]=(z[:,1],bn,pn,z[:,4]*z[:,5],np.where(bn,pn,1-pn)*z[:,5])     # time, side, price of No, dollars paid
            if i%50==0: print(time.strftime('%H:%M:%S'),'trades: batch',i+1,'of',len(P),flush=True)
    return T
# ---------------------------------------------------------------- 3. orders: first fill per market with the state at every daily decision
def orders(M,Z,T,now):
    O=[]
    for i,(t,bn,pn,_,usd) in T.items():
        m=M[i]; hi=min(m['end']-DMIN*86400,m['close'] or now); lo=max(m['end']-DMAX*86400,t[0]); D=np.floor((lo-HOUR*3600)/86400)*86400+HOUR*3600
        if D<lo: D+=86400
        cu=np.cumsum(usd)
        while D<hi:
            q=np.searchsorted(t,D,side='right')                       # trades known at the decision
            tl=(m['end']-D)/86400
            if q>=MINORDERS and cu[q-1]>=MINUSD and DMIN<=tl<DMAX and bisect_right(Z[m['ev'],int(m['end']//86400)],D)<=MAXSAME:
                k=np.flatnonzero(bn[:q])
                if len(k) and D-t[k[-1]]<=FRESH and PLO<=pn[k[-1]]<PHI:
                    L=pn[k[-1]]+m['tick']; z=np.searchsorted(t,D+WAIT,side='right'); f=None
                    if L<1:
                        for r in range(q,z):
                            if bn[r] and pn[r]<=L+1e-9: f=(t[r],L); break         # a buyer got No at our limit or cheaper: filled, we pay the limit
                            if not bn[r] and pn[r]<L-1e-9: f=(t[r],L); break      # somebody sold No below our limit: filled at the limit
                        O.append((D,m['ev'],-cu[q-1],i,L,*(f or (np.nan,np.nan))))
            D+=86400
    return sorted(O)
# ---------------------------------------------------------------- 4. money: a fixed share (STAKE) of the settled money per bet, one bet per event, cash comes back one day after settlement
def book(O,M,T,A,B,now):
    cash=1.; eq=1.; op=[]; done=set(); day=None; tried=set(); R=[]
    for D,ev,_,i,L,ft,fp in O:
        if D!=day: day=D; tried=set()
        if ev in done or ev in tried: continue                        # one order per event and day: the market with the most dollars traded comes first
        tried.add(ev)
        if not ft==ft: continue                                       # not filled within 24 h
        while op and min(op)[0]<=ft: x=min(op); op.remove(x); cash+=x[1]; eq+=x[2]
        s=STAKE*eq
        if s>cash: continue
        m=M[i]; c=fp+RATE[m['cat']]*fp*(1-fp); t,bn,pn=T[i][:3]
        if m['close']: pay,tc,st=m['no'],m['close'],'settled'
        else: pay,tc,st=float(pn[-1])-.01,now,'open, valued at the last trade less 1 cent'
        done.add(ev); cash-=s; v=s*pay/c; op.append((tc+86400,v,v-s,i)); R.append(dict(market=i,event=ev,category=m['cat'],question=m['q'],decision=iso(D),filled=iso(ft),price=round(fp,4),cost=round(c,5),days_to_end=round((m['end']-ft)/86400,1),scheduled_end=iso(m['end']),settled=iso(tc),payout=pay,stake=round(s,6),pnl=round(v-s,6),final_volume=round(m['vol']),result=st))
    return pd.DataFrame(R)
def main():
    a,b=sys.argv[1:3]; A=calendar.timegm(time.strptime(a,'%Y-%m-%d')); B=calendar.timegm(time.strptime(b,'%Y-%m-%d'))+86399; now=time.time(); f=f'{HERE}/final_1_{a}_{b}'
    M,Z=universe(A,B); print('independent Yes/No markets of the five categories:',len(M),'events',len({m["ev"] for m in M.values()}),'not settled yet',sum(m['close'] is None for m in M.values()),flush=True)
    T=tapes(M); O=orders(M,Z,T,now); R=book(O,M,T,A,B,now); R.to_csv(f+'_trades.csv',index=False); print('orders placed',len(O),'bets',len(R))
    if not len(R): return
    k=np.array([ts(x)//86400 for x in R.settled],int); k0=A//86400; k1=max(B//86400,k.max()); days=np.arange(k0,k1+1).astype('datetime64[D]'); pnl=np.zeros(len(days)); np.add.at(pnl,np.maximum(k-k0,0),R.pnl.values)
    e=1+np.cumsum(pnl); ret=pnl/np.r_[1.,e[:-1]]; pd.DataFrame(dict(date=days.astype(str),ret=ret)).to_csv(f+'.csv',index=False); lib.report(ret,days,'final_1, booked at settlement')
    # the same bets valued every day at the last traded price of No (a truer picture of the risk on the way)
    j0=min(k0,int(min(ts(x) for x in R.filled)//86400)); n=k1-j0+1; v=np.ones(n); ends=(np.arange(j0,k1+1)+1)*86400.
    for x in R.itertuples():
        i0=int(ts(x.filled)//86400)-j0; i1=max(i0,int(ts(x.settled)//86400)-j0); t,bn,pn=T[x.market][:3]; q=pn[np.maximum(np.searchsorted(t,ends[i0:i1],side='right')-1,0)]; v[i0:i1]+=x.stake*(q/x.cost-1); v[i1:]+=x.pnl
    rm=v/np.r_[1.,v[:-1]]-1; dm=np.arange(j0,k1+1).astype('datetime64[D]'); pd.DataFrame(dict(date=dm.astype(str),ret=rm)).to_csv(f+'_marked.csv',index=False); lib.report(rm,dm,'final_1, valued at the last trade every day')
    r=R.payout/R.cost-1; use=(R.stake*(pd.to_datetime(R.settled)-pd.to_datetime(R.filled)).dt.total_seconds()/86400).sum()/len(days)
    print(f'bets {len(R)}, lost {100*(R.payout<.5).mean():.1f}% (the prices said {100*(1-R.price.mean()):.1f}%), net per share {100*(R.payout-R.cost).mean():+.2f}c, net per bet {100*r.mean():+.2f}%, money in use on average {100*use:.0f}%, on the money in use {100*R.pnl.sum()/max(use,1e-9)*365/len(days):.0f}% a year'); print(R.groupby('category').agg(bets=('pnl','size'),lost=('payout',lambda x:int((x<.5).sum())),pnl=('pnl','sum')).round(4).to_string())
if __name__=='__main__': main()
