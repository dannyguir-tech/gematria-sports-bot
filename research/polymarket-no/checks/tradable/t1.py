import sys,time
sys.path.insert(0,'/work/mm/v2_check')
from client import CLOB,_slot
import requests
_slot('rate.lock',.278); t=time.time()
try:
    r=requests.get(CLOB+'/book',params=dict(token_id='113732820231608904682346496304917888352004831436510840986547065248348999143469'),timeout=15,headers={'User-Agent':'research-client/1.0'}); print(r.status_code,r.text[:300],round(time.time()-t,2))
except Exception as e: print(type(e).__name__,str(e)[:500],round(time.time()-t,2))
