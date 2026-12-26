# copy test, step 2: pick the wallets that won in one block of days (more than luck), then buy what they buy in the NEXT block, d seconds after their trade is on the chain, at the ask that was shown. BTC 5 minute rounds
import sys,duckdb,pandas as pd,numpy as np,glob,json; R=sys.argv[1]; prs=sys.argv[2:]; pd.set_option('display.width',250); fee=.05; c=duckdb.connect(); c.execute("set threads=1; set memory_limit='2000MB'"); NM={'a':'Nov 28-Dec 3','b':'Dec 4-8','c':'Dec 9-13','d':'Dec 16-20','e':'Dec 21-23'}
def stats(b):
    x=c.execute(f"select wal,st,sum(usd) usd,sum(gross-fee) pnl from '{R}/k/ful_{b}.parquet' group by all").fetchdf(); g=x.groupby('wal').agg(rounds=('st','size'),usd=('usd','sum'),pnl=('pnl','sum'),sd=('pnl','std')); g['t']=g.pnl/(g.sd*np.sqrt(g.rounds)); return g[g.rounds>=.2*x.st.nunique()]
def book(b):
    if b=='e': F=sorted(glob.glob(f'{R}/k/nb/[0-9]*.npy')); st=np.array([int(f.split('/')[-1][:-4]) for f in F]); a=np.stack([np.load(f)[:,::20] for f in F]).astype(float); up,dn=a[:,1],1000-a[:,0]          # every full second, exchange time
    else:
        lo,hi={'b':(1796342400,1796774400),'c':(1796774400,1797206400),'d':(1797379200,1797811200)}[b]; s=c.execute(f"select right(slug,10)::bigint st,s,bb,ba from read_parquet('{R}/b/snap/*.parquet') where slug like 'btc%' and s<300 and right(slug,10)::bigint between {lo} and {hi-1} order by 1,2").fetchdf(); s=s[s.groupby('st').s.transform('size')==300]; st=s.st.values[::300]; bb=s.bb.values.reshape(-1,300).astype(float); ba=s.ba.values.reshape(-1,300).astype(float); up,dn=np.where(ba>0,ba,1000),1000-bb
    A=np.stack([dn,up],1)/1000; A[(A>=.995)|(A<=.005)]=np.nan; return st,A      # index 1 = Up
def trades(b):
    if b=='e': return c.execute(f"select st,upwin uw,lower(wal) wal,sec::int sec,up::int up,q,z,buy::int buy from read_parquet('{R}/k/api2/t_btc_1.parquet') where sec between 200 and 285 and q between .01 and .99").fetchdf()
    return c.execute(f"select st,uw,wal,sec,up,q,z,buy from '{R}/k/cpf_{b}.parquet' where sec between 5 and 285 and q between .01 and .99").fetchdf()
def rep(st,stake,r):
    if len(st)<20: return f'({len(st)})'
    ret=(stake*r).sum()/stake.sum(); h=pd.DataFrame(dict(r=stake*r,k=stake,h=st//3600)).groupby('h').sum(); se=np.sqrt(((h.r-ret*h.k)**2).sum())/stake.sum(); return f"{100*ret:+.1f}% (t {ret/se:.1f})"
for pr in prs:
    a,b=pr[-2],pr[-1]; g=stats(a); sel={'t above 2':g[g.t>2].index,'20 biggest winners':g.nlargest(20,'pnl').index,'20 highest t':g.nlargest(20,'t').index}
    if len(pr)==3: h=stats(pr[0]); sel={'t above 2 in both blocks':g[g.t>2].index.intersection(h[h.t>2].index)}
    sel['losers (t below -2)']=g[g.t<-2].index; st,A=book(b); T=trades(b); T=T[T.st.isin(st)]; T['i']=np.searchsorted(st,T.st.values); D=len(st)/288; rows=[]
    for lab,W in sel.items():
        x=T[T.wal.isin(W)]; own=x.z*((x.up==x.uw)-x.q-fee*x.q*(1-x.q)); usd=(x.q*x.z); o=dict(who=lab,wallets=len(W),still_active=x.wal.nunique(),own=rep(x.st.values,usd.values,(own/usd).values),own_usd_day=round(own.sum()/D)); f=x.assign(b5=x.sec//5).sort_values('sec').drop_duplicates(['st','up','b5']); w=(f.up==f.uw).values.astype(float)
        for d in (0,1,2,3,5,10):
            s=np.minimum(f.sec.values+d,299); q=A[f.i.values,f.up.values,s]; k=~np.isnan(q); r=(w[k]-q[k]-fee*q[k]*(1-q[k]))/q[k]; o[f'+{d}s']=rep(f.st.values[k],q[k]*100,r)
            if d==2: o['copies_day']=round(k.sum()/D); o['paid_more_cents']=round(100*(q[k]-f.q.values[k]).mean(),2)
        rows.append(o)
    print(f'== picked on {" + ".join(NM[k] for k in pr[:-1])}, copied on {NM[b]} ({len(st)} rounds)'); print(pd.DataFrame(rows).to_string(index=False),flush=True)
