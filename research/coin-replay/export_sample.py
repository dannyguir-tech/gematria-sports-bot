# day.duckdb -> bin/: one flat file per column, coins with 150+ trades.
import duckdb,json,numpy as np,time
from oncurve import fix_creators
t0=time.time(); c=duckdb.connect('day.duckdb',read_only=True); c.execute("set threads=4; set memory_limit='11GB'")
MIN_TRADES=150
c.execute(f"create temp table k as select mint, creator, payer, symbol, created_ts, created_slot, mayhem, n, row_number() over (order by created_ts, mint)-1 as ci from coin where n>={MIN_TRADES}"); fix_creators(c)
c.execute("create temp table w as select wallet, row_number() over () -1 as wi from (select distinct wallet from tr join k using (mint) union select distinct creator from k union select distinct payer from k)")
t=c.sql("""select k.ci, tr.ts, (tr.slot-k.created_slot) dslot, tr.idx, tr.amm, tr.buy, w.wi, tr.sol, tr.tok, tr.q, tr.b, (coalesce(tr.fee_lamports,0)+coalesce(tr.tip_lamports,0))/1e9 fee
 from tr join k using (mint) join w on w.wallet=tr.wallet order by k.ci, tr.ts, tr.slot, tr.idx, tr.seq""").fetchnumpy()
import os; os.makedirs('bin',exist_ok=True)
for name,dt in (('ci','i4'),('ts','f8'),('dslot','i4'),('idx','i4'),('amm','u1'),('buy','u1'),('wi','i4'),('sol','f8'),('tok','f8'),('q','f8'),('b','f8'),('fee','f8')): np.asarray(t[name]).astype(dt).tofile(f'bin/{name}.bin')
ci=np.asarray(t['ci']); starts=np.searchsorted(ci,np.arange(ci.max()+2)).tolist()
rows=c.sql("select k.ci, k.mint, k.symbol, k.created_ts, k.mayhem, a.wi, b.wi from k join w a on a.wallet=k.creator join w b on b.wallet=k.payer order by k.ci").fetchall()
json.dump({'n':len(ci),'starts':starts,'coins':[{'mint':r[1],'sym':r[2],'t0':r[3],'mayhem':r[4],'dev':r[5],'payer':r[6]} for r in rows]},open('bin/meta.json','w'))
print(len(rows),'coins',len(ci),'trades',round(time.time()-t0,1),'s')
