exec(open('/work/mm/v_poly/vb.py').read())
import time
OUT='/work/mm/v2_check/leaks/'
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}
Mp,Zp,Tp=practice()
SETS={'practice':(Mp,Zp,Tp,NOW,30,120),'seen30-60':(*S['T2'],30,60),'T2':(*S['T2'],60,120),'T1':(*S['T1'],30,120),'T1b':(*S['T1b'],30,120)}
def run(tag,add=0.,Z=None,same=1,fn=None):
    M,Z0,T,now,a,b=SETS[tag]; return (fn or bets)(M,Z if Z is not None else Z0,T,.9,.985,a,b,same=same,now=now,add=add)
def s(W):
    if not len(W): return 'n 0'
    x=(W.pay-W.c).values; e=x.std(ddof=1)/math.sqrt(len(x)) if len(x)>1 else float('nan')
    return f'n {len(W):4d} lost {int((W.pay<.5).sum()):3d} half {int(((W.pay>=.5)&(W.pay<.6)).sum())} implied {(1-W.p).sum():5.1f} per share {100*x.mean():+.2f}+-{100*e:.2f}c held {((W.close-W.ft)/86400).mean():.0f}d'
