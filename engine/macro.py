# macro.py: builds out/macro.json for the macro screens: Fed odds, yield curve, volatility, world indices,
# positioning, price history for the asset charts and the latest US jobs and inflation figures.
# Each screen is built on its own; one that lacks data is left out and the rest still publish.
import csv, json, os, re, datetime, calendar as _cal
K=os.path.dirname(os.path.abspath(__file__))+'/'; D=K+'data/'
M={}; warn=[]
def fred(s):
    r=list(csv.reader(open(D+s+'.csv')))[1:]
    return [(x[0],float(x[1])) for x in r if len(x)>1 and x[1] not in ('','.')]
def psv(p):
    out={}
    for l in open(p).read().strip().split('\n')[1:]:
        q=l.split('|'); out[q[0]]=dict(date=q[1],last=float(q[2]),d1=float(q[3]),d5=float(q[4]),d20=float(q[5]))
    return out
def pct(a,b): return (a/b-1)*100
Y=psv(D+'yahoo_1y.psv')
try: YX=psv(D+'yahoo_extra.psv')
except Exception: YX={}
# ---- Fed odds from 30-day fed funds futures (the method CME FedWatch describes)
try:
    zq=json.load(open(D+'zq.json')); effr_d,effr=fred('EFFR')[-1]; lo=fred('DFEDTARL')[-1][1]; hi=fred('DFEDTARU')[-1][1]
    today=datetime.date.today()
    zq={k:v for k,v in zq.items() if (today-datetime.date.fromisoformat(v['date'])).days<=5}
    meets=[datetime.date.fromisoformat(e['date']) for e in json.load(open(K+'calendar.json'))['events'] if e['name']=='Fed decision']
    meets=[m for m in meets if m>today][:4]
    if len(meets)<1 or not zq: raise RuntimeError('no futures prices or meeting dates')
    mkey=lambda d:f'{d.year}-{d.month:02d}'
    def avg(d): v=zq.get(mkey(d)); return 100-v['price'] if v else None
    out=[]; pre=effr; meet_months={mkey(m) for m in meets}
    for m in meets:
        prev=(m.replace(day=1)-datetime.timedelta(days=1))
        if mkey(prev) not in meet_months and avg(prev) is not None and prev.replace(day=1)>today.replace(day=1): pre=avg(prev)
        N=_cal.monthrange(m.year,m.month)[1]; a=m.day/N; cur=avg(m)
        nxt=(m.replace(day=28)+datetime.timedelta(days=4)).replace(day=1)
        if a>0.8 and mkey(nxt) not in meet_months and avg(nxt) is not None: post=avg(nxt)
        elif cur is not None: post=(cur-a*pre)/(1-a)
        else: break
        C=post-effr  # cumulative move from today's effective rate
        if abs(C)>1.5: raise RuntimeError(f'implied move {C:.2f} looks wrong')
        steps=C/0.25; n=int(steps//1); p=steps-n
        odds={n*25:1-p,(n+1)*25:p}
        out.append({'date':m.isoformat(),'implied':round(post,3),'odds':{str(k):round(v*100) for k,v in odds.items() if v>=0.005}})
        pre=post
    if not out: raise RuntimeError('no meeting could be priced')
    M['fed']={'effr':effr,'range':[lo,hi],'asof':max(v['date'] for v in zq.values()),'meetings':out}
except Exception as e: warn.append(f'Fed odds hidden: {e}')
# ---- yield curve: today against about a month ago
try:
    T=[('1m','DGS1MO'),('3m','DGS3MO'),('6m','DGS6MO'),('1y','DGS1'),('2y','DGS2'),('5y','DGS5'),('10y','DGS10'),('30y','DGS30')]
    pts=[]
    for lab,s in T:
        try:
            v=fred(s); d0=datetime.date.fromisoformat(v[-1][0]); past=[x for x in v if datetime.date.fromisoformat(x[0])<=d0-datetime.timedelta(days=30)]
            pts.append({'t':lab,'now':v[-1][1],'ago':past[-1][1] if past else None,'date':v[-1][0]})
        except Exception: pass
    if len(pts)<5: raise RuntimeError(f'only {len(pts)} tenors')
    s2=next((p for p in pts if p['t']=='2y'),None); s10=next((p for p in pts if p['t']=='10y'),None)
    M['curve']={'points':pts,'s2s10':round((s10['now']-s2['now'])*100) if s2 and s10 else None,'asof':max(p['date'] for p in pts)}
except Exception as e: warn.append(f'Yield curve hidden: {e}')
# ---- volatility term structure
try:
    v9,v30,v3m=YX['^VIX9D']['last'],Y['^VIX']['last'],YX['^VIX3M']['last']
    st='Inverted · Stress' if v9>v30>v3m else ('Inverted' if v30>v3m else 'Normal')
    M['vol']={'vix9d':v9,'vix':v30,'vix3m':v3m,'skew':YX.get('^SKEW',{}).get('last'),'state':st,'ratio':round(v30/v3m,3)}
except Exception as e: warn.append(f'Volatility hidden: {e}')
# ---- world indices
WEI=[('US500','^GSPC'),('USTEC','^NDX'),('US30','^DJI'),('US2000','^RUT'),('UK100','^FTSE'),('DE40','^GDAXI'),('EU50','^STOXX50E'),('JP225','^N225')]
M['wei']=[{'n':n,'last':Y[s]['last'],'date':Y[s]['date'],'d1':pct(Y[s]['last'],Y[s]['d1']),'d5':pct(Y[s]['last'],Y[s]['d5']),'d20':pct(Y[s]['last'],Y[s]['d20'])} for n,s in WEI if s in Y]
# ---- positioning history (net as % of open interest)
COTS={'gold':('d','088691','Gold','Managed money'),'silver':('d','084691','Silver','Managed money'),'wti':('d','067651','WTI','Managed money'),
'sp':('t','13874A','US500','Leveraged funds'),'ndx':('t','209742','USTEC','Leveraged funds'),'rut':('t','239742','US2000','Leveraged funds'),'dow':('t','124603','US30','Leveraged funds'),
'btc':('t','133741','Bitcoin','Leveraged funds'),'eurusd':('t','099741','Euro','Leveraged funds'),'gbpusd':('t','096742','Sterling','Leveraged funds'),'usdjpy':('t','097741','Yen','Leveraged funds'),'audusd':('t','232741','Aussie dollar','Leveraged funds')}
cot={}
for k,(kind,code,name,who) in COTS.items():
    try:
        rows=json.load(open(D+f'cot_{kind}_{code}.json')); ser=[]
        for r in sorted(rows,key=lambda r:r['report_date_as_yyyy_mm_dd']):
            g=lambda x:float(r.get(x) or 0)
            net=g('m_money_positions_long_all')-g('m_money_positions_short_all') if kind=='d' else g('lev_money_positions_long')-g('lev_money_positions_short')
            oi=g('open_interest_all')
            if oi: ser.append([r['report_date_as_yyyy_mm_dd'][:10],round(net/oi*100,1)])
        if ser: cot[k]={'name':name,'who':who,'series':ser}
    except Exception: pass
cot['brent']=cot.get('wti')
M['cot']={k:v for k,v in cot.items() if v}
# ---- price history per asset for the drawer chart (one year, with 50- and 200-day averages)
KEYS={'gold':'GC=F','silver':'SI=F','wti':'CL=F','brent':'BZ=F','sp':'^GSPC','ndx':'^NDX','dow':'^DJI','rut':'^RUT','uk':'^FTSE','de':'^GDAXI','eu':'^STOXX50E','jp':'^N225','eurusd':'EURUSD=X','gbpusd':'GBPUSD=X','usdjpy':'JPY=X','audusd':'AUDUSD=X','btc':'BTC-USD'}
px={}
for k,s in KEYS.items():
    try:
        h=[(a,float(b)) for a,b in (l.split(',') for l in open(D+'hist/'+re.sub(r'[^A-Za-z0-9]','_',s)+'.csv').read().strip().split('\n')[1:])]
        v=[c for _,c in h]; out=[]
        for i in range(max(0,len(h)-260),len(h)):
            a50=sum(v[max(0,i-49):i+1])/min(50,i+1) if i>=49 else None; a200=sum(v[max(0,i-199):i+1])/min(200,i+1) if i>=199 else None
            r=lambda x:None if x is None else float(f'{x:.6g}')
            out.append([h[i][0],r(v[i]),r(a50),r(a200)])
        px[k]=out
    except Exception: pass
if len(px)<len(KEYS): warn.append(f'price charts missing for {len(KEYS)-len(px)} assets (no history file yet)')
M['px']=px
# ---- latest US jobs and inflation figures for the calendar
try:
    p=fred('PAYEMS'); M.setdefault('eco',{})['jobs']={'month':p[-1][0][:7],'change_k':round(p[-1][1]-p[-2][1])}
except Exception: pass
try:
    c=fred('CPIAUCSL'); M.setdefault('eco',{})['cpi']={'month':c[-1][0][:7],'yoy':round(pct(c[-1][1],c[-13][1]),1)}
except Exception: pass
M['warnings']=warn
json.dump(M,open(K+'out/macro.json','w'),separators=(',',':'))
print('macro: '+', '.join(k for k in ('fed','curve','vol','wei','cot','px','eco') if M.get(k))+(' | '+'; '.join(warn) if warn else ''))
