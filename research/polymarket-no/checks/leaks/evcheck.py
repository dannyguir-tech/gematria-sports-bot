"(b) practice bets against the event as the server lists it today"
exec(open('/work/mm/v2_check/leaks/base.py').read())
import collections,json
E=pickle.load(open(OUT+'events_practice.pkl','rb')); W=run('practice'); W['lost']=W.pay<.5
r=[]
for x in W.itertuples():
    e=E.get(x.ev); ms=(e or {}).get('markets',[]); me=next((m for m in ms if int(m['id'])==x.market),None); same=n1=n3=al=ne=arch=nl=0
    for m in ms:
        en=ts(m.get('endDate')); op=ts(m.get('acceptingOrdersTimestamp') or m.get('startDate') or m.get('createdAt')); arch+=bool(m.get('archived'))
        if int(m['id'])==x.market: continue
        if op is None or en is None: ne+=1; continue
        if op<=x.D:
            al+=1; dd=int(en//86400)-int(x.end//86400); same+=dd==0; n1+=abs(dd)<=1; n3+=abs(dd)<=3
        else: nl+=1
    r.append((e is not None,me is not None,len(ms),same,n1,n3,al,ne,nl,arch,bool((e or {}).get('negRisk')),bool((e or {}).get('archived')),ts((e or {}).get('endDate')) or np.nan))
C=pd.DataFrame(r,index=W.index,columns='ev_found in_event n same d1 d3 any noDates later arch neg evarch evend'.split()); W=pd.concat([W,C],axis=1); W.to_pickle(OUT+'practice_ev.pkl')
print('events found',C.ev_found.sum(),'market inside its event',C.in_event.sum(),'negRisk events',C.neg.sum(),'archived markets in the events',C.arch.sum(),'archived events',C.evarch.sum(),'siblings without dates',C.noDates.sum())
print('stand-alone filter wrong when checked with the event (another market with the same end day listed at the decision):',(C.same>0).sum(),s(W[W.same>0])); print(W[W.same>0][['q','D','p','pay','same','n']].head(20).to_string())
print('nothing else within +-1 day     ',s(W[W.d1==0])); print('nothing else within +-3 days    ',s(W[W.d3==0])); print('sibling within 1..3 days        ',s(W[(W.d3>0)&(W.same==0)])); print('no other listed, any end        ',s(W[W['any']==0])); print('others listed with other end days',s(W[(W['any']>0)&(W.same==0)])); print('event has one market in all     ',s(W[W.n==1]))
print('siblings came later             ',s(W[W.later>0]))
# decision against creation: questions whose text was made after the decision?
mk={int(m['id']):m for e in E.values() for m in e['markets']}; cr=np.array([ts((mk.get(i) or {}).get('createdAt')) or np.nan for i in W.market]); op=np.array([ts((mk.get(i) or {}).get('acceptingOrdersTimestamp') or (mk.get(i) or {}).get('startDate')) or np.nan for i in W.market]); print('created after the decision',np.nansum(cr>W.D.values),'opened after the decision',np.nansum(op>W.D.values),'median age at the decision',np.nanmedian((W.D.values-op)/86400).round(1),'days')
up=np.array([ts((mk.get(i) or {}).get('updatedAt')) or np.nan for i in W.market]); dd=(up-W.close.values)/86400; print('last change of the record after the settlement, days: quantiles',np.nanquantile(dd,[.05,.25,.5,.75,.95,.99]).round(1)); print('changed 7+ days after it settled',s(W[dd>7]),'| within 7 days',s(W[dd<=7]))
