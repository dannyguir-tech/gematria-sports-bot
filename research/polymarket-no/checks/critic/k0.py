# common part: all sets, June 16-30 included, own one-per-event replay of the rule with every entry variant
exec(open('/work/mm/v_poly/vb.py').read())
import time,json,collections
C='/work/mm/v2_check/critic/'; CH='/work/mm/v2_check/'
def loadall():
    S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}; P_=practice(); S['practice']=(*P_,NOW)
    x=pickle.load(open(CH+'leaks/set_G0.pkl','rb')); S['G0']=(x[0],x[1],x[2],x[3] if len(x)>3 else NOW); return S
WIN={'practice':(30,120),'G0':(30,120),'seen':(30,60),'T2':(60,120),'T1':(30,120),'T1b':(30,120)}
def L(W,pay='pay',c='c'):
    n=len(W)
    if n==0: return 'bets 0'
    x=(W[pay]-W[c]).values; e=x.std(ddof=1)/math.sqrt(n) if n>1 else float('nan')
    return f'bets {n:4d} lost {int((W.pay<.5).sum()):3d} implied {(1-W.p).sum():5.1f} | {100*x.mean():+.2f}c +-{100*e:.2f} (95% {100*(x.mean()-1.96*e):+.2f}..{100*(x.mean()+1.96*e):+.2f})'
