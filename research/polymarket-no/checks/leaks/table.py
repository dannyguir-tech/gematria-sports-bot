"all fill variants for all sets, open questions at the bid"
src=open('/work/mm/v2_check/leaks/fills.py').read().split("if __name__=='__main__':")[0]; exec(src)
SETS['G0']=(*pickle.load(open(OUT+'set_G0.pkl','rb')),30,120); B=pickle.load(open(OUT+'books.pkl','rb')); MA={}
for t in SETS: MA.update(SETS[t][0])
def ab(w):
    w=w.copy(); o=[]
    for i,p in zip(w.market,w.pay):
        if not MA[i]['close'] and i in B and 'error' not in B[i][1]: p=max([float(a['price']) for a in B[i][1].get('bids',[])] or [0.])
        o.append(p)
    w['pay']=o; return w
def f(W): x=(W.pay-W.c).values; return f'{len(W)}/{int((W.pay<.5).sum())}/{(1-W.p).sum():.1f} {100*x.mean():+.2f}'
r96=lambda i,m,p0,q,pn: .001 if p0>=.96 else .01
VAR=[('claimed',{}),('0.5c worse',dict(add=.005)),('1c worse',dict(add=.01)),('two later prints',dict(need=2)),('print strictly below limit',dict(strict=True)),('1 h later, then last price + 1 tick',dict(late=1.)),('24 h later, then last price + 1 tick',dict(late=24.)),('tick .01 below 96c, rounded up',dict(tickf=r96,roundup=True)),('no stand-alone filter',dict(same=10**6))]
print('bets/lost/implied cents a share; open questions at the bid'); print(f"{'':38s}"+''.join(f'{t:>24s}' for t in list(SETS)+['NEW G0+T1+T1b']))
for nm,k in VAR:
    W={t:ab(w2(t,**dict(k))) for t in SETS}; N=pd.concat([W[t] for t in ('G0','T1','T1b')]).sort_values('D').drop_duplicates('ev'); print(f'{nm:38s}'+''.join(f'{f(x):>24s}' for x in list(W.values())+[N]),flush=True)
