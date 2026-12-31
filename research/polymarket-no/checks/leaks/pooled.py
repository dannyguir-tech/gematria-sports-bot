"what is really new evidence, at the bid, with bets on one theme counted together"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import re
G0=pd.read_pickle(OUT+'g0_bets.pkl'); Bk=pd.read_pickle(OUT+'allbets3.pkl'); bid=dict(zip(Bk.market,Bk.bid)); op=dict(zip(Bk.market,Bk.open)); ask=dict(zip(Bk.market,Bk.ask))
KW=[('ru-ua','russia|ukrain|putin|zelensk|kyiv|crimea|donbas|donetsk|kupian|sloviansk|nato'),('cuba','cuba'),('venez','venezuel|maduro'),('iran-gulf','iran|hormuz|houthi|yemen|saudi|khamenei|pahlavi|oil|bab el|perim|aden|sanaa|tehran'),('israel','israel|gaza|hamas|hezbollah|lebanon|syria|netanyahu|palestin|knesset|deri'),('china','china|taiwan|xi jinping|chinese|philippin'),('ai','openai|\\bai\\b|gpt|grok|claude|anthropic|gemini|altman|nvidia|deepseek|xai|llm'),('korea','korea|kim jong'),('fed','powell|\\bfed\\b|warsh'),('trump','trump|vance|hegseth|cabinet|bondi|rubio|noem|patel|white house')]
def th(q,ev):
    for n,r in KW:
        if re.search(r,q.lower()): return n
    return f'e{ev}'
def rep(nm,W):
    x=(W.pay-W.c).values; n=len(x); e=x.std(ddof=1)/math.sqrt(n); k=[th(q,v) for q,v in zip(W.q,W.ev)]; ec=se(x,k); r=(W.pay/W.c-1).values; d=((W.close-W.ft)/86400).values
    print(f'{nm:52s} n {n} lost {int((W.pay<.5).sum())} implied {(1-W.p).sum():.1f} per share {100*x.mean():+.2f}c, single bets {100*(x.mean()-1.96*e):+.2f}..{100*(x.mean()+1.96*e):+.2f}, themes together {100*(x.mean()-1.96*ec):+.2f}..{100*(x.mean()+1.96*ec):+.2f} ({len(set(k))} themes), {36500*r.sum()/d.sum():+.1f}% a year on the money in use')
def atbid(w): w=w.copy(); w['pay']=[bid[i] if op.get(i) and bid.get(i)==bid.get(i) else p for i,p in zip(w.market,w.pay)]; return w
def won(w): w=w.copy(); w['pay']=[1. if op.get(i) else p for i,p in zip(w.market,w.pay)]; return w
P0=run('practice'); A=run('seen30-60'); B=run('T2'); C=run('T1b'); D=run('T1')
rep('practice',P0); rep('G0 (ends Jun 16-30, in no table)',G0); rep('T2 as claimed',B); rep('T1 + T1b, last - 1c',pd.concat([D,C]).sort_values('D').drop_duplicates('ev')); rep('T1 + T1b at the bid',atbid(pd.concat([D,C]).sort_values('D').drop_duplicates('ev')))
N=pd.concat([G0,D,C]).sort_values('D').drop_duplicates('ev'); rep('new evidence G0+T1+T1b, last - 1c',N); rep('new evidence G0+T1+T1b, at the bid',atbid(N)); rep('   if every open one ends No',won(N))
t2n=B[~B.ev.isin(A.ev)]; N2=pd.concat([N,t2n]).sort_values('D').drop_duplicates('ev'); rep('   plus the 18 T2 events that were not in the seen table',atbid(N2)); rep('   plus all of T2',atbid(pd.concat([N,B]).sort_values('D').drop_duplicates('ev')))
for add in (.005,.01): 
    z=atbid(N); z['c']=z.c+add; rep(f'   new evidence at the bid, entry {100*add:.1f} cent worse',z)
z=atbid(N); k=pd.Series([th(q,v) for q,v in zip(z.q,z.ev)],index=z.index); t=z.assign(k=k,x=z.pay-z.c).groupby('k').agg(n=('x','size'),lost=('pay',lambda v:int((v<.5).sum())),implied=('p',lambda v:round((1-v).sum(),1)),c=('x',lambda v:round(100*v.mean(),1))).sort_values('n',ascending=False); print(t.head(12).to_string())
