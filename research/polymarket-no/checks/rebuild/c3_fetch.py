import pickle,time,sys
R='/work/mm/v2_check/rebuild/'; sys.path.insert(0,R)
from c1_reread import markets,events,trades
d=pickle.load(open(R+'c2_pick.pkl','rb')); need=d['need']; t=time.time()
ids=sorted({str(i) for s,i in need}); MK=markets(ids); print('markets read',len(MK),'of',len(ids),round(time.time()-t),flush=True)
ev=sorted({str(v[2]) for v in need.values()}); EV=events(ev); print('events read',len(EV),'of',len(ev),round(time.time()-t),flush=True)
pickle.dump((MK,EV),open(R+'c3_facts.pkl','wb'))
cv={m['conditionId']:(m['volumeNum'] or 0) for m in MK.values()}; TR=trades(list(cv.items())); print('trades',len(TR),sum(map(len,TR.values())),round(time.time()-t)); pickle.dump((MK,EV,TR),open(R+'c3_fresh.pkl','wb')); print('done')
