# eco.py: builds events.json (key events per asset group) and calendar.json (the economic calendar screen).
# Dates come from the official calendars (Fed, BLS, ECB, Bank of England), with checked seed dates as a
# fallback, plus expiries and EIA days worked out from the exchanges' rules. Never fails the build.
import urllib.request, json, os, re, datetime, html
from zoneinfo import ZoneInfo
K=os.path.dirname(os.path.abspath(__file__))+'/'
UA={'User-Agent':'mac-and-cheese/1.0 (+https://aethernode.github.io/mac-and-cheese/)'}
LON=ZoneInfo('Europe/London'); NY=ZoneInfo('America/New_York'); FRA=ZoneInfo('Europe/Berlin')
TODAY=datetime.datetime.now(LON).date(); HORIZON=TODAY+datetime.timedelta(days=400)
D=datetime.date
MONTHS=['january','february','march','april','may','june','july','august','september','october','november','december']
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=40) as r: return r.read().decode('utf-8','replace')
def text(h): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',h)))
warn=[]
# ---- seed dates, each checked against the official source (December 2026)
SEED={
 'fomc':['2027-01-27','2027-03-17','2027-04-28','2027-06-09','2027-07-28','2027-09-15','2027-11-17','2028-01-26'],  # federalreserve.gov, revised schedule 12 Nov 2026 (26-27 Oct 2027 is a strategy meeting, no decision)
 'jobs':['2027-01-08','2027-02-05','2027-03-05','2027-04-02'],  # bls.gov release schedule
 'cpi':['2027-01-13','2027-02-11','2027-03-10','2027-04-13'],   # bls.gov release schedule
 'ecb':['2026-12-17','2027-02-04','2027-03-18','2027-04-29'],   # ecb.europa.eu Governing Council calendar
 'boe':['2026-12-17','2027-02-04','2027-03-18','2027-04-29','2027-06-17','2027-07-29','2027-09-16','2027-11-04','2027-12-16'],  # bankofengland.co.uk
}
WEEKDAY={'fomc':{2},'jobs':{3,4},'cpi':{0,1,2,3,4},'ecb':{3},'boe':{3}}  # sanity check on scraped dates (Mon=0)
def fed():
    h=text(get('https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm'))
    out=[]
    parts=re.split(r'(\d{4}) FOMC Meetings',h)
    for i in range(1,len(parts)-1,2):
        y=int(parts[i]); body=parts[i+1]
        for m in re.finditer(r'(?<!Released )\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan/Feb|Apr/May|Oct/Nov)\s+(\d{1,2})(?:-(\d{1,2}))?\*?(?=(.{0,80}))',body):
            mon=m.group(1).split('/')[-1].lower(); mon=[x for x in MONTHS if x.startswith(mon[:3])][0]
            dd=int(m.group(3) or m.group(2)); tail=re.split(r'january|february|march|april|may|june|july|august|september|october|november|december|jan/feb|apr/may|oct/nov',m.group(4).lower())[0]; yy=re.match(r'\s*,\s*(\d{4})',m.group(4))
            if 'strateg' in tail or 'notation vote' in tail or 'unscheduled' in tail: continue
            try: out.append(D(int(yy.group(1)) if yy else y,MONTHS.index(mon)+1,dd))
            except ValueError: pass
    return out
