# copy-test trades (tr/) -> <work>/copy/win/<tag>/ in the format of the coin replay, coins with 150+ trades, 80+ wallets and a market cap that reached $9,000. usage: export_tr.py <work> <tag> <start> <end> <sol usd>
import sys,json,os,time,datetime as DT; S=sys.argv[1]; sys.path.insert(0,os.environ.get('REPLAY','../coin-replay')); from oncurve import on; import numpy as np,duckdb
P=S+'/copy'; tag=sys.argv[2]; U=lambda x:DT.datetime.strptime(x,'%Y-%m-%dT%H:%M').replace(tzinfo=DT.timezone.utc).timestamp(); a,b,usd=U(sys.argv[3]),U(sys.argv[4]),float(sys.argv[5]); T0=time.time(); c=duckdb.connect(); c.execute("set threads=2; set memory_limit='3500MB'; set preserve_insertion_order=false"); c.execute(f"set temp_directory='{P}/tmpex{tag}'")
c.execute(f"create table coin as select id,m0,symbol,s0,t0,creator,payer,hash(creator) cw,hash(payer) pw from '{P}/meta/coin.parquet' where t0>={a} and t0<{b-4*3600} and not mayhem and vs between 29.9 and 30.1"); plan=json.load(open(P+'/plan.json')); parts=[]; n=0
c.execute("create table x(id int, slot int, idx int, amm boolean, buy boolean, w ubigint, sol float, tok float, q float, ts double)")
for st in plan:
    for f,lo,hi in plan[st]['files']:
        k=np.load(f'{P}/tr/{f}.clock.npz'); t0_,t1_=np.interp([lo,hi],k['slot'],k['t'])
        if t1_<a or t0_>b: continue
        s0,s1=np.interp([a,b],k['t'],k['slot']); c.register('ck',dict(slot=k['slot'].astype('i8'),t=k['t'])) if False else None
        c.execute(f"insert into x select t.id,t.slot,t.idx,t.amm,t.buy,t.w,t.sol,t.tok,t.q,0 from '{P}/tr/{f}.parquet' t semi join coin using(id) where slot between {max(lo,int(s0))} and {min(hi,int(s1))}"); n+=1; parts.append((k['slot'],k['t']))
print(tag,'files',n,'trades',c.sql('select count(*) from x').fetchall()[0][0],round(time.time()-T0),'s',flush=True)
# coins that can become a call at all: 150+ trades, 100+ wallets, 10,000 dollars market cap at some time
c.execute(f"create table k as select coin.*, row_number() over (order by t0,m0)-1 ci from coin join (select id from x group by id having count(*)>=150 and approx_count_distinct(w)>=80 and (max(case when amm then sol/tok else q*q/(30*1.073e9) end))*1e9*{usd}>=9000) using(id)")
off=[r[0] for r in c.sql('select id,creator from k').fetchall() if not on(r[1])]
if off: c.execute(f"update k set cw=pw where id in ({','.join(map(str,off))})")
t=c.sql("select k.ci, x.slot-k.s0 dslot, x.slot, x.idx, x.amm, x.buy, x.w, x.sol, x.tok, x.q from x join k using(id) order by k.ci, x.slot, x.idx, x.amm").fetchnumpy(); g=c.sql('select ci,m0,symbol,t0,cw,pw from k order by ci').fetchnumpy(); c.close()
A=lambda k,dt:np.ma.filled(np.ma.asarray(t[k]),np.nan if dt[0]=='f' else 0).astype(dt); ci=A('ci','i4'); sl=np.concatenate([p[0] for p in parts]); tt=np.concatenate([p[1] for p in parts]); o=np.argsort(sl,kind='stable'); sl,tt=sl[o],np.maximum.accumulate(tt[o]); ts=np.interp(A('slot','f8'),sl,tt)
amm,buy=A('amm','u1').astype(bool),A('buy','u1').astype(bool); sol,tok,q=A('sol','f8'),A('tok','f8'),A('q','f8'); K=206.9e6*84.99; f=.00625
pe=np.where(buy,sol*(1-f),sol/(1-f))/tok; B=(tok+np.sqrt(tok*tok+4*K/pe))/2; after=np.where(buy,B-tok,B); bb=np.where(amm,after,30*1.073e9/np.where(amm,1,q)); q=np.where(amm,K/after,q)
starts=np.searchsorted(ci,np.arange(ci.max()+2)); w=np.asarray(t['w']); u,inv=np.unique(np.concatenate([w,np.asarray(g['cw']),np.asarray(g['pw'])]),return_inverse=True); m=len(w); wi=inv[:m]; nk=len(g['ci']); dev,pay=inv[m:m+nk],inv[m+nk:]
# one-trade price spikes and dust in the pool: carry the last good state forward (as clean.py)
p=q/bb; lp=np.log(p); same=np.zeros(m,bool); same[1:-1]=(ci[1:-1]==ci[:-2])&(ci[1:-1]==ci[2:])&amm[1:-1]&amm[:-2]&amm[2:]; dp,dn,ac=np.zeros(m),np.zeros(m),np.zeros(m); dp[1:]=abs(lp[1:]-lp[:-1]); dn[:-1]=dp[1:]; ac[1:-1]=abs(lp[2:]-lp[:-2])
bad=(amm&(sol<.002))|(same&(dp>.08)&(dn>.08)&(ac<.03)); bad[starts[:-1]]=False; ix=np.maximum.accumulate(np.where(bad,0,np.arange(m))); use=bad&(ci[ix]==ci)&(amm[ix]==amm); q[use],bb[use]=q[ix[use]],bb[ix[use]]
d=f'{P}/win/{tag}'; os.makedirs(d,exist_ok=True)
for name,v,dt in (('ci',ci,'i4'),('ts',ts,'f8'),('dslot',A('dslot','i4'),'i4'),('idx',A('idx','i4'),'i4'),('amm',amm,'u1'),('buy',buy,'u1'),('wi',wi,'i4'),('sol',sol,'f8'),('tok',tok,'f8'),('q',q,'f8'),('b',bb,'f8'),('fee',np.zeros(m),'f8')): np.asarray(v).astype(dt).tofile(f'{d}/{name}.bin')
u.tofile(f'{d}/wallets.u64'); json.dump({'n':m,'starts':starts.tolist(),'end':b,'solusd':usd,'hasFee':False,'coins':[{'mint':str(g['m0'][i]),'sym':str(g['symbol'][i]),'t0':float(g['t0'][i]),'mayhem':False,'dev':int(dev[i]),'payer':int(pay[i])} for i in range(nk)]},open(f'{d}/meta.json','w')); print(tag,nk,'coins',m,'trades, spikes repaired',int(use.sum()),'bad',int((~np.isfinite(q/bb)).sum()),round(time.time()-T0),'s')
