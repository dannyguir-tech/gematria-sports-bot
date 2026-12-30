# filter lists chosen without one block of days: what did they earn on that block, 3 s and 10 s behind, sold by their own exit and by every other
import sys; sys.path.insert(0,'/work/flt'); from look2 import *
blk=np.load(S+'/flt/rules2/blk.npy'); 
import inspect
def go(which,lam,per):
    P_=[]; 
    for h in range(7):
        f=f'{S}/flt/rules2/r_{which}_{lam}_{h}_{per}.npz'
        if not os.path.exists(f): continue
        r=np.load(f); c=r['c']; ex=r['e'] if 'e' in r.files else None
        for top in (1,10,100):
            for z in range(min(top,len(c))):
                o=hit(c[z]); o=o[blk[o]==h] if len(blk)==len(coin) else o[np.isin(k[o],np.flatnonzero(blk==h))]; P_.append((h,top,z,len(o),*[np.nansum(Z['y3'][o,EX.index(e)]) for e in E_],*[np.nansum(Z['y10'][o,EX.index(e)]) for e in E_]))
    D=pd.DataFrame(P_,columns=['h','top','z','n']+[f'a{e}' for e in E_]+[f'b{e}' for e in E_]); print('=====',which,'lam',lam,'per day',per,'blocks',D.h.nunique())
    for top in (1,10,100):
        q=D[D.top==top]; g=q.groupby('h').sum(); N=q.n.sum(); print(f"  top {top:3d}: trades/rule {N/top:.0f} | 3 s: "+' '.join(f"{e} {100*q[f'a{e}'].sum()/N:+.1f}" for e in E_)+' | 10 s: '+' '.join(f"{e} {100*q[f'b{e}'].sum()/N:+.1f}" for e in E_)); print('      h300 by block 3 s: '+' '.join(f"{100*x:+.0f}" for x in g['ah300']/g.n)+' | 10 s: '+' '.join(f"{100*x:+.0f}" for x in g['bh300']/g.n))
E_=('h60','h120','h300','h600','h1800','run','std','qck','dbl','sl20','tp50')
for a in sys.argv[1:]: w,l,p=a.split(':'); go(w,l,p)
