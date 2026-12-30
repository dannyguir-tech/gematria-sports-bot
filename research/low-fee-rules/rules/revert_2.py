#!/usr/bin/env python
"""Rule 2 "crash bids, three times a day by hand" (frozen).  usage: final_2.py <perp dir> <spot dir> <from YYYY-MM-DD> <to YYYY-MM-DD>
Resting buy orders 12 / 20 % under the last price on the 10 most traded USDT perpetuals, renewed at 00:00, 08:00 and 16:00 UTC;
whatever was filled is sold at market at the next of these times. Never more than 1x the account. Needs only the hourly panel, computes everything itself.
Writes final_2_<from>_<to>.csv (date,ret) and final_2_<from>_<to>_fills.csv next to this file."""
import os,sys,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE)); import lib

NAME='final_2'
TOP=10                    # number of coins, by median daily volume of the 30 full days before today
DEPTH=(.12,.20)           # bids this far under the last hourly close
EVERY=8; OFFSET=0         # orders are renewed when (hour of the panel - OFFSET) % EVERY == 0, hour 0 = 2020-01-01 00:00 UTC
FLOOR=5e6                 # smallest allowed median daily volume (USDT)
VOLCAP=8.                 # no bid on a coin whose volume of the last 24 hours is this many times its median day or more
THROUGH=.0005             # a bid counts as filled only when the low is at least this far under it
MAKER=.0002               # fee of a filled resting order
GROSS=1.                  # all bids + positions together, as a multiple of the account

def simulate(P,a,b,top=TOP,depth=DEPTH,every=EVERY,offset=OFFSET,floor=FLOOR,volcap=VOLCAP,through=THROUGH,gross=GROSS,costx=1.,late=0,renew=None,skip=()):
    """hours a..b-1 of the panel, account starts at 1. returns daily returns (00:00 open to 00:00 open), first hour of each day, fills, deepest fall inside an hour.
    late = extra hours before a sale; renew = optional boolean array (hour -> orders are renewed), both only for stress tests"""
    nx=len(depth); cash=1.; lots=[]; bids=[]; fills=[]; daily=[]; days=[]; eq_day=1.; peak=1.; deepest=0.; last=P.last; seen={}
    skipj={P.idx[s] for s in skip if s in P.idx}
    for t in range(a,b+1):
        end=t==b
        have=t<P.T                                     # the panel may stop exactly at the end of the range: then use the last closes
        is_new=(renew[t] if renew is not None and t<len(renew) else (t-offset)%every==0) or end
        if t%24==0 and not end:                        # list of the day, from the 30 full days before today
            v=np.nansum(np.asarray(P.qv[t-720:t],dtype=float).reshape(30,24,P.N),1); med=np.median(v,0); order=np.argsort(-med,kind='stable')[:top]; uni=[int(j) for j in order if med[j]>=floor and int(j) not in skipj]; fee=lib.cost(med,'perp')
        # 1) positions: funding at the start of the hour, then sales
        keep=[]; value=0.
        for L in lots:
            j=L['j']; p=float(P.o[t,j]) if have else np.nan; dead=t>last[j] or not have
            if p>0: L['mark']=p
            f=float(P.fr[t,j]) if have else 0.
            if f==f: cash-=L['q']*L['mark']*f
            if is_new and L['due'] is None: L['due']=t+late
            if dead or end or (L['due'] is not None and t>=L['due'] and p>0):
                px=L['mark']*(.99 if (t>last[j] and have) else 1.); cash+=L['q']*px*(1-costx*fee[j]); fills.append((L['t'],j,L['x'],L['px'],L['amt'],t,px))
            else: keep.append(L); value+=L['q']*L['mark']
        lots=keep; E=cash+value
        if (t-a)%24==0 and t>a: daily.append(E/eq_day-1); days.append(t-24); eq_day=E
        peak=max(peak,E)
        if end: break
        # 2) new bids
        if is_new:
            bids=[]; amt=max(0.,gross*E-value)/top/nx; v24=np.nansum(np.asarray(P.qv[t-24:t][:,uni],dtype=float),0) if uni else []
            held={L['j'] for L in lots}
            for i,j in enumerate(uni):
                ref=float(P.c[t-1,j])
                if ref>0 and v24[i]<volcap*med[j] and j not in held: bids+=[[j,ref*(1-x),amt,x] for x in depth]
        # 3) what the hour does with them
        low=E-value; rest=[]; inside=cash
        for j,B,A,x in bids:
            lo=float(P.l[t,j]); op=float(P.o[t,j])
            if lo<=B*(1-through) and op>0:
                px=min(B,op); lots.append(dict(j=j,q=A/px,px=px,mark=px,t=t,due=None,x=x,amt=A/E)); cash-=A*(1+MAKER)
            else: rest.append([j,B,A,x])
        bids=rest; inside=cash
        for L in lots:
            lo=float(P.l[t,L['j']]); inside+=L['q']*(lo if lo>0 else L['mark']); cl=float(P.c[t,L['j']]); L['mark']=cl if cl>0 else L['mark']
        deepest=min(deepest,inside/peak-1)
    return np.array(daily),np.array(days),fills,deepest

def main():
    if len(sys.argv)<5: sys.exit(__doc__)
    P=lib.Panel(sys.argv[1]); d0,d1=sys.argv[3],sys.argv[4]; a=P.at(d0); b=min(P.at(d1)+24,P.T//24*24)
    if a<24*31: sys.exit('needs at least 31 days of data before <from>')
    r,h,fills,deep=simulate(P,a,b); dates=P.time[h].astype('datetime64[D]')
    with open(f'{HERE}/{NAME}_{d0}_{d1}.csv','w') as f: f.write('date,ret\n'); f.writelines(f'{d},{x:.10f}\n' for d,x in zip(dates,r))
    with open(f'{HERE}/{NAME}_{d0}_{d1}_fills.csv','w') as f:
        f.write('bought_hour,coin,depth,price,share_of_account,sold_hour,sold_price\n'); f.writelines(f'{P.time[t]},{P.names[j]},{x},{px:.10g},{am:.6f},{P.time[min(s,P.T-1)]},{sp:.10g}\n' for t,j,x,px,am,s,sp in fills)
    out=lib.report(r,dates,NAME); g=np.array([f[6]/f[3]-1 for f in fills]) if fills else np.zeros(1); w=np.sort(r)[::-1]; x10=r.copy(); x10[np.argsort(-r)[:10]]=0
    print(f"   fills {len(fills)} ({len(fills)/max(1,len(r))*30.4:.0f} a month), {100*(g>0).mean():.0f}% sold higher, average move {100*g.mean():.2f}%; days with a result other than 0: {100*np.mean(np.abs(r)>1e-9):.0f}%; deepest point inside an hour (all lows at once) {100*deep:.0f}%; per year without the 10 best days {100*(np.prod(1+x10)**(365/len(r))-1):.1f}%")
if __name__=='__main__': main()
