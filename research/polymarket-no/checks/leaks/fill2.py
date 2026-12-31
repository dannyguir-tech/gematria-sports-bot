"(f) does the need for a later print select good bets? every first signal filled at the limit, unfilled ones, first day only"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
SETS['G0']=(*pickle.load(open(OUT+'set_G0.pkl','rb')),30,120)
for t in SETS:
    M,Z,T,now,a,b=SETS[t]; O=orders2(M,Z,T,now,a=a,b=b); W=alle(O,M,T,now); print('==',t,'orders',len(O),'filled within 24 h',sum(o[5]==o[5] for o in O),f'({100*np.mean([o[5]==o[5] for o in O]):.0f}%)  claimed',s(W))
    O2=[(D,ev,c,i,L,D+3600,L) if ft!=ft else (D,ev,c,i,L,ft,fp) for D,ev,c,i,L,ft,fp in O]; V1=alle(O2,M,T,now); print('   every first signal counted as filled at the limit ',s(V1)); O3=[(D,ev,c,i,L,D+3600,min(L+.01,.9999)) if ft!=ft else (D,ev,c,i,L,ft,fp) for D,ev,c,i,L,ft,fp in O]; print('   same, unfilled ones bought 1 cent higher          ',s(alle(O3,M,T,now)))
    f=set(W.ev); un=V1[~V1.ev.isin(f)]; print('   events with a signal that never filled            ',s(un))
    fd={}; [fd.setdefault(o[1],o[0]) for o in O]; O4=[o for o in O if o[0]==fd[o[1]]]; print('   only the order of the first signal day            ',s(alle(O4,M,T,now)),flush=True)
