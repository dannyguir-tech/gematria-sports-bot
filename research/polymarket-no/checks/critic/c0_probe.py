exec(open('/work/mm/v2_check/critic/k0.py').read())
sys.path.insert(0,CH); from client import get,iso,GAMMA,DATA,CLOB
W=pd.read_pickle(C+'w_practice.pkl'); M=practice()[0]
ids=list(W.market[:2])+list(W.market[W.pay<.5][:2])
for i in ids:
    m=M[i]
    try: d=get(CLOB+'/markets/'+m['cid'],tries=3)
    except Exception as e: print('refused',str(e)[:200]); continue
    print(i,m['q'][:70],'| site end',iso(m['end']),'close',iso(m['close']),'no',m['no'],'cat',m['cat']); print('   ',{k:v for k,v in d.items() if k not in ('description','icon','image','rewards','tokens')})
