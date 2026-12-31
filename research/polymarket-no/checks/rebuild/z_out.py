import sys,pickle,csv,numpy as np
R='/work/mm/v2_check/rebuild/'; V='/work/mm/v_poly/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import iso
mine=pickle.load(open(R+'a5_mine.pkl','rb')); M,Z,T,now=pickle.load(open(V+'set_T2.pkl','rb')); same=dif=0; ex=[]
for i,t in mine['T'].items():
    if int(i) in T:
        a=T[int(i)]; ok=len(a[0])==len(t) and abs(a[0].sum()-sum(x[0] for x in t))<1 and abs(a[2].sum()-sum(x[2] for x in t))<1e-3 and int(a[1].sum())==sum(x[1] for x in t)
        same+=ok; dif+=not ok
        if not ok: ex.append((i,len(a[0]),len(t),M[int(i)]['close']))
print('order lists of my window: identical markets',same,'different',dif,ex[:5]); S={'practice':pickle.load(open(V+'practice.pkl','rb'))}
for t in ('T1','T1b','T2'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))
MK,EV,TR=pickle.load(open(R+'c3_fresh.pkl','rb')); need=pickle.load(open(R+'c2_pick.pkl','rb'))['need']; s=d=0; o=[]
for (k,i),v in need.items():
    a=S[k][2].get(i); n=len(TR[MK[str(i)]['conditionId']]); m=0 if a is None else len(a[0]); s+=n==m; d+=n!=m
    if n!=m: o.append((k,i,m,n,MK[str(i)]['closed']))
print('re-read markets: same number of orders',s,'different',d,o[:8])
res,X,T_,_=pickle.load(open(R+'c4_res.pkl','rb'))
with open(R+'reread_118_bets.csv','w') as f:
    w=csv.writer(f); w.writerow(['why','set','id','category','question','scheduled_end','order_placed','filled','limit','claimed_payout','server_prices_yes_no','server_status','server_settled','same_as_claimed'])
    for r in res: w.writerow([r['why'],r['set'],r['id'],r['cat'],r['q'],r['endDate'],iso(r['D']),iso(r['ft']),round(r['limit'],4),r['pay'],r['op'],r['uma'],r['closedTime'],'yes' if not r['problems'] else '; '.join(r['problems'])])
W=pickle.load(open(R+'g4_bets.pkl','rb'))
with open(R+'june_gap_bets.csv','w') as f:
    k=csv.writer(f); k.writerow(['id','event','category','question','scheduled_end','order_placed','filled','last_no_price','limit','fee','payout_no','settled','gain_per_share'])
    for w in W: k.writerow([w['id'],w['ev'],w['cat'],w['q'],iso(w['end']),iso(w['t']),iso(w['tf']),w['p'],w['c'],round(w['fee'],5),w['no'],iso(w['close']) if w['close'] else '',round(w['gain'],4)])
my=mine['W']; print('my window lost:',[(w['id'],w['q'][:70],iso(w['tf'])[:10],w['c']) for w in my if w['no']==0],'open:',[(w['id'],w['q'][:60],round(w['val'],4)) for w in my if w['no'] is None])
