# are the picks of the retrained model real profits? test: right after a pick, do people's typed-in SOL amounts still come out round at the rebuilt price?
import sys; sys.path.insert(0,'/work/flt'); sys.argv=['x','open']; from open_nov2 import *
def picks(D,rec,n):
    Z=dict(np.load(S+'/flt/allp2_meta.npz',allow_pickle=False)); day=np.array(list(Z['days']))[Z['k']]; te=(day>='2026-10-01')&(day<='2026-10-07'); ag=np.asarray(np.load(S+'/flt/allp2.npy',mmap_mode='r')[:,0])[te]>=np.log1p(24/2.37)-1e-4; F4={v:np.load(f'{S}/flt/cv2/{v}_F4.npy')[ag] for v in ('mood','h600','mix6')}; fk,fi=Z['k'][te][ag],Z['id'][te][ag]; z=np.load(f'{S}/flt/cv2/nov4_{rec}.npz'); sel=[]
    def best(k,i,s,n): v=np.sort(pd.DataFrame({'k':k,'i':i,'s':s}).groupby(['k','i']).s.max().to_numpy())[::-1]; return v[min(n*len(np.unique(k)),len(v))-1]
    for j in range(8):
        m=D['k']==j; a0=D['XX'][m][:,0]>=np.log1p(24/2.37)-1e-4; ix=np.flatnonzero(m)[a0]
        if j==0: sd={v:F4[v].std() for v in F4}; ps=sum(F4[v]/sd[v] for v in F4)/3; lim=best(fk,fi,ps,n)
        else: pm=D['k']==j-1; pa=D['XX'][pm][:,0]>=np.log1p(24/2.37)-1e-4; pv={v:z[f'{v}_{j-1}'][pa] for v in F4}; sd={v:pv[v].std() for v in F4}; ps=sum(pv[v]/sd[v] for v in F4)/3; lim=best(D['k'][pm][pa],D['id'][pm][pa],ps,n)
        if rec==3 and j<3: continue
        s=sum(z[f'{v}_{j}'][a0]/sd[v] for v in F4)/3; h=ix[s>=lim]; h=h[np.lexsort((D['slot'][h],D['id'][h]))]; u,f_=np.unique(D['id'][h],return_index=True); sel.append(h[f_])
    return np.concatenate(sel)
TR={}
def trades(d):
    if d not in TR:
        t=pq.read_table(f'{S}/T/b4/{d}.tr.parquet',columns=['id','slot','amm','buy','fake','anch','x','v','sol','ac']).to_pandas(); TR[d]=dict(tuple(t.groupby('id',sort=False)))
    return TR[d]
S0={}
def fit(d,i,slot,ext=711):
    "round share of buys over 0.05 SOL: 5 min before the pick, and from the pick to 5 min after; plus the share of buys by accounts that never sell"
    if d not in S0: c=pq.read_table(f'{S}/T/b4/{d}.co.parquet',columns=['id','s0','how']).to_pandas().set_index('id'); S0[d]=c
    t=trades(d).get(i); s=S0[d].loc[i].s0+slot; b=t[(t.amm==0)&(t.buy==1)&(t.fake==0)&(t.sol>.05)]; a=b[(b.slot<=s)&(b.slot>s-ext)]; z=b[(b.slot>s)&(b.slot<=s+ext)]; sellers=set(t.ac[t.buy==0]); r=lambda q:(q.anch&1).mean() if len(q)>=8 else np.nan
    zz=t[(t.amm==0)&(t.fake==0)&(t.slot>s)&(t.slot<=s+ext)]; return r(a),r(z),len(z),float((~z.ac.isin(sellers)).mean()) if len(z) else np.nan,int(S0[d].loc[i].how),bool(((t.amm==1)&(t.slot<=s+ext)).any())
if __name__=='__main__':
    D=nov(); pd.set_option('display.width',220)
    def table(o,lbl):
        nd=D['days']; R=pd.DataFrame([(nd[D['k'][j]],int(D['id'][j]),int(D['slot'][j]),D['y3'][j,EX.index('h300')],D['y10'][j,EX.index('h300')],D['y3'][j,EX.index('run')],bool(D['bad'][j]),*fit(nd[D['k'][j]],int(D['id'][j]),int(D['slot'][j]))) for j in o],columns=['day','id','slot','y3','y10','run','bad','fb','fa','nb','nosell','how','pool']); R['q']=np.fmin(R.fb,R.fa); print('=====',lbl,len(R),'picks | 5 min 3 s',round(100*np.nan_to_num(R.y3).mean()-.7,1)); 
        for a,b in ((-1,.03),(.03,.08),(.08,.15),(.15,.25),(.25,1.1)): m=(R.q>a)&(R.q<=b); print(f'   round share {a}-{b}: {int(m.sum())} picks, impossible {int(R.bad[m].sum())}, buys by accounts that never sell {R.nosell[m].mean():.2f} | 5 min {100*np.nan_to_num(R.y3[m]).mean()-.7:+.1f}% runner {100*np.nan_to_num(R.run[m]).mean()-.7:+.1f}%')
        m=R.q.isna(); print(f'   too few buys to tell: {int(m.sum())} picks, 5 min {100*np.nan_to_num(R.y3[m]).mean()-.7:+.1f}%'); return R
    R3=table(picks(D,3,20),'model with Nov 1-3 added, 20 a day'); R1=table(picks(D,1,20),'model without November, 20 a day'); R5=table(picks(D,1,50),'model without November, 50 a day'); rg=np.random.default_rng(3); f=np.flatnonzero((D['XX'][:,0]>=np.log1p(24/2.37)-1e-4)); f=np.sort(rg.choice(f,4000,False)); RR=table(f,'4000 random moments'); [x.to_pickle(S+f'/flt/m3_{n}.pkl') for x,n in ((R3,'r3'),(R1,'r1'),(R5,'r5'),(RR,'rr'))]
    print(R3.sort_values('y3',ascending=False).head(25).round(2).to_string(index=False)); print(R3.groupby('day').agg(n=('y3','size'),y=('y3','mean'),q=('q','mean'),slot=('slot','median')).round(2))
