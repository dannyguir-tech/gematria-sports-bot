"""r2.py <from> <to> <tag>   second version of the Polymarket "No" rule, frozen 2026-12-31 01:33 UTC. Range = scheduled end dates.
Rule: stand-alone Yes/No questions (geopolitics, politics, culture, tech, other; not part of a multi-candidate event; the only market of its event with that end date), listed 14+ days before the end;
buy No when the last purchase of No (orders of 100 dollars or more, at most 48 h old, at least 3 such orders and 300 dollars so far) was at 0.90 to 0.985, 30 to 120 days before the scheduled end;
limit = that price + 1 tick, 24 h, one bet per event, hold to settlement, 1% of the money per bet, taker fee always paid. Everything else as in the frozen final_1.py, whose functions are used unchanged.
The market lists are read with volume_num_min=300 (smaller markets can never qualify); the other markets of the same event are read from the event itself (this gave the same 134 bets as final_1.py)."""
exec(open('/work/mm/v_poly/vb.py').read())
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
LO,HI,DA,DB,STAKE2=.90,.985,30,120,.01
def load(a,b,tag):
    f=V+f'set_{tag}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    get=runpy.run_path(P+'final_1.py',run_name='lib')['get']; G['get']=get; g['tapes'].__globals__['get']=get
    A=calendar.timegm(time.strptime(a,'%Y-%m-%d')); B=calendar.timegm(time.strptime(b,'%Y-%m-%d'))+86399; MK={}
    W=[]; t=A
    while t<=B: W+=[(t,min(t+5*86400-1,B),c) for c in ('true','false')]; t+=5*86400
    def lst(w):
        a_,b_,c=w; cur=None; o=[]
        while True:
            p=[('closed',c),('end_date_min',g['iso'](a_)),('end_date_max',g['iso'](b_)),('start_date_max',g['iso'](b_-14*86400)),('volume_num_min',300),('version','v1'),('version','v2'),('limit',100),('include_tag','true')]+([('after_cursor',cur)] if cur else [])
            d=get(g['GAMMA']+'/markets/keyset',p); o+=d['markets']; cur=d.get('next_cursor')
            if not cur or not d['markets']: return o
    n=0; bad=0; M={}
    with ThreadPoolExecutor(3) as ex:
        for i,o in enumerate(ex.map(lst,W)):
            for m in o:
                n+=1
                try: r=g['row1'](m,max(B,G['SEAL']+1))
                except (KeyError,ValueError,TypeError,IndexError): bad+=1; continue
                if r and r[4]: M[r[4]['id']]=r[4]
            if i%10==0: print(time.strftime('%H:%M:%S'),'list',i+1,'of',len(W),'read',n,'usable',len(M),flush=True)
    print('markets read',n,'unreadable',bad,'usable',len(M),'events',len({m['ev'] for m in M.values()}),flush=True)
    ev=sorted({m['ev'] for m in M.values() if m['ev']>0}); Z=defaultdict(dict)
    def two(x):
        o=[]
        for c in ('true','false'):
            d=get(g['GAMMA']+'/events',[('id',i) for i in x]+[('closed',c),('limit',100)]); o+=d if isinstance(d,list) else d.get('events',d.get('data',[]))
        return o
    with ThreadPoolExecutor(3) as ex:
        for o in ex.map(two,[ev[i:i+10] for i in range(0,len(ev),10)]):
            for e in o:
                for x in e.get('markets') or []:
                    en,op=ts(x.get('endDate')),ts(x.get('acceptingOrdersTimestamp') or x.get('startDate'))
                    if en and op: Z[int(e['id']),int(en//86400)][int(x['id'])]=op
    for m in M.values(): Z[m['ev'],int(m['end']//86400)].setdefault(m['id'],0)
    Z={k:sorted(v.values()) for k,v in Z.items()}; print('events read, now trades',flush=True); T=g['tapes'](M); now=time.time(); pickle.dump((M,Z,T,now),open(f,'wb'),protocol=4); return M,Z,T,now
def readout(M,Z,T,now,tag,a=DA,b=DB,lo=LO,hi=HI,quiet=False):
    W=bets(M,Z,T,lo,hi,a,b,now=now)
    if quiet: return W
    n=len(W); x=(W.pay-W.c).values; op=~W.market.map(lambda i: bool(M[i]['close'])); e=x.std(ddof=1)/math.sqrt(n)
    print(f'{tag}: No {lo}-{hi}, {a}-{b} days: bets {n}, lost {int((W.pay<.5).sum())}, prices implied {(1-W.p).sum():.1f}, per share {100*x.mean():+.2f}c, 95% range {100*(x.mean()-1.96*e):+.2f} to {100*(x.mean()+1.96*e):+.2f}, per bet {100*(W.pay/W.c-1).mean():+.2f}%, held {((W.close-W.ft)/86400).mean():.0f} days, not settled yet {int(op.sum())}'); return W
