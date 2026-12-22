# <tag>.duckdb -> bin_<tag>/: one flat file per column, coins with 150+ trades. Pool reserves are rebuilt from the prices.
# usage: python export.py <tag> <the same file times>
import duckdb,json,numpy as np,time,os,sys
from oncurve import fix_creators
tag,files=sys.argv[1],sys.argv[2].split(',')
t0=time.time(); c=duckdb.connect(f'{tag}.duckdb',read_only=True); c.execute("set threads=2; set memory_limit='6GB'; set TimeZone='UTC'")
W="So11111111111111111111111111111111111111112"; U="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
F="["+",".join(f"'raw/swap_{x}.parquet'" for x in files)+"]"
px=c.sql(f"""select median(case when input_mint='{W}' then (output_amount/1e6)/(input_amount/1e9) else (input_amount/1e6)/(output_amount/1e9) end), min(epoch(block_time)), max(epoch(block_time)), count(*)
 from read_parquet({F}) where ((input_mint='{W}' and output_mint='{U}') or (input_mint='{U}' and output_mint='{W}')) and dex in ('orca_whirlpool','raydium_clmm') and input_amount>1e6 and output_amount>1e6""").fetchall()[0]
print(tag,'SOL $',round(px[0],2),'rows',px[3],time.strftime('%F %T',time.gmtime(px[1])),time.strftime('%F %T',time.gmtime(px[2])))
c.execute("""create temp view allt as select mint,ts,slot,idx,amm,wallet,buy,sol,tok,q,b from curve union all select a.mint,a.ts,a.slot,a.idx,a.amm,a.wallet,a.buy,a.sol,a.tok,null q,null b from amm a join grad g using(mint) where g.st>80""")
c.execute("create temp table k as select l.*, x.n, row_number() over (order by l.created_ts, l.mint)-1 ci from launch l join (select mint,count(*) n from allt group by 1 having n>=150) x using(mint)"); fix_creators(c)
c.execute("create temp table w as select wallet, row_number() over ()-1 wi from (select distinct wallet from allt semi join k using(mint) union select distinct creator from k union select distinct payer from k)")
t=c.sql("select k.ci,t.ts,(t.slot-k.created_slot) dslot,t.idx,t.amm,t.buy,w.wi,t.sol,t.tok,t.q,t.b from allt t join k using(mint) join w on w.wallet=t.wallet order by k.ci,t.slot,t.idx,t.amm").fetchnumpy()
ci=np.asarray(t['ci']).astype('i4'); ts=np.asarray(t['ts']).astype('f8'); amm=np.asarray(t['amm']).astype(bool); buy=np.asarray(t['buy']).astype(bool); sol=np.asarray(t['sol']).astype('f8'); tok=np.asarray(t['tok']).astype('f8')
q=np.ma.filled(np.ma.asarray(t['q'],dtype='f8'),np.nan).astype('f8'); b=np.ma.filled(np.ma.asarray(t['b'],dtype='f8'),np.nan).astype('f8')
K=206.9e6*84.99; f=.00625
pe=np.where(buy,sol*(1-f),sol/(1-f))/tok; B=(tok+np.sqrt(tok*tok+4*K/pe))/2; after=np.where(buy,B-tok,B)
b=np.where(amm,after,b); q=np.where(amm,K/after,q)
starts=np.searchsorted(ci,np.arange(ci.max()+2))
for i in range(len(starts)-1): ts[starts[i]:starts[i+1]]=np.maximum.accumulate(ts[starts[i]:starts[i+1]])
d=f'bin_{tag}'; os.makedirs(d,exist_ok=True)
for name,v,dt in (('ci',ci,'i4'),('ts',ts,'f8'),('dslot',t['dslot'],'i4'),('idx',t['idx'],'i4'),('amm',amm,'u1'),('buy',buy,'u1'),('wi',t['wi'],'i4'),('sol',sol,'f8'),('tok',tok,'f8'),('q',q,'f8'),('b',b,'f8')): np.asarray(v).astype(dt).tofile(f'{d}/{name}.bin')
np.zeros(len(ci),'f8').tofile(f'{d}/fee.bin')
rows=c.sql("select k.ci,k.mint,k.symbol,k.created_ts,k.mayhem,a.wi,b.wi from k join w a on a.wallet=k.creator join w b on b.wallet=k.payer order by k.ci").fetchall()
json.dump({'n':len(ci),'starts':starts.tolist(),'end':float(ts.max()),'solusd':float(px[0]),'hasFee':False,'coins':[{'mint':r[1],'sym':r[2],'t0':r[3],'mayhem':bool(r[4]),'dev':r[5],'payer':r[6]} for r in rows]},open(f'{d}/meta.json','w'))
print(tag,len(rows),'coins',len(ci),'trades, bad prices',int(np.sum(~np.isfinite(q/b))),round(time.time()-t0,1),'s')
