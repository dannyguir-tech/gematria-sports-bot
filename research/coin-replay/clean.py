# Repairs one-trade price spikes and dust trades in the pool part of bin_sep and bin_oct.
import numpy as np,json,sys
for d in ('bin_sep','bin_oct'):
    m=json.load(open(d+'/meta.json')); st=np.array(m['starts'])
    q=np.fromfile(d+'/q.bin','f8'); b=np.fromfile(d+'/b.bin','f8'); amm=np.fromfile(d+'/amm.bin','u1').astype(bool); sol=np.fromfile(d+'/sol.bin','f8'); ci=np.fromfile(d+'/ci.bin','i4')
    K=206.9e6*84.99; p=q/b; lp=np.log(p); same=np.zeros(len(p),bool); same[1:-1]=(ci[1:-1]==ci[:-2])&(ci[1:-1]==ci[2:])&amm[1:-1]&amm[:-2]&amm[2:]
    dprev=np.zeros(len(p)); dnext=np.zeros(len(p)); dprev[1:]=np.abs(lp[1:]-lp[:-1]); dnext[:-1]=np.abs(lp[1:]-lp[:-1])
    tiny=amm&(sol<0.002); spike=same&(dprev>.08)&(dnext>.08); across=np.zeros(len(p)); across[1:-1]=np.abs(lp[2:]-lp[:-2]); spike&=across<.03
    print(d,'amm trades',int(amm.sum()),'tiny',int(tiny.sum()),'one-trade spikes',int(spike.sum()), 'median |step| amm %.4f curve %.4f'%(np.median(dprev[amm]),np.median(dprev[~amm])))
    bad=tiny|spike; bad[st[:-1]]=False
    # carry the last good state forward (only inside the same coin and the same venue)
    idx=np.arange(len(p)); idx[bad]=0; idx=np.maximum.accumulate(np.where(bad,0,idx)); ok=(ci[idx]==ci)&(amm[idx]==amm); use=bad&ok
    q[use]=q[idx[use]]; b[use]=b[idx[use]]; q.tofile(d+'/q.bin'); b.tofile(d+'/b.bin')
    # jump at migration: last curve price vs first pool price
    g=[];
    first=np.where(amm[1:]&~amm[:-1]&(ci[1:]==ci[:-1]))[0]; r=(q[first+1]/b[first+1])/(q[first]/b[first]); print('  pool price / last curve price at migration: median %.3f, 10-90%% %.3f..%.3f, n=%d'%(np.median(r),*np.quantile(r,[.1,.9]),len(r)))
