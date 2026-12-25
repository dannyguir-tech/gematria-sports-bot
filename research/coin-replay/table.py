# Flattens the replays into one table, one row per coin and moment: r2-<tag>.pkl
# usage: python table.py <tag>
import json, glob, os, pandas as pd, sys
DIRS = (('sep', 'bin_sep'), ('oct', 'bin_oct'), ('oct15', 'bin'), ('n1', 'bin_n1'), ('n2', 'bin_n2'), ('n3', 'bin_n3'))
from concurrent.futures import ProcessPoolExecutor
def one(a):
    per, f = a; out = []
    for l in open(f):
        c = json.loads(l)
        for r in c['rows']:
            z = {k: v for k, v in r.items() if k not in ('checks', 'why', 'hard')}
            z['why'] = ' | '.join(r['why']); z['hard'] = ' | '.join(r['hard']); z['caution'] = str(r['caution'])
            z.update({'p_' + k: v for k, v in r['checks'].items()}); z['c'] = per + str(c['c']); z['per'] = per; z['mxCall'] = c['mxCall']; z['mxMin'] = c['mxMin']; z['callMc'] = c['mc']; out.append(z)
    return pd.DataFrame(out)
if __name__ == '__main__':
    tag = sys.argv[1]; J = [(p, f) for p, d in DIRS if os.path.isdir(d) for f in sorted(glob.glob(f'{d}/r2-{tag}-*.jsonl'))]
    with ProcessPoolExecutor(4) as ex: X = pd.concat(list(ex.map(one, J)), ignore_index=True)
    X.to_pickle(f'r2-{tag}.pkl'); print(X.shape, X.groupby('per').c.nunique().to_dict())
