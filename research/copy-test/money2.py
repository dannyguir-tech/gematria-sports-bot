import sys; S=sys.argv[1]; P=S+'/copy'; src=open(P+'/money.py').read(); sys.argv=['x',S]; exec(src[:src.index('for N in (10,20,30):')]); z=pd.read_parquet(P+'/rank.parquet').sort_values(['t','w']); z=z[z.d>=day('2026-09-08')]; c.execute(f"create table x as select w,id,xs10 from '{P}/sig/B_*.parquet' semi join z using(w,id)"); z=z.merge(c.sql('select * from x').fetchdf(),on=['w','id'])
print('money rules, only the 29 unseen days, 1% bot fee per side')
for lbl,a,b in (('rank 1-10',1,10),('rank 11-20',11,20),('rank 21-30',21,30),('rank 31-40',31,40),('rank 41-50',41,50),('rank 51-60',51,60),('rank 61-70',61,70),('rank 71-80',71,80)):
    q=z[(z.rk>=a)&(z.rk<=b)].sort_values(['t','w']).drop_duplicates(['d','id'])
    for ret,dl,ex in (('ms3',3,'xs3'),('ms10',10,'xs10')): m=money(q,ret,dl,ex,.01); print(f'{lbl:11s} {dl:2d} s: bankroll {100*m[0]:+6.1f}%  trades {m[1]:4d}  per trade {100*m[2]:+5.1f}%  green days {100*m[3]:.0f}%  deepest fall {100*m[5]:.0f}%')
