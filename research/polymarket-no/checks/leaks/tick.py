"tick size is read as stored TODAY (0.001 once a price has been above .96 / below .04): what if the tick at the decision was 0.01"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
import collections
for t in SETS:
    M=SETS[t][0]; W=run(t); print(t,'tick of the bets',collections.Counter(M[i]['tick'] for i in W.market).most_common(),'all markets',collections.Counter(m['tick'] for m in M.values()).most_common(4),'| signal price not on a 0.01 grid',int((abs((W.p-W.market.map(lambda i:M[i]['tick']))*100-((W.p-W.market.map(lambda i:M[i]['tick']))*100).round())>1e-6).sum()))
def seen(i,m,p0,q,pn):
    "tick as visible in the tape: 0.001 when one of the last 50 prints is a clean multiple of .001 that is not a multiple of .01, or price beyond .96"
    x=pn[max(0,q-50):q]*1000; c=np.abs(x-np.round(x))<1e-6; f=c&(np.round(x)%10!=0)
    return .001 if (f.any() or p0>=.96) and m['tick']<.01 else max(m['tick'],.01)
def rule96(i,m,p0,q,pn): return .001 if p0>=.96 else .01
row('base: tick as stored today')
row('tick .01 below 96 cents, .001 from 96 cents on',tickf=rule96)
row('tick .01 always',tickf=lambda *a:.01)
row('tick .001 always',tickf=lambda *a:.001)
row('tick seen in the last 50 prints',tickf=seen)
row('tick .01 below 96 cents and limit rounded up to the grid',tickf=rule96,roundup=True)
row('tick .01 below 96 cents, limit rounded up, 2 later prints',tickf=rule96,roundup=True,need=2)
