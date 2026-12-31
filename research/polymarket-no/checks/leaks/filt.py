exec(open('/work/mm/v2_check/leaks/base.py').read())
X=pd.read_pickle(OUT+'localtapes.pkl'); X['c']=X.px*X.sz; X['pn']=np.where(X.oi==1,X.px,1-X.px)
for t,z in X.groupby('src'): 
    n=np.histogram(z.c,[0,1,9.9,25,50,99.99,1e12])[0]; print(t,'cash <1,1-10,10-25,25-50,50-100,100+',n,'| tokens quantiles',np.quantile(z.sz,[0,.001,.01,.1,.5]).round(2)); b=z[(z.pn>.88)&(z.pn<.99)]; print('     No at .88-.99: buyNo',((b.oi==1)&(b.sd>0)).sum(),'cash<100 share',round(float((b[(b.oi==1)&(b.sd>0)].c<99.99).mean()),3),'sellYes',((b.oi==0)&(b.sd<0)).sum(),'cash<100 share',round(float((b[(b.oi==0)&(b.sd<0)].c<99.99).mean()),3),'min tokens sellYes',b[(b.oi==0)&(b.sd<0)].sz.min())
R=pickle.load(open(OUT+'tapes15.pkl','rb')); hs=set(X.mid)
for i,(rows,ok) in R.items():
    if i in hs:
        z=X[X.mid==i]; f=pd.DataFrame(rows); f['c']=f.price*f['size']; print(i,z.src.unique(),len(z),'unfiltered',len(f),'cash>=10',(f.c>=10).sum(),'cash>=25',(f.c>=25).sum(),'tokens>=100',(f['size']>=100).sum(),'cash>=100',(f.c>=100).sum())
