import sys,os,ctypes,time,json,numpy as np,pyarrow as pa,pyarrow.parquet as pq,duckdb
S='/work'; L=ctypes.CDLL(S+'/flt/f2.so'); P=lambda a:a.ctypes.data_as(ctypes.c_void_p); I=ctypes.c_int64
for f in ('rowsize','run','wtab'): getattr(L,f).restype=ctypes.c_size_t
L.rows.restype=ctypes.c_void_p
NX,NH,NP=108,7,7; NE=NH+NP
X=('age mc prog ret15 ret60 ret300 dd tath xl bounce ret_first n15 n60 n300 ntot v15 v60 v300 vtot bs15 bs60 bs300 net15 net60 net300 acc1 acc2 '
 'ub60 ub300 nb60 nb300 nbsh big300 avgb medb whale dust same burst rsh60 rsh300 rn60 rn300 vola drop300 worst ubtot nh top1 top5 top10 circ hhi devnow devsold devb bunL bunN snpL snpN bunC ret20 hprof in2 hg60 hg300 sellr sellr60 bigsell '
 'b_kn b_ln b_bot b_win b_dmp b_ear b_roi b_wr b_ho b_sz t_kn t_ln t_win t_dmp t_roi f_kn f_win f_dmp f_roi h_kn h_dmp h_win h_fast d_n d_roi b_sk b_mx b_pos b_sum t_sk t_pos f_sk f_pos h_sk b_s60').split()
EX='h15 h30 h60 h120 h300 h600 h1800 run std qck scp dbl sl20 tp50'.split()
RT=np.dtype([('id','i4'),('slot','i4'),('t','i4'),('kind','u1'),('x','f4',NX),('y3','f4',NE),('y10','f4',NE),('pk','f4'),('gin','i4')]); assert RT.itemsize==L.rowsize()
END=8450   # slots of the first hour
def sortkey(id_,slot,x,w): return np.lexsort((((x.astype('u8')*np.uint64(0x9E3779B97F4A7C15))^w)*np.uint64(0xBF58476D1CE4E5B9)>>np.uint64(20),slot,id_))
def run(id_,slot,t,buy,w,kw,x,v,sol,s0,dev,gs,tab=None,th=2,end=END):
    a=[np.ascontiguousarray(y) for y in (id_.astype('i4'),slot.astype('i4'),t.astype('i4'),buy.astype('u1'),w.astype('u8'),kw.astype('u8'),x.astype('i8'),v.astype('i8'),sol.astype('f4'),s0.astype('i4'),dev.astype('u8'),gs.astype('i4'))]
    tw,tf=(np.zeros(1,'u8'),np.zeros((1,9),'f4')) if tab is None else tab; r=L.run(I(len(id_)),*[P(y) for y in a],I(0 if tab is None else len(tw)),P(tw),P(tf),ctypes.c_int(end),ctypes.c_int(th))
    return np.frombuffer((ctypes.c_char*(r*RT.itemsize)).from_address(L.rows()),dtype=RT).copy() if r else np.empty(0,RT)
def wtab(id_,slot,buy,acc,wk,x,sol,s0,v,gs):
    cr=np.empty(len(id_),'f4'); L.copyres(I(len(id_)),*[P(np.ascontiguousarray(a)) for a in (id_.astype('i4'),slot.astype('i4'),buy.astype('u1'),acc.astype('u8'),v.astype('i8'),s0.astype('i4'),gs.astype('i4'))],ctypes.c_int(END),P(cr))
    m=min(len(id_),4000000); ow=np.empty(m,'u8'); of=np.empty((m,9),'f4'); k=L.wtab(I(len(id_)),P(np.ascontiguousarray(id_.astype('i4'))),P(np.ascontiguousarray(slot.astype('i4'))),P(np.ascontiguousarray(buy.astype('u1'))),P(np.ascontiguousarray(acc.astype('u8'))),P(np.ascontiguousarray(wk.astype('u8'))),P(np.ascontiguousarray(x.astype('i8'))),P(np.ascontiguousarray(sol.astype('f4'))),P(np.ascontiguousarray(s0.astype('i4'))),P(cr),P(ow),P(of),ctypes.c_size_t(m)); return ow[:k].copy(),of[:k].copy()
