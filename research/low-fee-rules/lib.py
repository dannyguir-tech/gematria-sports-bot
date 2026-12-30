"""Shared tools for the Binance hourly panel (all coins that ever traded, dead ones included).
P = Panel(dir_perp) : P.c[t,j] close of hour t of coin j ... arrays are read-only memory maps, float32, NaN when the coin does not trade.
hour t covers [t0+t h, t0+t+1 h). c[t] is known at the END of hour t. A decision made with data up to hour t can trade at the open of hour t+1 at the earliest.
fr[t,j] = funding rate paid at the START of hour t (longs pay shorts when positive); a position held from before that moment pays/receives it."""
import json,os,numpy as np
class Panel:
    def __init__(s,d):
        i=json.load(open(d+'/info.json')); s.T=i['hours']; s.coins=i['coins']; s.names=[x['name'] for x in s.coins]; s.sym=[x['sym'] for x in s.coins]; s.first=np.array([x['first'] for x in s.coins]); s.last=np.array([x['last'] for x in s.coins]); s.N=len(s.names); s.idx={n:j for j,n in enumerate(s.names)}
        for k in ('o','h','l','c','qv','tb','fr'):
            if os.path.exists(f'{d}/{k}.npy'): setattr(s,k,np.load(f'{d}/{k}.npy',mmap_mode='r'))
        s.time=np.datetime64('2020-01-01T00','h')+np.arange(s.T)
    def at(s,when): return int((np.datetime64(when,'h')-np.datetime64('2020-01-01T00','h')).astype(int))
    def liq(s,t,j=None,days=30):
        "median daily quote volume (USDT) over the last `days` days before hour t, NaN-safe"
        a=np.asarray(s.qv[max(0,t-24*days):t,:] if j is None else s.qv[max(0,t-24*days):t,j]); n=a.shape[0]//24; a=a[a.shape[0]-24*n:].reshape((n,24)+a.shape[1:]); return np.nanmedian(np.nansum(a,1),0) if n else np.zeros(a.shape[2:])
def cost(liq,kind='perp',maker=False):
    """one-way cost as a fraction (fee + half spread + slippage for an order of about $1,000-$5,000), by median daily volume in USDT.
    perp taker fee 0.05% (maker 0.02%), spot 0.10%. Maker orders: no slippage, but a fill may only be assumed when the price trades THROUGH the limit."""
    fee={'perp':.0002 if maker else .0005,'spot':.001}[kind]; liq=np.asarray(liq,dtype=float); slip=np.select([liq>=5e8,liq>=1e8,liq>=2e7,liq>=5e6],[.0001,.0003,.0006,.0012],.003); return fee+(0 if maker else slip)
def report(daily,dates,name='',bench=None):
    "daily = net return per calendar day on the money set aside (not on notional). prints and returns a dict"
    r=np.nan_to_num(np.asarray(daily,float)); d=np.asarray(dates,dtype='datetime64[D]'); eq=np.cumprod(1+r); dd=(eq/np.maximum.accumulate(np.r_[1,eq])[1:]-1).min(); m=d.astype('datetime64[M]'); um=np.unique(m); mr=np.array([np.prod(1+r[m==x])-1 for x in um]); y=d.astype('datetime64[Y]')
    out=dict(name=name,days=len(r),total=float(eq[-1]-1),cagr=float(eq[-1]**(365/len(r))-1) if eq[-1]>0 else -1.,vol=float(r.std()*365**.5),sharpe=float(r.mean()/(r.std()+1e-12)*365**.5),maxdd=float(dd),months_up=float((mr>0).mean()),worst_month=float(mr.min()),worst_day=float(r.min()),t=float(r.mean()/(r.std()+1e-12)*len(r)**.5),by_year={str(k):round(float(np.prod(1+r[y==k])-1),4) for k in np.unique(y)})
    print(f"{name}: {len(r)} days, total {100*out['total']:.0f}%, per year {100*out['cagr']:.1f}%, vol {100*out['vol']:.0f}%, Sharpe {out['sharpe']:.2f}, t {out['t']:.1f}, worst fall {100*dd:.0f}%, months up {100*out['months_up']:.0f}%, worst month {100*mr.min():.1f}%, worst day {100*r.min():.1f}% | "+' '.join(f"{k}:{100*v:.0f}%" for k,v in out['by_year'].items())); return out
