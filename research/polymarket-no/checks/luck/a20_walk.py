# picking in real time: at the start of each half-year take the best of the 88 cells on questions settled so far, score it on the entries of the next half-year (last one = Jul-Dec 2026 data)
exec(open('/work/mm/v2_check/luck/common.py').read())
C=pickle.load(open(HERE+'cells.pkl','rb')); S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}; tt,R_=pickle.load(open(HERE+'refresh.pkl','rb'))
M={};Z={};T={}
for m,z,t in [practice()]+[S[k][:3] for k in ('T2','T1','T1b')]:
    M.update(m); T.update(t); [Z.__setitem__(k,sorted(set(Z.get(k,[]))|set(v))) for k,v in z.items()]
now=S['T1b'][3]; cuts=['2024-07-01','2025-01-01','2025-07-01','2026-01-01','2026-07-01','2027-01-02']; keys=[k for k in C if k[0]==1]
def value(w):
    o=~w.market.map(lambda i: bool(M[i]['close'])).astype(bool); return np.array([(p+.01 if (R_.get(int(i)) is None or R_[int(i)].get('bestAsk') is None) else 1-(float(R_[int(i)].get('bestBid') or 0)+float(R_[int(i)]['bestAsk']))/2) if q else p for i,q,p in zip(w.market,o,w.pay)])
full={}
for how in ('losses below price (z)','t','cents'):
    tot=[]; txt=[]
    for a,b in zip(cuts[:-1],cuts[1:]):
        A0,B0=pd.Timestamp(a).timestamp(),pd.Timestamp(b).timestamp(); best=None
        for k in keys:
            w=C[k]; w=w[w.close<A0]
            if len(w)<25: continue
            q=1-w.p; x=w.pay-w.c; s=(q.sum()-(w.pay<.5).sum())/math.sqrt((q*w.p).sum()) if how.startswith('loss') else x.mean()/(max(x.std(),.03)/len(w)**.5) if how=='t' else x.mean()
            if best is None or s>best[0]: best=(s,k,100*x.mean())
        k=best[1]
        if k not in full: full[k]=bets(M,Z,T,k[3],k[4],k[1],k[2],now=now); full[k]['val']=value(full[k])
        w=full[k]; w=w[(w.ft>=A0)&(w.ft<B0)]; y=(w.val-w.c); tot.append(w.assign(y=y)); txt.append(f'{a[:7]}: {k[3]}-{k[4]} {k[1]}-{k[2]}d ({best[2]:+.1f}c so far) -> next {100*y.mean():+.1f}c ({len(w)}, lost {int((w.pay<.5).sum())} of {(1-w.p).sum():.1f})')
    t=pd.concat(tot); print(how,'|',' | '.join(txt),f'|| all {len(t)} bets {100*t.y.mean():+.2f}c +- {100*t.y.std()/len(t)**.5:.2f}, lost {int((t.pay<.5).sum())} of {(1-t.p).sum():.1f} implied')
