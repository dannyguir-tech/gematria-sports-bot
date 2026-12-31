exec(open('/work/mm/v_poly/vb.py').read())
import re,datetime as dt
M,Z,T=practice()
MO={m:i+1 for i,m in enumerate('january february march april may june july august september october november december'.split())}; MO.update({k[:3]:v for k,v in list(MO.items())}); MO['sept']=9
P1=re.compile(r'\b(by end of|by the end of|by|before|on|through|until|in|end of|after)\s+(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec)\b\.?(?:\s+(\d{1,2})(?:st|nd|rd|th)?(?!\d))?(?:,?\s*(\d{4}))?',re.I)
P2=re.compile(r'\b(by end of|by the end of|before|in|by|during|end of)\s+(20\d\d)\b',re.I)
def qdate(q,op):
    "last day the question allows, from its text; None if it names none"
    m=P1.search(q or ''); o=dt.datetime.fromtimestamp(op,dt.timezone.utc)
    if m:
        w=m[1].lower(); mo=MO[m[2].lower()]; y=int(m[4]) if m[4] else None; d=int(m[3]) if m[3] else None
        def mk(y):
            if d: x=dt.datetime(y,mo,d,tzinfo=dt.timezone.utc); return x-dt.timedelta(days=1) if w=='before' else x
            if w=='before': return dt.datetime(y,mo,1,tzinfo=dt.timezone.utc)-dt.timedelta(days=1)
            return dt.datetime(y,mo,calendar.monthrange(y,mo)[1],tzinfo=dt.timezone.utc)
        try:
            if y: return mk(y).timestamp()
            x=mk(o.year); return (x if x>=o-dt.timedelta(days=2) else mk(o.year+1)).timestamp()
        except ValueError: return None
    m=P2.search(q or '')
    if m: y=int(m[2]); return dt.datetime(y-1 if m[1].lower()=='before' else y,12,31,tzinfo=dt.timezone.utc).timestamp()
    return None
opn={}
for (ev,day),v in Z.items(): opn[ev,day]=min(v)
for lo,hi,a,b in ((.9,.985,30,120),(.95,.985,30,120),(.9,.985,30,60),(.9,.985,60,120),(.9,.985,14,30)):
    W=bets(M,Z,T,lo,hi,a,b); W['qd']=[qdate(r.q,opn.get((r.ev,int(r.end//86400)),r.D)) for r in W.itertuples()]; W['gap']=(W.end-W.qd.astype(float))/86400
    print(f'== No {lo}-{hi}, {a}-{b} days: {line(W)}')
    print('   end = date in the question (within 2 days) ',line(W[W.gap.abs()<=2])); print('   end 3+ days after it                      ',line(W[W.gap>2])); print('   end 3+ days before it                     ',line(W[W.gap<-2])); print('   no date in the question                   ',line(W[W.gap.isna()]))
W=bets(M,Z,T,.9,.985,30,120); W['qd']=[qdate(r.q,opn.get((r.ev,int(r.end//86400)),r.D)) for r in W.itertuples()]; W['gap']=(W.end-W.qd.astype(float))/86400
print(W[W.gap>2].assign(e=pd.to_datetime(W.end,unit='s').dt.date)[['q','e','gap','p','pay']].round(1).head(25).to_string()); print(W[W.gap<-2].assign(e=pd.to_datetime(W.end,unit='s').dt.date)[['q','e','gap','p','pay']].round(1).head(12).to_string()); print(W[W.gap.isna()].assign(e=pd.to_datetime(W.end,unit='s').dt.date)[['q','e','p','pay']].sample(25,random_state=2).to_string())
