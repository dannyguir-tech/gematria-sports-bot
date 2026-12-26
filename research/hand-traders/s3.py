import pandas as pd,numpy as np,sys,glob
from scipy.stats import spearmanr
O=sys.argv[1]+'/people'; pd.set_option('display.width',260); X=pd.read_pickle(O+'/X.pkl'); m=pd.read_pickle(O+'/m.pkl').set_index('w'); Z=X[X.solo].copy()
for c in ('ndays','nh','ntr','mdd','mchg','mchg60','mvol','nosell','fast','early'): Z[c]=m[c].reindex(Z.index)
W=Z[Z.t>=2]; L=Z[Z.t<=-2]
hab=['n','perday','ndays','mcost','cost','win','half','med','hold','mc','age','pool','ntr','mdd','mchg60','mchg','mvol','b10','imp','jump','a3','a30','a60','a300','nosell','fast','early','rest6','nh']
print('solo winners',len(W),'solo losers',len(L)); print(pd.DataFrame({'win p25':W[hab].quantile(.25),'WIN median':W[hab].median(),'win p75':W[hab].quantile(.75),'lose p25':L[hab].quantile(.25),'LOSE median':L[hab].median(),'lose p75':L[hab].quantile(.75)}).round(3).to_string())
# which habits in A (not profit) go with a better result in B?
print('rank correlation of a habit in A with the result per coin in B (solo, all)'); print({c:round(spearmanr(Z[c],Z.rc_b,nan_policy='omit')[0],2) for c in ['rc']+hab})
# groups by habit: exit speed and depth of loss
print('B result by habit in A, solo wallets'); 
def cut(c,bins,lab):
    g=Z.groupby(pd.cut(Z[c],bins)); print(lab); print(pd.DataFrame({'wallets':g.size(),'A':g.rc.mean().mul(100).round(1),'B':g.rc_b.mean().mul(100).round(1),'B in profit %':(g.apply(lambda x:(x.pnl_b>0).mean())*100).round(0)}).T.to_string())
cut('half',[-1,.02,.05,.1,.2,.3,.5,1],'share of coins that lost half or more'); cut('hold',[-1,20,40,60,120,300,900,1e9],'typical hold, seconds'); cut('mc',[0,50,80,120,200,400,1000,1e9],'typical market cap at entry, SOL'); cut('age',[-1,30,60,180,600,3600,1e9],'typical coin age, seconds'); cut('perday',[0,3,5,8,12,20,40,100],'coins per day'); cut('mcost',[0,.2,.5,1,2,5,1000],'typical size, SOL'); cut('mdd',[0,.5,.6,.7,.8,.9,1.01],'price against the high so far'); cut('win',[-1,.2,.3,.4,.5,.6,1],'share of winning coins'); cut('ntr',[0,2.2,2.5,3,4,6,100],'trades per coin')
