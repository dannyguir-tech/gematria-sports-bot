exec(open('/work/mm/v2_check/leaks/base.py').read())
import json,gzip,collections
D=P+'data/'
import pyarrow.parquet as pq
Q=pd.concat([pd.read_parquet(D+f+'.parquet').assign(srcf=f) for f in ('metaT_census','metaT_old','metaT_new','metaT_long')]).drop_duplicates('id')
print(len(Q)); print(Q.dtypes.to_string()); Q['end']=Q.end.astype(float); Q['open']=Q.open.astype(float)
A0=calendar.timegm((2024,1,1,0,0,0)); B0=calendar.timegm((2026,6,15,0,0,0))+86399
U=Q[(Q.end>=A0)&(Q.end<=B0)&(Q.o0=='Yes')&(Q.end-Q.open>=14*86400)&(Q.vol>=300)&(~Q.neg.fillna(False).astype(bool))]
print('yes/no, not negrisk, 14+ days, vol>=300, in practice window',len(U)); print(U.cat.value_counts().to_string())
mine=set(Mp); ids=set(int(i) for i in U.id); c=U[U.cat.isin(['geo','politics','culture','tech','other'])]; print('five cats here',len(c),'claimed set',len(mine),'overlap',len(mine&set(c.id.astype(int))))
for t in ('tape_c0','tape_long','tape_rest','tape_conf','tape_new','tape_big','tape_bigf'):
    fs=sorted(glob.glob(D+t+'/*.parquet')); 
    if fs: p=pq.ParquetFile(fs[0]); print(t,len(fs),p.metadata.num_rows,p.schema_arrow.names); 
    if os.path.exists(D+t+'.idx'): print(open(D+t+'.idx').read()[:300].replace('\n',' / '))
