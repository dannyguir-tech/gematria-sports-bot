exec(open('/work/mm/v2_check/critic/k14_sim.py').read().split("if __name__=='__main__':")[0])
t0_=time.time(); starts=[calendar.timegm((2025,m,1,0,0,0)) for m in range(1,13)]+[calendar.timegm((2026,1,1,0,0,0))]; ku=lambda g:float(np.exp(g.normal(math.log(.59),.22)))
res={}
for nm,worse,rt,rm,lab in (('real step, resting order',0.,.1,.02,'ties as in the data'),('real step, resting order',.003,.1,.02,'0.3c worse, ties as in the data'),('bought at once at the careful price',0.,.1,.02,'ties as in the data'),('HARSH (1c step, two later orders, +0.5c)',0.,.1,.02,'ties as in the data'),('real step, resting order',.003,.25,.05,'0.3c worse, STRONG ties')):
    F=Flow(OS[nm]); g=np.random.default_rng(21); Y=[];D=[];R12=[];K=[]
    for j in range(1000): k=ku(g); v,nb,nl,dep=year(F,starts[j%13],k,g,rt=rt,rm=rm,worse=worse); Y.append(100*(v[-1]-1)); D.append(100*fall(v)); K.append(k); m=v[30::30]/v[:-30:30][:len(v[30::30])]-1; R12.append(100*m.min())
    Y=np.array(Y);D=np.array(D); res[nm,lab]=(Y,D); print(f"{nm} | {lab}: loss ratio unknown (middle {np.median(K):.2f}, 90% {np.percentile(K,5):.2f}..{np.percentile(K,95):.2f})\n    year mean {Y.mean():+.1f}% (5/25/50/75/95%: {' '.join(f'{q:+.1f}' for q in np.percentile(Y,[5,25,50,75,95]))}), below zero {np.mean(Y<0):.0%}, below dollars at 4.5% {np.mean(Y<4.5):.0%} | worst fall middle {np.median(D):.1f}%, 1 year in 10 {np.percentile(D,10):.1f}%, 1 in 20 {np.percentile(D,5):.1f}%, 1 in 100 {np.percentile(D,1):.1f}% | worst month middle {np.median(R12):.1f}%, 1 in 20 {np.percentile(R12,5):.1f}%  ({round(time.time()-t0_)} s)",flush=True)
# share of the pot that hangs on one block of news
O=OS['real step, resting order']; P=pot(O,M,T,now,endmark='bid'); n=len(P['v']); X=collections.defaultdict(lambda:np.zeros(n)); Xf=collections.defaultdict(lambda:np.zeros(n))
for i,ev,Dd,f,c,pay,s,tc,pp,o in P['B']:
    a=int(f//DAY)-P['j0']; b=max(a,int(tc//DAY)-P['j0']); ff=fine(M[i]['q'],ev); X[broad(ff) or ff][a:b]+=s; Xf[ff][a:b]+=s
a0=calendar.timegm((2025,1,1,0,0,0))//86400-P['j0']
for nm_,x in (('one person/country/war',Xf),('one broad block',X)): m=np.max([z for z in x.values()],axis=0)/P['v']; w=max(x,key=lambda k:(x[k]/P['v']).max()); print(f'share of the pot in the biggest theme ({nm_}): 2025-26 average {100*m[a0:].mean():.0f}%, highest {100*m[a0:].max():.0f}% ({w})')
pickle.dump(res,open(C+'sim.pkl','wb'))
