"is the stored payout in line with the last trades"
exec(open('/work/mm/v2_check/leaks/base.py').read())
for t in SETS:
    M,Z,T,now,a,b=SETS[t]; W=run(t); bad=[]; n=0
    for r in W.itertuples():
        m=M[r.market]
        if not m['close']: continue
        n+=1; tt,bn,pn=T[r.market][:3]; q=np.searchsorted(tt,m['close'],side='right'); l=pn[:q][-1]
        if abs(l-m['no'])>.3: bad.append((m['q'][:70],round(l,3),m['no'],time.strftime('%F',time.gmtime(m['close'])),round((m['close']-tt[:q][-1])/3600,1)))
    al=0;ba=0
    for i,m in M.items():
        if m['close'] and i in T:
            al+=1; ba+=abs(T[i][2][-1]-m['no'])>.3
    print(t,'settled bets',n,'payout far from the last trade (30c+)',len(bad),'| all markets',al,'far',ba); [print('     ',x) for x in bad[:20]]
