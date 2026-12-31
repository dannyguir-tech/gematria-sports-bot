import sys; sys.path.insert(0,'/work/mm/v2_check/luck')
exec(open('/work/mm/v_poly/r2.py').read())
import time; from themes import fine,broad
HERE='/work/mm/v2_check/luck/'
def tab():
    A=pd.read_pickle(HERE+'bets_all.pkl'); A['x']=A.pay-A.c; A['fine']=[fine(q,e) for q,e in zip(A.q,A.ev)]; A['broad']=A.fine.map(broad); A['endm']=pd.to_datetime(A.end-6*3600,unit='s').dt.strftime('%Y-%m'); A['lost']=(A.pay<.5); A['held']=(A.close-A.ft)/86400; A['dte']=(A.end-A.ft)/86400; return A
def L(w,t=''):
    n=len(w); x=w.x.values; e=x.std(ddof=1)/math.sqrt(n) if n>1 else np.nan; return f'{t} n {n} lost {int(w.lost.sum())} implied {(1-w.p).sum():.1f} per share {100*x.mean():+.2f}c (plain 95% {100*(x.mean()-1.96*e):+.2f}..{100*(x.mean()+1.96*e):+.2f}) avg price {100*w.p.mean():.1f}'
