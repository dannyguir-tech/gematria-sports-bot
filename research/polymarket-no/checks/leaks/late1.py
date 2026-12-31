exec(open('/work/mm/v2_check/leaks/base.py').read())
import collections
L=[];n=0;c=collections.Counter()
for f in glob.glob(P+'cache/final/list_*_14.pkl'):
    a=int(f.split('list_')[1].split('_')[0])
    for i,ev,day,opn,r,l in pickle.load(open(f,'rb')):
        n+=1
        if l: L.append((i,ev,day,opn)); c[time.strftime('%Y-%m',time.gmtime(day*86400))]+=1
print('rows in lists',n,'left out because settled on or after 2026-07-01 (or no settlement time)',len(L)); print(sorted(c.items()))
pickle.dump(L,open(OUT+'late_ids.pkl','wb')); 
D=collections.Counter(); 
M=SETS['practice'][0]; print('practice closed: payout values',collections.Counter(round(m['no'],2) if 0.02<m['no']<.98 else ('~1' if m['no']>=.98 else '~0') for m in M.values()).most_common(12))
d=np.array([(m['close']-m['end'])/86400 for m in M.values()]); print('settled after the end by days: >3',(d>3).sum(),'>7',(d>7).sum(),'>14',(d>14).sum(),'>30',(d>30).sum(),'of',len(d))
W=run('practice'); w=(W.close-W.end)/86400; 
for a,b,nm in ((-999,-1,'settled 1+ day before the end'),(-1,3,'settled within -1..3 days'),(3,14,'3-14 days later'),(14,999,'14+ days later')): z=W[(w>=a)&(w<b)]; print('  ',nm,s(z))
for t in SETS: 
    W=run(t); M=SETS[t][0]; v=W.pay; print(t,'payouts not 0/1:',W[(v>.02)&(v<.97)][['q','p','pay']].values.tolist()[:6])
