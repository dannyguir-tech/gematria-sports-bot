# was T2 (60-120 days ahead) really unseen? How many of its questions were already in the 30-60 day set (or in the first version's opened set) whose results had been read before
import json
import sys
R='/work/mm/v2_check/rebuild/'
exec(open(R+'e2_tickeffect.py').read().split("\nif __name__=='__main__':")[0])
M,Z,T,now=pickle.load(open(V+'set_T2.pkl','rb')); a=bets(M,Z,T,.9,.985,60,120,now=now); b=bets(M,Z,T,.9,.985,30,60,now=now); c=bets(M,Z,T,.97,.995,14,60,now=now); f=bets(M,Z,T,.9,.985,14,60,now=now)
sb=set(b.market); sc=set(c.market); eb=set(b.ev); ec=set(c.ev)
print('T2 bets',len(a),'| same question also a bet in the 30-60 day set seen before:',int(a.market.isin(sb).sum()),'| same event:',int(a.ev.isin(eb).sum()),'| same question in the first version (97-99.5, 14-60 d):',int(a.market.isin(sc).sum()),'| in either',int((a.market.isin(sb|sc)).sum()))
seen=a.market.isin(sb|sc); gg=lambda W: f'bets {len(W)} lost {int((W.pay<.5).sum())} implied {(1-W.p).sum():.1f} per share {100*(W.pay-W.c).mean():+.2f}c (95% +-{196*(W.pay-W.c).std(ddof=1)/len(W)**.5:.2f})'
print('  T2 on questions already seen  :',gg(a[seen])); print('  T2 on questions never seen    :',gg(a[~seen])); print('  T2 on events never seen       :',gg(a[~a.ev.isin(eb|ec)]))
# T1b/T1 against everything
W=pd.read_pickle(R+'b4_final.pkl'); print('whole T2 window rule 30-120:',gg(bets(M,Z,T,.9,.985,30,120,now=now)))
t1=pickle.load(open(V+'set_T1.pkl','rb')); t1b=pickle.load(open(V+'set_T1b.pkl','rb')); w1=bets(*t1[:3],.9,.985,30,120,now=t1[3]); w1b=bets(*t1b[:3],.9,.985,30,120,now=t1b[3])
P=practice(); wp=bets(*P,.9,.985,30,120); print('T1b events also bet in practice',int(w1b.ev.isin(set(wp.ev)).sum()),'in T2 sets',int(w1b.ev.isin(set(a.ev)|eb).sum()),'of',len(w1b)); print('T2 events also in practice',int(a.ev.isin(set(wp.ev)).sum()))
E=pd.concat([w1,w1b,a[~a.ev.isin(eb|ec)]]).sort_values('D').drop_duplicates('ev'); print('really unseen (T1+T1b+T2 on events never seen):',gg(E))
F=pickle.load(open(R+'c5_facts.pkl','rb'))
E['pay']=[(float(json.loads(F[i]['outcomePrices'])[1]) if F[i]['closed'] else 1-float(F[i]['ask'])) if i in F else p for i,p in zip(E.market,E.pay)]; print('   same with open ones at the best bid now:',gg(E))