def bls(path):
    h=text(get('https://www.bls.gov/schedule/news_release/'+path))
    out=[]
    for mo,dd,yy in re.findall(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.? (\d{1,2}), (\d{4})\b',h):
        try: out.append(D(int(yy),[x[:3] for x in MONTHS].index(mo[:3].lower())+1,int(dd)))
        except ValueError: pass
    return out
def ecb():
    h=text(get('https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html'))
    toks=re.split(r'(\d{2}/\d{2}/\d{4})',h); out=[]
    for i in range(1,len(toks)-1,2):
        desc=toks[i+1][:160].lower()
        if 'monetary policy meeting' in desc and 'day 2' in desc and 'non-monetary' not in desc:
            dd,mm,yy=map(int,toks[i].split('/')); out.append(D(yy,mm,dd))
    return out
def boe():
    h=text(get('https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates'))
    out=[]
    for wd,dd,mo in re.findall(r'\b(Monday|Tuesday|Wednesday|Thursday|Friday) (\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December)\b',h):
        for y in (TODAY.year,TODAY.year+1,TODAY.year+2):
            try: d=D(y,MONTHS.index(mo.lower())+1,int(dd))
            except ValueError: continue
            if d.strftime('%A')==wd and d>=TODAY-datetime.timedelta(days=30): out.append(d); break
    return out
SCRAPE={'fomc':fed,'jobs':lambda:bls('empsit.htm'),'cpi':lambda:bls('cpi.htm'),'ecb':ecb,'boe':boe}
DATES={}
for k,fn in SCRAPE.items():
    seed=sorted(D.fromisoformat(x) for x in SEED[k])
    try:
        got=sorted({d for d in fn() if TODAY<=d<=HORIZON and d.weekday() in WEEKDAY[k]})
        if len(got)>=2:
            # official page wins inside the range it covers; seed fills anything beyond it
            DATES[k]=sorted(set(got)|{d for d in seed if d>got[-1]})
        else:
            raise RuntimeError(f'only {len(got)} dates found')
    except Exception as e:
        warn.append(f'{k}: official page not read ({str(e)[:120]}); using checked dates'); DATES[k]=seed
    DATES[k]=[d for d in DATES[k] if d>=TODAY]
    if len(DATES[k])<2: warn.append(f'{k}: fewer than 2 upcoming dates; add the next official dates to SEED in calendar.py')
# ---- business-day rules
def easter(y):
    a=y%19;b=y//100;c=y%100;d=b//4;e=b%4;f=(b+8)//25;g=(b-f+1)//3;h=(19*a+b-d-g+15)%30;i=c//4;k=c%4;l=(32+2*e+2*i-h-k)%7;m=(a+11*h+22*l)//451;mo=(h+l-7*m+114)//31;dy=(h+l-7*m+114)%31+1
    return D(y,mo,dy)
def nth(y,m,wd,n):
    d=D(y,m,1); d+=datetime.timedelta(days=(wd-d.weekday())%7); return d+datetime.timedelta(weeks=n-1)
def lastwd(y,m,wd):
    d=(D(y+(m==12),m%12+1,1)-datetime.timedelta(days=1)); return d-datetime.timedelta(days=(d.weekday()-wd)%7)
def observed(d): return d-datetime.timedelta(days=1) if d.weekday()==5 else (d+datetime.timedelta(days=1) if d.weekday()==6 else d)
def us_hol(y):  # NYMEX / US federal (as used for EIA timing)
    return {observed(D(y,1,1)),nth(y,1,0,3),nth(y,2,0,3),easter(y)-datetime.timedelta(days=2),lastwd(y,5,0),observed(D(y,6,19)),observed(D(y,7,4)),nth(y,9,0,1),nth(y,11,3,4),observed(D(y,12,25))}
def fed_hol(y): return us_hol(y)-{easter(y)-datetime.timedelta(days=2)}|{nth(y,10,0,2),observed(D(y,11,11))}
def uk_hol(y): return {observed(D(y,1,1)),easter(y)-datetime.timedelta(days=2),easter(y)+datetime.timedelta(days=1),observed(D(y,12,25)),D(y,12,28) if D(y,12,26).weekday()>=5 else D(y,12,26)}
HOL={}
def isbd(d,cal):
    key=(cal,d.year)
    if key not in HOL: HOL[key]=us_hol(d.year) if cal=='us' else uk_hol(d.year)
    return d.weekday()<5 and d not in HOL[key]
def back(d,n,cal):
    while n>0:
        d-=datetime.timedelta(days=1)
        if isbd(d,cal): n-=1
    return d
EV=[]  # (date, name, groups, region, importance, London time or '')
def at(d,hh,mm,tz):
    return datetime.datetime(d.year,d.month,d.day,hh,mm,tzinfo=tz).astimezone(LON).strftime('%-I:%M %p').replace('AM',' AM').replace('PM',' PM').replace('  ',' ')
for d in DATES['fomc']: EV.append((d,'Fed decision',['us_macro','us'],'US','High',at(d,14,0,NY)))
for d in DATES['jobs']: EV.append((d,'US jobs report',['us_macro','us'],'US','High',at(d,8,30,NY)))
for d in DATES['cpi']: EV.append((d,'US CPI',['us_macro','us'],'US','High',at(d,8,30,NY)))
for d in DATES['ecb']: EV.append((d,'ECB decision',['euro'],'Euro area','High',at(d,14,15,FRA)))
for d in DATES['boe']: EV.append((d,'Bank of England decision',['uk'],'UK','High',at(d,12,0,LON)))
MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
for i in range(0,14):
    y,m=TODAY.year+(TODAY.month-1+i)//12,(TODAY.month-1+i)%12+1
    f3=nth(y,m,4,3)
    if not isbd(f3,'us'): f3=back(f3,1,'us')
    if m in (3,6,9,12): EV.append((f3,'Quarterly expiry',['us','euro','uk'],'Indices','Medium',''))
    else: EV.append((f3,'US monthly options expiry',['us'],'Indices','Low',''))
    # WTI: the contract for the next month stops trading 3 business days before the 25th (4 if the 25th is not a business day)
    t=D(y,m,25); wti=back(t,3 if isbd(t,'us') else 4,'us'); cm=MN[m%12]
    EV.append((wti,f'WTI {cm} futures expire',['oil'],'Oil','Medium',''))
    # Brent: the contract two months ahead stops on the last business day of the month
    b=D(y+(m==12),m%12+1,1)-datetime.timedelta(days=1)
    while not isbd(b,'uk'): b-=datetime.timedelta(days=1)
    EV.append((b,f'Brent {MN[(m+1)%12]} futures expire',['oil'],'Oil','Medium',''))
# EIA weekly petroleum report: Wednesday 10:30 New York, a day later after a Monday-to-Wednesday federal holiday
w=TODAY+datetime.timedelta(days=(2-TODAY.weekday())%7)
while w<=TODAY+datetime.timedelta(days=120):
    hol=fed_hol(w.year)|fed_hol(w.year+1)
    d=w+datetime.timedelta(days=1) if any((w-datetime.timedelta(days=k)) in hol for k in range(0,3)) else w
    EV.append((d,'EIA crude stocks',['oil'],'Oil','Medium',at(d,10,30,NY))); w+=datetime.timedelta(days=7)
EV=sorted({(e[0],e[1]):e for e in EV if TODAY<=e[0]<=HORIZON}.values())
groups={}
for d,n,gs,_,_,tm in EV:
    for g in gs: groups.setdefault(g,[]).append({'date':d.isoformat(),'name':n,**({'time':tm} if tm else {})})
for g in ('us_macro','us','oil','euro','uk'): groups.setdefault(g,[])
def save(p,o):
    tmp=p+'.tmp'; json.dump(o,open(tmp,'w'),indent=1); os.replace(tmp,p)
save(K+'events.json',groups)
save(K+'calendar.json',{'built':TODAY.isoformat(),'warnings':warn,'events':[{'date':d.isoformat(),'name':n,'region':r,'importance':imp,'time':tm} for d,n,_,r,imp,tm in EV]})
print(f'{len(EV)} calendar events; next: '+'; '.join(f"{d} {n}" for d,n,*_ in EV[:5]))
for x in warn: print('WARNING',x)
