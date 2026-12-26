# (new engine, Dec 14-20, same recorder; weights = mean of both halves of Nov 28 - Dec 13; also keeps the best prices every 50 ms)
# one hour of BTC rounds: full recorded order book -> events, odds every 0.1 s, replay (sim/mm)
import sys,time,os,subprocess,json,random,glob; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from hf import *; import duckdb,numpy as np,pandas as pd; import pw; from pw import Phi_,L
D='estradax/polymarket-5m-updown'; coin='btc'
def z100(st,day):
    pw.S0,pw.S1=0,300; c=duckdb.connect(); f=c.execute(f"select ts,any_value(price) p,any_value(tw) tw from read_parquet('{R}/k/d/cl_{coin}_*.parquet') where ts between {int(st.min())-9000} and {int(st.max())+900} group by 1 order by 1").fetchdf(); x=np.load(f'{R}/bn/{coin.upper()}.npy',mmap_mode='r'); o0=int(f.ts.min()); n=int((f.ts.max()-o0)//10)+1; x=np.asarray(x[(x[:,0]>=o0-2)&(x[:,0]<o0+n*10+20)])
    P=np.full(n,np.nan); W=P.copy(); i=((f.ts-o0)//10).values.astype(int); P[i]=f.p; W[i]=f.tw; gap=np.isnan(P)|np.isnan(W); P=pd.Series(P).ffill().values; W=pd.Series(W).ffill().values; N=np.full(n*10+10,np.nan); j=(x[:,0]-o0).astype(np.int64)+1; k=(j>=0)&(j<len(N)); N[j[k]]=x[k,1]; N=pd.Series(N).ffill().bfill().values
    dW=np.r_[0,np.diff(W)]*60; tr=np.r_[np.nan,10*P[:-1]+5.5*np.diff(P)]; H=20; B=np.zeros(n); off=np.zeros(n)
    for h in range(H): B+=np.r_[np.full(6*h,np.nan),tr[:n-6*h]]+off; off=off+np.r_[np.full(6*h,np.nan),dW[:n-6*h]]
    B/=H; bad=pd.Series(gap.astype(int)).rolling(6*H+2,min_periods=1).max().values>0; d5=np.zeros(len(N)); d5[5:]=np.log(N[5:]/N[:-5])**2/5; c5=np.concatenate([[0],np.cumsum(d5)]); cN=np.concatenate([[0],np.cumsum(N)])
    sec=np.arange(300); t=(st[:,None]+sec[None,:]-o0).astype(np.int64); T=(st+300-o0).astype(np.int64)[:,None]; i0=((st-o0)//10).astype(int); iT=i0+30; K=W[i0-1]+(P[i0-1]-P[i0-7])/60; kb=(t-11)//10; tj=kb*10+9
    # tenth-of-a-second Binance price, 0.1 s old when it is used
    ds=sorted({time.strftime('%Y-%m-%d',time.gmtime(o0+a)) for a in range(0,n*10,3600)}|{day}); a=np.concatenate([np.load(f'{R}/bn/ms/BTC_{d}.npy') for d in ds if os.path.exists(f'{R}/bn/ms/BTC_{d}.npy')]); d0=[d for d in ds if os.path.exists(f'{R}/bn/ms/BTC_{d}.npy')][0]; import calendar; q0=calendar.timegm(time.strptime(d0,'%Y-%m-%d')); a=pd.Series(a).ffill().bfill().values
    ix=((st[:,None,None]-q0)*10+sec[None,:,None]*10+np.arange(10)[None,None,:]-2); S=P[kb][:,:,None]*a[np.clip(ix,0,len(a)-1)]/N[tj][:,:,None]
    cB=np.concatenate([[0],np.nancumsum(np.where(np.isnan(B),0,B))]); A=(iT-6)[:,None]; done=np.where(kb>=A,cB[kb+1]-cB[A],0.); fr=np.maximum(tj+1,T-60); part=np.where(t>=fr,(cN[t+1]-cN[fr])*P[kb]/N[tj],0.); inside=(t>=T-60)[:,:,None]; base=(done+part-P[iT-7][:,None])[:,:,None]; rest=(T-t)[:,:,None]
    e=np.where(inside,(base+S*rest)/60,S); v=lambda Q:(c5[t+1]-c5[np.maximum(t+1-Q,0)])/Q; sg=np.sqrt(np.maximum(.5*v(300)+.5*v(1800),1e-13))[:,:,None]*S; uu=np.maximum(rest-np.arange(10)[None,None,:]/10,3.); V=np.where(inside,uu**3/(3*3600.),uu-60+20.); z=(e-K[:,None,None])/(sg*np.sqrt(V)); return np.clip(np.nan_to_num(z),-8,8),bad[np.minimum(iT-1,n-1)]|bad[i0-1]
def hour(h):
    d,hh=h.split('/'); out=f'{R}/k/mn/{d}_{hh}.parquet'
    if os.path.exists(out): return
    t=time.time(); P={}
    for k in ('book_changes','book_snapshots','trades'): P[k]=f'{R}/b/tmp/{k}_{d}_{hh}.parquet'; get(D,f'data/{k}/{h}.parquet',P[k])
    t1=time.time(); c=duckdb.connect(); c.execute(f"set threads=1; set memory_limit='2500MB'; set temp_directory='{R}/b/tmp/t_{d}_{hh}'")
    c.execute(f"create temp table mk as select row_number() over(order by slug)::int m,slug s,(right(slug,10)::bigint+300)*1000 en from (select distinct slug from read_parquet('{P['book_changes']}') where coin='{coin}')")
    c.execute(f"""create temp table ev as with b as (select mk.m,(en-epoch_ms(ts))::int t,bid_price bp,bid_size bs,ask_price ap,ask_size az,round(coalesce(bid_price[1],0)*1000)::smallint bb,round(coalesce(ask_price[1],1)*1000)::smallint ba,seq u from (select *,row_number() over(partition by slug order by seq) rn from read_parquet('{P['book_snapshots']}') where outcome='up' and coin='{coin}') x join mk on mk.s=x.slug where rn<=2 or rn%20=0)
      select mk.m,(en-epoch_ms(ts))::int t,0::tinyint k,case when side='bid' then 0 else 1 end::tinyint s,(case when side='bid' then round(price*1000) else 1000-round(price*1000) end)::smallint p,size::float z,round(coalesce(best_bid,0)*1000)::smallint bb,round(coalesce(best_ask,1)*1000)::smallint ba,seq u,2 o from read_parquet('{P['book_changes']}') l join mk on mk.s=l.slug where outcome='up'
      union all select m,t,2::tinyint,0::tinyint,0::smallint,0::float,bb,ba,u,0 from b union all select m,t,0::tinyint,0::tinyint,round(unnest(bp)*1000)::smallint,unnest(bs)::float,bb,ba,u,1 from b union all select m,t,0::tinyint,1::tinyint,(1000-round(unnest(ap)*1000))::smallint,unnest(az)::float,bb,ba,u,1 from b
      union all select mk.m,(en-epoch_ms(ts))::int,1::tinyint,case when (outcome='up')=(taker_side='sell') then 0 else 1 end::tinyint,(case when taker_side='sell' then round(price*1000) else 1000-round(price*1000) end)::smallint,size::float,0::smallint,0::smallint,seq,-1 from read_parquet('{P['trades']}') tr join mk on mk.s=tr.slug""")
    a=c.execute("select m,t,k,s,p,z,bb,ba from ev where t between -3000 and 330000 order by m,u,o").fetchnumpy(); n=len(a['m']); dt=np.dtype([('m','<i4'),('t','<i4'),('k','i1'),('s','i1'),('p','<i2'),('z','<f4'),('bb','<i2'),('ba','<i2')]); r=np.zeros(n,dt)
    for x in dt.names: r[x]=np.clip(a[x],0,1000) if x=='p' else a[x]
    b=f'{R}/b/tmp/mn_{d}_{hh}.bin'; r.tofile(b); mk=c.execute('select m,s from mk order by m').fetchall(); c.close(); st=np.array([int(s.rsplit('-',1)[1]) for _,s in mk]); par=int(st[0]//86400)%2; z,bad=z100(st,d); sc=np.mean([np.load(f'{R}/k/sc_{coin}_{p}.npy') for p in (0,1)],0); sc[290:]=sc[289]; Z=L(Phi_(z*sc[None,:,None])).reshape(len(st),3000); w=np.mean([np.fromfile(f'{R}/k/w_{coin}_{p}.bin','f4').reshape(300,3) for p in (0,1)],0).astype('f4'); w[290:]=w[289]; w.tofile(b+'.w')
    gt=300000-np.arange(0,300000,50); SR=[]
    for m,_ in mk:
        g=r[(r['m']==m)&(r['k']!=1)]; tl=np.minimum.accumulate(g['t'].astype(int)) if len(g) else np.zeros(1,int); ii=np.searchsorted(-tl,-gt,side='right')-1; SR.append(np.stack([np.where(ii>=0,g['bb'][np.maximum(ii,0)],0),np.where(ii>=0,g['ba'][np.maximum(ii,0)],1000)]).astype('i2') if len(g) else np.zeros((2,len(gt)),'i2'))
    np.savez_compressed(f'{R}/k/mn/{d}_{hh}.npz',st=st,s=np.stack(SR),bad=bad); k=~bad; fr=np.zeros(k.sum(),np.dtype([('m','<i4'),('z','<f4',(3000,))])); fr['m']=np.array([m for m,_ in mk])[k]; fr['z']=Z[k]; fr.tofile(b+'.f'); t2=time.time(); subprocess.run([R+'/sim/mm',b,b+'.f',b+'.w',b+'.csv','0.05'],check=True)
    q=pd.read_csv(b+'.csv'); S=dict(mk); q['st']=q.m.map(lambda m:int(S[m].rsplit('-',1)[1])); q['used']=int(k.sum()); q.drop(columns='m').to_parquet(out+'.tmp'); os.replace(out+'.tmp',out)
    for x in list(P.values())+[b,b+'.f',b+'.w',b+'.csv']: os.remove(x)
    os.system(f'rm -rf {R}/b/tmp/t_{d}_{hh}'); print(h,len(mk),'rounds used',int(k.sum()),n,'events, load',round(t1-t,1),'prep',round(t2-t1,1),'sim',round(time.time()-t2,1),'s fills',len(q),flush=True)
if __name__=='__main__':
    os.makedirs(R+'/k/mn',exist_ok=True); H=sorted(p.split('data/fills/')[1][:-8] for p,_ in json.load(open(R+'/b_tree.json'))); H=[h for h in H if '2026-12-14/06'<h<'2026-12-21']; random.Random(7).shuffle(H); k,n=int(sys.argv[2]),int(sys.argv[3]); lim=int(sys.argv[4]) if len(sys.argv)>4 else 10**9
    for h in H[k::n][:lim]:
        try: hour(h)
        except Exception as e: print(h,'FAILED',repr(e)[:300],flush=True)
