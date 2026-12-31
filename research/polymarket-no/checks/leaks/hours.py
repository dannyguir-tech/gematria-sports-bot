"is 14:00 UTC special; is the 48 h rule special; union with the left-out categories"
exec(open('/work/mm/v2_check/leaks/base.py').read())
SETS['G0']=(*pickle.load(open(OUT+'set_G0.pkl','rb')),30,120)
for h in (0,4,8,12,14,16,20):
    G['HOUR']=h; print(f'decision at {h:02d}:00 UTC'); [print('    ',f'{t:10s}',s(run(t))) for t in SETS]
G['HOUR']=14
for fr in (6,24,96,240):
    G['FRESH']=fr*3600; print(f'last No purchase at most {fr} h old'); [print('    ',f'{t:10s}',s(run(t))) for t in SETS]
G['FRESH']=48*3600
print('all non-sports non-crypto categories together, one bet per event')
RATE.update(finance=.05,economy=.05,elections=.01,mentions=.05,weather=.05)
for t,k in (('practice','practice'),('T1b','T1b')):
    M2,Z2,T2,now2=pickle.load(open(OUT+f'other_{k}.pkl','rb')); W=run(t); X=bets(M2,Z2,T2,.9,.985,30,120,now=now2); U=pd.concat([W,X]).sort_values('ft').drop_duplicates('ev'); print('    ',t,'claimed five',s(W),'| the other five',s(X),'| together',s(U)); print('          ',{c:s(z) for c,z in X.groupby('cat')})
