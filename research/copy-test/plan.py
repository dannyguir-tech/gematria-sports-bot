# which slots come from which file (files overlap a little; two are repeats), and what time each stretch covers
import sys,os,glob,json,re,numpy as np,pyarrow.parquet as pq
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/copy'
def rng(f):
    p=pq.ParquetFile(f'{S}/tr/{f}.parquet'); lo,hi=1<<60,0
    for g in range(p.metadata.num_row_groups):
        r=p.metadata.row_group(g)
        if not r.num_rows: continue
        s=r.column(1).statistics; lo=min(lo,s.min); hi=max(hi,s.max)
    return lo,hi
def make(files):
    R={f:rng(f) for f in files}; files=sorted(files,key=lambda f:(R[f][1],f)); keep=[]
    for f in files:
        while keep and R[f][0]<=R[keep[-1]][0]+50 and R[f][1]>=R[keep[-1]][1]: keep.pop()      # a later file that repeats the earlier one in full
        keep.append(f)
    out=[];last=0
    for f in keep: out.append([f,max(last+1,R[f][0]),R[f][1]]); last=R[f][1]
    ck=lambda f:np.load(f'{S}/tr/{f}.clock.npz')['t']
    return {'files':out,'start':float(ck(out[0][0])[0]),'end':float(ck(out[-1][0])[-1])}
if __name__=='__main__':
    names=sorted(re.sub(r'\.parquet$','',os.path.basename(x)) for x in glob.glob(S+'/tr/*.parquet')); plan={}
    for a in sys.argv[1:]:
        k,lo,hi=a.split(':'); plan[k]=make([n for n in names if lo<=n<=hi]); p=plan[k]; import time; print(k,len(p['files']),'files',time.strftime('%F %T',time.gmtime(p['start'])),time.strftime('%F %T',time.gmtime(p['end'])))
        for x,y in zip(p['files'],p['files'][1:]):
            if y[1]-x[2]>400: print('   hole between',x[0],'and',y[0],y[1]-x[2],'slots')
    json.dump(plan,open(S+'/plan.json','w'))
