import duckdb,json,sys,numpy as np,time
S=sys.argv[1]+'/copy'; P=json.load(open(S+'/plan.json')); c=duckdb.connect(); c.execute("set threads=1")
for st in 'AB':
    p=P[st]; H={}
    for f,a,z in p['files']:
        k=np.load(f'{S}/tr/{f}.clock.npz'); r=c.sql(f"select (slot//1000)::int as g, count(*) filter (where not amm) cu, count(*) filter (where amm) am from '{S}/tr/{f}.parquet' where slot between {a} and {z} group by 1").fetchall()
        for g,x,y in r:
            t=int(np.interp(g*1000+500,k['slot'].astype(float),k['t'])//600); u=H.setdefault(t,[0,0]); u[0]+=x; u[1]+=y
    lo,hi=int(p['start']//600)+1,int(p['end']//600)-1; X=np.array([H.get(t,[0,0]) for t in range(lo,hi)]); print(st,'10-minute blocks',len(X),'median curve/pool trades',np.median(X,axis=0))
    for j,n in ((0,'curve'),(1,'pool')):
        low=[lo+i for i in np.where(X[:,j]<.12*np.median(X[:,j]))[0]]; runs=[]
        for t in low:
            if runs and t-runs[-1][1]<=1: runs[-1][1]=t
            else: runs.append([t,t])
        print('  almost no',n,'trades:',[(time.strftime('%m-%d %H:%M',time.gmtime(a*600)),(b-a+1)*10) for a,b in runs][:40],'(start, minutes)')
