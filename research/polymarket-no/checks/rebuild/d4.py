import sys,pickle,json
R='/work/mm/v2_check/rebuild/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from client import ts,iso
from c1_reread import markets
ids=[909320,1122325,1538069,1538078,1538079,919772,1515775,1515806,1515807,1116645]; F=markets([str(i) for i in ids])
for i,m in F.items(): print(i,m['question'][:55],'listed',m['acceptingOrdersTimestamp'],'startDate',m['startDate'],'end',m['endDate'],'days ahead',round((ts(m['endDate'])-ts(m['acceptingOrdersTimestamp'] or m['startDate']))/86400,1))
rows=pickle.load(open(R+'c2_pick.pkl','rb'))['rows']; print('claimed bets on markets the server calls Crude Oil:',[(r['id'],r['q'][:60],r['cat']) for r in rows if 'Crude' in r['q']])
import re,collections
w=[r for r in rows if r['set'] in('practice','T1b','T1','T2_60_120','T2_30_60')]
print('bets on finance-like questions in the claimed sets:',sum(bool(re.search(r'\bhit\b.*\$|stock|share price|close above|market cap|Fed |rate cut|recession|inflation|bitcoin|ethereum|\bBTC\b',r['q'],re.I)) for r in w))
