# crypto-only copy of a panel: stock, fund, metal, commodity and currency contracts left out (sorted by name and by weekend trading, before any 2026 result was seen)
import sys,json,numpy as np,os
S='/work/mm'
LOW='''AAOI AAPL ABBV ACN ADBE AGPU AKAM ALAB AMAT AMC AMD AMGN AMZN ANET APLD APP ARM ASML ASTS AVGO AXTI BABA BBX BE BITO BMNR BNC BOT BSP BWET BYD BZ CBRS CEG CIEN CL COHR COIN COPPER COST CRCL CRDO CRML CRM CRWD CRWV CSOPSAMSUNG2L CSOPSKHYNIX2L CVNA CXMT CYPH DDOG DELL DJT DRAM EWT EWY FLEX FLNC FRHC GDX GEV GIGADEV GLW GME GOOGL GPRO GS HIMS HK0625 HK0700 HK0992 HK1810 HOOD HPE HYUNDAI IBM INTC INTW IONQ IREN JPM KLAC KORU KSTR KUAISHOU LITE LLY LRCX LYTE MCD MDB MDT#2 MEITUAN MELI META MINIMAX MP MRK MRNA MRVL MSFT MSTR MU MUU MVLL NATGAS NBIS NET NFLX NKE NOK NOW NVDA NVDL NVO OKLO ONDS ORCL OXY PANW PDD PFE PLTR POPMART PYPL QCOM QNTX QQQ RAM RDDT RDW RKLB RUM SAMSUNGEM SAMSUNG SECZ SHAZ SHOP SKDD SKHYNIX SKHY SKUU SMCI SMR SNDK SNPS SNXX SOXL SOXS SPCX SPY SQQQ STM STXX TBT TEM TENCENT TER TMF TQQQ TSLA TSLL TSM TTWO TWST TXN UBER UNH UNITREE USAR USDEX UVXY VRT VST WDC WMT XAG XAU XOM XPD XPT ZHIPU ZHONGJI'''.split()
MORE='''IBIT ZCSH IBKR EWZ EWZS TEAM XLE FWDI SONY ZM AMDL BX EBAY XAUT XBI JNJ NU#2 OPENAI OURA DIS KODEX200 KO MSTU RIVN ANTHROPIC BAC DKNG IWM PATH VKTX CSCO GTLB MOONSHOT SMH STRC BRKB CAT EQT EWJ HD HUT LGELECTRONICS NAVER PENG SNOW SOFI TZA USDBRL V ZS HANMI MARA PAYP URNM WEN XIAOMI HK1888 SOXX ETN NIO CCJ ARTY IGV ANT#2 PAXG'''.split()
NO=set(LOW+MORE); a,b=sys.argv[1:3]; i=json.load(open(a+'/info.json')); nm=[c['name'].replace('USDT','') for c in i['coins']]
if 'spot' in a: NO={x.split('#')[0] for x in NO if '#' not in x}
j=[k for k,n in enumerate(nm) if n not in NO]; print('left out',len(nm)-len(j),'of',len(nm),'| names on the list that are not in the panel:',[x for x in NO if x not in nm][:20] if 'spot' not in a else ''); os.makedirs(b,exist_ok=True)
if 'spot' in a: print('left out here:',[n for n in nm if n in NO])
for k in ('o','h','l','c','qv','tb','fr'):
    if os.path.exists(f'{a}/{k}.npy'): x=np.load(f'{a}/{k}.npy',mmap_mode='r'); y=np.empty((x.shape[0],len(j)),'f4'); s=5000; [y.__setitem__(slice(t,t+s),np.asarray(x[t:t+s])[:,j]) for t in range(0,x.shape[0],s)]; np.save(f'{b}/{k}.npy',y)
i['coins']=[i['coins'][k] for k in j]; json.dump(i,open(b+'/info.json','w'))
