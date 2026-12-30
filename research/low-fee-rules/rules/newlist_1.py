"""FROZEN RULE 1 "short the youngest fading coins, long ETH against them"
usage: final_1.py <perp dir> <spot dir> <from YYYY-MM-DD> <to YYYY-MM-DD> [hour=14] [delay=0] [cost=1] [start=0] [only=even|odd]
(the options are for robustness checks only; the frozen rule is the call without options; the spot dir is not used)

UNIVERSE  every USDT perpetual on a crypto coin from 1 to 60 days after its first hour of trading. A symbol that comes back after a stop counts as new again,
          except when the pause was shorter than 100 hours. Not coins, never traded: stocks, funds, metals, currencies, stablecoins, index products (list NONCOIN) and anything whose v7 (below) is under 3% a day.
SIGNAL    once a day at 14:00 UTC, with data up to the close of the 13:00 hour:
          m7 = last close / close 168 hours earlier - 1 (coins younger than that: / close of their very first hour). wanted: -25% < m7 <= 0
          v7 = sqrt(mean of the squared hourly log returns of the last 168 hours, or since listing) * sqrt(24)
          dv = median of the 24-hour USDT volumes counted back from now, up to 30 of them, only since listing. wanted: >= 5 million
          of all coins that qualify take the 5 youngest (same age: the higher dv first)
SIZE      short each with  min(10%, 0.5% / v7)  of the account
HEDGE     long ETHUSDT perpetual, the same USDT amount as all shorts together
TRADES    at the open of the 14:00 hour, market orders. Close what is no longer among the five; open what is new; correct an existing short (or the ETH) only when it is more than 25% away from the wanted size
STOP      each short: buy stop at 2 x its average entry price (fill = the worse of stop and next open, plus slippage), then no new short in that coin for 24 hours
COSTS     lib.cost (fee 0.05% + slippage by dv) on every order, funding on everything, a coin that stops trading is bought back 1% above its last close"""
import sys,os,csv,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE)); import lib
NONCOIN=set("""BTCDOM DEFI FOOTBALL BLUEBIRD USDC FDUSD TUSD USDP DAI USDE USDS USD1 BUSD EUR EURI GBP JPY TRY BRL AUD CAD CHF CNH KRW MXN NZD EURUSD GBPUSD USDJPY USDCNH
PAXG XAUT XAU XAG XPT XPD XCU GOLD SILVER COPPER PLATINUM PALLADIUM WTI BRENT USOIL UKOIL NATGAS NG XNG XTI XBR US30 US100 US500 NAS100 NDX HK50 JP225 DAX VIX
SPY QQQ IWM EWY EWJ FXI TQQQ SQQQ SOXL SOXS SOXX SMH VOO VTI VTV GLD SLV GDX TLT USO UNG XLE XLF XLK ARKK KWEB EEM EFA IBIT ETHA
TSLA NVDA AAPL AMZN GOOGL GOOG META MSFT MSTR COIN HOOD CRCL PLTR INTC AMD TSM MU AVGO NFLX ORCL BABA SNDK GME AMC ABNB ADBE AFRM AMAT ANET ARM ASML ASTS AXP BA BAC BBAI BIDU BITF BLK BMNR BRKB
CAT CCJ CEG CLSK CORZ COST CRM CRWD CRWV DDOG DE DELL DIS DJT DKNG EA ENPH FCX FIG FSLR GE GEV GLW GLXY GM GS HPQ HUT IBM IONQ IREN JD JNJ JPM KO LCID LLY LMT LRCX LULU LUNR MA MARA MCD MRNA MRVL MS
NET NIO NKE NNE NOW NVO OKLO OXY PANW PDD PEP PFE PYPL QBTS QCOM QUBT RBLX RDDT RGTI RIOT RIVN RKLB ROKU RTX SBET SBUX SHOP SMCI SMR SNAP SNOW SOFI SPCX TEM TGT TXN UBER UNH UPST VRT VST VZ WDC WMT XOM XPEV XYZ ZM ZS
OPENAI ANTHROPIC SPACEX""".split())
AGE_MIN,AGE_MAX,LOW,HIGH,MINVOL,FLOOR,N,RISK,CAP,BAND,STOP,PAUSE=24,60*24,-.25,0.,5e6,.03,5,.005,.10,.25,1.,24
def run(P,t1,hour=14,delay=0,cost=1.,start=0.,only=''):
    eth=P.idx['ETHUSDT']; T0=24*30; col=lambda a,j,x,y: np.asarray(a[x:y,j],dtype=float)
    base=lambda s: s[:-4] if s.endswith('USDT') else s
    new=[j for j in range(P.N) if P.first[j]>=72 and base(P.sym[j]) not in NONCOIN and not any(P.sym[i]==P.sym[j] and i!=j and P.first[i]<P.first[j] and P.first[j]-P.last[i]<100 for i in range(P.N))]
    if only: new=[j for j in new if sum(map(ord,P.sym[j]))%2==(only=='odd')]
    new.sort(key=lambda j:P.first[j]); ex=os.path.join(HERE,'exclude.txt')
    if os.path.exists(ex): drop=set(open(ex).read().split()); new=[j for j in new if P.sym[j] not in drop]     # optional list of further non-coins, one symbol per line
    W={}
    def win(j):
        "the young part of a coin's life, column 0 = listing hour"
        if j not in W:
            f=int(P.first[j]); e=int(min(P.last[j]+1,f+AGE_MAX+24*40,t1)); w={k:col(getattr(P,k),j,f,e) for k in ('o','h','c','qv','fr')}; w['fr']=np.nan_to_num(w['fr']); c=w['c']; ix=np.where(np.isfinite(c),np.arange(len(c)),0); np.maximum.accumulate(ix,out=ix); w['cf']=c[ix]; w['q']=np.r_[0.,np.cumsum(np.nan_to_num(w['qv']))]; w['r2']=np.r_[0.,0.,np.cumsum(np.diff(np.log(w['cf']))**2)]; W[j]=w   # r2[k] = sum of squared returns of the hours 1..k-1
        return W[j]
    def dv(j,k):
        "median 24-hour volume of the last up to 30 blocks before hour k of the coin's life"
        q=win(j)['q']; k=min(k,len(q)-1); nb=min(30,k//24); return float(np.median([q[k-24*b]-q[k-24*b-24] for b in range(nb)])) if nb else 0.
    eo,eh,el,ec,ef=[col(getattr(P,k),eth,0,t1) for k in ('o','h','l','c','fr')]; ef=np.nan_to_num(ef)
    for t in range(1,t1):
        if ec[t]!=ec[t]: ec[t]=ec[t-1]
        if eo[t]!=eo[t]: eo[t]=eh[t]=el[t]=ec[t-1]
    eq=1.; H=0.; lastE=eo[T0]; B={}; cool={}; days=[]; rets=[]; e0=1.; log=[]; lo=0; npos=[]; gross=[]; worst=9.; orders=[]; dead=False; paid=fund=0.
    def close(j,p,t,why):
        nonlocal eq,paid
        b=B.pop(j); q=b['q']; k=t-int(P.first[j]); c=q*p*float(lib.cost(dv(j,k)))*cost; eq+=q*(b['p']-p)-c; paid+=c; b['pnl']+=q*(b['p']-p)-c; orders.append(t); log.append((P.names[j],str(P.time[b['t']]),str(P.time[min(t,P.T-1)]),t-b['t'],b['a'],p,b['w'],b['pnl']/b['e'],why))
    for t in range(T0,t1):
        ob=eo[t]; x=H*(ob-lastE)-H*ob*ef[t]; eq+=x; fund-=H*ob*ef[t]; lastE=ob
        for j in list(B):
            b=B[j]; k=t-int(P.first[j]); w=win(j)
            if t>P.last[j]: close(j,b['p']*1.01,t,'stopped trading'); continue
            o=w['o'][k] if k<len(w['o']) else np.nan
            if o!=o: continue      # no price this hour: keep the position as it is
            f=b['q']*o*w['fr'][k]; d=b['q']*(b['p']-o)+f; eq+=d; fund+=f; b['pnl']+=d; b['p']=o
            if b['s']: close(j,max(b['a']*(1+STOP),o),t,'stop'); cool[j]=t+PAUSE
        if t%24==(hour+delay)%24 and not dead:
            while lo<len(new) and P.first[new[lo]]<t-AGE_MAX-48: lo+=1
            cand=[]
            for j in new[lo:]:
                k=t-delay-int(P.first[j])
                if k<AGE_MIN: break
                if k>AGE_MAX or t>P.last[j] or cool.get(j,0)>t: continue
                w=win(j); cf=w['cf']; m7=cf[k-1]/cf[max(0,k-1-168)]-1
                if not LOW<m7<=HIGH or not np.isfinite(w['o'][k+delay]): continue
                a=max(1,k-168); v7=((w['r2'][k]-w['r2'][a])/(k-a)*24)**.5; q=dv(j,k)
                if v7<FLOOR or q<MINVOL: continue
                cand.append((k,-q,j,min(CAP,RISK/v7)))
            cand.sort(); want={j:w for _,_,j,w in cand[:N]}; money=eq*start
            for j in list(B):
                if j not in want:
                    x=win(j)['o']; k=t-int(P.first[j]); p=x[k] if k<len(x) else np.nan
                    if p==p: close(j,p,t,'no longer wanted')
            for _,_,j,_ in cand[:N]:
                k=t-int(P.first[j]); p=win(j)['o'][k]; tg=want[j]; b=B.get(j); cur=b['q']*p/eq if b else 0.
                if b and abs(tg-cur)<BAND*tg: continue
                if start and abs(tg-cur)*money<5: continue      # exchange minimum 5 USDT
                dq=tg*eq/p-(b['q'] if b else 0.); c=abs(dq)*p*float(lib.cost(dv(j,k)))*cost; eq-=c; paid+=c; orders.append(t)
                if not b: B[j]=dict(q=dq,p=p,a=p,s=False,t=t,w=tg,e=eq,pnl=-c)
                else:
                    if dq>0: b['a']=(b['a']*b['q']+p*dq)/(b['q']+dq)
                    b['q']+=dq; b['pnl']-=c
            g=sum(b['q']*b['p'] for b in B.values()); ch=g-H*ob
            if (abs(ch)>BAND*g or g==0) and not (start and 0<abs(ch)*start<20 and g>0) and ch!=0: c=abs(ch)*float(lib.cost(P.liq(t,eth)))*cost; eq-=c; paid+=c; H=g/ob; orders.append(t)
        # inside the hour: stop touched? worst moment (all shorts at their high, ETH at its low): margin left?
        low=eq+H*(el[t]-ob); g=H*ob; gs=0.
        for j,b in B.items():
            k=t-int(P.first[j]); w=win(j)
            if k<len(w['h']) and w['h'][k]==w['h'][k]:
                h=w['h'][k]; low-=b['q']*(h-b['p']); gs+=b['q']*h
                if h>=b['a']*(1+STOP): b['s']=True
                c=w['c'][k]
                if c==c: d=b['q']*(b['p']-c); eq+=d; b['pnl']+=d; b['p']=c
        if g+gs>0:
            worst=min(worst,low/(g+gs))
            if low<.05*(g+gs): dead=True; eq=1e-9; B.clear(); H=0.     # liquidated
        eq+=H*(ec[t]-ob); lastE=ec[t]; npos.append(len(B)); gross.append((gs+g)/max(eq,1e-9))
        if t%24==23: days.append(P.time[t].astype('datetime64[D]')); rets.append(eq/e0-1); e0=eq
    return np.array(days),np.array(rets),dict(log=log,npos=np.array(npos),gross=np.array(gross),worst=worst,orders=np.array(orders),T0=T0,dead=dead,paid=paid,fund=fund,new=len(new))
if __name__=='__main__':
    perp,spot,frm,to=sys.argv[1:5]; opt=dict(a.split('=') for a in sys.argv[5:]); kw={k:(v if k=='only' else int(v) if k in ('hour','delay') else float(v)) for k,v in opt.items()}
    P=lib.Panel(perp); t1=min(P.T,P.at(to)+24); d,r,x=run(P,t1,**kw); a,b=np.datetime64(frm),np.datetime64(to); m=(d>=a)&(d<=b); d,r=d[m],r[m]
    lib.report(r,d,f'rule 1 newlist {" ".join(sys.argv[5:])}'.strip()); h=np.arange(x['T0'],t1); hm=(h>=P.at(frm)); L=[z for z in x['log'] if frm<=z[2][:10]<=to]; o=x['orders']; no=((o>=P.at(frm))&(o<t1)).sum(); mon=len(d)/30.4
    if L: p=np.array([z[7] for z in L]); u=np.array([z[3] for z in L])/24; print(f"closed shorts {len(L)} ({len(L)/mon:.1f} a month), won {100*(p>0).mean():.0f}%, average {100*p.mean():.2f}% of the account, best {100*p.max():.1f}%, worst {100*p.min():.1f}%, held {np.median(u):.0f} days (median) / {u.mean():.1f} (mean), orders {no/mon:.0f} a month incl. ETH, stops {sum(z[8]=='stop' for z in L)}, stopped trading {sum(z[8]=='stopped trading' for z in L)}")
    print(f"open shorts {x['npos'][hm].mean():.1f} on average, gross exposure {x['gross'][hm].mean():.2f} (max {x['gross'][hm].max():.2f}) x account, smallest margin ratio {x['worst']:.2f}, liquidated {x['dead']}, new listings known {x['new']}")
    if not opt:
        with open(f'{HERE}/final_1_{frm}_{to}.csv','w',encoding='utf-8') as f: f.write('date,ret\n'); f.writelines(f'{q},{y:.8f}\n' for q,y in zip(d,r))
        with open(f'{HERE}/final_1_trades_{frm}_{to}.csv','w',newline='',encoding='utf-8') as f: w=csv.writer(f); w.writerow('coin,opened,closed,hours,avg_entry,exit,weight,result_on_account,reason'.split(',')); w.writerows(L)
        print('written',f'{HERE}/final_1_{frm}_{to}.csv')
