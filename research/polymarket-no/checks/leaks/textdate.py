"(a) only questions with a date in the text, the text date (midnight New York) as the scheduled end; whole rule run again on ALL markets, not only on the bets"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import re,datetime as dt
src=open(V+'clean.py').read(); a=src.index('MO={'); b=src.index('opn={}'); exec(src[a:b])
def f(tag,mode):
    M,Z,T,now,a,b=SETS[tag]; lab={}
    M2={};Z2={}
    import collections; W0=collections.defaultdict(list)
    for i,m in M.items():
        k=(m['ev'],int(m['end']//86400)); z=Z.get(k,[]); op=min([x for x in z if x>0] or [T[i][0][0] if i in T else m['end']-100*86400]); q=qdate(m['q'],op)
        if q is None: continue
        e=q+86400+5*3600-60; M2[i]=dict(m,end=e if mode!='same' else m['end']); lab[i]=(m['end']-e)/86400
        k2=(m['ev'],int(M2[i]['end']//86400)); W0[k2]+=[(k,z)]
    for k2,L in W0.items():
        d=dict(L); Z2[k2]=sorted(sum(d.values(),[]))
    T2={i:T[i] for i in T if i in M2}
    W=bets(M2,Z2,T2,.9,.985,a,b,now=now); W['moved']=W.market.map(lab); return W,len(M2),len(M),lab
for t in SETS:
    W,n2,n,lab=f(t,'same'); print(f'{t:10s} markets with a date in the text {n2} of {n}; stored end more than 2 days off the text date: {sum(abs(x)>2 for x in lab.values())}'); print('    only those, stored end    ',s(W)); W,_,_,_=f(t,'text'); print('    text date used as the end ',s(W)); w=W[W.moved.abs()<=2]; print('      of these end agrees     ',s(w)); print('      end differs > 2 days    ',s(W[W.moved.abs()>2]),flush=True)
