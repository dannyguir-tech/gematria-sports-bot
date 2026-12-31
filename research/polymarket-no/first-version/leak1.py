import sys; sys.path.insert(0,'/work/mm/poly/lib'); sys.path.insert(0,'/work/mm')
from rule import *; import re,datetime as dt
S='/work/mm/poly/data/'
Q=pd.concat([pd.read_parquet(S+f,columns=['id','q','end','close','open']) for f in ('metaT_census.parquet','metaT_old.parquet','metaT_new.parquet','metaT_long.parquet','metaT_census_long.parquet')]).drop_duplicates('id').set_index('id')
MO={m:i+1 for i,m in enumerate('january february march april may june july august september october november december'.split())}; MO.update({k[:3]:v for k,v in list(MO.items())})
P=re.compile(r'\b(?:by|before|on|through|until|by end of|by the end of|in)\s+(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)\.?(?:\s+(\d{1,2})(?:st|nd|rd|th)?\b)?(?:,?\s*(\d{4}))?',re.I)
import calendar
def dl(q,op):
    m=P.search(q or '')
    if not m: return np.nan
    mo=MO[m[1].lower()]; o=dt.datetime.fromtimestamp(op,dt.timezone.utc); y=int(m[3]) if m[3] else None
    try:
        if y is None:
            y=o.year; dy=int(m[2]) if m[2] else calendar.monthrange(y,mo)[1]
            if dt.datetime(y,mo,dy,tzinfo=dt.timezone.utc)<o-dt.timedelta(days=2): y+=1
        dy=int(m[2]) if m[2] else calendar.monthrange(y,mo)[1]
        return dt.datetime(y,mo,dy,tzinfo=dt.timezone.utc).timestamp()
    except ValueError: return np.nan
D=get(sys.argv[1]); D=D[(D.o0=='Yes')&D['cat'].isin(G5)&~D.neg.astype(bool)]
F=bets(D); F=F.join(Q[['q']],on='id'); F['dl']=[dl(a,b) for a,b in zip(F.q,F.open)]; F['gap']=(F.end-F.dl)/86400; F['late']=(F.tx-F.dl)/86400
print('bets',len(F)); print('all',sh(F),hy(F)); print(perf(F))
for n,z in (('question has a date, end within 2 days of it',F[F.gap.abs()<=2]),('end 3+ days after the date in the question',F[F.gap>2]),('end before that date',F[F.gap<-2]),('no date in the question',F[F.dl.isna()]),('bought after the date in the question',F[F.late>1])): print(f'{n:48s}',sh(z),hy(z,10))
print('payout of No by group: lost share',{n:round(100*(z.pay<.5).mean(),1) for n,z in (('same',F[F.gap.abs()<=2]),('later',F[F.gap>2]),('none',F[F.dl.isna()]))})
F.to_parquet('/work/mm/v_poly/bets_'+sys.argv[1].split('.')[0].replace(',','_')+'.parquet')
