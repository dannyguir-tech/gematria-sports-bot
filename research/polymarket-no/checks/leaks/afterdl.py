exec(open('/work/mm/v2_check/leaks/base.py').read())
A=pd.read_pickle(OUT+'allbets3.pkl'); A['left']=(A.qd.astype(float)+86400+5*3600-A.ft)/86400
for t in SETS:
    W=A[A.set==t]; z=W[W.left<=0]; print(t,'bought after the date in the text had passed',s(z),'| 0-14 days before it',s(W[(W.left>0)&(W.left<14)]),'| 14-30',s(W[(W.left>=14)&(W.left<29.5)]))
    for r in z.itertuples(): print('      ',time.strftime('%F',time.gmtime(r.ft)),'end',time.strftime('%F',time.gmtime(r.end)),round(r.p,3),round(r.pay,2),r.q[:80])
