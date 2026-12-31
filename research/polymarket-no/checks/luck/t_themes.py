import sys; sys.path.insert(0,'/work/mm/v2_check/luck')
import pandas as pd; from themes import fine,broad
B=pd.read_csv('/work/mm/v2_check/luck/questions_no_results.csv'); B['fine']=[fine(q,e) for q,e in zip(B.q,B.ev)]; B['broad']=B.fine.map(broad)
for s in ('practice','T1b','T2','seen'):
    b=B[B.set==s]; f=b.fine.where(~b.fine.str.startswith('single'),'(single)'); print(s,len(b),'groups',b.fine.nunique(),'| singles',int(b.fine.str.startswith('single').sum()),'|',f.value_counts().head(40).to_dict()); print('   ',b.broad.value_counts().to_dict())
print('\n'.join(B[B.fine.str.startswith('single')].drop_duplicates('ev').q.str[:90].values))
