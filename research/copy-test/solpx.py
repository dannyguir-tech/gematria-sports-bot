# SOL price in dollars at the start of a swap file, from USDC trades. usage: solpx.py <scratch> <file time> ...
import sys; S=sys.argv[1]; sys.path.insert(0,S+'/copy'); import rng,duckdb; W="So11111111111111111111111111111111111111112"; U="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
import json; tree=[x['path'] for x in json.load(open(S+'/copy/tree.json'))]
for f in sys.argv[2:]:
    p=[x for x in tree if x.endswith(f'swap_{f}.parquet')][0]; src=rng.Src(p); c=duckdb.connect()
    for tb,_,_ in rng.groups(src,['dex','input_mint','output_mint','input_amount','output_amount'],per=8,threads=4):
        c.register('tb',tb); print(f,tb.num_rows,c.sql(f"select median(case when input_mint='{W}' then (output_amount/1e6)/(input_amount/1e9) else (input_amount/1e6)/(output_amount/1e9) end), count(*) from tb where ((input_mint='{W}' and output_mint='{U}') or (input_mint='{U}' and output_mint='{W}')) and input_amount>1e6 and output_amount>1e6").fetchall(),round(src.bytes/1e6),'MB',flush=True); break
