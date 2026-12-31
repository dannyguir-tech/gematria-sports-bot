exec(open('/work/mm/v2_check/leaks/base.py').read())
R=pickle.load(open(OUT+'tapes15.pkl','rb')); allT={}
for t in SETS: allT.update(SETS[t][2])
for i,(rows,ok) in R.items():
    o=allT[i]; new=sorted((r['timestamp'],round(r['price']*r['size'],4)) for r in rows if r['price']*r['size']>=100); old=sorted(zip(o[0].tolist(),np.round(o[3],4).tolist())); a=[x for x in old if x not in set(new)]
    if a: print(i,'only in the stored tape',a[:6])
