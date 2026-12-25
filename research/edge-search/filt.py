# every filter "one kind of moment + one or two conditions", every way to sell. Found on LEARN, confirmed on CHOOSE. The sealed stretch is not read.
import sys; sys.path.insert(0,sys.argv[1]+'/edge'); from lib import *; import itertools; T0=time.time(); NQ=6
tr=data(*LEARN); te=data(*CHOOSE); tr=tr[tr.x_age>=np.log(11)-1e-6]; te=te[te.x_age>=np.log(11)-1e-6]; F=[f for f in feats(tr.columns,True) if f!='kind']; nd1=tr.d.nunique(); nd2=te.d.nunique(); print('days',nd1,nd2,'signs',len(F),flush=True)
AG=[10,20,40,60,90,120,180,240,360,480,660,900,1200,1800,2400,3600,4800,7200,10800,14400,21600,28800,43200,64800,86400,129600,172800]; LV=[50,75,100,150,200,300,400,600,1000,2000,4000,8000,20000]
def kinds(z):
    a=np.expm1(z.x_age.to_numpy('f8')); m=np.exp(z.x_mc.to_numpy('f8')); k=z.kind.to_numpy(); out=np.full(len(z),'',object)
    ia=np.abs(np.log(np.maximum(a[:,None],1)/np.array(AG)[None])).argmin(1); out[k==0]=['age %ds'%AG[i] for i in ia[k==0]]
    il=np.array([np.searchsorted(LV,x*1.0001,'right')-1 for x in m]); out[k==1]=['cap %d SOL'%LV[max(i,0)] for i in il[k==1]]; out[k==2]='waking up'; return out
tr['mk']=kinds(tr); te['mk']=kinds(te); print(tr.groupby('mk').size().to_string(),flush=True); TOT=0; cand=[]
for mk,g in list(tr.groupby('mk')):
    h=te[te.mk==mk]
    for amm in (0,1,2):
        a=g if amm==2 else g[g.amm==amm]; b=h if amm==2 else h[h.amm==amm]
        if amm==2 and min((g.amm==0).mean(),(g.amm==1).mean())<.03: continue
        if len(a)<2000 or len(b)<300: continue
        XA=a[F].to_numpy('f4'); XB=b[F].to_numpy('f4'); B=[];BB=[];nm=[]
        for j,f in enumerate(F):
            x=XA[:,j]; fin=x[np.isfinite(x)]
            if len(fin)<.3*len(x): continue
            for c in np.unique(np.quantile(fin,np.linspace(0,1,NQ+2)[1:-1])):
                u=x>=c; r=u.mean()
                if r<.02 or r>.98: continue
                B.append(u);BB.append(XB[:,j]>=c);nm.append((f,float(c)))
        B=np.stack([np.ones(len(a),bool)]+B,1).astype('f4'); BB=np.stack([np.ones(len(b),bool)]+BB,1).astype('f4'); nm=[('all',0.)]+nm; K=B.shape[1]; C=B.T@B; CC=BB.T@BB; iu=np.triu_indices(K,1)
        for e in EX:
            y=np.minimum(a[e+'3'].to_numpy('f4'),3); yy=np.minimum(b[e+'3'].to_numpy('f4'),3); s=(B*y[:,None]).T@B; q=(B*(y*y)[:,None]).T@B; ss=(BB*yy[:,None]).T@BB
            def four(M):  # both, first only, second only, neither
                p=M[iu]; f=M[0][iu[0]]; g2=M[0][iu[1]]; t=M[0,0]; return np.stack([p,f-p,g2-p,t-f-g2+p])
            n,su,sq,n2,su2=map(four,(C,s,q,CC,ss)); TOT+=n.size
            with np.errstate(all='ignore'):
                me=su/n; sd=np.sqrt(np.maximum(sq/n-me*me,1e-6)/n); lo=me-3*sd; me2=su2/n2
            ok=(n>=3*nd1)&(n2>=1.5*nd2)&(me>0); lo=np.where(ok,lo,-9); top=np.argsort(-lo.ravel())[:40]
            for i in top:
                si,pi=np.unravel_index(i,lo.shape)
                if lo[si,pi]<=-9: break
                cand.append((mk,amm,e,nm[iu[0][pi]],nm[iu[1][pi]],int(si),float(n[si,pi]),float(me[si,pi]),float(lo[si,pi]),float(n2[si,pi]),float(me2[si,pi])))
    print(f'{mk:14s} {time.time()-T0:5.0f} s, filters so far {TOT/1e6:.0f}M, positive kept {len(cand)}',flush=True)
z=pd.DataFrame(cand,columns='mk amm e a b sign n avg lo n2 avg2'.split()); z.to_pickle(E+'/filt.pkl'); print('ALL',f'{TOT/1e6:.0f}M filters')
if len(z):
    z=z.sort_values('lo',ascending=False); print('kept from learn',len(z),'| average on choose',round(100*np.average(z.avg2.fillna(0),weights=z.n2),2),'% | share still above zero',round(100*(z.avg2>0).mean()),'%'); print('best 200 by learn: choose average',round(100*np.average(z.avg2[:200].fillna(0),weights=z.n2[:200]),2)); pd.set_option('display.width',260); pd.set_option('display.max_colwidth',40); print(z.head(25).round(3).to_string()); print(z[z.avg2>0].sort_values('avg2',ascending=False).head(25).round(3).to_string())
