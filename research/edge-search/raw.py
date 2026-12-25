# own plain check of single trades against the raw rows: price of real trades around our purchase and sale. No code shared with coin.cpp.
import sys,json,numpy as np,pandas as pd,duckdb,pyarrow.parquet as pq
S=sys.argv[1]; P=S+'/copy'; z=pd.read_pickle(S+'/edge/picks_look.pkl'); n=int(sys.argv[2]); plan=json.load(open(P+'/plan.json'))
top=z.sort_values('h53',ascending=False).head(8); rnd=z.sample(n,random_state=5); q=pd.concat([top,rnd]).drop_duplicates('id'); c=duckdb.connect(); c.execute("set threads=2")
def clock(st):
    f=plan[st]['files']; s=np.concatenate([np.load(f'{P}/tr/{x}.clock.npz')['slot'] for x,_,_ in f]).astype('f8'); t=np.concatenate([np.load(f'{P}/tr/{x}.clock.npz')['t'] for x,_,_ in f]); o=np.argsort(s,kind='stable'); s,t=s[o],np.maximum.accumulate(t[o]); u,i=np.unique(s,return_index=True); return u,t[i]
CK={k:clock(k) for k in 'AB'}; out=[]
for _,r in q.iterrows():
    st='A' if r.d<20703 else 'B'; s,t=CK[st]; s0,s1=np.interp([r.t-3,r.t+320],t,s); rows=[]
    for f,a,b in plan[st]['files']:
        if b<s0 or a>s1: continue
        x=c.sql(f"select * from '{P}/tr/{f}.parquet' where id={int(r.id)} and slot between {max(a,int(s0)-2)} and {min(b,int(s1)+2)}").fetchdf(); rows.append(x)
    x=pd.concat(rows,ignore_index=True); x['ts']=np.interp(x.slot.astype('f8'),s,t)-r.t; x['px']=x.sol/x.tok*1e9   # average price of the trade itself, as market cap in SOL
    x=x[x.sol>=.02]; w=lambda a,b: x[(x.ts>a)&(x.ts<=b)]
    e=x[x.ts<=3].tail(3); nx=x[x.ts>3].head(3); so=x[x.ts<=303].tail(3); so2=x[x.ts>303].head(3); med=lambda y: float(np.median(y.px)) if len(y) else np.nan
    out.append((r.m0[:8],int(r.kind),int(r.amm),round(r.mc),med(e),med(nx),med(so),med(so2),len(w(0,303)),round(w(0,303)[w(0,303).buy.astype(bool)].sol.sum(),1),100*r.h53,100*(med(so2)/med(nx)*.975*.98-1),100*(med(so)/med(e)*.975*.98-1)))
d=pd.DataFrame(out,columns='mint kind amm mc entry_before entry_after exit_before exit_after trades buySOL claimed next_trades own'.split()); print(d.round(1).to_string()); print('averages: claimed',d.claimed.mean().round(1),'| from the next real trades',d.next_trades.mean().round(1),'| from the last real trades',d.own.mean().round(1)); print('random part only',d.iloc[8:][['claimed','next_trades','own']].mean().round(1).to_dict())
