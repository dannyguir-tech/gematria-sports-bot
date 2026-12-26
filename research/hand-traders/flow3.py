# same accounting, split into coins that stayed on the curve (closed system: every coin sold there was bought there) and coins that went to the pool; completeness check per coin
import sys,os,numpy as np,pandas as pd,time
S=sys.argv[1]; k_,n_=int(sys.argv[2]),int(sys.argv[3]); O=S+'/people'; tt=time.time(); sys.argv=['x','B','0','1']; src=open(S+'/copy/drive.py').read().split("if __name__=='__main__':")[0].replace("os.path.dirname(os.path.dirname(os.path.abspath(__file__)))",repr(S)); exec(compile(src,'drive','exec'))
KC=30.0*1.073e9
B=pd.read_parquet(O+'/w_B.parquet'); hum=(B.early<.25)&(B.mhold>=30)&(B.fast<.2)&(B.nosell<.5)&(B.n/B.ndays<=60)&(B.nh<=20); HW=np.sort(B.w[hum].values.astype('u8')); BW=np.sort(B.w[~hum].values.astype('u8')); isin=lambda a,s: s[np.minimum(np.searchsorted(s,a),len(s)-1)]==a
TIER=np.array([420,1470,2460,3440,4420,9820,14740,19650,24560,29470,34380,39300,44210,49120,54030,98240.]); TF=np.array([.0125,.012,.0115,.011,.0105,.01,.0095,.009,.0085,.008,.0075,.007,.0065,.006,.0055,.005,.003]); R=[]; C=[]
for b in range(k_,64,n_):
    d=load(b); ID=d['id'].astype('i8'); keep=t0[ID]<END-86400; d={x:v[keep] for x,v in d.items()}; ID=d['id'].astype('i8'); T=d['ts'].astype('f8'); W=d['w'].astype('u8'); buy=d['buy'].astype(bool); s=d['sol'].astype('f8'); x=d['tok'].astype('f8'); a=d['amm'].astype(bool); q=d['q'].astype('f8')
    st=np.flatnonzero(np.r_[True,ID[1:]!=ID[:-1]]); en=np.r_[st[1:],len(ID)]-1; sg=np.where(buy,x,-x); cv=~a; net=np.add.reduceat(np.where(cv,sg,0),st); grad=np.add.reduceat(a.astype('i8'),st)>0
    lastcurve=np.maximum.reduceat(np.where(cv,np.arange(len(ID)),-1),st); ok0=lastcurve>=0; out=np.where(ok0,1.073e9-KC/q[np.maximum(lastcurve,0)],np.nan); full=np.abs(net-out)<=.01*np.maximum(out,1e7)
    vol=np.add.reduceat(s,st); mcmax=np.maximum.reduceat(np.where(cv,q*q/KC*1e9,0),st); cid=ID[st]; C.append(pd.DataFrame({'id':cid,'grad':grad,'full':full,'vol':vol,'n':en-st+1}))
    G=dict(zip(cid,grad)); fl=pd.Series(full,index=cid); gr=pd.Series(grad,index=cid)
    with np.errstate(all='ignore'): mc=np.nan_to_num(s/x*1e9,nan=0,posinf=0)
    f=np.where(a,TF[np.searchsorted(TIER,mc,side='right')],.0125); pay=np.where(buy,s*(1+f),0); get=np.where(~buy,np.where(a,s,s*(1-f)),0); fee=np.where(buy,s*f,np.where(a,s*f/(1-f),s*f))
    g=pd.DataFrame({'id':ID,'w':W,'pay':pay,'get':get,'bt':np.where(buy,x,0),'st':np.where(~buy,x,0),'fee':fee,'t':np.where(buy,T,np.inf)}).groupby(['id','w'],sort=False).agg(pay=('pay','sum'),get=('get','sum'),bt=('bt','sum'),st=('st','sum'),fee=('fee','sum'),t=('t','min')).reset_index()
    i=g.id.values; w=g.w.values; age=g.t.values-t0[i]; cr=(w==dev[i])|(w==payer[i]); nb=(g.bt.values==0)&(g.st.values>0); tr=(g.st.values>g.bt.values*1.02+1); la=age<=1.0
    g['grp']=np.select([cr,nb,tr,la,isin(w,BW),isin(w,HW)],['1 creator','2a sold, never bought','2b sold more than bought','3 bought in the launch second','4 bots','5 hand traders'],'6 everybody else'); g['full']=g.id.map(fl); g['grad']=g.id.map(gr); g['cash']=g['get']-g['pay']; g['left']=np.maximum(g.bt-g.st,0); g['extra']=np.maximum(g.st-g.bt,0)
    g=g[g.full.astype(bool)]; ins=g.grp.isin(['1 creator','3 bought in the launch second']).values; ex=g.grp.isin(['2a sold, never bought','2b sold more than bought']).values; tr2=~ins&~ex
    sh=np.where(ex,g.extra/np.maximum(g.st,1),0); g['pex']=g['get']*sh; g['own']=g['cash']-g['pex']          # money from coins that were never bought by this wallet / the rest
    for nm,m in (('ins',ins),('ex',ex),('trd',tr2)): g['c_'+nm]=np.where(m,g['own'],0); g['l_'+nm]=np.where(m,g['left'],0)
    c=g.groupby(['grad','id']).agg(E=('extra','sum'),PE=('pex','sum'),LI=('l_ins','sum'),LT=('l_trd','sum'),CI=('c_ins','sum'),CX=('c_ex','sum'),CT=('c_trd','sum'),fee=('fee','sum'),cash=('cash','sum'),hand=('id','size')).reset_index(); R.append(c)
pd.concat(R).to_pickle(f'{O}/flowd_{k_}.pkl'); print(k_,round(time.time()-tt),'s')
