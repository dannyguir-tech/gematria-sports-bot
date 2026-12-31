# proof of the price step at the decision from ALL taker orders (no 100-dollar filter) of a random sample of claimed bets
import sys,pickle,random,collections,numpy as np,time
R='/work/mm/v2_check/rebuild/'; V='/work/mm/v_poly/'
sys.path.insert(0,'/work/mm/v2_check'); sys.path.insert(0,R)
from a3_trades import fetch,conv
from client import iso
rows=pickle.load(open(R+'c2_pick.pkl','rb'))['rows']; rnd=random.Random(5)
c=[r for r in rows if r['vol']<60000]; s=rnd.sample(c,30); n=0; t=time.time(); out=[]
for k in range(0,30,6):
    b=s[k:k+6]; o,q=fetch([r['cid'] for r in b],filt=False); n+=q
    for r in b:
        z=conv(o[r['cid']]); a=[x for x in z if x[0]<=r['D']]; w=[x for x in a if x[0]>r['D']-7*86400]
        fine=lambda p: abs(p*1000-round(p*1000))<1e-6 and abs(p*100-round(p*100))>1e-6
        ff=[x[0] for x in z if fine(x[2])]; last=r['limit']-r['tick']; hi=[x[0] for x in z if x[2]>.96+1e-9 or x[2]<.04-1e-9]
        out.append((last,len(w),sum(fine(x[2]) for x in w),bool(ff and ff[0]<=r['D']),bool(hi and hi[0]<=r['D'])))
        print(r['set'],r['id'],r['q'][:50],f"last No {last:.4f} | orders in the 7 days before {len(w)}, of these priced in thousandths {sum(fine(x[2]) for x in w)} | first thousandth price {iso(ff[0])[:10] if ff else None}, decision {iso(r['D'])[:10]}, first No price above .96 {iso(hi[0])[:10] if hi else None}",flush=True)
print('requests',n,round(time.time()-t),'s'); o=np.array(out,float); print('step .001 seen before the decision in',int(o[:,3].sum()),'of',len(o),'| last below .96:',int((o[:,0]<.96).sum()),'of these step .001 seen',int(o[o[:,0]<.96][:,3].sum()),'| last .96 or more:',int((o[:,0]>=.96).sum()),'seen',int(o[o[:,0]>=.96][:,3].sum()))
pickle.dump(out,open(R+'e3.pkl','wb'))
