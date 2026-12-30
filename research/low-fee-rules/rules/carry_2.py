#!/usr/bin/env python
"""FINAL RULE 2 (lane carry): dollars at 4.5% a year, and only while the futures buyers pay well: buy BTC and ETH and short the same amount as a perp (no price risk), collect the funding.
usage: python -I final_2.py <perp dir> <spot dir> <from YYYY-MM-DD> <to YYYY-MM-DD> [cost multiplier=1] [extra delay in hours=0] [rate on idle dollars=0.045]
Checks at the end of hours 0, 8, 16 UTC (after the settlement at the start of those hours), orders at the open of the next hour. Own accounting, no research engine."""
import sys,os;sys.path.insert(0,'/work/mm')
import lib,numpy as np,warnings;warnings.simplefilter('ignore')
COINS=('BTCUSDT','ETHUSDT');LOOK=168       # hours of past funding
ENTER,LEAVE=4.,2.                          # average funding in 0.01% per day: open at 4 or more (14.6% a year), close under 2 (7.3% a year)
COLL,COLLMIN=1/3,.15                       # futures money = 1/3 of the short; under 15% both legs are cut back to restore 1/3
MM=.03                                     # liquidation when the futures money falls under 3% of the short
def main(pd_,sd_,frm,to,cmult=1.,delay=0,rate=.045):
    P=lib.Panel(pd_);Q=lib.Panel(sd_);t0=P.at(frm);n=len(COINS);t1=min(P.at(to)+24,P.T,1+min(min(P.last[P.idx[c]],Q.last[Q.idx[c]]) for c in COINS));t1=t0+(t1-t0)//24*24;a=max(0,t0-24*31)
    def col(X,name,arr,j): v=np.asarray(arr[a:t1,j],float).copy();lo,hi=max(0,X.first[j]),X.last[j];h=np.arange(a,t1);v[(h<lo)|(h>hi)]=np.nan;return v      # the spot panel holds wrapped 2017-2019 rows outside first..last
    jp=[P.idx[c] for c in COINS];js=[Q.idx[c] for c in COINS]
    po,ph,fr=[np.stack([col(P,c,x,j) for c,j in zip(COINS,jp)],1) for x in (P.o,P.h,P.fr)];fr=np.nan_to_num(fr);so,sc,pc=np.stack([col(Q,c,Q.o,j) for c,j in zip(COINS,js)],1),np.stack([col(Q,c,Q.c,j) for c,j in zip(COINS,js)],1),np.stack([col(P,c,P.c,j) for c,j in zip(COINS,jp)],1)
    q=np.zeros(n);f=np.zeros(n);s=np.zeros(n);U=1.;E=1.;ret=[];E0=1.;todo=np.zeros(n,int);when=-1;cut=False;S=dict(trades=0,fund=0.,cost=0.,interest=0.,inv=0.,cuts=0,liq=0);cp=np.full(n,.0006);cs=np.full(n,.0011)
    for t in range(t0,t1):
        i=t-a;h=q>0
        ok=h&np.isfinite(po[i]);U-=(q[ok]*(po[i,ok]-f[ok])).sum();f[ok]=po[i,ok];ok=h&np.isfinite(so[i]);s[ok]=so[i,ok]      # U = all dollars incl. open result of the shorts
        x=(q*f*fr[i])[h].sum();U+=x;S['fund']+=x                                                                         # funding on what was held before this hour
        if (t-t0)%24==0 or t==t0:
            for k in range(n): cp[k]=lib.cost(P.liq(t,jp[k]))*cmult;z=np.asarray(Q.qv[max(0,t-720):t,js[k]]);cs[k]=lib.cost(np.nanmedian(np.nansum(z[len(z)%24:].reshape(-1,24),1)) if len(z)>=24 else 0,'spot')*cmult
        tr=np.isfinite(po[i])&np.isfinite(so[i])
        if when==t:
            for k in range(n):
                if todo[k]<0 and q[k]>0 and tr[k]: c=q[k]*(f[k]*cp[k]+s[k]*cs[k]);U+=q[k]*s[k]-c;S['cost']+=c;q[k]=0;S['trades']+=2
            E=U+(q*s).sum()
            for k in range(n):
                if todo[k]>0 and q[k]==0 and tr[k]: z=E/(1+COLL)/n;q[k]=z/so[i,k];s[k]=so[i,k];f[k]=po[i,k];c=z*cs[k]+q[k]*f[k]*cp[k];U-=z+c;S['cost']+=c;S['trades']+=2
            when=-1
        if cut and tr[q>0].all():
            N=(q*f).sum();E=U+(q*s).sum();w=min(1.,E/(1+COLL)/N) if N>0 else 1.;z=q*(1-w);c=(z*(f*cp+s*cs)).sum();U+=(z*s).sum()-c;S['cost']+=c;q-=z;S['cuts']+=1;cut=False
        N=(q*f).sum()
        if N>0:
            hi=np.where(np.isfinite(ph[i]),np.maximum(ph[i],f),f)
            if U-(q*(hi-f)).sum()<MM*(q*hi).sum(): S['liq']+=1;U=(q*s*(1-cs)).sum();q[:]=0;N=0.;print('LIQUIDATED',P.time[t])
        x=max(0.,U-COLL*N)*rate/8760;U+=x;S['interest']+=x;S['inv']+=N/(U+(q*s).sum())
        cl=np.where(np.isfinite(pc[i]),pc[i],f);cut=N>0 and U-(q*(cl-f)).sum()<COLLMIN*(q*cl).sum()
        if t%8==0 and t+1+delay<t1:
            F=fr[max(0,i-LOOK+1):i+1].sum(0)/(LOOK/24)*1e4;todo=np.where((q>0)&(F<LEAVE),-1,np.where((q==0)&(F>=ENTER)&np.isfinite(sc[i])&np.isfinite(pc[i])&(np.abs(pc[i]/sc[i]-1)<.03),1,0))
            if (todo!=0).any(): when=t+1+delay
        if (t-t0)%24==23:
            v=np.where(np.isfinite(sc[i]),sc[i],s);E=U-(q*(cl-f)).sum()+(q*v).sum()
            if t==t1-1: E-=(q*(cl*cp+v*cs)).sum()
            ret.append(E/E0-1);E0=E
    days=np.datetime64(frm,'D')+np.arange(len(ret));S['inv']/=max(1,t1-t0);return np.array(ret),days,S
if __name__=='__main__':
    a=sys.argv;r,d,S=main(a[1],a[2],a[3],a[4],float(a[5]) if len(a)>5 else 1.,int(a[6]) if len(a)>6 else 0,float(a[7]) if len(a)>7 else .045);here=os.path.dirname(os.path.abspath(__file__));tag='' if len(a)<=5 else '_'+'_'.join(a[5:])
    with open(f'{here}/final_2_{a[3]}_{a[4]}{tag}.csv','w') as f: f.write('date,ret\n');f.writelines(f'{x},{y:.8f}\n' for x,y in zip(d,r))
    lib.report(r,d,'final_2 BTC/ETH funding or dollars');base=1.045**(len(r)/365)-1
    print(f"  extra over dollars at 4.5%: {100*((1+np.prod(1+r)-1)/(1+base)-1)/(len(r)/365):.2f}% a year; short size {S['inv']:.2f} of the money on average, orders {S['trades']}, margin repairs {S['cuts']}, liquidations {S['liq']}, funding {100*S['fund']:.1f}%, interest {100*S['interest']:.1f}%, costs {100*S['cost']:.1f}%")
