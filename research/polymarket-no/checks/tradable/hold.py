import pandas as pd
F=pd.read_pickle('bk.pkl'); pd.set_option('display.width',200); pd.set_option('display.max_colwidth',90)
print(F[F.hold][['kind','cat','q','p','end_date']].groupby('kind').head(8).to_string()); n=F[F.kind=='near']; print('near misses: why?'); print('events',n.ev.nunique()); print(n.groupby('ev').size().sort_values(ascending=False).head(8)); print(n[~n.hold][['cat','q','p','age_h','end_date']].head(40).to_string())
