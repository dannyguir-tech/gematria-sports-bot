"(d) settled much later than the end / open questions in the unseen sets, losers by how they were settled; (c) categories"
exec(open('/work/mm/v2_check/leaks/base.py').read())
for t in SETS:
    W=run(t); M=SETS[t][0]; op=~W.market.map(lambda i: bool(M[i]['close'])); d=(W.close-W.end)/86400; print('==',t,'open',int(op.sum())); 
    for a,b,nm in ((-999,-1,'settled 1+ day before the end'),(-1,3,'-1..3 days'),(3,14,'3-14 days later'),(14,999,'14+ days later')): z=W[(d>=a)&(d<b)&~op]; print(f'   {nm:30s}',s(z))
    print('   by category:'); print(W.groupby('cat').apply(s).to_string())
# whole market population: how many usable questions of the unseen lists have no result at all
for t in ('practice','T2','T1','T1b'):
    M=SETS[t][0]; now=SETS[t][3]; x=[m for m in M.values() if not m['close'] and m['end']<now-86400]; y=[m for m in M.values() if m['close'] and not (m['no']<.02 or m['no']>.98)]; z0=[m for m in M.values() if m['close'] and m['close']>m['end']+14*86400]; print(t,'markets',len(M),'past their end and still open',len(x),'settled neither 0 nor 1',len(y),'settled 14+ days after the end',len(z0),'of these Yes',sum(m['no']<.5 for m in z0))
    for m in (x+y)[:12]: print('      ',m['id'],m['cat'],m['q'][:80],time.strftime('%F',time.gmtime(m['end'])),'No pays',m['no'],'same event end',len(SETS[t][1].get((m['ev'],int(m['end']//86400)),[])))
