"every open and recently closed market (volume 300+) with a scheduled end that can matter for decisions Dec 17 .. now (end = Jan 16 .. Apr 30 2027); raw records kept"
import sys,json,time,pickle
sys.path.insert(0,'/work/mm/v2_check')
from client import get,ts,iso,GAMMA,DATA,CLOB
from concurrent.futures import ThreadPoolExecutor
now=time.time(); D0=1797084000 # 2026-12-12 14:00
import calendar
A=calendar.timegm((2027,1,11,0,0,0)); B=int(now+121*86400)
W=[]; t=A
while t<=B: W+=[(t,min(t+5*86400-1,B),c) for c in ('false','true')]; t+=5*86400
def lst(w):
    a,b,c=w; cur=None; o=[]
    while True:
        p=[('closed',c),('end_date_min',iso(a)),('end_date_max',iso(b)),('start_date_max',iso(now)),('volume_num_min',300),('version','v1'),('version','v2'),('limit',100),('include_tag','true')]+([('after_cursor',cur)] if cur else [])
        d=get(GAMMA+'/markets/keyset',p); o+=d['markets']; cur=d.get('next_cursor')
        if not cur or not d['markets']: return o
R=[]
with ThreadPoolExecutor(3) as ex:
    for i,o in enumerate(ex.map(lst,W)):
        R+=o
        if i%6==0: print(time.strftime('%H:%M:%S'),i+1,'of',len(W),len(R),flush=True)
pickle.dump((now,R),open('raw_list.pkl','wb')); print('done',len(R),flush=True)
