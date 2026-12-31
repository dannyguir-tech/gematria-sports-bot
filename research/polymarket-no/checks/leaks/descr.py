"(a) third source for the deadline: the description of the question (11:59 PM ET date)"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import re,datetime as dt
MO={m:i+1 for i,m in enumerate('january february march april may june july august september october november december'.split())}
R1=re.compile(r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(20\d\d)?',re.I)
A=pd.read_pickle(OUT+'allbets3.pkl'); RAW=pickle.load(open(OUT+'raw_bets.pkl','rb')); E=pickle.load(open(OUT+'events_practice.pkl','rb')); D={int(m['id']):m.get('description') for e in E.values() for m in e['markets']}
def dates(x,end):
    o=[]
    for m in R1.finditer(x or ''):
        y=int(m[3]) if m[3] else None
        try:
            if y: o.append(dt.datetime(y,MO[m[1].lower()],int(m[2]),tzinfo=dt.timezone.utc).timestamp())
            else: o.append(min((dt.datetime(yy,MO[m[1].lower()],int(m[2]),tzinfo=dt.timezone.utc).timestamp() for yy in (2023,2024,2025,2026,2027)),key=lambda v:abs(v-end)))
        except ValueError: pass
    return o
g_=[]
for r in A.itertuples():
    x=D.get(r.market) or (RAW.get(r.market) or {}).get('description'); d=dates(x,r.end); g_.append(np.nan if not d else min(((r.end-v)/86400 for v in d),key=abs))
A['dgap']=g_; A['mx']=[max([(v-r.end)/86400 for v in dates(D.get(r.market) or (RAW.get(r.market) or {}).get('description'),r.end)] or [np.nan]) for r in A.itertuples()]
for t in SETS:
    W=A[A.set==t]; nd=W[W.gap.isna()]
    print('==',t,'a date in the description agrees with the stored end (2 days)',s(W[W.dgap.abs()<=2])); print('      description names dates, none agrees   ',s(W[W.dgap.abs()>2])); print('      no date in the description             ',s(W[W.dgap.isna()])); print('      no date in the question, but description agrees',s(nd[nd.dgap.abs()<=2]),'| neither',s(nd[~(nd.dgap.abs()<=2)])); ok=(W.gap.abs()<=2)|(W.dgap.abs()<=2); print('      question or description agrees         ',s(W[ok]),'| neither agrees',s(W[~ok]))
    z=W[~ok]
    if t=='practice':
        for r in z.head(40).itertuples(): print('        ',time.strftime('%F',time.gmtime(r.end)),time.strftime('%F',time.gmtime(r.close)),round(r.p,3),round(r.pay,2),r.q[:90])
