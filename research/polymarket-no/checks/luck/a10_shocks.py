# real shock days in the sample, one-sided theme groups, forced theme shocks on the whole pot, value today
exec(open('/work/mm/v2_check/luck/pot.py').read())
import re
al=np.arange(len(W)); z=np.zeros(len(W),int); D=lambda j: np.datetime64(int(j),'D')
# direction inside a theme: written before looking at results; war = something violent or seizing happens, peace = deal/meeting/withdrawal, out = a person leaves, is charged, arrested, dies
PEACE=re.compile(r"ceasefire|peace|deal|agree|meet|talk|normaliz|withdraw|visit|shake hands|seen together|accord|security guarantee|referendum|lift|reopen|returns to normal|disarm|pardon|released|recogni|cede|joins? nato|phase ii|summit|unban",re.I)
OUT=re.compile(r"\bout\b|resign|arrest|charged|impeach|jail|prison|indict|removed|fired|leave|step down|cease to be|expelled|divorce|guilty|sentenced|regime fall|leadership change|dissolved|election called|confidence",re.I)
WARR=re.compile(r"strike|invade|invasion|war\b|clash|capture|enter|attack|military|nuclear|nuke|offensive|closed?\b|close |blockade|annex|coup|no longer under|forces|troops|test|take over|takes|acquire|intervention|target|sabotage|transit|obtains",re.I)
def dirn(q):
    return 'out' if OUT.search(q) else 'peace' if PEACE.search(q) else 'war' if WARR.search(q) else 'other'
W['dirn']=[dirn(q) for q in W.q]; W['one']=W.fine+'/'+W.dirn
for stake in (.01,.02,.03):
    e,A_,T0=run(al,z,stake); acc=[a[0] for a in A_]; ST={a[0]:a[1] for a in A_}
    L=pd.unique(W.one.values[acc]); ix={l:i for i,l in enumerate(L)}; cnt=np.zeros((len(L),len(e))); val=np.zeros((len(L),len(e)))
    for j in acc:
        a,b=dayin[j]-T0,dayout[j]-T0; k=ix[W.one.values[j]]; cnt[k,a:b]+=1
        if b>a: val[k,a:b]+=PATH[j]*(ST[j]/cost[j])
    sh=val/e; top=sh.max(0); two=np.sort(sh,0)[-2:].sum(0); m=np.unravel_index(cnt.argmax(),cnt.shape); w1=np.unravel_index(sh.argmax(),sh.shape); s=slice(200,len(e)); print(f'stake {stake:.0%}, questions of one theme that point the same way: most open at once {int(cnt.max())} ({L[m[0]]}, {D(T0+m[1])}); value of the biggest such group: average {100*top[s].mean():.1f}%, 95% of days below {100*np.quantile(top[s],.95):.1f}%, worst {100*top.max():.1f}% ({L[w1[0]]}, {D(T0+w1[1])}); two biggest: average {100*two[s].mean():.1f}%, worst {100*two.max():.1f}%')
    # year results when shocks are forced: all open bets of the biggest theme lose on day x (and the 2nd biggest too): effect on the 12 months around it, using the real year 2025 and 2026
    LF=pd.unique(W.fine.values[acc]); ixf={l:i for i,l in enumerate(LF)}; vf=np.zeros((len(LF),len(e)))
    for j in acc:
        a,b=dayin[j]-T0,dayout[j]-T0
        if b>a: vf[ixf[W.fine.values[j]],a:b]+=PATH[j]*(ST[j]/cost[j])
    sf=vf/e; tf=sf.max(0); t2=np.sort(sf,0)[-2:].sum(0); a=np.arange(400,len(e)-365) if len(e)>800 else np.arange(200,len(e)-300); yr=np.array([e[min(i+180,len(e)-1)]/e[i-185]-1 for i in a]); print(f'   12 months around a shock: without {100*yr.mean():+.1f}%; with one whole theme lost {100*np.mean((1+yr)*(1-tf[a])-1):+.1f}% (worst day {100*np.min((1+yr)*(1-tf[a])-1):+.1f}%); with the two biggest themes lost in one month {100*np.mean((1+yr)*(1-t2[a])-1):+.1f}% (worst {100*np.min((1+yr)*(1-t2[a])-1):+.1f}%); with the biggest one-way group lost {100*np.mean((1+yr)*(1-top[a])-1):+.1f}%, two such {100*np.mean((1+yr)*(1-two[a])-1):+.1f}%')
# real shocks inside the sample: how many of the open bets of the theme were lost within 30 days (all qualifying bets, money no limit)
fi_=W.fine.values; print('real shocks in the sample (every qualifying bet):')
for nm,day,ths in (('Trump tariffs','2025-04-01',('trump-and-his-people','china-taiwan')),('Israel strikes Iran','2025-06-12',('iran','israel-gaza-syria-lebanon')),('US captures Maduro','2026-01-02',('latin-america','trump-and-his-people')),('war with Iran','2026-02-27',('iran','israel-gaza-syria-lebanon','yemen')),('Israel into Lebanon, Iran strikes','2024-09-25',('israel-gaza-syria-lebanon','iran')),('government shutdown/Epstein bill','2025-11-10',('epstein','us-government-and-courts'))):
    d0=pd.Timestamp(day).timestamp()+86400; o=(W.ft<d0)&(W.close>=d0)&np.isin(fi_,ths); l=o&W.lost&(W.close<d0+31*86400); print(f'   {nm} {day}: open bets on {ths} {int(o.sum())}, lost within 30 days {int(l.sum())}, lost at all {int((o&W.lost).sum())}, implied {(1-W.p[o]).sum():.1f}')
# what is open today
o=W[W.open]; print('open today',len(o),'by theme',o.fine.value_counts().head(8).to_dict()); print('one-way groups today',o.one.value_counts().head(6).to_dict())
# settling of T1b: what the last prices say
A=pd.read_pickle(HERE+'tab.pkl'); b=A[A.set=='T1b']; op=b[b.open]; q=op.pay.values+.01; r=np.random.default_rng(3); n=len(b); base=(b[~b.open].pay.sum()-b.c.sum()); f=np.array([(base+(r.random(len(q))<q).sum())/n for _ in range(20000)]); print('T1b after settling, if the last prices are right: mean',round(100*f.mean(),2),'5-95%',np.round(100*np.quantile(f,[.05,.95]),2),'| no more losses',round(100*(base+len(q))/n,2),'| every further loss takes',round(100/n,2),'c; if real tick (0.51c dearer)',round(100*f.mean()-.51,2))
