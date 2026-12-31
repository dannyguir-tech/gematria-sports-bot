"whole practice population (scheduled end 2024-01-01..2026-06-15) from the downloads of the frozen script; no request is sent"
import sys,glob,os,pickle,runpy,calendar,time
P='/work/mm/poly/'; V='/work/mm/v_poly/'
sys.argv=['final_1.py']; g=runpy.run_path(P+'final_1.py',run_name='lib'); G=g['orders'].__globals__; np=g['np']; pd=g['pd']
def noget(*a,**k): raise RuntimeError('a request would be needed: '+str(a)[:200])
G['get']=noget
A=calendar.timegm((2024,1,1,0,0,0)); B=calendar.timegm((2026,6,15,0,0,0))+86399
t0=time.time(); M,Z=g['universe'](A,B); print('markets',len(M),round(time.time()-t0),'s',flush=True); T=g['tapes'](M); print('with trades',len(T),round(time.time()-t0),'s')
pickle.dump((M,Z,T),open(V+'practice.pkl','wb'),protocol=4)
