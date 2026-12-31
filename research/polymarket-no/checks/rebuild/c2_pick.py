# step 3a: choose the bets to read again: 40 random practice bets, every lost bet of all sets, 40 random won bets
exec(open('/work/mm/v_poly/vb.py').read())
import random
R='/work/mm/v2_check/rebuild/'
S={'practice':(*practice(),NOW)}
for t in ('T1','T1b','T2'): S[t]=pickle.load(open(V+f'set_{t}.pkl','rb'))
B={}
B['practice']=bets(*S['practice'][:3],.90,.985,30,120); B['T1']=bets(*S['T1'][:3],.90,.985,30,120,now=S['T1'][3]); B['T1b']=bets(*S['T1b'][:3],.90,.985,30,120,now=S['T1b'][3]); B['T2_60_120']=bets(*S['T2'][:3],.90,.985,60,120,now=S['T2'][3]); B['T2_30_60']=bets(*S['T2'][:3],.90,.985,30,60,now=S['T2'][3])
for k,w in B.items(): print(k,line(w),'| pay values',dict(w.pay.round(3).value_counts().head(4)))
rows=[]
for k,w in B.items():
    s=k.split('_')[0]; M=S[s][0]
    for x in w.itertuples(): rows.append(dict(set=k,src=s,id=int(x.market),ev=int(x.ev),cat=x.cat,q=x.q,D=x.D,ft=x.ft,limit=x.p,cost=x.c,pay=x.pay,end=x.end,close=M[x.market]['close'],no=M[x.market]['no'],tick=M[x.market]['tick'],cid=M[x.market]['cid'],vol=M[x.market]['vol']))
rnd=random.Random(20261231); pr=[r for r in rows if r['set']=='practice']; s1=rnd.sample(pr,40); lost=[r for r in rows if r['pay']<.5]; print('lost by set',pd.Series([r['set'] for r in lost]).value_counts().to_dict())
won=[r for r in rows if r['close'] and r['pay']>.5]; key=lambda r:(r['set'],r['id']); used={key(r) for r in s1+lost}; s3=rnd.sample([r for r in won if key(r) not in used],40)
half=[r for r in rows if r['close'] and abs(r['pay']-.5)<1e-9]; print('paid .5:',[(r['set'],r['q'][:80]) for r in half]); odd=[r for r in rows if r['close'] and min(abs(r['pay']-z) for z in (0,.5,1))>1e-9]; print('settled with an odd payout:',[(r['set'],r['id'],r['q'][:80],r['pay']) for r in odd])
P=[dict(r,why=w) for w,L in (('random practice',s1),('lost',lost),('random won',s3)) for r in L]
ev={(r['src'],r['ev']) for r in P}; need={}
for s in S:
    for i,m in S[s][0].items():
        if (s,m['ev']) in ev: need[(s,i)]=(m['cid'],m['vol'],m['ev'],i in S[s][2])
print('markets of these events in the project data',len(need),'with trades',sum(v[3] for v in need.values()),'volume >=1e6:',sum(v[1]>=1e6 for v in need.values()),'sum vol',sum(v[1] for v in need.values()))
pickle.dump(dict(P=P,need=need,rows=rows),open(R+'c2_pick.pkl','wb'))
