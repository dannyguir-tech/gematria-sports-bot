# Does the "Winner wallets" sign help at the moment the Scan alert fires? The alerts are those of the older replay of the script's own code (mon-*.jsonl), normal coins only.
import sys,json,glob; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; per=sys.argv[2]; dirn,d0=dict(sep=('bin_sep','2026-09-15'),oct=('bin_oct','2026-10-03'))[per]; PERDAY=int(sys.argv[3]); LB=int(sys.argv[4])
c=duckdb.connect(); c.execute("set threads=1; set memory_limit='2500MB'; set preserve_insertion_order=false"); c.execute(f"set temp_directory='{P}/tmpwm{per}{PERDAY}'")
coins=json.load(open(f'{S}/realday/{dirn}/meta.json'))['coins']; R=[]
for f in glob.glob(f'{S}/realday/{dirn}/mon-*.jsonl'):
    for l in open(f):
        z=json.loads(l)
        if coins[z['c']]['mayhem']: continue
        for k in ('strong','pass'):
            if k in z: x=z[k]; R.append((coins[z['c']]['mint'],k,'strong' in z,z['t0']+x['s'],x['mc'],x.get('score'),x['runner'],x['steady'],x['mx']))
A=pd.DataFrame(R,columns=['mint','who','also','t','mc','score','runner','steady','mx']); c.register('A0',A); c.execute(f"create table A as select A0.*, m.id from A0 join '{P}/meta/coin.parquet' m on m.m0=A0.mint"); print(per,'alerts',len(A[A.who=='strong']),'found',c.sql("select count(*) from A where who='strong'").fetchall())
a=day(d0); lo=(a-LB)*86400; hi=(a+3)*86400
c.execute(f"create table s as select id,w,t,age,mc,buyers,peak4h from '{P}/sig/B_*.parquet' where t>={lo} and t<{hi} and mc<50000")
c.execute("create table lst as select id, arg_min(t,t) t0, arg_min(peak4h,t) pk from s where age>=120 and buyers>=20 and mc>=50 group by id")
c.execute(f"create table pickc as select id from (select id, row_number() over (partition by floor(t0/86400) order by hash(id+7)) r from lst where pk>=2) where r<={PERDAY}")
c.execute("create table early as select s.w, s.id, lst.t0+14400 known from s join lst using(id) semi join pickc using(id) where s.buyers<=80 and s.age>=10")
# what was known at each alert's hour
out=[]
for h in range(a*24,(a+3)*24):
    n=c.sql(f"select count(*) from A where t>={h*3600} and t<{(h+1)*3600}").fetchall()[0][0]
    if not n: continue
    c.execute(f"create or replace temp table st as select w, count(*) n, max(known) k from early where known<{h*3600} and known>={h*3600-LB*86400} group by w having count(*)>=2 order by n desc, k desc limit 3000")
    out.append(c.sql(f"""select A.*, (select count(*) from st) nst, count(distinct s.w) nb, count(distinct case when st.w is not null then s.w end) nw from A left join s on s.id=A.id and s.t<=A.t and s.t>A.t-900 left join st on st.w=s.w where A.t>={h*3600} and A.t<{(h+1)*3600} group by all""").fetchdf())
o=pd.concat(out); o.to_parquet(f'{P}/winmon_{per}_{PERDAY}_{LB}.parquet'); print('learned wallets',o.nst.min(),o.nst.max())
