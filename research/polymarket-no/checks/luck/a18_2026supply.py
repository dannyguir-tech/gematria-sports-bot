import runpy,numpy as np
g_=runpy.run_path('/work/mm/v2_check/luck/a9b_2026.py',run_name='lib'); rng=np.random.default_rng(3); ks=rng.gamma(41.8,1/63.05,100000)
for stake in (.01,.02,.03): g_['show'](f'supply of bets as in 2026 only, stake {stake:.0%}, both price readings',[g_['year'](ks[i],stake,.2,.005*(i%2)) for i in range(1500)])
