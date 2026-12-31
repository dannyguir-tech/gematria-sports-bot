exec(open('/work/mm/v2_check/leaks/base.py').read())
A=pd.read_pickle(OUT+'allbets2.pkl'); RAW=pickle.load(open(OUT+'raw_bets.pkl','rb')); f=lambda t: time.strftime('%y-%m-%d',time.gmtime(t))
L=A[A.pay<.5]
for r in L.itertuples(): x=RAW.get(r.market,{}); print(f'{r.set:9s} {r.cat:8s} D {f(r.D)} fill {time.strftime("%m-%d %H:%M",time.gmtime(r.ft))} p {r.p:.3f} pay {r.pay:.3f} end {time.strftime("%y-%m-%d %H:%M",time.gmtime(r.end))} close {f(r.close)} gap {r.gap:.0f} | {r.q[:80]} | {str(x.get("slug"))[:60]}')
N=A[A.gap.isna()&(A.set=='practice')]
print('no date in the text, practice',len(N)); 
for r in N.sample(40,random_state=1).itertuples(): print(f'{r.cat:8s} D {f(r.D)} p {r.p:.3f} pay {r.pay:.2f} end {time.strftime("%y-%m-%d %H:%M",time.gmtime(r.end))} close {f(r.close)} | {r.q[:80]}')
