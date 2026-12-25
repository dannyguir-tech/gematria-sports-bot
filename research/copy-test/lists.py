# Which list of "known wallets" separates best, and how fast does it age? usage: lists.py <scratch> <stretch> <first day> <last day> <tag>
import sys,json; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); from lib2 import *; P=S+'/copy'; st,a,b,tag=sys.argv[2],day(sys.argv[3]),day(sys.argv[4]),sys.argv[5]
c=duckdb.connect(); c.execute("set threads=1; set memory_limit='2800MB'; set preserve_insertion_order=false"); c.execute(f"set temp_directory='{P}/tmplists{tag}'"); e=(b+1)*86400; nd=b-a+1
c.execute(f"create table s as select id,w,t,age,mc,buyers,peak4h from '{P}/sig/{st}_*.parquet' where t>={a*86400} and t<{e} and mc<50000")
c.execute("create table lst as select id, arg_min(t,t) t0, arg_min(peak4h,t) pk from s where age>=120 and buyers>=20 and mc>=50 group by id")
c.execute("create table W as select w, count(*) n, count(distinct floor(t/86400)) nd from s group by w having count(*)>=5"); L={}
pick=lambda cond,k,salt: f"select id from (select id, row_number() over (partition by floor(t0/86400) order by hash(id+{salt})) r from lst where {cond} and t0<{e-14400}) where r<={k}"
def add(n,q): c.execute(f"create or replace table L_{n} as {q}"); L[n]=c.sql(f'select count(*) from L_{n}').fetchall()[0][0]
add('win50',f"select s.w from s join lst using(id) semi join ({pick('pk>=2',50,7)}) p using(id) where s.buyers<=80 and s.age>=10 group by s.w having count(*)>=2 order by count(*) desc limit 3000")
add('win15',f"select s.w from s join lst using(id) semi join ({pick('pk>=2',15,7)}) p using(id) where s.buyers<=80 and s.age>=10 group by s.w having count(*)>=2 order by count(*) desc limit 3000")
# what a browser sees by itself: every coin page opened (any outcome): wallets that bought in the 15 minutes before to 5 minutes after the coin reached the list; known = seen in 2+ coins
for k in (15,40): add(f'seen{k}',f"select s.w from s join lst using(id) semi join ({pick('true',k,3)}) p using(id) where s.t>lst.t0-600 and s.t<lst.t0+300 group by s.w having count(*)>=2 order by count(*) desc limit 6000")
add('busy3k',f"select w from W where nd>={max(1,round(.7*nd))} order by n desc limit 3000")
add('busy10k',f"select w from W where nd>={max(1,round(.7*nd))} order by n desc limit 10000")
add('steady3k',f"select w from W where nd>={max(1,round(.85*nd))} and n<=60*nd order by nd desc, n desc limit 3000")
add('all30',"select w from W where n>=30")
print(tag,L,flush=True); c.execute("copy ("+' union all '.join(f"select '{k}' l, w from L_{k}" for k in L)+f") to '{P}/lists_{tag}.parquet'")
