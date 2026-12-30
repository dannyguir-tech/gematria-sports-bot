# recipe 1 and 3: the model for November. trains the versions mood, h600, mix6 on practice (+ Nov 1-3 for recipe 3) and stores scores for the November moments. No result is printed.
import os; os.environ["OMP_WAIT_POLICY"]="passive"; import sys; sys.path.insert(0,'/work/flt'); from lib3 import *
rec=int(sys.argv[1]); th=int(sys.argv[2]); t0=time.time()
A=np.load(S+'/flt/allp2.npy',mmap_mode='r'); Z=dict(np.load(S+'/flt/allp2_meta.npz',allow_pickle=False)); D={k:Z[k] for k in ('id','k','slot','t','y3','y10','pk','gin')}; nm=list(Z['names']); BAD=['top1','top5','same']; e=lambda x:EX.index(x)
VA={'mood':(BAD+['hour'],'h300'),'h600':(BAD+MOOD,'h600'),'mix6':(BAD+['hour'],'mix')}
def novday(d): N=load([d],0,where=S+'/flt/nrows4',minn=30); M=mood(N); z=np.load(f'{S}/flt/nrows4/{d}.npz'); m=z['r']['x'][:,X.index('ntot')]>=np.log1p(30)-1e-6; N['XX']=np.concatenate([N['XX'],M,z['dh'][m]],1).astype('f4'); return N
nd=[f'2026-11-0{i}' for i in range(1,9)]; NV=[novday(d) for d in nd]; assert NV[0]['XX'].shape[1]==len(nm),(NV[0]['XX'].shape,len(nm))
X0=np.asarray(A); Y3=D['y3']; ID=D['id'].astype('i8'); K_=D['k'].astype('i8')
if rec==3:
    a=NV[:3]; X0=np.concatenate([X0]+[p['XX'] for p in a]); Y3=np.concatenate([Y3]+[p['y3']-.007 for p in a]); ID=np.concatenate([ID]+[p['id'].astype('i8') for p in a]); K_=np.concatenate([K_]+[np.full(len(p['id']),K_.max()+1+i) for i,p in enumerate(a)])
DD={'id':ID,'k':K_}; rg=np.random.default_rng(5); r_=rg.random(len(ID)); key=K_*10**8+ID; o=np.lexsort((r_,key)); i_=key[o]; st=np.flatnonzero(np.r_[True,i_[1:]!=i_[:-1]]); rk=np.empty(len(ID),'i4'); rk[o]=np.arange(len(ID))-np.repeat(st,np.diff(np.r_[st,len(ID)])); few=rk<3; oldr=X0[:,0]>=np.log1p(24/2.37)-1e-4; wt=w_(DD)
if rec==3: wt=wt*np.where(K_>Z['k'].max(),4.,1.)        # the three newest days count four times
def tgt(n): return np.nanmean(np.minimum(Y3[:,[e('h120'),e('h300'),e('h600'),e('run'),e('sl20'),e('tp50')]],3),1) if n=='mix' else np.minimum(Y3[:,e(n)],3.)
full=lgb.Dataset(X0,label=np.zeros(len(ID)),weight=wt,params={**PM,'num_threads':th,'feature_pre_filter':False,'min_data_in_leaf':600},free_raw_data=True).construct(); del X0; print('binned',round(time.time()-t0),'s',flush=True); out={}
for v,(drop,tn) in VA.items():
    y=tgt(tn); ix=np.flatnonzero(few&oldr&np.isfinite(y)); con=[0. if x in drop else 1. for x in nm]; sub=full.subset(ix); sub.construct(); sub.set_label(y[ix]); sub.set_weight(wt[ix]); sc=[np.zeros(len(p['id'])) for p in NV]; ps=np.zeros(0)
    for sd in (3,11):
        b=lgb.train({**PM,'num_threads':th,'seed':sd,'feature_contri':con,'bagging_fraction':.5,'min_data_in_leaf':600,'feature_pre_filter':False},sub,150); b.save_model(f'{S}/flt/cv2/final4_{rec}_{v}_{sd}.txt')
        for j,p in enumerate(NV): sc[j]+=b.predict(p['XX'],num_threads=th)/2
    for j in range(len(nd)): out[f'{v}_{j}']=sc[j].astype('f4')
    print(v,len(ix),round(time.time()-t0),'s',flush=True)
np.savez(f'{S}/flt/cv2/nov4_{rec}.npz',**out); print('done')
