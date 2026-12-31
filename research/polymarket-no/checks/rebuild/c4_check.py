# step 3b: rebuild every picked bet from the fresh server data and compare with the claimed bet
import sys,json,pickle,collections
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import ts,iso
from mycat import cat
from a4_rule import *
from a3_trades import conv
d=pickle.load(open(R+'c2_pick.pkl','rb')); P=d['P']; MK,EV,TR=pickle.load(open(R+'c3_fresh.pkl','rb'))
BAD={'sports','esports','crypto','updown','finance','economy','weather','elections','mentions'}
def yn(m):
    try: return json.loads(m['outcomes'])==['Yes','No']
    except Exception: return False
X={}; sibl=collections.defaultdict(list)
for e in EV.values():
    for m in e['markets']:
        en=ts(m['endDate'])
        if en: sibl[(int(e['id']),int(en)//DAY)].append((listed(m),m['id']))
for i,m in MK.items():
    ev=int(m['events'][0]['id']); en=ts(m['endDate']); X[i]=dict(id=i,cid=m['conditionId'],q=m['question'],cat=cat(m),end=en,listed=listed(m),close=ts(m['closedTime']) if m['closed'] else None,no=payout_no(m),tick=float(m['orderPriceMinTickSize'] or .01),ev=ev,ok=yn(m) and not m.get('negRisk') and cat(m) not in BAD and en-listed(m)>=14*DAY)
    if i not in {b for a,b in sibl[(ev,int(en)//DAY)]}: sibl[(ev,int(en)//DAY)].append((listed(m),i))
T={i:conv(TR.get(m['cid'],[])) for i,m in X.items()}
rng={'practice':(ts('2024-01-01T00:00:00Z'),ts('2026-06-15T23:59:59Z')),'T1':(ts('2026-12-16T00:00:00Z'),ts('2026-12-31T23:59:59Z')),'T1b':(ts('2027-01-01T00:00:00Z'),ts('2027-01-01T23:59:59Z')),'T2_60_120':(ts('2026-07-01T00:00:00Z'),ts('2026-12-15T23:59:59Z')),'T2_30_60':(ts('2026-07-01T00:00:00Z'),ts('2026-12-15T23:59:59Z'))}
win={'T2_60_120':(60,120),'T2_30_60':(30,60)}
res=[]; tab=collections.Counter()
for p in P:
    i=str(p['id']); m=MK[i]; x=X[i]; a,b=rng[p['set']]; lo,hi=win.get(p['set'],(30,120))
    C={j:y for j,y in X.items() if y['ev']==x['ev'] and y['ok'] and a<=y['end']<=b}
    W=engine(C,sibl,T,dmin=lo,dmax=hi); w=next((w for w in W if w['id']==i),None); prob=[]
    if not x['ok']: prob.append('market not allowed: '+str((m['outcomes'],m['negRisk'],x['cat'])))
    if w is None: prob.append('no such bet; engine gives '+str([(w['id'],iso(w['t'])) for w in W]))
    else:
        for nm,u,v,tol in (('order day',w['t'],p['D'],1),('fill time',w['tf'],p['ft'],1),('limit',w['c'],p['limit'],1e-6),('cost',w['c']+w['fee'],p['cost'],1e-6)):
            if abs(u-v)>tol: prob.append(f'{nm} mine {u} claimed {v}')
        if p['close']:
            if x['no'] is None or abs(x['no']-p['pay'])>1e-9: prob.append(f"payout mine {x['no']} claimed {p['pay']}")
            if x['close'] is None or abs(x['close']-p['close'])>1: prob.append(f"settled mine {x['close']} claimed {p['close']}")
        else:
            prob+= [] if not m['closed'] else [f"now settled: pays {x['no']} at {iso(x['close'])}, claimed value {p['pay']:.3f}"]
    tab[(p['why'],'same' if not prob else 'DIFFERENT')]+=1; res.append(dict(p,problems=prob,mine=w,op=m['outcomePrices'],uma=m['umaResolutionStatus'],umas=m['umaResolutionStatuses'],closed=m['closed'],closedTime=m['closedTime'],umaEnd=m['umaEndDate'],endDate=m['endDate'],last=T[i][-1][2] if T[i] else None,lasttime=T[i][-1][0] if T[i] else None))
print(dict(tab))
for r in res:
    if r['problems']: print(r['why'],r['set'],r['id'],r['q'][:70],r['problems'])
pickle.dump((res,X,T,dict(sibl)),open(R+'c4_res.pkl','wb'))
print('\nLOST BETS')
for r in res:
    if r['why']=='lost': print(f"{r['set']:9s} {r['id']:8d} {r['cat']:8s} {r['q'][:88]:88s} end {r['endDate'][:16]} bet {iso(r['ft'])[:10]} at {r['limit']:.3f} | closed {r['closed']} {str(r['closedTime'])[:16]} prices {r['op']} {r['uma']} {r['umas']} last No {r['last']:.3f} claimed pay {r['pay']:.3f}")
print('\nclosing check of the 40 random won bets and the random practice bets')
z=[r for r in res if r['why']!='lost']; print(collections.Counter((r['why'],r['op'],r['uma']) for r in z)); print('disputed on the way:',[(r['set'],r['id'],r['q'][:70],r['umas'],r['op']) for r in z if 'disputed' in str(r['umas'])])
print('last trade of No in won bets, lowest:',sorted((round(r['last'],3),r['id'],r['q'][:60]) for r in z if r['pay']==1)[:8])
