# one row per wallet and day (UTC day of the entry). "cut" = value at the midnight after the entry, "fin" = final result
import duckdb,sys,time
S=sys.argv[1]+'/copy'; st=sys.argv[2]; t0=time.time(); c=duckdb.connect(); c.execute(f"set threads=3; set memory_limit='9GB'; set temp_directory='{S}/tmpwd'; set preserve_insertion_order=false")
c.execute(f"""copy (select w, floor(t/86400)::int as d, count(*)::int n, count(*) filter (where flags&1=1)::int ntr,
 sum(pnl) own, sum(pnlcut) owncut, count(*) filter (where pnl>0)::int win, count(*) filter (where pnlcut>0)::int wincut, sum(cost) as cost,
 sum(ms3) c3, sum(mscut3) c3cut, sum(m3) m3, sum(mcut3) m3cut, sum(ms10) c10, sum(mscut10) c10cut, sum(m10) m10, sum(mcut10) m10cut,
 sum(least(ms3,3)) k3, sum(least(mscut3,3)) k3cut, sum(least(ms3,3)*least(ms3,3)) kk3, sum(least(mscut3,3)*least(mscut3,3)) kk3cut,
 count(*) filter (where ms3<=-.5)::int dump, count(*) filter (where mscut3<=-.5)::int dumpcut, count(*) filter (where hold>=0 and hold<60)::int fast, count(*) filter (where hold<0)::int nosell,
 sum(ln(1+age)) lage, sum(ln(mc)) lmc, sum(buy) buys, sum(ntr0) trs from (select *, ntr as ntr0 from '{S}/sig/{st}_*.parquet') group by 1,2) to '{S}/wd_{st}.parquet'""")
print(st,c.sql(f"select count(*), count(distinct w), min(d), max(d), sum(n) from '{S}/wd_{st}.parquet'").fetchall(),round(time.time()-t0),'s')
