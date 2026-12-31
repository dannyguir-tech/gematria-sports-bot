# how much of the pot's 11% is luck of which bets were skipped when the cash was used up; real price step; June 16-30 gap added
import sys,pickle,random,time,os
R='/work/mm/v2_check/rebuild/'; sys.path.insert(0,R)
exec(open(R+'e2_tickeffect.py').read().split("if __name__=='__main__':")[0])
from b1_pot import pot,summary
import json
def merged(gap=False):
    S=[practice()+(NOW,)]+[pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T2','T1','T1b')]; M={};Z=collections.defaultdict(set);T={}
    for m,z,t,_ in S: M.update(m); T.update(t); [Z[k].update(v) for k,v in z.items()]
    now=S[-1][3]
    if gap:
        Mg,Zg,Tg=pickle.load(open(R+'g4_sets.pkl','rb')); M.update(Mg); T.update(Tg); [Z[k].update(v) for k,v in Zg.items()]
    return M,{k:sorted(v) for k,v in Z.items()},T,now
def aslist(W,M): return [dict(id=int(x.market),tf=x.ft,c=x.p,fee=x.c-x.p,no=(M[x.market]['no'] if M[x.market]['close'] else None),close=M[x.market]['close'],val=x.pay,ev=x.ev) for x in W.itertuples()]
def tl(T,ids): return {i:list(zip(T[i][0].tolist(),T[i][1].tolist(),T[i][2].tolist())) for i in ids}
A=ts('2024-01-01T00:00:00Z'); B=ts('2026-12-31T01:45:00Z')
def show(name,L,TT,**kw):
    c,n,s=pot(L,TT,A,B,**kw); u=summary(c); tk=None; print(f"{name}: bets {n} skipped {s} | total {100*u['total']:.1f}% per year {100*u['per_year']:.1f}% worst fall {100*u['worst']:.1f}% free cash {100*u['avg_cash']:.0f}% | {u['halves']}",flush=True); return u
def many(name,L,TT,runs=120,drop=.1,**kw):
    y=[];w=[];h=[]
    for k in range(runs):
        r=random.Random(k); c,n,s=pot([b for b in L if r.random()>drop],TT,A,B,**kw); u=summary(c); y.append(100*u['per_year']); w.append(100*u['worst']); h.append(u['halves'])
    print(f"   {name}, {runs} runs with {drop:.0%} of the bets missed at random: per year median {np.median(y):.1f}% (5-95%: {np.percentile(y,5):.1f}..{np.percentile(y,95):.1f}), worst fall median {np.median(w):.1f}% (5-95%: {np.percentile(w,5):.1f}..{np.percentile(w,95):.1f})",flush=True)
if __name__=='__main__':
    gap=len(sys.argv)>1 and sys.argv[1]=='gap'; M,Z,T,now=merged(gap); print('gap added' if gap else 'claimed data only')
    for tick,off in (('final',1),('rule',1)):
        W=eng(M,Z,T,now,30,120,tick,off); L=aslist(W,M); TT=tl(T,{b['id'] for b in L}); print(tick,ln(W)); W.to_pickle(R+f"b4_{'gap_' if gap else ''}{tick}.pkl")
        show(f'{tick} step, 1% a bet',L,TT); show(f'{tick} step, 0.5% a bet',L,TT,frac=.005)
        t0=time.time(); many(f'{tick} step 1%',L,TT); print(round(time.time()-t0),'s')
