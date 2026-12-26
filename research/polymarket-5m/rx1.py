# old engine: best prices of the Up share every 50 ms for a few hours (only the needed columns are read)
import sys,json,time,calendar,os; R=sys.argv[1]; sys.path.insert(0,R+'/src'); from rf import RF; from hf import op; import pyarrow.parquet as pq,numpy as np,pandas as pd
D='estradax/polymarket-5m-updown'; size=lambda p:int(op(f'https://huggingface.co/datasets/{D}/resolve/main/{p}',{'Range':'bytes=0-0'}).headers['Content-Range'].split('/')[1]); os.makedirs(R+'/k/rx',exist_ok=True)
for h in sys.argv[2:]:
    out=f"{R}/k/rx/{h.replace('/','_')}.npz"
    if os.path.exists(out): continue
    t=time.time(); p=f'data/book_changes/{h}.parquet'; f=pq.ParquetFile(RF(D,p,size(p)),pre_buffer=True); X=[]
    for i in range(f.metadata.num_row_groups):
        x=f.read_row_group(i,columns=['ts','slug','coin','outcome','best_bid','best_ask','seq']).to_pandas(); X.append(x[(x.coin=='btc')&(x.outcome=='up')].drop(columns=['coin','outcome']))
    x=pd.concat(X).sort_values('seq'); st=[]; S=[]
    for s,g in x.groupby('slug',observed=True):
        s0=int(str(s).rsplit('-',1)[1]); tt=(g.ts.astype('datetime64[us, UTC]').astype('int64').values//1000-s0*1000) if hasattr(g.ts.dtype,'tz') and g.ts.dtype.tz is not None else (g.ts.astype('datetime64[us]').astype('int64').values//1000-s0*1000); tt=np.maximum.accumulate(tt); bb=np.round(np.nan_to_num(g.best_bid.values)*1000).astype(int); ba=np.where(np.isfinite(g.best_ask.values),np.round(np.nan_to_num(g.best_ask.values)*1000),1000).astype(int); gt=np.arange(0,300000,50); ii=np.searchsorted(tt,gt,side='right')-1
        if (ii>=0).mean()<.9: continue
        st.append(s0); S.append(np.stack([np.where(ii>=0,bb[np.maximum(ii,0)],0),np.where(ii>=0,ba[np.maximum(ii,0)],1000)]).astype('i2'))
    np.savez_compressed(out,st=np.array(st),s=np.stack(S)); print(h,len(st),'rounds',round(time.time()-t),'s',flush=True)
