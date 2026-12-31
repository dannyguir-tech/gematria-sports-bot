"(a) do questions that settled early have their stored end pulled forward? compare text date, stored end and settlement for ALL questions of the lists"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import re,datetime as dt,collections
src=open(V+'clean.py').read(); a=src.index('MO={'); b=src.index('opn={}'); exec(src[a:b])
SETS['G0']=(*pickle.load(open(OUT+'set_G0.pkl','rb')),30,120)
for t in ('practice','T2','G0','T1','T1b'):
    M,Z,T,now,_,_=SETS[t]; R=[]
    for i,m in M.items():
        z=[x for x in Z.get((m['ev'],int(m['end']//86400)),[]) if x>0]; op=min(z) if z else m['end']-90*86400; q=qdate(m['q'],op)
        if q is None: continue
        R.append((i,(m['end']-q)/86400,((m['close'] or now)-m['end'])/86400,m['no'],((m['close'] or now)-q)/86400,bool(m['close'])))
    D=pd.DataFrame(R,columns='i gap late no lateq closed'.split()); D['yes']=D.no<.5; c=D[D.closed]
    E1=c[c.lateq<-2]  # settled 2+ days before the text date = something happened early
    print('==',t,'dated questions',len(D),'| settled 2+ days before the text date:',len(E1),'of these Yes',int(E1.yes.sum()),'| stored end pulled forward by 2+ days in',int((E1.gap<-2).sum()),'of which Yes',int((E1[E1.gap<-2]).yes.sum()),'| stored end within a day of the settlement',int(((E1.gap<-2)&(E1.late.abs()<=1.5)).sum()))
    L=c[c.lateq>=-2]; print('      settled at/after the text date',len(L),'stored end 2+ days earlier than the text',int((L.gap<-2).sum()),'later',int((L.gap>2).sum()))
    x=E1[(E1.gap<-2)&(E1.late.abs()<=1.5)]
    for r in x.head(12).itertuples(): m=M[r.i]; print('         ',m['q'][:80],'| end',time.strftime('%F %H:%M',time.gmtime(m['end'])),'settled',time.strftime('%F %H:%M',time.gmtime(m['close'])),'No pays',m['no'],'in T',r.i in T)
