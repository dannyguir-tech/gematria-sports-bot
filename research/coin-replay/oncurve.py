# Can this address have a private key? Only points on the ed25519 curve can. About one coin in ten names a program account as its
# creator, a different one each time. In this data none of them ever trades, while the wallet that paid for the launch trades
# the coin 99.5% of the time: that wallet is taken as the dev.
P = 2**255 - 19
D = (-121665 * pow(121666, P - 2, P)) % P
IDX = {c: i for i, c in enumerate('123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz')}

def on(address):
    n = 0
    for c in address: n = n * 58 + IDX[c]
    y = int.from_bytes(n.to_bytes(32, 'big'), 'little') & ((1 << 255) - 1); y2 = y * y % P
    return pow((y2 - 1) * (D * y2 + 1) % P, (P - 1) // 2, P) in (0, 1)

def fix_creators(con):
    """table k: creator = payer where the declared creator is a program account"""
    off = [(a,) for (a,) in con.sql('select distinct creator from k').fetchall() if not on(a)]
    con.execute('create temp table program_account(a varchar)')
    if off: con.executemany('insert into program_account values (?)', off)
    n = con.sql('select count(*) from k where creator in (select a from program_account)').fetchall()[0][0]
    con.execute('update k set creator = payer where creator in (select a from program_account)')
    print(n, 'coins declare a program account as their creator: the paying wallet is taken as the dev')
