"(d) questions that never entered practice: settled after 2026-07-01, still open today, archived"
exec(open('/work/mm/v2_check/leaks/base.py').read())
sys.path.insert(0,'/work/mm/v2_check'); import client; from client import get,GAMMA; import collections,json
os.makedirs(OUT+'cache/final',exist_ok=True); G['HERE']=OUT[:-1]; g['tapes'].__globals__['HERE']=OUT[:-1]; G['get']=client.get; g['tapes'].__globals__['get']=client.get
def ks(**k):
    o=[];cur=None
    while True:
        p=[(a,b) for a,b in k.items()]+[('version','v1'),('version','v2'),('limit',100),('include_tag','true')]+([('after_cursor',cur)] if cur else [])
        d=get(GAMMA+'/markets/keyset',p); o+=d['markets']; cur=d.get('next_cursor')
        if not cur or not d['markets']: return o
L=[x[0] for x in pickle.load(open(OUT+'late_ids.pkl','rb'))]; r1=[]
for c in ('true','false'): d=get(GAMMA+'/markets',[('id',i) for i in L]+[('closed',c),('limit',100),('include_tag','true')]); r1+=d if isinstance(d,list) else d.get('markets',d.get('data',[]))
print('late ones read',len(r1),flush=True)
r2=ks(closed='false',end_date_min='2024-01-01T00:00:00Z',end_date_max='2026-06-15T23:59:59Z',volume_num_min=300); print('still open today with a scheduled end 2024-01-01..2026-06-15, volume 300+:',len(r2),flush=True)
r3=[];r4=[]
try:
    r3=ks(closed='true',archived='true',end_date_min='2024-01-01T00:00:00Z',end_date_max='2024-03-31T23:59:59Z',volume_num_min=300); print('archived=true, closed, Q1 2024:',len(r3),collections.Counter(m.get('archived') for m in r3),flush=True)
    r4=ks(closed='false',archived='true',end_date_min='2024-01-01T00:00:00Z',end_date_max='2026-12-31T23:59:59Z',volume_num_min=300); print('archived=true, not closed, 2024-2026:',len(r4),collections.Counter(m.get('archived') for m in r4),flush=True)
except RuntimeError as e: print('archived question refused',e)
pickle.dump((r1,r2,r3,r4),open(OUT+'missing_raw.pkl','wb'))
M={};Z=collections.defaultdict(dict)
for m in r1+r2+r4:
    r=g['row1'](m,G['SEAL']+1)
    if r:
        Z[r[1],r[2]][r[0]]=r[3]
        if r[4]: M[r[0]]=r[4]
M={i:m for i,m in M.items() if m['end']<calendar.timegm((2026,6,16,0,0,0))}
Z={k:sorted(set(v.values())|set(Zp.get(k,[]))) for k,v in Z.items()}
print('usable for the rule (five categories, stand-alone or not)',len(M),collections.Counter(m['cat'] for m in M.values()),'in the practice set already',len(set(M)&set(Mp)),flush=True)
for m in M.values(): print('   ',m['id'],time.strftime('%F',time.gmtime(m['end'])),'settled',time.strftime('%F',time.gmtime(m['close'])) if m['close'] else 'OPEN','No pays',m['no'],m['cat'],m['q'][:90],'same end day listed:',len(Z.get((m['ev'],int(m['end']//86400)),[])))
T=g['tapes'](M); pickle.dump((M,Z,T),open(OUT+'missing.pkl','wb')); W=bets(M,Z,T,.9,.985,30,120); print(s(W)); print(W[['q','D','p','pay']].to_string())
