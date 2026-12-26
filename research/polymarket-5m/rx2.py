# how fast do the quotes follow Binance? average move of the Up price after a sharp Binance move, every 50 ms
import sys,glob,calendar,time; R=sys.argv[1]; import numpy as np,pandas as pd
def bz(days):
    o=[]; 
    for d in days: a=np.load(f'{R}/bn/ms20/BTC_{d}.npy'); o.append(a)
    a=pd.Series(np.concatenate(o)).ffill().bfill().values.astype('f8'); return a,calendar.timegm(time.strptime(days[0],'%Y-%m-%d'))
def go(lab,st,s,jump):
    # s: rounds x 2 x 6000 (50 ms); Binance on the same grid: last trade before the moment
    out=[]; W=60; days={}
    for r in range(len(st)):
        d=time.strftime('%Y-%m-%d',time.gmtime(st[r])); 
        if d not in days: days[d]=bz([d])
        a,q0=days[d]; i0=int(st[r]-q0)*50; g=np.arange(-20,6000+W+20); ix=np.clip(i0+(g*50)//20-1,0,len(a)-1); p=np.log(a[ix]); bb,ba=s[r].astype(float); m=(bb+ba)/2000; ok=(bb>0)&(ba<1000)&(ba>bb); m=np.where(ok,m,np.nan)
        ret=(p[2:]-p[:-2])*1e4; ret=ret[18:18+6000]        # move of the last 100 ms, in 1/100 %
        ev=np.where(np.abs(ret)>=jump)[0]; ev=ev[(ev>=600)&(ev<4600)]; last=-999
        for e in ev:
            if e-last<40: continue
            last=e
            if not (.2<m[e-20]<.8): continue
            seg=m[e-20:e+W+1]; b=p[20+e-20:20+e+W+1]
            if np.isnan(seg).any(): continue
            out.append(np.r_[np.sign(ret[e])*(seg-seg[18]),np.sign(ret[e])*(b-b[18])*1e4])
    if not out: print(lab,'no jumps'); return
    x=np.array(out); a=x[:,:W+21].mean(0)*100; b=x[:,W+21:].mean(0); fin=a[-20:].mean(); L=(np.arange(W+21)-20)*50
    print(f'== {lab}: {len(x)} jumps of {jump}+ hundredths of a percent; Up price moves {fin:.2f} cents in the end; Binance itself {b[-20:].mean():.1f}')
    print('ms after the Binance trade:',' '.join(f'{l}:{100*v/fin:.0f}%' for l,v in zip(L,a) if l in(-500,-200,-100,-50,0,50,100,150,200,250,300,400,500,600,800,1000,1500,2000,2500,3000)))
for lab,F in (('old',sorted(glob.glob(R+'/k/rx/*.npz'))),):
    st=np.concatenate([np.load(f)['st'] for f in F]); s=np.concatenate([np.load(f)['s'] for f in F]); print(len(st),'old rounds'); [go('old engine',st,s,j) for j in (1.5,3)]
F=sorted(glob.glob(R+'/k/nb/*.npy')); st=np.array([int(f.split('/')[-1][:-4]) for f in F]); s=np.stack([np.load(f) for f in F]); print(len(st),'new rounds'); [go('new engine',st,s,j) for j in (1.5,3)]