def merge(tabs):
    "sum the day tables, then turn sums into rates: n roi wr dump hold early size days"
    w=np.concatenate([a for a,_ in tabs]); f=np.concatenate([b for _,b in tabs]); u,inv=np.unique(w,return_inverse=True); s=np.stack([np.bincount(inv,f[:,k],len(u)) for k in range(9)],1); n,i,o,wi,d,h,e,dy,cs=s.T
    return u,np.ascontiguousarray(np.stack([n,(o-i)/np.maximum(i,.02),wi/n,d/n,h/n,e/n,i/n,dy,cs/(n+20)],1).astype('f4'))
def rebuilt(day):
    "one rebuilt day (token moves): normal coins, curve trades, failed ones removed"
    co=pq.read_table(f'{S}/T/b4/{day}.co.parquet'); C={k:co[k].to_numpy(zero_copy_only=False) for k in ('id','s0','t0','dev','mints','bad','tg','nt')}; N=int(C['id'].max())+1; ok=np.zeros(N,bool); ok[C['id'][(C['mints']==1)&(C['bad']==0)]]=True; s0=np.zeros(N,'i4'); s0[C['id']]=C['s0']; dev=np.zeros(N,'u8'); dev[C['id']]=C['dev']
    t=pq.read_table(f'{S}/T/b4/{day}.tr.parquet',columns=['id','slot','t','amm','buy','fake','ac','wa','x','v','sol']); T={k:t[k].to_numpy() for k in t.column_names}; gs=np.full(N,-1,'i4'); g=T['amm']==1; ii,ss=T['id'][g],T['slot'][g]; o=np.lexsort((ss,ii)); u,f=np.unique(ii[o],return_index=True); gs[u]=ss[o][f]; tg=np.zeros(N,'i8'); tg[C['id']]=np.where(C['tg']>0,C['s0']+(C['tg']-C['t0'])*2.37,0); gs=np.where((gs<0)&(tg>0),tg.astype('i4'),gs)
    m=(T['amm']==0)&(T['fake']==0)&ok[T['id']]; T={k:v[m] for k,v in T.items()}
    # the curve is empty at 279.9M tokens left: from then on nobody can buy or sell there, whether the move into the pool was seen or not
    # only where no sale follows: a sale after that proves that the path is a little off, not that the curve was empty
    ls=np.full(N,-1,'i4'); q=T['buy']==0; np.maximum.at(ls,T['id'][q],T['slot'][q])
    e=(T['v']<=279950000000000)&(T['slot']>=ls[T['id']]); es=np.full(N,2**31-1,'i4'); np.minimum.at(es,T['id'][e],T['slot'][e]); gs=np.where(es<2**31-1,np.where(gs>0,np.minimum(gs,es),es),gs).astype('i4')
    # doubt: 1 = path repaired, 2 = still impossible somewhere (less than 225M or more than 1073.3M tokens left)
    doubt=np.zeros(N,'u1'); doubt[C['id']]=(co['how'].to_numpy()>0); q=(T['v']<225000000000000)|(T["v"]>1085000000000000); doubt[np.unique(T['id'][q])]=2
    return dict(T,doubt=doubt,s0=s0,dev=dev,gs=gs,ok=ok,mint=co['mint'],cid=C['id'],t0=C['t0'],nt=C['nt'])
def real(trades,s0,dev,gs):
    "real trades (dict id slot t buy w x v sol): random order inside a slot, tokens left put on the same grid"
    o=sortkey(trades['id'],trades['slot'],trades['x'],trades['w']); T={k:np.ascontiguousarray(v[o]) for k,v in trades.items()}; v=np.empty(len(o),'i8'); L.prep(I(len(o)),P(T['id'].astype('i4')),P(T['slot'].astype('i4')),P(T['buy'].astype('u1')),P(T['x'].astype('i8')),P(T['v'].astype('i8')),P(v)); T['v']=v; return dict(T,s0=s0,dev=dev,gs=gs)
