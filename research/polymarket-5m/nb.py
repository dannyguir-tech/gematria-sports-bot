# new engine: complete order book of Dec 21-23 (another recorder, exchange time stamps), read round by round from the public file; same odds rule and weights as before (made from Nov 28 - Dec 13), same replay program
import sys,time,os,io,subprocess,json,calendar; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from rf import RF; from hf import op; import duckdb,numpy as np,pandas as pd,pyarrow.parquet as pq; from pw import Phi_,L
D='millibook/polymarket-btc-5m-l2-3d'; T_=dict(json.load(open(R+'/rd/millibook__polymarket-btc-5m-l2-3d.json')))
class Seg(io.RawIOBase):      # file object that only holds one piece of the remote file
    def __init__(s,a,b,n): s.a=a; s.b=b; s.n=n; s.o=0
    def seekable(s): return True
    def readable(s): return True
    def seek(s,o,w=0): s.o=o if w==0 else (s.o+o if w==1 else s.n+o); return s.o
    def tell(s): return s.o
    def read(s,k=-1):
        k=s.n-s.o if k is None or k<0 else k; i=s.o-s.a; assert 0<=i and i+k<=len(s.b),(s.o,k,s.a,len(s.b)); s.o+=k; return s.b[i:i+k]
    def readinto(s,b): r=s.read(len(b)); b[:len(r)]=r; return len(r)
def one():
    a=np.load(R+'/bn/BTC.npy',mmap_mode='r'); t0=calendar.timegm((2026,12,19,0,0,0)); a=np.asarray(a[(a[:,0]>=t0)&(a[:,0]<calendar.timegm((2026,12,20,0,0,0)))][:,:2]); return np.concatenate([a,np.load(R+'/bn/BTC_dec.npy')])
