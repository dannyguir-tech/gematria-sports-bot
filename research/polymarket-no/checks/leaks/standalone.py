"(b) stand-alone filter: dropped, by event regardless of end date, end date within +-1/3 days, siblings counted even if listed later"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import collections
def zvar(Z,mode):
    E=collections.defaultdict(list)
    for (e,d),v in Z.items(): E[e].append((d,v))
    o={}
    for (e,d),v in Z.items():
        if mode=='event': o[e,d]=sorted(sum((x for _,x in E[e]),[]))
        elif mode=='day1': o[e,d]=sorted(sum((x for q,x in E[e] if abs(q-d)<=1),[]))
        elif mode=='day3': o[e,d]=sorted(sum((x for q,x in E[e] if abs(q-d)<=3),[]))
        elif mode=='ever': o[e,d]=[0]*len(v)       # siblings with the same end day counted from the start, also when listed later (that is look-ahead, only a test)
        elif mode=='everevent': o[e,d]=[0]*len(sum((x for _,x in E[e]),[]))
    return o
for t in SETS:
    Z=SETS[t][1]; print('==',t); print('   as claimed                                       ',s(run(t))); print('   no stand-alone filter                            ',s(run(t,same=10**6)))
    for sm in (2,3,5): print(f'   up to {sm} with the same end day                     ',s(run(t,same=sm)))
    W=run(t,same=10**6); W1=run(t); z=W[~W.ev.isin(W1.ev)]; print('   events that only come in without the filter      ',s(z))
    for mode,nm in (('day1','only one with the end within +-1 day'),('day3','only one with the end within +-3 days'),('event','only one listed in the event, any end date'),('ever','no sibling with the same end day, also none listed later'),('everevent','no sibling at all in the event, also none listed later')): print(f'   {nm:55s}',s(run(t,Z=zvar(Z,mode))),flush=True)
