# Fetches all market data for Mac and Cheese into ./data and eia.json. Standard library only.
# Essential: Yahoo prices for the 20 core symbols. Everything else falls back to the last saved file.
import urllib.request, urllib.parse, json, os, sys, time, re, datetime
K=os.path.dirname(os.path.abspath(__file__))+'/'; D=K+'data/'; H=D+'hist/'
os.makedirs(H,exist_ok=True)
UA={'User-Agent':'mac-and-cheese/1.0 (+https://aethernode.github.io/mac-and-cheese/)'}
def get(url,tries=4):
    err=None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=40) as r: return r.read().decode('utf-8','replace')
        except Exception as e:
            err=e
            if i<tries-1: time.sleep([5,15,30,45][i] if '429' in str(e) else 3*(i+1))
    raise RuntimeError(f'{url}: {err}')
def save(path,text):  # write atomically so a crash never leaves half a file
    tmp=path+'.tmp'; open(tmp,'w').write(text); os.replace(tmp,path)
def hname(sym): return re.sub(r'[^A-Za-z0-9]','_',sym)
fails=[]; notes=[]
start=(datetime.date.today()-datetime.timedelta(days=760)).isoformat()
# FRED: core series feed the scores; extra series feed the macro screens (curve, Fed odds)
CORE=['BAMLH0A0HYM2','DEXJPUS','DEXUSEU','DEXUSUK','DFII10','DGS10','DGS2','DTWEXBGS','ICSA','NFCI','T10Y2Y','T10YIE','VIXCLS']
EXTRA=['DGS1MO','DGS3MO','DGS6MO','DGS1','DGS5','DGS30','DFEDTARU','DFEDTARL','EFFR','PAYEMS','CPIAUCSL']
for s in CORE+EXTRA:
    try:
        t=get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}&cosd={start}')
        if not t.lower().startswith('observation_date') and 'DATE' not in t[:20].upper(): raise RuntimeError('not csv')
        if t.count('\n')<5: raise RuntimeError('too few rows')
        save(D+s+'.csv',t)
    except Exception as e: (fails if s in CORE else notes).append(f'FRED {s}: {e}')
# CFTC: 60 weeks, enough to rebuild a year of scores and chart positioning
q='$order=report_date_as_yyyy_mm_dd%20DESC&$limit=60'
for kind,ds,codes in [('d','72hh-3qpy',['088691','084691','067651']),('t','gpe5-46if',['13874A','209742','239742','124603','133741','099741','096742','097741','232741'])]:
    for c in codes:
        try:
            j=json.loads(get(f'https://publicreporting.cftc.gov/resource/{ds}.json?cftc_contract_market_code={c}&{q}'))
            if not j or 'report_date_as_yyyy_mm_dd' not in j[0]: raise RuntimeError('empty')
            save(D+f'cot_{kind}_{c}.json',json.dumps(j))
        except Exception as e: fails.append(f'CFTC {c}: {e}')
# Yahoo chart API (unofficial). Two years of daily closes so 200-day averages work back in time.
S=['GC=F','SI=F','^FTSE','^GDAXI','^STOXX50E','^RUT','CL=F','BZ=F','^GSPC','^NDX','^DJI','^N225','BTC-USD','^VIX','DX-Y.NYB','EURUSD=X','GBPUSD=X','JPY=X','AUDUSD=X','HG=F']
XS=['^VIX9D','^VIX3M','^SKEW']
day=lambda t:datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date().isoformat()
def yahoo(s,rng='2y'):
    u='https://query1.finance.yahoo.com/v8/finance/chart/'+urllib.parse.quote(s,safe='')+f'?range={rng}&interval=1d&includePrePost=false'
    res=json.loads(get(u))['chart']['result'][0]
    pts=[[day(t),c] for t,c in zip(res.get('timestamp') or [],res['indicators']['quote'][0]['close']) if c is not None]
    m=res['meta']; live,lt=m.get('regularMarketPrice'),m.get('regularMarketTime')
    if live and lt and pts:
        if day(lt)==pts[-1][0]: pts[-1][1]=live
        elif day(lt)>pts[-1][0]: pts.append([day(lt),live])
    if len(pts)<30: raise RuntimeError('too few prices')
    return pts
def row(s,pts):
    v=[p[1] for p in pts]; n=len(v); avg=lambda k:sum(v[-k:])/min(k,n); f=lambda x:f'{x:.5f}' if x<20 else f'{x:.2f}'; yr=v[-252:]
    return '|'.join([s,pts[-1][0],f(v[-1]),f(v[-2]),f(v[-6]),f(v[-21]),f(avg(50)),f(avg(200)),f(max(yr)),f(min(yr))])