def z100(st,day,X):     # copy of mk.z100, only the 1-second price table is handed in
    coin='btc'; c=duckdb.connect(); f=c.execute(f"select ts,any_value(price) p,any_value(tw) tw from read_parquet('{R}/k/d/cl_{coin}_*.parquet') where ts between {int(st.min())-9000} and {int(st.max())+900} group by 1 order by 1").fetchdf(); o0=int(f.ts.min()); n=int((f.ts.max()-o0)//10)+1; x=X[(X[:,0]>=o0-2)&(X[:,0]<o0+n*10+20)]
    P=np.full(n,np.nan); W=P.copy(); i=((f.ts-o0)//10).values.astype(int); P[i]=f.p; W[i]=f.tw; gap=np.isnan(P)|np.isnan(W); P=pd.Series(P).ffill().values; W=pd.Series(W).ffill().values; N=np.full(n*10+10,np.nan); j=(x[:,0]-o0).astype(np.int64)+1; k=(j>=0)&(j<len(N)); N[j[k]]=x[k,1]; N=pd.Series(N).ffill().bfill().values
    dW=np.r_[0,np.diff(W)]*60; tr=np.r_[np.nan,10*P[:-1]+5.5*np.diff(P)]; H=20; B=np.zeros(n); off=np.zeros(n)
    for h in range(H): B+=np.r_[np.full(6*h,np.nan),tr[:n-6*h]]+off; off=off+np.r_[np.full(6*h,np.nan),dW[:n-6*h]]
    B/=H; bad=pd.Series(gap.astype(int)).rolling(6*H+2,min_periods=1).max().values>0; d5=np.zeros(len(N)); d5[5:]=np.log(N[5:]/N[:-5])**2/5; c5=np.concatenate([[0],np.cumsum(d5)]); cN=np.concatenate([[0],np.cumsum(N)])
    sec=np.arange(300); t=(st[:,None]+sec[None,:]-o0).astype(np.int64); T=(st+300-o0).astype(np.int64)[:,None]; i0=((st-o0)//10).astype(int); iT=i0+30; K=W[i0-1]+(P[i0-1]-P[i0-7])/60; kb=(t-11)//10; tj=kb*10+9
    ds=sorted({time.strftime('%Y-%m-%d',time.gmtime(o0+a)) for a in range(0,n*10,3600)}|{day}); ds=[d for d in ds if os.path.exists(f'{R}/bn/ms/BTC_{d}.npy')]; a=np.concatenate([np.load(f'{R}/bn/ms/BTC_{d}.npy') for d in ds]); q0=calendar.timegm(time.strptime(ds[0],'%Y-%m-%d')); a=pd.Series(a).ffill().bfill().values
    ix=((st[:,None,None]-q0)*10+sec[None,:,None]*10+np.arange(10)[None,None,:]-2); S=P[kb][:,:,None]*a[np.clip(ix,0,len(a)-1)]/N[tj][:,:,None]
    cB=np.concatenate([[0],np.nancumsum(np.where(np.isnan(B),0,B))]); A=(iT-6)[:,None]; done=np.where(kb>=A,cB[kb+1]-cB[A],0.); fr=np.maximum(tj+1,T-60); part=np.where(t>=fr,(cN[t+1]-cN[fr])*P[kb]/N[tj],0.); inside=(t>=T-60)[:,:,None]; base=(done+part-P[iT-7][:,None])[:,:,None]; rest=(T-t)[:,:,None]
    e=np.where(inside,(base+S*rest)/60,S); v=lambda Q:(c5[t+1]-c5[np.maximum(t+1-Q,0)])/Q; sg=np.sqrt(np.maximum(.5*v(300)+.5*v(1800),1e-13))[:,:,None]*S; uu=np.maximum(rest-np.arange(10)[None,None,:]/10,3.); V=np.where(inside,uu**3/(3*3600.),uu-60+20.); z=(e-K[:,None,None])/(sg*np.sqrt(V)); return np.clip(np.nan_to_num(z),-8,8),bad[np.minimum(iT-1,n-1)]|bad[i0-1],K
EV=np.dtype([('m','<i4'),('t','<i4'),('k','i1'),('s','i1'),('p','<i2'),('z','<f4'),('bb','<i2'),('ba','<i2')]); C=['token_side','event_type','side','price','new_size','best_bid','best_ask','exchange_ts_ms','recv_ts_ns','bid_prices','bid_sizes','ask_prices','ask_sizes','is_checkpoint','gap_reset']
def rnd(d,md,g0,g1,off,end,mid,st,won,Z,w,tr,out):
    t=time.time(); u=f'https://huggingface.co/datasets/{D}/resolve/main/data/book_deltas/{d}.parquet'
    for i in range(6):
        try: b=op(u,{'Range':f'bytes={off}-{end-1}'}).read(); assert len(b)==end-off; break
        except Exception:
            if i==5: raise
            time.sleep(2*(i+1))
    x=pq.ParquetFile(Seg(off,b,T_[f'data/book_deltas/{d}.parquet']),metadata=md).read_row_groups(list(range(g0,g1+1)),columns=C,use_threads=False).to_pandas(); del b; t1=time.time(); x=x[x.token_side=='UP'].reset_index(drop=True); en=(st+300)*1000
    tl=(en-x.exchange_ts_ms.values).astype(np.int64); keep=(tl>-3000)&(tl<330000); x=x[keep].reset_index(drop=True); tl=tl[keep]; tl=np.minimum.accumulate(tl); N=len(x); bb=np.round(np.nan_to_num(x.best_bid.values)*1000).astype(int); ba=np.where(np.isfinite(x.best_ask.values)&(x.best_ask.values>0),np.round(np.nan_to_num(x.best_ask.values)*1000),1000).astype(int); ty=x.event_type.values; rows=[]; order=[]
    dl=(ty=='DELTA')&np.isin(x.side.values,['BID','ASK']); r=np.zeros(dl.sum(),EV); bidd=x.side.values[dl]=='BID'; pt=np.round(x.price.values[dl]*1000); r['t']=tl[dl]; r['s']=~bidd; r['p']=np.where(bidd,pt,1000-pt); r['z']=x.new_size.values[dl]; r['bb']=bb[dl]; r['ba']=ba[dl]; rows.append(r); order.append(np.where(dl)[0]*2.+1)
    sn=np.where(ty=='SNAPSHOT')[0]; pick=sn[:2].tolist()+sn[2::25].tolist()+np.where(x.gap_reset.fillna(False).values.astype(bool)&(ty=='SNAPSHOT'))[0].tolist()
    for i in sorted(set(pick)):
        bp,bs,ap,az=[np.asarray(x[k].iloc[i],float) for k in ('bid_prices','bid_sizes','ask_prices','ask_sizes')]; q=np.zeros(1+len(bp)+len(ap),EV); q['t']=tl[i]; q['bb']=bb[i]; q['ba']=ba[i]; q['k'][0]=2; q['p'][1:1+len(bp)]=np.round(bp*1000); q['z'][1:1+len(bp)]=bs; q['s'][1+len(bp):]=1; q['p'][1+len(bp):]=1000-np.round(ap*1000); q['z'][1+len(bp):]=az; rows.append(q); order.append(i*2.+1+np.arange(len(q))/(len(q)+1))
    # trades go in front of the book lines of the same millisecond
    a=tr; tt=(en-a.exchange_ts_ms.values).astype(np.int64); k=(tt>-3000)&(tt<330000); a=a[k]; tt=tt[k]; q=np.zeros(len(a),EV); up=np.array([str(v)=='UP' for v in a.token_side]); sell=np.array([str(v).lower()=='sell' for v in a.taker_side]); pt=np.round(a.price.values*1000); pos=np.searchsorted(-tl,-tt,side='left'); q['t']=tt; q['k']=1; q['s']=~(up==sell); q['p']=np.where(sell,pt,1000-pt); q['z']=a['size'].values; rows.append(q); order.append(pos*2.-.5+np.arange(len(a))/(len(a)+1.)*.4)
    e=np.concatenate(rows)[np.argsort(np.concatenate(order),kind='stable')]; e['m']=1; e['t']=np.minimum.accumulate(e['t']); f=f'{out}.bin'; e.tofile(f); fr=np.zeros(1,np.dtype([('m','<i4'),('z','<f4',(3000,))])); fr['m']=1; fr['z'][0]=Z; fr.tofile(f+'.f'); w.tofile(f+'.w'); t2=time.time(); subprocess.run([R+'/sim/mm',f,f+'.f',f+'.w',f+'.csv','0.05'],check=True)
    q=pd.read_csv(f+'.csv').drop(columns='m'); q['st']=st; q['win']=np.where(q.side==0,won,1-won); q.to_parquet(out+'.tmp')
    # best prices every 50 ms, for the reaction test
    gt=300000-np.arange(0,300000,50); ii=np.searchsorted(-tl,-gt,side='right')-1; sr=np.stack([np.where(ii>=0,bb[np.maximum(ii,0)],0),np.where(ii>=0,ba[np.maximum(ii,0)],1000)]).astype('i2'); np.save(out+'.npy',sr); os.replace(out+'.tmp',out+'.parquet')
    for y in ('','.f','.w','.csv'): os.remove(f+y)
    lag=(x.recv_ts_ns.values/1e6-x.exchange_ts_ms.values); print(d,st,N,'events trades',len(a),'load',round(t1-t,1),'prep',round(t2-t1,1),'sim',round(time.time()-t2,1),'recorder delay ms',round(float(np.median(lag))),flush=True)
if __name__=='__main__':
    k_,n_=int(sys.argv[2]),int(sys.argv[3]); os.makedirs(R+'/k/nb',exist_ok=True); X=one(); w=np.mean([np.fromfile(f'{R}/k/w_btc_{p}.bin','f4').reshape(300,3) for p in (0,1)],0).astype('f4'); w[290:]=w[289]; sc=np.mean([np.load(f'{R}/k/sc_btc_{p}.npy') for p in (0,1)],0); sc[290:]=sc[289]; c=duckdb.connect(); c.execute('set threads=1')
    M=c.execute(f"select market_id::varchar m,open_ts_ms//1000 st,settlement_outcome w,price_to_beat k from read_parquet('{R}/k/mb/markets/*.parquet') order by 2").fetchdf(); M['w']=M.w.astype(float)
    for d in ('2026-12-21','2026-12-22','2026-12-23'):
        q0=calendar.timegm(time.strptime(d,'%Y-%m-%d')); m=M[(M.st>=q0)&(M.st<q0+86400)&M.w.notna()].reset_index(drop=True); z,bad,K=z100(m.st.values.astype(np.int64),d,X); Z=L(Phi_(z*sc[None,:,None])).reshape(len(m),3000).astype('f4')
        if k_==0: dk=(K-m.k.values); print(d,'rounds',len(m),'feed gaps',int(bad.sum()),'start price vs official: median abs diff $',round(float(np.nanmedian(np.abs(dk))),2),'max',round(float(np.nanmax(np.abs(dk))),2),flush=True)
        p=f'data/book_deltas/{d}.parquet'; md=pq.ParquetFile(RF(D,p,T_[p])).metadata; g=md.row_group(0); jm=[g.column(j).path_in_schema for j in range(g.num_columns)].index('market_id'); G={}
        for i in range(md.num_row_groups):
            g=md.row_group(i); a=g.column(0); a=min(a.dictionary_page_offset or a.data_page_offset,a.data_page_offset); G.setdefault(str(g.column(jm).statistics.min),[]).append((i,a))
        F=sorted((v[0][1],k) for k,v in G.items()); nxt={k:(F[i+1][0] if i+1<len(F) else T_[p]) for i,(o,k) in enumerate(F)}
        for i in list(range(len(m)))[k_::n_]:
            r=m.iloc[i]; out=f'{R}/k/nb/{int(r.st)}'
            if bad[i] or r.m not in G or os.path.exists(out+'.parquet'): continue
            tr=c.execute(f"select exchange_ts_ms,token_side,taker_side,price,size from read_parquet('{R}/k/mb/trades/*.parquet') where market_id='{r.m}' order by exchange_ts_ms").fetchdf()
            try: rnd(d,md,G[r.m][0][0],G[r.m][-1][0],G[r.m][0][1],nxt[r.m],r.m,int(r.st),float(r.w),Z[i],w,tr,out)
            except Exception as e: print(d,int(r.st),'FAILED',repr(e)[:400],flush=True)
        del md
