#!/usr/bin/env python
"""FINAL RULE 1 (lane carry): funding ranking book. Long the perps with the lowest past funding, short those with the highest, about 105 small positions.
usage: python -I final_1.py <perp dir> <spot dir> <from YYYY-MM-DD> <to YYYY-MM-DD> [cost multiplier=1] [extra delay in hours=0]
Every day at 01:00 UTC, with data up to the end of hour 00:00-01:00, orders at the open of hour 01:00 (+ delay). The spot dir is not used.
Written without the research engine (own accounting in coin quantities), works on any panel of the same shape."""
import sys,os;sys.path.insert(0,'/work/mm')
import lib,numpy as np,warnings;warnings.simplefilter('ignore')
from scipy.stats import rankdata
# ---- frozen settings
LOOK=(72,168,336)      # hours of past funding
TOP,FLOOR,AGE=150,5e6,720  # most traded coins, lowest median daily volume in USDT, hours since the first trade
VMIN=.015              # coins that move less than 1.5% a day are left out (stable coins, gold)
IN,OUT=.30,.45         # open inside the outer 30%, keep until outside the outer 45%
CLIP=(.02,.30);CAP=.05 # volatility limits for the size, largest weight of one coin
GROSS=1.;BAND=.5       # each side = 100% of the money, trade only when the weight is more than 50% away from target
MAXG=2.                # after the day's orders the total open size may not exceed 2x the money
MM=.05                 # liquidation when equity falls under 5% of the open positions
def main(pd_,frm,to,cmult=1.,delay=0,quiet=False):
    P=lib.Panel(pd_);N=P.N;end=min(P.T,int(P.last.max())+1);d0=P.at(frm)//24;d1=min(P.at(to)//24,end//24-1);first=P.first;last=np.where(P.last<end-30,P.last,-1)   # hour in which a coin stopped trading (-1: still alive at the end of the data)
    q=np.zeros(N);px=np.zeros(N);side=np.zeros(N,int);E=1.;ret=[];days=[];S=dict(trades=0,turn=0.,fund=0.,cost=0.,price=0.,worst=0.,pos=[],gross=[],dead=0);cst=np.full(N,.0035);ruined=False
    for D in range(d0,d1+1):
        h0=24*D;O=np.asarray(P.o[h0:h0+24],float);C=np.asarray(P.c[h0:h0+24],float);H=np.asarray(P.h[h0:h0+24],float);L=np.asarray(P.l[h0:h0+24],float);F=np.nan_to_num(np.asarray(P.fr[h0:h0+24],float));E0=E;want=None
        for k in range(24):
            if ruined: break
            o=O[k];held=q!=0
            if held.any():                                       # mark at the open, then funding on what was held before this moment
                ok=held&np.isfinite(o);g=(q[ok]*(o[ok]-px[ok])).sum();E+=g;S['price']+=g;px[ok]=o[ok]
                f=(q[held]*px[held]*F[k,held]).sum();E-=f;S['fund']-=f
            if k==1+delay and want is not None:                  # trade at the open
                tr=np.isfinite(o);w=np.where(held,q*px/E,0.);tgt=np.where(side!=0,want,0.)
                go=tr&(((tgt==0)&(w!=0))|((tgt!=0)&((tgt*w<=0)|(np.abs(tgt-w)>BAND*np.abs(tgt)))))
                size=np.abs(np.where(go,tgt,w)).sum()
                if size>MAXG:                                    # too large in total: put the positions that outgrew their target the most back to target, one by one
                    over=np.where(tr&(tgt!=0)&~go,np.abs(w)/np.maximum(np.abs(tgt),1e-12),0.)
                    for j in np.argsort(-over,kind='stable'):
                        if size<=MAXG or over[j]<=1: break
                        go[j]=True;size-=abs(w[j])-abs(tgt[j])
                c=(np.abs(tgt-w)[go]*E*cst[go]*cmult).sum();S['trades']+=int(go.sum());S['turn']+=np.abs(tgt-w)[go].sum();q[go]=tgt[go]*E/o[go];px[go]=o[go];E-=c;S['cost']+=c
            held=q!=0
            if held.any():
                adv=np.where(q>0,L[k],H[k]);adv=np.where(np.isfinite(adv),adv,px);worst=np.minimum(q*(adv-px),0)[held].sum();G=(np.abs(q)*px)[held].sum();S['worst']=min(S['worst'],worst/E)
                if E+worst<MM*G: E=1e-9;q[:]=0;ruined=True;print('LIQUIDATED',P.time[h0+k]);break
                dead=held&(last==h0+k)                            # the coin stops trading: last close, 1% worse, plus the normal cost
                if dead.any():
                    c=C[k];g=(q[dead]*(c[dead]-px[dead])).sum();x=(np.abs(q[dead])*c[dead]*(.01+cst[dead]*cmult)).sum();E+=g-x;S['price']+=g;S['cost']+=x;q[dead]=0;side[dead]=0;S['dead']+=int(dead.sum())
            if k==0:                                             # decision with everything known at the end of hour 00:00-01:00
                t=h0+1;c=C[0];liq=np.nan_to_num(P.liq(t));b=np.arange(h0,-1,-24)[:31][::-1];cl=np.log(np.asarray(P.c[b],float));r=np.diff(cl,axis=0)
                vol=np.nanstd(r,0,ddof=1);nr=np.isfinite(r).sum(0)
                el=np.isfinite(c)&(t-first>=AGE)&(liq>=FLOOR)&(nr>=20)&(vol>=VMIN);e=np.flatnonzero(el);e=e[np.argsort(-liq[e],kind='stable')][:TOP]
                if len(e)>=20 and t>=max(LOOK):
                    FR=np.nan_to_num(np.asarray(P.fr[t-max(LOOK):t,:][:,e],float));sc=np.zeros(len(e))
                    for w in LOOK: sc+=rankdata(np.round(FR[-w:].sum(0),9))/len(e)/len(LOOK)
                    pct=np.full(N,.5);pct[e]=(rankdata(np.round(sc,9)+1e-7*rankdata(liq[e])/len(e))-.5)/len(e);inu=np.zeros(N,bool);inu[e]=True
                    old=side;side=np.where(inu&(pct<=IN),1,np.where(inu&(pct>=1-IN),-1,np.where(inu&(old==1)&(pct<=OUT),1,np.where(inu&(old==-1)&(pct>=1-OUT),-1,0))))
                    iv=1/np.clip(vol,*CLIP);want=np.zeros(N)
                    for s in (1,-1):
                        m=side==s
                        if m.any(): want[m]=s*np.minimum(iv[m]/iv[m].sum()*GROSS,CAP)
                    cst=lib.cost(liq)
        if not ruined:
            held=q!=0;c=C[23];ok=held&np.isfinite(c);g=(q[ok]*(c[ok]-px[ok])).sum();E+=g;S['price']+=g;px[ok]=c[ok]
            if D==d1 and held.any(): x=(np.abs(q)*px*cst)[held].sum()*cmult;E-=x;S['cost']+=x      # everything is closed on the last day
            S['pos'].append(int(held.sum()));S['gross'].append((np.abs(q)*px)[held].sum()/E)
        ret.append(E/E0-1);days.append(np.datetime64('2020-01-01')+D)
    return np.array(ret),np.array(days),S
if __name__=='__main__':
    a=sys.argv;r,d,S=main(a[1],a[3],a[4],float(a[5]) if len(a)>5 else 1.,int(a[6]) if len(a)>6 else 0);here=os.path.dirname(os.path.abspath(__file__));tag='' if len(a)<=5 else '_c'+a[5]+('_d'+a[6] if len(a)>6 else '')
    with open(f'{here}/final_1_{a[3]}_{a[4]}{tag}.csv','w') as f: f.write('date,ret\n');f.writelines(f'{x},{y:.8f}\n' for x,y in zip(d,r))
    lib.report(r,d,'final_1 funding ranking book');n=len(r)
    print(f"  per day: {S['trades']/n:.1f} trades, turnover {S['turn']/n:.2f} of the money; average positions {np.mean(S['pos']):.0f}, open size {np.mean(S['gross']):.2f}x (max {np.max(S['gross']):.2f}x); worst case inside one hour {100*S['worst']:.1f}%; coins that died while held {S['dead']}")
