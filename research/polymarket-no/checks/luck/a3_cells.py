exec(open('/work/mm/v2_check/luck/common.py').read())
M,Z,T=practice(); t0=time.time(); C={}
WI=((7,14),(14,21),(14,30),(21,30),(30,45),(45,60),(30,60),(60,90),(60,120),(30,120),(14,60)); BA=((.8,.9),(.9,.95),(.95,.97),(.97,.985),(.985,.995),(.9,.985),(.95,.985),(.97,.995))
for same in (1,999):
    for a,b in WI:
        for lo,hi in BA:
            w=bets(M,Z,T,lo,hi,a,b,same=same); C[same,a,b,lo,hi]=w[['market','ev','cat','q','ft','p','c','pay','end','close']].copy()
    print('same',same,round(time.time()-t0),'s',flush=True)
pickle.dump(C,open(HERE+'cells.pkl','wb'))
for same in (1,999):
    print('== only market with that end' if same==1 else '== lists included'); T_=pd.DataFrame({f'{lo}-{hi}':{f'{a}-{b}':(lambda w: f"{100*(w.pay-w.c).mean():+.1f} ({len(w)},{int((w.pay<.5).sum())}/{(1-w.p).sum():.0f})")(C[same,a,b,lo,hi]) for a,b in WI} for lo,hi in BA}); print(T_.to_string())
import pyarrow.parquet as pq
f=pq.read_table(V+'bets_f_c0.parquet').to_pandas(); print(f.shape,f.columns.tolist()); print(f.head(3).to_string())
