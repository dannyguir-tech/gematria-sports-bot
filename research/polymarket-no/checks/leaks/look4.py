exec(open('/work/mm/v2_check/leaks/base.py').read())
D=P+'data/'; R=[]
for t in ('tape_c0','tape_long','tape_rest','tape_conf','tape_new','tape_big','tape_bigf'):
    x=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(D+t+'/*.parquet'))]); x['src']=t; c=x.px*x.sz; print(t,len(x),'markets',x.mid.nunique(),'min cash',round(float(c.min()),2),'1% cash',round(float(c.quantile(.01)),2),'w',x.w.describe()[['min','50%','max']].round(2).tolist(),'ts',iso(x.ts.min()) if 'iso' in globals() else x.ts.min(),x.ts.max()); R.append(x)
X=pd.concat(R); X.to_pickle(OUT+'localtapes.pkl'); print(len(X),X.mid.nunique())
print(X[X.src=='tape_c0'].head(5).to_string())
Q=pd.concat([pd.read_parquet(D+f+'.parquet') for f in ('metaT_census','metaT_old','metaT_new','metaT_long')]).drop_duplicates('id')
A0=calendar.timegm((2024,1,1,0,0,0)); B0=calendar.timegm((2026,6,15,0,0,0))+86399
U=Q[(Q.end>=A0)&(Q.end<=B0)&(Q.o0=='Yes')&(Q.end-Q.open>=14*86400)&(Q.vol>=300)&(~Q.neg.fillna(False).astype(bool))]
h=set(X.mid.unique()); print(U.assign(h=U.id.isin(h)).groupby('cat').h.agg(['size','sum']).to_string())
