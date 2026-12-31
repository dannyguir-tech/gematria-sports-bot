"side readings fixed before the sealed run: every qualifying bet (also when the money was in use), 0.5c / 1c worse. Rebuilds the market facts of the unseen months from ids (the frozen script did not keep its lists)."
import sys,glob,os,json,time,runpy,pickle
P='/work/mm/poly/'; V='/work/mm/v_poly/'
sys.argv=['final_1.py']; g=runpy.run_path(P+'final_1.py',run_name='lib'); np=g['np']; pd=g['pd']; get=g['get']; row1=g['row1']; G=g['GAMMA']
import calendar
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
A=calendar.timegm((2026,7,1,0,0,0)); B=calendar.timegm((2026,12,15,0,0,0))+86399
F=[f for f in glob.glob(P+'cache/final/*.npz') if os.path.getmtime(f)>=calendar.timegm((2026,12,31,1,21,30))]; print('trade files of the sealed run',len(F))
R=np.concatenate([np.load(f)['a'] for f in F]); ids=sorted({int(x) for x in np.unique(R[:,0]) if x>=0}); print('markets with an order of 100 dollars or more',len(ids))
f=V+'side_markets.pkl'
if os.path.exists(f): MK,EV=pickle.load(open(f,'rb'))
else:
    MK={}
    def one(b):
        o=[]
        for c in ('true','false'):
            d=get(G+'/markets',[('id',i) for i in b]+[('closed',c),('limit',100),('include_tag','true')]); o+=d if isinstance(d,list) else d.get('markets',d.get('data',[]))
        return o
    with ThreadPoolExecutor(3) as ex:
        for o in ex.map(one,[ids[i:i+50] for i in range(0,len(ids),50)]):
            for m in o: MK[int(m['id'])]=m
    print('facts read for',len(MK),flush=True)
    ev=sorted({int((m.get('events') or [{}])[0].get('id') or 0) for m in MK.values()}-{0}); EV={}
    def two(b):
        o=[]
        for c in ('true','false'):
            d=get(G+'/events',[('id',i) for i in b]+[('closed',c),('limit',100)]); o+=d if isinstance(d,list) else d.get('events',d.get('data',[]))
        return o
    with ThreadPoolExecutor(3) as ex:
        for o in ex.map(two,[ev[i:i+10] for i in range(0,len(ev),10)]):
            for e in o: EV[int(e['id'])]=[(int(x['id']),x.get('endDate'),x.get('acceptingOrdersTimestamp') or x.get('startDate')) for x in e.get('markets') or []]
    pickle.dump((MK,EV),open(f,'wb'))
print('markets',len(MK),'events',len(EV),flush=True)
