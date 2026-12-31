from vb import *
M,Z,T=practice()
for a,b in ((7,14),(14,21),(14,30),(21,30),(30,45),(45,60),(30,60),(60,90),(60,120),(30,120),(14,60)):
    print(f'== {a}-{b} days')
    for lo,hi in ((.8,.9),(.9,.95),(.95,.97),(.97,.985),(.985,.995),(.9,.985),(.95,.985),(.97,.995)):
        W=bets(M,Z,T,lo,hi,a,b); print(f'  No {lo}-{hi}',line(W))
    W=bets(M,Z,T,.9,.985,a,b); print('     .90-.985 by half-year of settlement (n, lost):',halves(W))
