# history.py: keeps one row per asset per day in history/scores.csv and writes out/history.json for the page.
# It rebuilds any weekday in the past year (260 weekdays, matching the 1Y price chart) that has no saved row, scoring each day with only
# the data that was published by then. Never fails the build: problems are printed as warnings.
import csv, json, os, sys, datetime, shutil, subprocess, tempfile
from zoneinfo import ZoneInfo
K=os.path.dirname(os.path.abspath(__file__))+'/'; R=os.path.dirname(K.rstrip('/'))+'/'; HD=R+'history/'
os.makedirs(HD,exist_ok=True)
F=HD+'scores.csv'; COLS=['date','key','name','mac','cheese','state','price','kind']
LON=ZoneInfo('Europe/London'); now=datetime.datetime.now(LON); today=now.date()
def load():
    try: return [r for r in csv.DictReader(open(F))]
    except Exception: return []
def write(rows):
    rows.sort(key=lambda r:(r['date'],r['key']))
    tmp=F+'.tmp'
    with open(tmp,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=COLS); w.writeheader(); w.writerows({c:r.get(c,'') for c in COLS} for r in rows)
    os.replace(tmp,F)
def board_rows(B,d,kind):
    return [dict(date=d,key=a['key'],name=a['name'],mac=a['score'],cheese=a['trend'],state=a['state'],price=f"{a['last']:.6g}",kind=kind) for a in B['assets']]
rows=load(); had_today=any(r['date']==today.isoformat() for r in rows)
dates={r['date'] for r in rows}
backfilled=0
# ---- rebuild past days when the history is short
def hist(sym):
    import re
    p=K+'data/hist/'+re.sub(r'[^A-Za-z0-9]','_',sym)+'.csv'
    return [(a,float(b)) for a,b in (l.split(',') for l in open(p).read().strip().split('\n')[1:])]
def psv_line(s,pts):
    v=[p[1] for p in pts]; n=len(v); avg=lambda k:sum(v[-k:])/min(k,n); f=lambda x:f'{x:.5f}' if x<20 else f'{x:.2f}'; yr=v[-252:]
    return '|'.join([s,pts[-1][0],f(v[-1]),f(v[-2]),f(v[-6]),f(v[-21]),f(avg(50)),f(avg(200)),f(max(yr)),f(min(yr))])
WINDOW=275  # weekdays; a few more than the 260 trading days on the 1Y chart, to cover market holidays
want=[];_d=today-datetime.timedelta(days=1)
while len(want)<WINDOW:
    if _d.weekday()<5: want.append(_d)
    _d-=datetime.timedelta(days=1)
missing=[d for d in want if d.isoformat() not in dates]
if missing and os.path.isdir(K+'data/hist'):
    try:
        S=[l.split('|')[0] for l in open(K+'data/yahoo_1y.psv').read().strip().split('\n')[1:]]
        H={s:hist(s) for s in S}
        
        fred={f[:-4]:list(csv.reader(open(K+'data/'+f))) for f in os.listdir(K+'data') if f.endswith('.csv')}
        cots={f:json.load(open(K+'data/'+f)) for f in os.listdir(K+'data') if f.startswith('cot_')}
        try: W=json.load(open(K+'data/eia_weekly.json'))
        except Exception: W=None
        days=missing
        lag={'ICSA':5,'NFCI':5}
        for d in sorted(days):
            base=tempfile.mkdtemp(prefix='mc-asof-')+'/'
            try:
                os.makedirs(base+'data'); os.makedirs(base+'out')
                for k,rows_ in fred.items():
                    cut=(d-datetime.timedelta(days=lag.get(k,1))).isoformat()
                    with open(base+f'data/{k}.csv','w',newline='') as f: csv.writer(f).writerows([rows_[0]]+[r for r in rows_[1:] if r and r[0]<=cut])
                for k,j in cots.items():
                    cut=(d-datetime.timedelta(days=3)).isoformat(); jj=[x for x in j if x['report_date_as_yyyy_mm_dd'][:10]<=cut]
                    if not jj: raise RuntimeError('positioning history too short')
                    json.dump(jj,open(base+'data/'+k,'w'))
                lines=['sym|date|last|d1|d5|d20|sma50|sma200|hi|lo']
                for s in S:
                    pts=[p for p in H[s] if p[0]<=d.isoformat()]
                    if len(pts)<200: raise RuntimeError(f'not enough price history for {s} before this day')
                    lines.append(psv_line(s,pts))
                open(base+'data/yahoo_1y.psv','w').write('\n'.join(lines)+'\n')
                if W:
                    ww=[x for x in W if x[0]<=(d-datetime.timedelta(days=5)).isoformat()]
                    L,P,Y=ww[-1],ww[-2],ww[-53]; we=datetime.date.fromisoformat(L[0])
                    eia={'stocks_m':round(L[1],1),'week_change_m':round(L[1]-P[1],1),'vs_last_year_m':round(L[1]-Y[1],1),'week_label':f"{we.day} {we.strftime('%b')}",'week_end':L[0]}
                else: eia=json.load(open(K+'eia.json'))
                json.dump(eia,open(base+'eia.json','w'))
                shutil.copy(K+'events.json',base+'events.json')
                json.dump({'asof_iso':d.isoformat()+'T21:00:00Z','asof_label':d.isoformat(),'yahoo_label':'close '+d.isoformat(),'sources':''},open(base+'meta.json','w'))
                subprocess.run([sys.executable,'-I',K+'score.py'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env={**os.environ,'MC_BASE':base})
                rows+=board_rows(json.load(open(base+'out/board.json')),d.isoformat(),'rebuilt'); backfilled+=1
            except Exception as e:
                print(f'WARNING history: {d} not rebuilt ({str(e)[:160]})')
            finally: shutil.rmtree(base,ignore_errors=True)
    except Exception as e: print('WARNING history: rebuild skipped:',str(e)[:200])
# ---- today's live row (replaced on every run, so the last run of the day stands)
try:
    B=json.load(open(K+'out/board.json'))
    rows=[r for r in rows if r['date']!=today.isoformat()]+board_rows(B,today.isoformat(),'live')
    write(rows)
except Exception as e: print('WARNING history: today not saved:',e)
# ---- page data: last 290 days per asset (covers the 1Y chart)
per={}
for r in sorted(rows,key=lambda r:r['date']):
    per.setdefault(r['key'],[]).append([r['date'],int(r['mac']),int(r['cheese'])])
json.dump({k:v[-290:] for k,v in per.items()},open(K+'out/history.json','w'),separators=(',',':'))
# ---- should this run save the history to the repository? Once a day: first run after 9 PM London on weekdays,
# or the weekend run; plus any run that rebuilt past days.
due=(not had_today and (now.hour>=21 or today.weekday()>=5)) or backfilled>0
print(f'history: {len(rows)} rows, {backfilled} days rebuilt, save to repository: {"yes" if due else "no"}')
if os.environ.get('GITHUB_OUTPUT'):
    open(os.environ['GITHUB_OUTPUT'],'a').write(f"snapshot={'1' if due else '0'}\n")
