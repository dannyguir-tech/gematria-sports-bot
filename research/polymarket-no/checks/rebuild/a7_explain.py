exec(open('/work/mm/v_poly/vb.py').read())
R='/work/mm/v2_check/rebuild/'
mine=pickle.load(open(R+'a5_mine.pkl','rb'))['W']; M,Z,T,now=pickle.load(open(V+'set_T2.pkl','rb')); a=ts('2026-08-15T00:00:00Z'); b=ts('2026-10-31T23:59:59Z'); iso=g['iso']
full=bets(M,Z,T,.90,.985,30,120,now=now); sub=full[(full.end>=a)&(full.end<=b)]; me={int(w['id']):w for w in mine}; cl=set(sub.market); fe={int(x.ev):x for x in full.itertuples()}
print('mine',len(me),'claimed set cut to my ends',len(cl),'both',len(cl&set(me)),'only claimed',len(cl-set(me)))
n=0; oth=0
for i,w in me.items():
    if i in cl: continue
    x=fe.get(int(w['ev']))
    if x is not None and int(x.market)!=i: n+=1; oth+=not(a<=x.end<=b)
    else: print('unexplained',i,w['q'])
    print('  ',i,w['q'][:60],'pays',w['no'],'| event already bet on',iso(x.ft)[:10],'question ending',iso(x.end)[:10],'mine would be',iso(w['tf'])[:10])
print('explained by an earlier bet on another date of the same event:',n,'of these with an end outside my range',oth); x=[me[i]['gain'] for i in me if i not in cl]; print('these',len(x),'lost',sum(me[i]['no']==0 for i in me if i not in cl),'per share',round(100*sum(x)/len(x),2))
for i in cl-set(me): print('only claimed',i,M[i]['q'])
