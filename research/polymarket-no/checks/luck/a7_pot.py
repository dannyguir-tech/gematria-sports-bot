exec(open('/work/mm/v2_check/luck/pot.py').read())
al=np.arange(len(W)); z=np.zeros(len(W),int); D=lambda j: np.datetime64(int(j),'D')
def dd(e): return (e/np.maximum.accumulate(np.r_[1.,e])[1:]-1).min()
fi=W.fine.values; br=W.broad.values
for stake in (.01,.02,.03):
    e,A_,T0=run(al,z,stake); yrs=len(e)/365.25; d=np.arange(T0,T0+len(e)).astype('datetime64[D]'); mo=pd.Series(e,index=pd.DatetimeIndex(d)).resample('ME').last(); mr=mo/np.r_[1.,mo.values[:-1]]-1
    y=pd.Series(e,index=pd.DatetimeIndex(d)).resample('YE').last(); yr=y/np.r_[1.,y.values[:-1]]-1; r12=pd.Series(e).pct_change(365).dropna(); nb=len(A_); acc=np.array([a[0] for a in A_])
    dep=np.zeros(len(e)); 
    for j,s,v in A_: dep[dayin[j]-T0:dayout[j]-T0]+=s
    print(f'stake {stake:.0%}: bets taken {nb} of {len(W)}, lost {int((payv[acc]<.5).sum())}, a year {100*(e[-1]**(1/yrs)-1):.1f}%, worst fall {100*dd(e):.1f}%, worst month {100*mr.min():.1f}% ({mr.idxmin():%Y-%m}), months up {np.mean(mr>0):.0%}, worst 12 months {100*r12.min():+.1f}%, in use mean {np.mean(dep/e):.0%} max {np.max(dep/e):.0%}, by year',{str(k.year):round(100*v,1) for k,v in yr.items()})
    # concentration and shocks
    st=np.array([a[1] for a in A_]); res={}
    for nm,lab in (('theme',fi),('block',br)):
        L=pd.unique(lab[acc]); cnt=np.zeros((len(L),len(e))); val=np.zeros((len(L),len(e))); ix={l:i for i,l in enumerate(L)}
        for (j,s,v) in A_:
            a,b=dayin[j]-T0,dayout[j]-T0; k=ix[lab[j]]; cnt[k,a:b]+=1
            if b>a: val[k,a:b]+=PATH[j]*(s/cost[j])
        m=np.unravel_index(cnt.argmax(),cnt.shape); sh=val/e; top=sh.max(0); g=~np.array([str(l).startswith('single') for l in L]) if nm=='theme' else np.ones(len(L),bool)
        w1=np.unravel_index(sh.argmax(),sh.shape); two=np.sort(sh,0)[-2:].sum(0); act=slice(200,len(e))
        print(f'   {nm}: most open bets on one {nm} at once {int(cnt.max())} ({L[m[0]]}, {D(T0+m[1])}); value of the biggest {nm}: average {100*top[act].mean():.1f}% of the money, 95% of days below {100*np.quantile(top[act],.95):.1f}%, worst day {100*top.max():.1f}% ({L[w1[0]]}, {D(T0+w1[1])}); two biggest together: average {100*two[act].mean():.1f}%, worst {100*two.max():.1f}% ({D(T0+int(two.argmax()))}); today {100*top[-3]:.1f}% / {100*two[-3]:.1f}%')
        if stake==.01: print('     ',nm,'most open at once:',{str(L[k]):int(cnt[k].max()) for k in np.argsort(-cnt.max(1))[:10]})
    opn=np.zeros(len(e)); 
    for j,s,v in A_: opn[dayin[j]-T0:dayout[j]-T0]+=1
    print('   open bets at once: mean',round(opn[200:].mean()),'max',int(opn.max()),D(T0+int(opn.argmax())))
# losses in time: how many lost in the same month / week, per theme
l=W[W.lost].copy(); l['m']=pd.to_datetime(l.close,unit='s').dt.strftime('%Y-%m'); l['w']=pd.to_datetime(l.close,unit='s').dt.strftime('%G-%V'); l['day']=pd.to_datetime(l.close,unit='s').dt.date
print('lost bets by month of settlement',l.groupby('m').size().to_dict()); print('most lost in a week',l.groupby('w').size().sort_values().tail(3).to_dict(),'in a theme in a month',l.groupby(['fine','m']).size().sort_values().tail(4).to_dict())
print(l[['q','fine','p','day']].assign(p=l.p.round(3)).sort_values('day').to_string())
