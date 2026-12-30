# today's filters on the rebuilt days. python stat.py <first> <last> [points off]
import sys,json,glob,os; import numpy as np
S='/work/flt/now/res/'; a,b=sys.argv[1:3]; off=float(sys.argv[3])/100 if len(sys.argv)>3 else .007
ds=[os.path.basename(f)[:10] for f in sorted(glob.glob(S+'2*.mon.jsonl')) if a<=os.path.basename(f)[:10]<=b]; nd=len(ds); rs=np.random.default_rng(1); print('days',nd,ds[0],ds[-1])
def line(lbl,R):
    if len(R)<5: print(f'{lbl:44s} {len(R):6d} trades'); return
    k=np.array([r[0] for r in R]); o=[]
    for n in ('h300F','h600F','h300','h600','runner','steady'):
        y=np.array([r[1][n] for r in R])-off; o.append(100*y.mean())
        if n=='h600F': s=np.bincount(k,y,nd); c=np.bincount(k,minlength=nd); q=rs.integers(0,nd,(3000,nd)); v=s[q].sum(1)/np.maximum(1,c[q].sum(1)); lo,hi=100*np.quantile(v,[.025,.975]); won=100*(y>0).mean(); g=100*(s>0).mean(); hl=100*(y<=-.5).mean()
    print(f"{lbl:44s} {len(R):6d} trades {len(R)/nd:6.1f}/day | bot 3 s: 5 min {o[0]:+6.1f}% 10 min {o[1]:+6.1f}% [{lo:+.1f},{hi:+.1f}] | 10 s: 5 min {o[2]:+6.1f}% 10 min {o[3]:+6.1f}% runner {o[4]:+6.1f}% steady {o[5]:+6.1f}% | won {won:.0f}% lost half {hl:.0f}% green {g:.0f}%")
C=[];B={'first':[],'rand':[],'bot':[]};M={'pass':[],'strong':[]}
for i,d in enumerate(ds):
    for l in open(f'{S}{d}.call.jsonl'):
        j=json.loads(l)
        if j['rows'] and j['rows'][0]['s']==0: C.append((i,j['rows'][0]))
    for l in open(f'{S}{d}.bot.jsonl'):
        j=json.loads(l)
        for x in B:
            if x in j: B[x].append((i,j[x]))
    for l in open(f'{S}{d}.mon.jsonl'):
        j=json.loads(l)
        for x in M:
            if x in j: M[x].append((i,j[x]))
print('--- verdict of the script at a VolTrak-like call (100 holders, $10K cap, $10K in 5 min)'); line('every call',C)
for md in sorted({r[1]['mode']+' / '+str(r[1]['kind']) for r in C}): line('  '+md,[r for r in C if r[1]['mode']+' / '+str(r[1]['kind'])==md])
for lo,hi in ((0,30),(30,50),(50,70),(70,85),(85,101)): line(f'  crash odds {lo}-{hi}%',[r for r in C if r[1]['odds'] is not None and lo<=r[1]['odds']<hi])
for g in sorted({str(r[1].get('grade')) for r in C}): line('  grade '+g,[r for r in C if str(r[1].get('grade'))==g])
print('--- paper bot rules'); [line('  '+dict(first='any active coin, first moment',rand='any active coin, random moment',bot='BOT SAYS BUY')[x],B[x]) for x in B]
print('--- Scan tab'); [line('  '+dict(**{'pass':'coin passes the list filter','strong':'STRONG alert'})[x],M[x]) for x in M]; hi=[r for r in M['strong'] if r[1]['s']>=60]; line('  STRONG alert, coin 60 s or older',hi); line('  STRONG alert, score 8 or more',[r for r in M['strong'] if r[1]['score']>=8])
