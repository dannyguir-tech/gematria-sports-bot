exec(open('/work/mm/v2_check/critic/k0.py').read())
Q=pd.read_pickle(C+'clob_q.pkl'); R=pickle.load(open(C+'clob.pkl','rb')); Q['cend']=[ts(R[i].get('end_date_iso')) if R[i].get('end_date_iso') else np.nan for i in Q.market]; Q['slug']=[R[i].get('market_slug') for i in Q.market]
Q['d_site_clob']=np.floor(Q.end/86400)-np.floor(Q.cend/86400); Q['d_text']=np.where(Q.qd.notna(),np.floor(Q.end/86400)-np.floor(Q.qd.astype(float)/86400),np.nan); Q['d_clob_text']=np.floor(Q.cend/86400)-np.floor(Q.qd.astype(float)/86400)
print('records',len(Q),'without an end date there',int(Q.cend.isna().sum()))
for w,x in Q.groupby('why'):
    k=x.d_site_clob; print(f'{w:7s} n {len(x)} | site end = server copy (0-1 day) {int((k.abs()<=1).sum())}, site later by 2+ days {int((k>1).sum())}, site earlier by 2+ days {int((k<-1).sum())}')
off=Q[Q.d_site_clob.abs()>1]; print('all with a difference of 2+ days:',len(off)); print(off.assign(site=pd.to_datetime(off.end,unit='s').dt.date,copy=pd.to_datetime(off.cend,unit='s').dt.date,closed=pd.to_datetime(off.close,unit='s').dt.date,text=pd.to_datetime(off.qd,unit='s').dt.date)[['set','why','q','site','copy','text','closed','no']].to_string(max_colwidth=62))
b=Q[(Q.why=='off')]; print('stored date disagrees with the text:',len(b),'| the copy sides with the text',int((b.d_clob_text.abs()<=2).sum()),'| the copy sides with the site',int((b.d_site_clob.abs()<=1).sum()))
