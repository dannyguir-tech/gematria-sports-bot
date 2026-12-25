# slow, plain re-calculation of random signals, written separately from sim.cpp
import sys,json,math,random,duckdb,numpy as np
S=sys.argv[1]+'/copy'; st=sys.argv[2]; buckets=sys.argv[3].split(','); n=int(sys.argv[4]); random.seed(5)
c=duckdb.connect(); c.execute("set threads=2"); plan=json.load(open(S+'/plan.json'))[st]
clk=[(np.load(f'{S}/tr/{f}.clock.npz')) for f,_,_ in plan['files']]; cs=np.concatenate([x['slot'] for x in clk]).astype(float); ct=np.concatenate([x['t'] for x in clk]); o=np.argsort(cs,kind='stable'); cs=cs[o]; ct=np.maximum.accumulate(ct[o])
import bisect
T=[(420,.0125),(1470,.012),(2460,.0115),(3440,.011),(4420,.0105),(9820,.01),(14740,.0095),(19650,.009),(24560,.0085),(29470,.008),(34380,.0075),(39300,.007),(44210,.0065),(49120,.006),(54030,.0055),(98240,.005)]
def fee(p,amm): return .0125 if not amm else next((f for m,f in T if p*1e9<m),.003)
bad=0; tot=0; worst={}
for b in buckets:
    sig=c.sql(f"select * from '{S}/sig/{st}_{int(b):02d}.parquet' using sample {n} rows (reservoir, 7)"); cols=sig.columns; sig=[type('R',(),dict(zip(cols,r),__getitem__=lambda q,k: getattr(q,k)))() for r in sig.fetchall()]
    for g in sig:
        rows=[]
        for f,a,z in plan['files']: rows+=c.sql(f"select slot,idx,amm,buy,w,sol,tok,q from '{S}/tr/{f}.parquet' where id={int(g.id)} and slot between {a} and {z}").fetchall()
        tr=[]
        for s,i,amm,buy,w,sol,tok,q in rows:
            t=float(np.interp(s,cs,ct))
            if not amm: Q=q;B=32190000000.0/q
            else:
                eff=sol*(1-.00625) if buy else sol/(1-.00625); pe=eff/tok; K=206.9e6*84.99      # K/(x(x-tok))=pe, x = larger token side
                x=tok/2+math.sqrt(tok*tok/4+K/pe); B=x-tok if buy else x; Q=K/B
            tr.append([t,Q,B,amm,buy,w,sol,tok])
        for i in range(1,len(tr)-1):
            if tr[i-1][3] and tr[i][3] and tr[i+1][3]:
                l=lambda k: math.log(tr[k][1]/tr[k][2])
                if abs(l(i)-l(i-1))>.08 and abs(l(i+1)-l(i))>.08 and abs(l(i+1)-l(i-1))<.03: tr[i][1:3]=tr[i-1][1:3]
        me=[i for i,x in enumerate(tr) if x[5]==int(g.w)]; e0=next(i for i in me if tr[i][4] and tr[i][6]>=.1); t0=tr[e0][0]; assert abs(t0-g.t)<1e-3,(t0,g.t)
        bought=sum(tr[i][7] for i in me if i<e0); sold=0; half=None
        for i in me:
            if i<e0 or tr[i][0]>t0+86400: continue
            if tr[i][4]: bought+=tr[i][7]
            else:
                sold+=min(tr[i][7],max(0,bought-sold)) if sold+tr[i][7]>bought*1.02 else tr[i][7]
                if half is None and sold>=.5*bought: half=tr[i][0]
        def state(t):
            k=None
            for x in tr:
                if x[0]<=t: k=x
                else: break
            return k
        for d in (1,3,10,30):
            s=state(t0+d); p0=s[1]/s[2]; net=.499*(1-fee(p0,s[3])); got=s[2]*net/(s[1]+net)*.995
            end=min(t0+d+86400,plan['end']); out=end if half is None else min(end,half+d); out=max(out,t0+d); k=tr.index(s); stop=next((x[0] for x in tr[k+1:] if x[1]/x[2]<=.7*p0),None)
            for name,x in (('m',out),('ms',out if stop is None else max(t0+d,min(out,stop+d)))):
                q=state(x); r=(q[1]*got/(q[2]+got)*(1-fee(q[1]/q[2],q[3]))*.995-.001)/.5-1; e=abs(r-g[f'{name}{d}']); tot+=1; worst[name+str(d)]=max(worst.get(name+str(d),0),e)
                if e>.002: bad+=1; print('DIFF',int(g.id),name,d,round(r,4),round(float(g[f'{name}{d}']),4),'hold',g.hold)
print('checked',tot,'results, different:',bad,'largest difference',{k:round(v,6) for k,v in worst.items()})
