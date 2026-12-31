exec(open('/work/mm/v2_check/luck/common.py').read())
import heapq
W=pd.read_pickle(HERE+'all_once.pkl').sort_values(['D','ft']).reset_index(drop=True)
S={t:pickle.load(open(V+f'set_{t}.pkl','rb')) for t in ('T1','T1b','T2')}; Mp,Zp,Tp=practice(); TA={**Tp,**S['T2'][2],**S['T1'][2],**S['T1b'][2]}
J0=int(W.ft.min()//86400); J1=int(W.close.max()//86400)+2; 
# daily value of one share of every bet, from the day of the purchase until the day before settlement (last trade), then the payout
PATH=[]
for r in W.itertuples():
    t,bn,pn=TA[r.market][:3]; a=int(r.ft//86400); b=max(a,int(r.close//86400)); e=(np.arange(a,b)+1)*86400.; PATH.append(pn[np.maximum(np.searchsorted(t,e,side='right')-1,0)])
dayin=(W.ft//86400).astype(int).values; dayout=np.maximum(dayin,(W.close//86400).astype(int).values); cost=W.c.values; payv=W.pay.values
def pot(idx,shift,stake,pay=None,T0=None,T1=None,marked=True,order=None,ft=None,close=None):
    """idx = bets in order of time, shift = days added to each; stake of the settled money per bet, no bet when cash is used up (as in the frozen book()).
    returns daily marked equity from day T0 to T1, list of accepted bets"""
    pay=payv[idx] if pay is None else pay; f=W.ft.values[idx]/86400+shift; c_=W.close.values[idx]/86400+shift; o=np.argsort(f,kind='stable'); cash=eq=1.; H=[]; A_=[]
    for j in o:
        while H and H[0][0]<=f[j]: x=heapq.heappop(H); cash+=x[1]; eq+=x[2]
        s=stake*eq
        if s>cash+1e-12: continue
        v=s*pay[j]/cost[idx[j]]; cash-=s; heapq.heappush(H,(c_[j]+1,v,v-s)); A_.append((j,s,v))
    T0=int(f.min()) if T0 is None else T0; T1=int(c_.max())+1 if T1 is None else T1; n=T1-T0+1; E=np.zeros(n+1); 
    for j,s,v in A_:
        i=idx[j]; a=dayin[i]+int(shift[j])-T0; b=dayout[i]+int(shift[j])-T0
        if marked and b>a:
            p=PATH[i]*(s/cost[i])-s; aa=max(a,0); bb=min(b,n)
            if bb>aa: E[aa:bb]+=p[aa-a:bb-a]
        if b<n: E[max(b,0)]+=0; E[n]+=0
        if b<n: STEP[max(b,0)]+=v-s
    return E[:n],A_
def run(idx,shift,stake,pay=None,T0=None,T1=None,marked=True):
    global STEP
    f=W.ft.values[idx]/86400+shift; T0=int(f.min()) if T0 is None else T0; T1=int((W.close.values[idx]/86400+shift).max())+1 if T1 is None else T1; STEP=np.zeros(T1-T0+2); E,A_=pot(idx,shift,stake,pay,T0,T1,marked); return 1+E+np.cumsum(STEP)[:len(E)],A_,T0
