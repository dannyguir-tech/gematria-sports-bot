# same as reopen.py, three readings: all coins | without coins whose path is impossibly low (fake profits) | also without impossibly high ones
import sys; sys.path.insert(0,'/work/flt'); sys.argv=['x']; from open_nov import *
def flags(d):
    t=pq.read_table(f'{S}/T/b4/{d}.tr.parquet',columns=['id','amm','fake','v']); i,a,f,v=[t[k].to_numpy() for k in ('id','amm','fake','v')]; m=(a==0)&(f==0); i,v=i[m],v[m]; o=np.zeros(i.max()+1,'u1'); o[np.unique(i[v>1085e12])]=1; o[np.unique(i[v<225e12])]=2; return o
def grp(where,a,b,young,lev):
    ds=[os.path.basename(f)[:10] for f in sorted(glob.glob(f'{S}/flt/{where}/2*.npz')) if a<=os.path.basename(f)[:10]<=b]; D=load(ds,0,where=f'{S}/flt/{where}'); fl=np.zeros(len(D['id']),'u1')
    for j,d in enumerate(ds): m=D['k']==j; fl[m]=FL[d][np.minimum(D['id'][m],len(FL[d])-1)]
    keep=(fl<{'all':9,'nolow':2,'strict':1}[lev])&((D['XX'][:,0]>=np.log1p(24/2.37)-1e-4)|young)
    for k in KS: D[k]=D[k][keep]
    return sortit(D)
def short(D,B,folder,tag):
    r=np.load(f'{S}/flt/{folder}/r_{tag}.npz'); c=r['c'][:100]; e=r['s'][:100,1].astype(int); R=[]
    for i in range(100): o=hits(B,D,c[i],0); y=np.nan_to_num(D['y3'][o,EX.index(XS[e[i]])])-OFF; z=np.nan_to_num(D['y10'][o,EX.index(XS[e[i]])])-OFF; R.append((len(o),y.sum(),z.sum()))
    R=np.array(R); return f"#1 {100*R[0,1]/max(1,R[0,0]):+.1f}% ({int(R[0,0])}) best 100 {100*R[:,1].sum()/R[:,0].sum():+.1f}% / 10 s {100*R[:,2].sum()/R[:,0].sum():+.1f}%"
if __name__=='__main__':
    a,b='2025-11-01','2026-05-31'; FL={os.path.basename(f)[:10]:flags(os.path.basename(f)[:10]) for f in glob.glob(S+'/T/b4/202[56]-*.tr.parquet') if a<=os.path.basename(f)[:10]<=b}; q2=np.load(S+'/flt/rules2/q.npz'); q4=np.load(S+'/flt/rules4/q.npz')
    for lev in ('all','nolow','strict'):
        D=grp('orows4',a,b,False,lev); B=binned(D,q2); print(lev,'| 2a 3/day',short(D,B,'rules2','vis_3_-1_3'),'| 6/day',short(D,B,'rules2','vis_3_-1_6'),'| 15/day',short(D,B,'rules2','vis_3_-1_15')); D=grp('orows4',a,b,True,lev); B=binned(D,q4); print('     | 2c 6/day',short(D,B,'rules4','vis_3_-1_6'),'| 15/day',short(D,B,'rules4','vis_3_-1_15'),flush=True)
