import pandas as pd,sys
D='/work/mm/poly/data/'
import pyarrow.parquet as pq
for f in ('u100_c0','u100_conf','u100_long','u100_rest','full100','f_c0','metaT_census','metaT_old','metaT_new','metaT_long','metaT_census_long'):
    p=pq.ParquetFile(D+f+'.parquet'); print(f,p.metadata.num_rows,p.schema_arrow.names[:40])