def oldrows(p):
    try: return {l.split('|')[0]:l for l in open(p).read().strip().split('\n')[1:]}
    except Exception: return {}
HEAD='sym|date|last|d1|d5|d20|sma50|sma200|hi|lo'
old=oldrows(D+'yahoo_1y.psv'); rows=[HEAD]; stale=[]
for s in S:
    try:
        pts=yahoo(s); rows.append(row(s,pts)); save(H+hname(s)+'.csv','date,close\n'+''.join(f'{d},{c}\n' for d,c in pts)); time.sleep(1.0)
    except Exception as e:
        if s in old: rows.append(old[s]); stale.append(s)
        else: fails.append(f'Yahoo {s}: {e}')
if len(rows)==len(S)+1: save(D+'yahoo_1y.psv','\n'.join(rows)+'\n')
oldx=oldrows(D+'yahoo_extra.psv'); xr=[HEAD]
for s in XS:
    try:
        pts=yahoo(s,'1y'); xr.append(row(s,pts)); save(H+hname(s)+'.csv','date,close\n'+''.join(f'{d},{c}\n' for d,c in pts)); time.sleep(1.0)
    except Exception as e:
        notes.append(f'Yahoo {s}: {e}')
        if s in oldx: xr.append(oldx[s])
save(D+'yahoo_extra.psv','\n'.join(xr)+'\n')
# Fed funds futures (30-day), one contract per month, for the Fed odds screen. Implied rate = 100 - price.
MC='FGHJKMNQUVXZ'; today=datetime.date.today(); zq={}
try: zq=json.load(open(D+'zq.json'))
except Exception: zq={}
for i in range(0,9):
    y,m=today.year+(today.month-1+i)//12,(today.month-1+i)%12+1; key=f'{y}-{m:02d}'
    for sym in (f'ZQ{MC[m-1]}{y%100:02d}.CBT',f'ZQ{MC[m-1]}{y%100:02d}'):
        try:
            res=json.loads(get('https://query1.finance.yahoo.com/v8/finance/chart/'+urllib.parse.quote(sym,safe='')+'?range=5d&interval=1d',tries=2))['chart']['result'][0]
            p=res['meta'].get('regularMarketPrice'); t=res['meta'].get('regularMarketTime')
            if p and 90<p<100.5 and t: zq[key]={'price':p,'date':day(t),'symbol':sym}; break
        except Exception: pass
    else: notes.append(f'Fed funds future {key}: not found')
    time.sleep(0.6)
zq={k:v for k,v in zq.items() if k>=f'{today.year}-{today.month:02d}'}
save(D+'zq.json',json.dumps(zq,indent=1))
# EIA weekly crude stocks (excluding SPR): latest summary plus the full weekly series
try:
    h=get('https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=WCESTUS1&f=W')
    W=[]
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',h,flags=re.S|re.I):
        txt=re.sub(r'<[^>]+>',' ',tr); txt=re.sub(r'&nbsp;',' ',txt); txt=re.sub(r'\s+',' ',txt).strip()
        mm=re.match(r'(\d{4})-[A-Z][a-z]{2}',txt)
        if not mm: continue
        for a,b,val in re.findall(r'(\d{2})/(\d{2}) ([\d,]+)',txt): W.append((f'{mm.group(1)}-{a}-{b}',int(val.replace(',',''))/1000))
    if len(W)<60: raise RuntimeError('table not found')
    W.sort()
    L,P,Y=W[-1],W[-2],W[-53]; d=datetime.date.fromisoformat(L[0])
    save(K+'eia.json',json.dumps({'stocks_m':round(L[1],1),'week_change_m':round(L[1]-P[1],1),'vs_last_year_m':round(L[1]-Y[1],1),'week_label':f"{d.day} {d.strftime('%b')}",'week_end':L[0]},indent=1))
    save(D+'eia_weekly.json',json.dumps(W[-160:]))
except Exception as e: fails.append(f'EIA: {e}')
print('\n'.join(fails) if fails else 'all core data fetched')
if notes: print('optional data missing (screens fall back or hide):\n'+'\n'.join(notes))
if stale: print('kept last price for: '+', '.join(stale))
# Prices are essential; other sources fall back to the last saved files.
if any(x.startswith('Yahoo') for x in fails) or len(stale)>len(S)//3: sys.exit('Price fetch failed; site not updated.')
