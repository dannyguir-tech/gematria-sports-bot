# November (and the older days) once more, only picks with a trustworthy price: people's typed-in SOL amounts come out round at the rebuilt price, before AND after the pick
import sys; sys.path.insert(0,'/work/flt'); sys.argv=['x','open']; from m3check import *
def tab(D,o,ex): 
    nd=D['days']; F=[fit(nd[D['k'][j]],int(D['id'][j]),int(D['slot'][j])) for j in o]; q=np.array([np.fmin(a[0],a[1]) for a in F],float); return pd.DataFrame({'k':D['k'][o],'q':q,'y3':np.nan_to_num(D['y3'][o,EX.index(ex)])-OFF,'y10':np.nan_to_num(D['y10'][o,EX.index(ex)])-OFF})
def show(lbl,T,nd):
    r=[]
    for n,m in (('all',np.ones(len(T),bool)),('price ok',T.q>.03),('price doubtful',T.q<=.03)): z=T[m]; r.append(f"{n} {len(z)}: "+(f"3 s {100*z.y3.mean():+.1f}% 10 s {100*z.y10.mean():+.1f}% won {100*(z.y3>0).mean():.0f}%" if len(z)>4 else '-'))
    print(f'{lbl:34s} '+' | '.join(r),flush=True)
def group(where,a,b):
    ds=[os.path.basename(f)[:10] for f in sorted(glob.glob(f'{S}/flt/{where}/2*.npz')) if a<=os.path.basename(f)[:10]<=b]; D=load(ds,0,where=f'{S}/flt/{where}'); D['bad']=np.zeros(len(D['id']),bool); D['days']=ds; return D
def allof(D,tags):
    KB=KS+('bad',); old=D['XX'][:,0]>=np.log1p(24/2.37)-1e-4; D2=sort2(dict({k:D[k][old] for k in KB},days=D['days'])); D4=sort2(dict({k:D[k].copy() for k in KB},days=D['days'])); q2=np.load(S+'/flt/rules2/q.npz'); q4=np.load(S+'/flt/rules4/q.npz'); B2,B4=binned(D2,q2),binned(D4,q4); rg=np.random.default_rng(5); f=np.flatnonzero(np.r_[True,D2['coin'][1:]!=D2['coin'][:-1]]); f=np.sort(rg.choice(f,min(4000,len(f)),False)); [show('every coin, first moment, '+e,tab(D2,f,e),len(D['days'])) for e in ('h300','h600')]
    for fo,t in tags:
        r=np.load(f'{S}/flt/{fo}/r_{t}.npz'); DD,B=(D4,B4) if fo=='rules4' else (D2,B2); e=XS[int(r['s'][0,1])]; o=hits(B,DD,r['c'][0],1); show(f'{fo} {t} #1 {e}',tab(DD,o,e),len(D['days']))
T_=[('rules2','vis_3_-1_3'),('rules2','vis_3_-1_6'),('rules2','vis_3_-1_15'),('rules2','all_3_-1_6'),('rules3','vis_3_-1_6'),('rules3','vis_3_-1_15'),('rules4','vis_3_-1_6'),('rules4','vis_3_-1_15')]
if __name__=='__main__':
    print('NOVEMBER 1-8'); D=nov(); allof(D,T_)
    for rec,n in ((1,20),(1,50),(3,20)): o=picks(D,rec,n); [show(f'model recipe {rec}, {n} a day, {e}',tab(D,o,e),8) for e in ('h300','run')]
    TR.clear(); print('OLDER 28 DAYS'); allof(group('orows4','2025-11-01','2026-05-31'),[t for t in T_ if t[1][:3]=='vis' and t[0]!='rules3'])
