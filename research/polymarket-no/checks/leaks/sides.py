"(e) is 1 - price right for orders that sell Yes: compare with orders that buy No in the same market within 10 minutes"
exec(open('/work/mm/v2_check/leaks/base.py').read())
X=pd.read_pickle(OUT+'localtapes.pkl'); W=run('practice'); X=X[X.mid.isin(set(Mp))]; X=X.drop_duplicates(['mid','ts','oi','sd','px','sz']); X=X.sort_values(['mid','ts'],kind='stable'); X['pn']=np.where(X.oi==1,X.px,1-X.px); X=X[(X.pn>=.85)&(X.pn<.99)]
X['k']=np.where((X.oi==1)&(X.sd>0),'buyNo',np.where((X.oi==0)&(X.sd<0),'sellYes',np.where((X.oi==1)&(X.sd<0),'sellNo','buyYes'))); print(X.k.value_counts().to_dict(),'markets',X.mid.nunique())
P={k:X[X.k==k][['mid','ts','pn']].astype({'ts':'int64'}).sort_values('ts') for k in ('buyNo','sellYes','sellNo','buyYes')}
def cmp(a,b):
    z=pd.merge_asof(P[a],P[b].rename(columns={'pn':'pb','ts':'t2'}).assign(ts=lambda d:d.t2),on='ts',by='mid',direction='nearest',tolerance=600); z=z.dropna(); d=100*(z.pn-z.pb); print(f'{a:8s} minus nearest {b:8s} within 10 min: n {len(z)}, mean {d.mean():+.2f}c, median {d.median():+.2f}c, equal within 0.1c {100*(d.abs()<=.1001).mean():.0f}%')
cmp('sellYes','buyNo'); cmp('buyYes','sellNo'); cmp('buyNo','sellNo'); cmp('sellYes','sellNo'); cmp('sellYes','buyYes'); cmp('buyNo','buyYes')
