# all moments + creator history, same-name coins, market mood (only what was known at the time) -> edge/all.parquet
import sys,duckdb,numpy as np,pandas as pd,json,time,glob
S=sys.argv[1]; E=S+'/edge'; P=S+'/copy'; sys.path.insert(0,E); from names import *
t0=time.time(); c=duckdb.connect(); c.execute(f"set threads=4; set memory_limit='9GB'; set temp_directory='{E}/tmp'; set TimeZone='UTC'")
c.execute(f"create table co as select * from read_parquet('{E}/co/*.parquet')")
c.execute(f"""create table k as select a.id::int id,a.t0,hash(a.creator) cr,hash(a.payer) pa,upper(trim(a.symbol)) sy,a.mayhem,b.m,b.peak1h,b.peak24h,b.grad,b.dev,b.bun,b.last from '{P}/meta/coin.parquet' a left join co b on a.id=b.id""")
R=lambda p,o,a,b: f"over (partition by {p} order by t0 range between {a} preceding and {b} preceding)"
c.execute(f"""create table h as select id,
  (count(*) {R('cr','t0',86400,1)})::int c1, (count(*) {R('cr','t0',604800,1)})::int c7, (count(*) {R('pa','t0',86400,1)})::int p1, (count(*) {R('pa','t0',604800,1)})::int p7,
  max(ln(peak1h)) {R('pa','t0',604800,3600)} ppk, avg((m>=150)::int) {R('pa','t0',604800,3600)} p150, avg((grad>=0 and grad<3600)::int) {R('pa','t0',604800,3600)} pgr, avg(ln(peak1h)) {R('pa','t0',604800,3600)} pmpk, avg((last<.2*peak24h)::int) {R('pa','t0',604800,90000)} pdead,
  (count(*) {R('sy','t0',86400,1)})::int s1, (count(*) {R('sy','t0',604800,1)})::int s7, max(ln(peak1h)) {R('sy','t0',604800,3600)} spk, (max(t0) {R('sy','t0',604800,1)}) slast, t0 from k""")
print('history',round(time.time()-t0),'s',c.sql("select count(*),avg(p7),avg(s1) from h").fetchall())
hr=c.sql("select floor(t0/3600)::int h, count(*) n, count(*) filter (where m>=150) n150, count(*) filter (where grad>=0) ng from k where not mayhem group by 1 order by 1").fetchdf().set_index('h')
gr=c.sql("select floor((t0+grad)/3600)::int h, count(*) g from k where grad>=0 group by 1").fetchdf().set_index('h')
X=pd.concat([pd.read_parquet(f).assign(st=np.uint8(ord(f.split('/')[-1][0])-65)) for f in sorted(glob.glob(E+'/mom/*.parquet'))],ignore_index=True); print('moments',X.shape,round(time.time()-t0),'s')
G=json.load(open(P+'/gaps.json')); bad=np.zeros(len(X),bool); t=X.t.to_numpy()
for a,b in G: bad|=(t>=a-4*3600)&(t<b)
print('dropped around data holes',bad.mean().round(3)); X=X[~bad&(X.x_age.to_numpy()>=np.log(11)-1e-6)].reset_index(drop=True); t=X.t.to_numpy()
# market mood: hours before (launches, graduations), 10-minute buckets for the results of all moments (each only once it is closed)
H=np.floor(t/3600).astype(int); idx=np.arange(hr.index.min(),hr.index.max()+2); n=hr.n.reindex(idx); n150=hr.n150.reindex(idx); g=gr.g.reindex(idx)
def lag(s,a,b): r=s.shift(a).rolling(b-a+1,min_periods=1).mean(); return r.reindex(H).to_numpy('f4')
X['m_n1']=lag(n,1,1); X['m_nr']=lag(n,1,1)/lag(n,1,24); X['m_g1']=lag(g,1,1); X['m_gr']=lag(g,1,1)/lag(g,1,24); X['m_150']=lag(n150,2,4)/lag(n,2,4)
b=np.floor(t/600).astype(int); j=np.arange(b.min(),b.max()+1)
def mood(col,close,win,mask): 
    z=pd.DataFrame({'b':b[mask],'y':np.minimum(X[col].to_numpy()[mask],3)}).groupby('b').y.agg(['sum','size']).reindex(j,fill_value=0); k=int(np.ceil(close/600))+1; r=z.shift(k).rolling(win,min_periods=1).sum(); return (r['sum']/r['size'].clip(lower=30)).reindex(b).to_numpy('f4')
g0=(X.kind==0).to_numpy(); X['m_h5a']=mood('h53',310,6,g0); X['m_h5b']=mood('h53',310,36,g0); X['m_h5c']=mood('h53',310,144,g0); X['m_runa']=mood('run3',14410,18,g0); X['m_runb']=mood('run3',14410,144,g0); X['m_act']=(pd.Series(X.x_v300.to_numpy()).groupby(b).size().reindex(j,fill_value=0).shift(1).rolling(6).mean().reindex(b)).to_numpy('f4')
X['m_hour']=((t%86400)/3600).astype('f4'); X['m_wd']=(np.floor(t/86400)+3)%7
c.register('q',X[['id','t']].assign(i=np.arange(len(X)))); z=c.sql("select q.i, h.c1,h.c7,h.p1,h.p7,h.ppk,h.p150,h.pgr,h.pmpk,h.pdead,h.s1,h.s7,h.spk,ln(1+h.t0-h.slast) sago from q join h on q.id=h.id order by q.i").fetchdf(); assert len(z)==len(X)
for k in z.columns[1:]: X['c_'+k]=z[k].to_numpy('f4')
X['d']=np.floor(t/86400).astype('i4'); X=X.sort_values(['t','id']).reset_index(drop=True); X.to_parquet(E+'/all.parquet',compression='zstd',index=False); print('done',X.shape,round(time.time()-t0),'s'); print(X.groupby('d').size().to_string()[:1500])
