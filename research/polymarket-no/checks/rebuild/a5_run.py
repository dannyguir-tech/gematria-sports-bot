# step 1e: put the pieces together and run the rule on my own population
import sys,json,time,pickle,collections,csv,random
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import ts,iso
from mycat import cat
from a4_rule import *
from a3_trades import conv
def build(C,E,raw):
    "C raw candidate markets, E events with all markets -> engine inputs"
    sibl=collections.defaultdict(list); full={}
    for e in E.values():
        for m in e['markets']:
            en=ts(m['endDate'])
            if en is None: continue
            full[m['id']]=m; sibl[(e['id'],int(en)//DAY)].append((listed(m),m['id']))
    X={}
    for i,m in C.items():
        ev=m['events'][0]['id']; en=ts(m['endDate']); cl=ts(m.get('closedTime')) if m.get('closed') else None
        X[i]=dict(id=i,cid=m['conditionId'],q=m['question'],cat=cat(m),end=en,listed=listed(m),close=cl,no=payout_no(m),tick=float(m['orderPriceMinTickSize'] or .01),ev=ev,closed=m.get('closed'),uma=m.get('umaResolutionStatus'),op=m['outcomePrices'])
        if i not in {b for a,b in sibl[(ev,int(en)//DAY)]}: sibl[(ev,int(en)//DAY)].append((listed(m),i))
    T={i:conv(raw.get(m['cid'],[])) for i,m in X.items()}
    return X,sibl,T
if __name__=='__main__':
    C,E=pickle.load(open(R+'a2_events.pkl','rb')); raw=pickle.load(open(R+'a3_trades.pkl','rb')); X,sibl,T=build(C,E,raw)
    print('markets',len(X),'with trades',sum(bool(v) for v in T.values()),'closed without clean payout',[(i,m['q'][:50],m['op'],m['uma']) for i,m in X.items() if m['closed'] and m['no'] is None][:10])
    s=collections.Counter(); W=engine(X,sibl,T,now=ts('2026-12-31T00:00:00Z'),stats=s); print(dict(s)); print(line(W,'my rebuild, ends 2026-08-15..10-31:'))
    for c in sorted({w['cat'] for w in W}): print('  ',line([w for w in W if w['cat']==c],c))
    pickle.dump(dict(W=W,X=X,sibl=dict(sibl),T=T),open(R+'a5_mine.pkl','wb'))
    with open(R+'a5_mine.csv','w') as f:
        k=csv.writer(f); k.writerow(['id','event','category','question','scheduled_end','order_placed','filled','last_no_price','limit','fee','payout_no','settled','gain_per_share'])
        for w in W: k.writerow([w['id'],w['ev'],w['cat'],w['q'],iso(w['end']),iso(w['t']),iso(w['tf']),w['p'],w['c'],round(w['fee'],5),w['no'],iso(w['close']) if w['close'] else '',round(w['gain'],4)])
