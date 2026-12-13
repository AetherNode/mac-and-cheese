import json, html, re, os
K=os.path.dirname(os.path.abspath(__file__))+'/'
B=json.load(open(K+'out/board.json'))
META=json.load(open(K+'meta.json'))
A=B['assets']; R=B['regime']; e=html.escape

def _load(p,d):
    try: return json.load(open(p))
    except Exception: return d
MAC=_load(K+'out/macro.json',{}); HIST=_load(K+'out/history.json',{}); CAL=_load(K+'calendar.json',{'events':[]})
ALOG=_load(os.path.dirname(K.rstrip('/'))+'/history/alerts_log.json',[])
# reuse news, regime and helper logic from render3 without executing its page build
NEWS=[(n['tag'],n['headline'],n['summary'],n['source'],n['url'],n['affects']) for n in json.load(open(K+'news.json'))]
def tilecls(a):
    s,t,st=a['score'],a['trend'],a['state']
    if st=='Aligned':
        if abs(s)>=4 and abs(t)>=4: return 'sr' if s<0 else 'sl'
        return 'or' if s<0 else 'ol'
    if st=='Conflict': return 'oy'
    if st=='Macro only': return 'or' if s<0 else 'ol'
    if st=='Trend only': return 'or' if t<0 else 'ol'
    return 'ow'
def statetxt(a):
    s,t,st=a['score'],a['trend'],a['state']; d=lambda x:'short' if x<0 else 'long'
    return {'Aligned':f"Aligned, {d(s)}",'Conflict':'Conflict','Macro only':f"Mac only, {d(s)}",'Trend only':f"Cheese only, {d(t)}",'Neutral':'No lean'}[st]
def lean(a):
    if a['state']=='Aligned': return 'long' if a['score']>0 else 'short'
    return 'mixed'
def px(a):
    v=a['last']; return f"{v:,.0f}" if v>=1000 else (f"{v:.4f}" if v<20 else f"{v:,.2f}")
def num(x): return f"{x:+d}" if x else "0"
def mi(x): return num(x).replace('-','−')
def short(a): return a['name'].split(' (')[0].replace(' crude','')
def sc(v,big=False): return f'<i class="sc{" big" if big else ""}"><u style="--p:{(v+10)*5}%"></u></i>'
ENDS='<span class="ends"><em>−10</em><em>0</em><em>+10</em></span>'
GO=[]
for a in A:
    if a['group'] not in GO: GO.append(a['group'])
def spark(k):
    h=HIST.get(k,[])[-60:]
    if len(h)<5: return ''
    n=len(h)-1; P=lambda j:' '.join(f"{i*120/n:.1f},{12-v[j]*1.05:.1f}" for i,v in enumerate(map(lambda r:(r[1],r[2]),h)))
    return (f'<span class="spk"><svg viewBox="0 0 120 24" preserveAspectRatio="none" aria-hidden="true"><line x1="0" y1="12" x2="120" y2="12" class="z"/>'
      f'<polyline points="{P(1)}" class="c"/><polyline points="{P(0)}" class="m"/></svg><span>{len(h)}d</span></span>')
def tile(i,a):
    k=a['key']
    return (f'<button class="tile {tilecls(a)}" data-f="{lean(a)}" data-k="{k}" data-g="{GO.index(a["group"])*100+i}" data-m="{a["score"]}" data-c="{a["trend"]}" style="view-transition-name:t-{k}" aria-label="{e(a["name"])}, Mac {num(a["score"])}, Cheese {num(a["trend"])}, {e(statetxt(a))}">'
      f'<span class="tt"><span class="gk">{e(a["group"])}</span><b>{e(short(a))}</b><span class="p">{px(a)}<em class="{"u" if a["d5"]>0 else "d"}">{a["d5"]:+.1f}% 5d</em></span></span>'
      f'<span class="nums"><span>Mac<span class="v" data-n="{a["score"]}">{mi(a["score"])}</span>{sc(a["score"])}{ENDS}</span><span>Cheese<span class="v" data-n="{a["trend"]}">{mi(a["trend"])}</span>{sc(a["trend"])}{ENDS}</span></span>'
      f'<span class="s">{e(statetxt(a))}</span>{spark(k)}</button>')
def div(v,mx):  # diverging bar
    w=min(abs(v)/mx,1)*50
    side='l' if v<0 else 'r'
    c='red' if v<0 else ('lime' if v>0 else 'yel')
    return f'<i class="db"><u class="{side} {c}" style="width:{w:.1f}%"></u></i>'
def row(a,i):
    return (f'<button class="lr" data-k="{a["key"]}" data-f="{lean(a)}" data-g="{GO.index(a["group"])*100+i}" data-m="{a["score"]}" data-c="{a["trend"]}" style="view-transition-name:r-{a["key"]}">'
      f'<span class="ln"><b>{e(short(a))}</b><small>{e(a["group"])}</small></span>'
      f'<span class="lc"><span class="lv">{mi(a["score"])}</span>{div(a["score"],10)}</span>'
      f'<span class="lc"><span class="lv">{mi(a["trend"])}</span>{div(a["trend"],10)}</span>'
      f'<span class="ls {tilecls(a)}">{e(statetxt(a))}</span>'
      f'<span class="l5 {"u" if a["d5"]>0 else "d"}">{a["d5"]:+.1f}%</span></button>')
def pnum(s):
    m=re.search(r'[-+]?\d+(\.\d+)?',s); return float(m.group()) if m else 0
# ---- Cheese Pull: chart setups checked against the scores (out/setups.json, optional)
SET=_load(K+'out/setups.json',{})
SA=SET.get('assets',{}) if isinstance(SET,dict) else {}
def _pp(v,ref):
    return f"{v:,.0f}" if ref>=1000 else (f"{v:.4f}" if ref<20 else f"{v:,.2f}")
def _tm(ts):
    import datetime as _d
    from zoneinfo import ZoneInfo as _Z
    t=_d.datetime.fromtimestamp(ts,_d.timezone.utc).astimezone(_Z('Europe/London')); return t.strftime('%a ')+t.strftime('%-I:%M %p').lstrip('0')
FAM={'pattern':'breakout','level':'key level','fib':'Fibonacci'}
def pull_status(a,v):
    s=v.get('setup')
    if not s: return 'none'
    if not s.get('callable'): return 'forming'
    if s['agree']>=6: return 'idea'
    d=s['dir']; m,c=a['score'],a['trend']
    if d*(m+c)<0: return 'against'
    if d*m<0 or d*c<0: return 'split'
    return 'nolean'
def _bars(n,v,col):
    if v is None: return f'<div class="cppq"><span>{n}</span><i class="cppb">'+'<b></b>'*10+'</i><em>–</em></div>'
    return f'<div class="cppq"><span>{n}</span><i class="cppb">'+''.join(f'<b style="background:{col}"></b>' if j<v else '<b></b>' for j in range(10))+f'</i><em>{v}/10</em></div>'
def _chart(v):
    ch=v['chart']; s=v.get('setup'); O,H,L,C=ch['o'],ch['h'],ch['l'],ch['c']; n=len(C); st=ch['start']
    if n<10: return ''
    lo,hi=min(L),max(H)
    if s:
        for y in (s['zone'][0],s['zone'][1],s['invalid']): lo,hi=min(lo,y),max(hi,y)
    pad=(hi-lo)*.06 or 1; lo-=pad; hi+=pad
    W,Hh,cw=640,200,470/n; X=lambda i:10+i*cw+cw/2; Y=lambda y:8+(hi-y)/(hi-lo)*(Hh-16)
    g=[]
    if s:
        for (x0,y0,x1,y1) in s['lines']:
            if x1==x0: continue
            m=(y1-y0)/(x1-x0); a0=max(x0,st); y_=lambda x:y0+m*(x-x0)
            col='var(--yellow)' if s['family']=='fib' else ('var(--lime)' if (y0+y1)/2<=sum(C[-5:])/5 else 'var(--red)')
            g.append(f'<line x1="{X(a0-st):.1f}" y1="{Y(y_(a0)):.1f}" x2="{X(x1-st):.1f}" y2="{Y(y_(x1)):.1f}" stroke="{col}" stroke-width="1.4" opacity=".9"/>')
    wk={True:[],False:[]}; bd={True:[],False:[]}; bw=cw*.64
    for i in range(n):
        up=C[i]>=O[i]; x=X(i)
        wk[up].append(f'M{x:.1f} {Y(H[i]):.1f}V{Y(L[i]):.1f}')
        bd[up].append(f'M{x-bw/2:.1f} {Y(max(O[i],C[i])):.1f}h{bw:.1f}v{max(1,abs(Y(O[i])-Y(C[i]))):.1f}h-{bw:.1f}z')
    for up,col in ((True,'var(--lime)'),(False,'var(--red)')):
        if wk[up]: g.append(f'<path d="{"".join(wk[up])}" stroke="{col}" fill="none"/><path d="{"".join(bd[up])}" fill="{col}"/>')
    if s:
        d=s['dir']; z0,z1=s['zone']; zc='var(--lime)' if d>0 else 'var(--red)'
        g.append(f'<line x1="{X(n-1):.1f}" y1="{Y(C[-1]):.1f}" x2="520" y2="{Y((z0+z1)/2):.1f}" stroke="{zc}" stroke-dasharray="2 3"/>')
        g.append(f'<rect x="520" y="{Y(z1):.1f}" width="110" height="{max(8,Y(z0)-Y(z1)):.1f}" rx="6" fill="{zc}" fill-opacity=".14" stroke="{zc}" stroke-dasharray="4 3"/>')
        g.append(f'<text x="526" y="{Y(z1)-5:.1f}" class="cppzt" fill="{zc}">Target zone</text>')
        g.append(f'<line x1="480" y1="{Y(s["invalid"]):.1f}" x2="630" y2="{Y(s["invalid"]):.1f}" stroke="var(--red)" stroke-dasharray="3 3"/><text x="630" y="{Y(s["invalid"])+(13 if d>0 else -5):.1f}" text-anchor="end" class="cppzt" fill="var(--red)">Invalid {"below" if d>0 else "above"} {_pp(s["invalid"],C[-1])}</text>')
    return f'<svg viewBox="0 0 {W} {Hh}" class="cppch" role="img" aria-label="Hourly chart, last {n} hours, with the setup drawn on">{"".join(g)}</svg>'
def _rec(x): return f"{x['hit']} of {x['n']} hit target · average {x['avgR']:+.2f}R" if x and x['n'] else 'none yet'
def pull_card(a,full=True):
    v=SA.get(a['key'])
    if not v: return '<p class="pp">Chart setups are unavailable on this build.</p>' if full else ''
    s=v.get('setup'); st=pull_status(a,v); ref=v['last']; lead='long' if lean(a)=='long' else ('short' if lean(a)=='short' else 'mixed')
    tagc={'long':'lime','short':'red','mixed':'yel'}[lead]
    inner=a["name"].split(" (")[-1].rstrip(")") if "(" in a["name"] else ""
    head=(f'<div class="cpph"><div class="cppn">{e(short(a))}<span>{e(inner+" · " if inner else "")}1 hour</span></div>'
          f'<div class="cpptg {tagc}">Mac {mi(a["score"])} · Cheese {mi(a["trend"])} · {e(statetxt(a))}</div></div>')
    if not s:
        return f'<div class="cppc{"" if full else " cppcb"}" data-k="{a["key"]}">{head}<p class="pp">No clear setup on the hourly chart right now.</p>{_chart(v) if full else ""}</div>'
    d=s['dir']; side='Long' if d>0 else 'Short'
    info=f'{e(s["name"])}'+(f' · {s["touches"]} touches' if s.get('touches') else '')
    word='completed' if s['done'] else ('in play' if s.get('callable') else 'forming')
    meta=f'Found {_tm(s["found_ts"])} · {word} · {s["candles"]} candles · {e(s["change"].lower())}'
    z=f'{_pp(s["zone"][0],ref)} to {_pp(s["zone"][1],ref)}'
    if st=='idea':
        call=f'<div class="cppcall {"lime" if d>0 else "red"}">{side} idea · target {z} · invalid {"below" if d>0 else "above"} {_pp(s["invalid"],ref)} · about {s["window_h"]} hours</div>'
    elif st=='against':
        call=f'<div class="cppcall yel">No idea · the chart says {side.lower()}, Mac &amp; Cheese leans {"short" if d>0 else "long"}. Wait for them to agree.</div>'
    elif st=='split':
        call=f'<div class="cppcall yel">No idea · the chart says {side.lower()}, but Mac ({mi(a["score"])}) and Cheese ({mi(a["trend"])}) point different ways. Wait for both to agree.</div>'
    elif st=='nolean':
        call=f'<div class="cppcall yel">No idea · the chart says {side.lower()}, but Mac &amp; Cheese has no lean either way.</div>'
    else:
        call=f'<div class="cppcall cr">Forming · no idea until it breaks out. Expected break: {side.lower()}.</div>'
    if not full:
        return f'<button class="cppc cppcb {st}" data-k="{a["key"]}">{head}<div class="cppm">{info}</div><div class="cppmeta">{meta}</div>{call}<div class="cppmeta">Quality {s["overall"]}/10 · Mac &amp; Cheese agrees {s["agree"]}/10</div></button>'
    q=s['q']; ev=v.get('event',{'v':1,'label':''})
    bars=(_bars('Clarity',q['clarity'],'var(--fg)')+_bars('Uniformity',q['uniformity'],'var(--fg)')+_bars('Initial trend',q['initial'],'var(--fg)')+
          _bars('Breakout',q['breakout'],'var(--fg)')+_bars('Mac &amp; Cheese agrees',s['agree'],'var(--lime)')+_bars('Event risk · '+e(ev['label']),ev['v'],'var(--yellow)'))
    vo=v['vol']; rc=v.get('rec',{}); fam=FAM.get(s['family'],'')
    side_=(f'<div class="cppk">Expected move from here</div><div class="cppv"><span>Next hour</span><span>± {_pp(vo["h1"],ref)}</span></div>'
           f'<div class="cppv"><span>Next 4 hours</span><span>± {_pp(vo["h4"],ref)}</span></div><div class="cppv"><span>Typical day range</span><span>{_pp(vo["day"],ref)}</span></div>'
           f'<div class="cppk">Track record, last {SET.get("summary",{}).get("days","")} days</div>'
           f'<div class="cppr">{e(short(a))} {fam} ideas: {_rec(rc.get("family"))}</div>'
           f'<div class="cppr">With the score agreeing: {_rec(rc.get("family_agree"))}</div>')
    return (f'<div class="cppc" data-k="{a["key"]}">{head}<div class="cppm">{info}</div><div class="cppmeta">{meta}</div>{_chart(v)}{call}'
            f'<div class="cppg"><div>{bars}<div class="cppmeta">Overall quality {s["overall"]}/10</div></div><div>{side_}</div></div></div>')
def pull_board():
    if not SA: return ''
    order={'idea':0,'against':1,'split':1,'nolean':2,'forming':3,'none':4}
    xs=sorted([a for a in A if a['key'] in SA],key=lambda a:(order[pull_status(a,SA[a['key']])],-(SA[a['key']].get('setup') or {}).get('overall',0)))
    shown=[a for a in xs if pull_status(a,SA[a['key']])!='none']
    ni=sum(1 for a in xs if pull_status(a,SA[a['key']])=='idea'); nw=sum(1 for a in xs if pull_status(a,SA[a['key']]) in ('against','split','nolean')); nf=sum(1 for a in xs if pull_status(a,SA[a['key']])=='forming')
    S_=SET.get('summary',{})
    rec=(f'Track record over the last {S_.get("days","")} days, worked out hour by hour with only what was known at the time: '
         f'all chart ideas {_rec(S_.get("chart"))}; with Mac &amp; Cheese agreeing {_rec(S_.get("agree"))}; against the score {_rec(S_.get("against"))}.')
    cards_=''.join(pull_card(a,False) for a in shown) or '<p class="pp">No setups on the hourly charts right now.</p>'
    return (f'<section class="cppl" id="pull"><h2>Cheese Pull</h2><p class="cppls">Chart setups on the hourly charts, checked against the Mac &amp; Cheese score. '
            f'{ni} idea{"s" if ni!=1 else ""} · {nw} waiting for the score to agree · {nf} forming</p><div class="cpplg">{cards_}</div>'
            f'<p class="nt2">{rec} Information only, not advice. Setups are found automatically and are often wrong; the track record shows how often.</p></section>')
def detail(a):
    c=tilecls(a)
    drv=''
    for d in a['drivers']:
        v=d['pts']*d['w']; nm=e(d['name'])+(' <em>×2</em>' if d['w']==2 else '')
        bar=div(v,2) if d['w'] else '<i class="db off"></i>'
        drv+=f'<div class="cr"><div class="ct"><span class="n">{nm}</span><span class="t">{e(d["read"])}</span></div>{bar}<div class="src">{e(d["src"])}</div></div>'
    trd=''
    for t in a['trendrows']:
        v=pnum(t[1]); trd+=f'<div class="cr"><div class="ct"><span class="n">{e(t[0])}</span><span class="t">{e(t[1])}</span></div>{div(v if t[2] else 0,20) if t[2] else div(0,1)}</div>'
    st=a['state']
    chk={'Aligned':('Aligned',"Mac and Cheese point the same way."),'Conflict':('Conflict',"Mac and Cheese point opposite ways."),'Macro only':('Mac only',"Mac leans one way; price has not confirmed it."),'Trend only':('Cheese only',"Price is trending; the Mac backdrop does not lean the same way."),'Neutral':('No lean',"Neither Mac nor Cheese has a clear direction.")}[st]
    fl=''.join(f'<div class="sv"><span>{e(n)} neutral</span><span>Mac {mi(a["score"])} → {mi(nw)}</span></div>' for n,nw in a['flips']) or '<p class="pp">No single driver moves the Mac score materially.</p>'
    ev=''.join(f'<div class="evr"><span>{e(x[1])}</span><span>{e(x[0])}</span></div>' for x in sorted(a['events'],key=lambda x:x[2]))
    return (f'<template id="d-{a["key"]}" data-c="{c}" data-share="{e(short(a))} is a {num(a["score"])} on Mac &amp; Cheese, Cheese {num(a["trend"])}." data-name="{e(short(a))}" data-group="{e(a["group"])}" data-mac="{a["score"]}" data-cheese="{a["trend"]}" data-state="{e(statetxt(a))}" data-px="{px(a)}" data-d5="{a["d5"]:+.1f}">'
      f'<div class="hd"><div><span class="gk2">{e(a["group"])}</span><b>{e(a["name"])}</b><span class="q">{e(a["stance"])} · {e(a["conviction"].lower())} conviction</span><span class="q">{px(a)} · 5d {a["d5"]:+.1f}% · 20d {a["d20"]:+.1f}%</span></div>'
      f'<div class="hb"><button class="ib pv" aria-label="Previous asset">‹</button><button class="ib nx" aria-label="Next asset">›</button><button class="ib x" aria-label="Close">×</button></div></div>'
      f'<div class="two"><div>Mac<span class="v">{mi(a["score"])}</span>{sc(a["score"],1)}{ENDS}</div><div>Cheese<span class="v">{mi(a["trend"])}</span>{sc(a["trend"],1)}{ENDS}</div></div>'
      f'<div class="verdict {c}"><b>{chk[0]}.</b> {chk[1]}</div><p class="pp why">{e(a["why"])}</p>'
      f'<div class="sec gps">Price</div><div class="gp" data-k="{a["key"]}"></div>'
      f'<div class="sec shs">Score history</div><div class="shc" data-k="{a["key"]}"></div>'
      f'<div class="sec">Cheese Pull · chart setup</div>{pull_card(a)}'
      f'<div class="sec">Mac · economic drivers</div>{drv}<div class="sec">Cheese · price trend</div>{trd}'
      f'<div class="sec">Mac · driver sensitivity</div>{fl}'
      f'<div class="sec cts">Positioning</div><div class="ctc" data-k="{a["key"]}"></div>'
      f'<div class="sec">Key events</div><div class="evs">{ev}</div>'
      f'<button class="share">Share this reading</button><div class="shm" hidden><div class="shp"><img alt="Share card preview"></div><div class="shl"><button data-to="instagram">Instagram</button><button data-to="snapchat">Snapchat</button><button data-to="facebook">Facebook</button><button data-to="x">X</button><button data-to="whatsapp">WhatsApp</button><button data-to="save">Save image</button><button data-to="copy">Copy link</button></div></div></template>')
# ---- board summary
nl=sum(lean(a)=='long' for a in A); ns=sum(lean(a)=='short' for a in A); nm=len(A)-nl-ns
avgM=sum(a['score'] for a in A)/len(A); avgC=sum(a['trend'] for a in A)/len(A)
board=round((avgM+avgC)/2)
mixed=[short(a) for a in A if lean(a)=='mixed']
tone='Risk-off' if board<=-3 else ('Risk-on' if board>=3 else 'Two-way')
if ns>=nl: line=f"{ns} of {len(A)} assets aligned short"
else: line=f"{nl} of {len(A)} assets aligned long"
line+= (f"; {', '.join(mixed)} mixed." if mixed else '.') if len(mixed)<=3 else f"; {nm} mixed."
# ---- map
pts={}
for a in A: pts.setdefault((a['score'],a['trend']),[]).append(a)
def X(v): return 200+v*14.5
def Y(v): return 200-v*14.5
mp=['<svg viewBox="0 10 400 396" class="map" role="img" aria-label="Mac and Cheese map: Mac score across, Cheese score up">',
 '<defs><radialGradient id="gl" r=".7"><stop offset="0" stop-color="#4EE3AE" stop-opacity=".16"/><stop offset="1" stop-color="#4EE3AE" stop-opacity="0"/></radialGradient><radialGradient id="gs" cx="0" cy="1" r=".9"><stop offset="0" stop-color="#FF6A3D" stop-opacity=".22"/><stop offset="1" stop-color="#FF6A3D" stop-opacity="0"/></radialGradient><radialGradient id="gr" cx="1" cy="0" r=".9"><stop offset="0" stop-color="#4EE3AE" stop-opacity=".2"/><stop offset="1" stop-color="#4EE3AE" stop-opacity="0"/></radialGradient></defs>',
 '<rect x="40" y="40" width="320" height="320" rx="26" class="mf"/>',
 '<rect x="40" y="200" width="160" height="160" rx="22" fill="url(#gs)"/><rect x="200" y="40" width="160" height="160" rx="22" fill="url(#gr)"/>']
for v in (-10,-5,5,10):
    mp.append(f'<line x1="{X(v)}" y1="40" x2="{X(v)}" y2="360" class="gd"/><line x1="40" y1="{Y(v)}" x2="360" y2="{Y(v)}" class="gd"/>')
mp.append('<line x1="200" y1="40" x2="200" y2="360" class="ax"/><line x1="40" y1="200" x2="360" y2="200" class="ax"/>')
mp.append('<text x="360" y="30" class="ql lime" text-anchor="end">Aligned long</text><text x="40" y="377" class="ql red">Aligned short</text><text x="40" y="30" class="ql yel">Conflict</text><text x="360" y="377" class="ql yel" text-anchor="end">Conflict</text>')
mp.append('<text x="200" y="398" class="al" text-anchor="middle">Mac →</text><text x="16" y="200" class="al" text-anchor="middle" transform="rotate(-90 16 200)">Cheese →</text>')
mp.append('<text x="40" y="398" class="tn">−10</text><text x="360" y="398" class="tn" text-anchor="end">+10</text>')
items=sorted(pts.items(),key=lambda kv:(kv[0][1],kv[0][0]))
dots=[(X(m),Y(c),7+2*(len(g)-1)) for (m,c),g in items]
boxes=[]
def hit(b):
    x0,y0,x1,y1=b
    if x0<42 or x1>358 or y0<42 or y1>358: return True
    for (cx,cy,r) in dots:
        if x0<cx+r and x1>cx-r and y0<cy+r and y1>cy-r: return True
    for q in boxes:
        if x0<q[2]+3 and x1>q[0]-3 and y0<q[3]+2 and y1>q[1]-2: return True
    return False
for j,((m,c),g) in enumerate(items):
    a=g[0]; cl='red' if lean(a)=='short' else ('lime' if lean(a)=='long' else 'yel')
    x,y=X(m),Y(c); r=7+2*(len(g)-1); lab=' · '.join(short(z) for z in g); w=len(lab)*6.1; h=11
    cands=[(r+5,4,'start'),(-r-5,4,'end'),(0,-r-6,'middle'),(0,r+13,'middle'),(r+3,-r-2,'start'),(-r-3,-r-2,'end'),(r+3,r+10,'start'),(-r-3,r+10,'end')]
    pick=None
    for dx,dy,an in cands:
        x0={'start':x+dx,'end':x+dx-w,'middle':x+dx-w/2}[an]; b=(x0,y+dy-h+2,x0+w,y+dy+2)
        if not hit(b): pick=(dx,dy,an,b); break
    if not pick:
        dx,dy,an=cands[0]; pick=(dx,dy,an,(x+dx,y+dy-h,x+dx+w,y+dy))
    dx,dy,an,b=pick; boxes.append(b)
    keys=','.join(z['key'] for z in g)
    mp.append(f'<g class="pt {cl}" data-ks="{keys}" tabindex="0" role="button" aria-label="{e(lab)}: Mac {num(m)}, Cheese {num(c)}" style="--d:{j*60}ms"><circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" class="halo"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{4.5+1.5*(len(g)-1)}" class="dot"/><text x="{x+dx:.1f}" y="{y+dy:.1f}" text-anchor="{an}" class="pl">{e(lab)}</text></g>')
mp.append('</svg>')
MAP=''.join(mp)
# ---- regime
def rt(k,v,d,c,sig): return f'<div class="rt {c}"><div class="k"><i class="d {c}"></i>{k}</div><div class="v">{v}</div><div class="dd">{d}</div><div class="sig">{sig}</div></div>'
def sig(v):  # same thresholds as the scoring, so the backdrop never contradicts the asset tabs
    return ('red','Supports shorts') if v<0 else (('lime','Supports longs') if v>0 else ('yel','Neutral'))
vS=-1 if (R['vix']>25 or R['vix5']>30) else (1 if R['vix']<16 else 0)
hS=-1 if R['hy5']>0.20 else (1 if R['hy5']<-0.20 else 0)
nS=1 if R['nfci']<-0.3 else (-1 if R['nfci']>0 else 0)
rS=1 if R['real5']<-0.10 else (-1 if R['real5']>0.10 else 0)
dS=-1 if R['dxy50']>1 else (1 if R['dxy50']<-1 else 0)
cS=1 if R['ics']<220000 else (-1 if R['ics']>260000 else 0)
RT={'Volatility (VIX)':rt('Volatility (VIX)',f"{R['vix']:.1f}",f"{R['vix5']:+.0f}% in 5 days",*sig(vS)),
'High-yield spread':rt('High-yield spread',f"{R['hy']:.2f}%",f"{R['hy5']:+.2f} in 5 days",*sig(hS)),
'Financial conditions':rt('Financial conditions',f"{R['nfci']:.2f}",'Loose' if nS>0 else ('Tight' if nS<0 else 'Neutral'),*sig(nS)),
'US 10y yield':rt('US 10y yield',f"{R['y10']:.2f}%",f"{R['y10_5']:+.2f} in 5 days",'yel','Mixed: depends on the asset'),
'10y real yield':rt('10y real yield',f"{R['real']:.2f}%",f"{R['real5']:+.2f} in 5 days",*sig(rS)),
'10y breakeven':rt('10y breakeven',f"{R['be']:.2f}%",'Inflation expectations','yel','Mixed: depends on the asset'),
'US dollar (DXY)':rt('US dollar (DXY)',f"{R['dxy']:.1f}",f"{R['dxy50']:+.1f}% vs 50-day",*sig(dS)),
'Jobless claims':rt('Jobless claims',f"{R['ics']/1000:.0f}k",'Low' if cS>0 else ('High' if cS<0 else 'Normal'),*sig(cS))}
RG=[('Volatility and credit',['Volatility (VIX)','High-yield spread','Financial conditions']),('Rates and inflation',['US 10y yield','10y real yield','10y breakeven']),('Dollar and labour',['US dollar (DXY)','Jobless claims'])]
regime=''.join(f'<div class="rg"><div class="rl">{n}</div><div class="reg">'+''.join(RT[k] for k in ks)+'</div></div>' for n,ks in RG)
# ---- ticker
def tk(sym,val,chg,v): return f'<span class="ti"><b>{sym}</b><span>{val}</span><em class="{"u" if v>0 else "d" if v<0 else "n"}">{chg}</em></span>'
T=[tk(e(short(a)),px(a),f"{a['d5']:+.1f}%",a['d5']) for a in A]+[tk('DXY',f"{R['dxy']:.1f}",f"{R['dxy50']:+.1f}%",R['dxy50']),tk('US10Y',f"{R['y10']:.2f}%",f"{R['y10_5']*100:+.0f}bp",R['y10_5']),tk('VIX',f"{R['vix']:.1f}",f"{R['vix5']:+.0f}%",R['vix5'])]
TKH=''.join(T)
cards=''.join(f'<article class="nc{" on" if i==0 else ""}"><span class="ng">{e(t)}</span><h3>{e(h)}</h3>'+(f'<p>{e(b)}</p>' if b else '')+f'<div class="nf"><a href="{u}" target="_blank" rel="noopener noreferrer">{e(s)}</a>'+''.join(f'<span>{e(x)}</span>' for x in af)+'</div></article>' for i,(t,h,b,s,u,af) in enumerate(NEWS))
tiles=''.join(tile(i,a) for i,a in enumerate(A))
rows=''.join(row(a,i) for i,a in enumerate(A))
dets=''.join(detail(a) for a in A)
# ---- macro screens
import datetime as _dt
from zoneinfo import ZoneInfo as _Z
TODAY=_dt.datetime.now(_Z('Europe/London')).date()
def fdate(iso,wd=True):
    d=_dt.date.fromisoformat(iso); return (d.strftime('%a ') if wd else '')+f"{d.day} {d.strftime('%b')}"
def card(id_,title,sub,body,note=''):
    return f'<article class="scr" id="{id_}"><div class="sh"><h3>{title}</h3><span class="sub">{sub}</span></div>{body}'+(f'<p class="nt2">{note}</p>' if note else '')+'</article>'
def blab(bp):
    bp=int(bp); return 'Hold' if bp==0 else (f'Hike {bp}bp' if bp>0 else f'Cut {-bp}bp')
S_=[]
F_=MAC.get('fed')
if F_:
    m0=F_['meetings'][0]; dd=(_dt.date.fromisoformat(m0['date'])-TODAY).days
    keys=sorted({0,-25,25}|{int(k) for k in m0['odds']})
    rows_=''.join(f'<div class="fo"><div class="fl"><span>{blab(k)}</span><b class="{"red" if k>0 else "lime" if k<0 else ""}">{m0["odds"].get(str(k),0)}%</b></div><i class="fb2"><u class="{"red" if k>0 else "lime" if k<0 else "cr"}" style="width:{m0["odds"].get(str(k),0)}%"></u></i></div>' for k in keys)
    later=''.join(f'<div class="fn2"><span>{fdate(m["date"])}</span><span>'+' · '.join(f'{blab(k)} {v}%' for k,v in sorted(m['odds'].items(),key=lambda z:int(z[0])))+'</span></div>' for m in F_['meetings'][1:3])
    S_.append(card('wirp','Fed odds',f'Fed funds futures, {fdate(F_["asof"],False)}',f'<p class="sl2">Next decision · {fdate(m0["date"])} · in {dd} days</p><div class="fos">{rows_}</div>'+(f'<div class="flt">{later}</div>' if later else ''),
      f'Moves are from today’s effective rate of {F_["effr"]:.2f}% (target range {F_["range"][0]:.2f}–{F_["range"][1]:.2f}%).'))
C_=MAC.get('curve')
if C_:
    P_=C_['points']; vals=[p['now'] for p in P_]+[p['ago'] for p in P_ if p['ago'] is not None]; lo,hi=min(vals)-.15,max(vals)+.15
    X_=lambda i:14+i*(292/(len(P_)-1)); Yy=lambda v:12+(hi-v)/(hi-lo)*104
    now_=' '.join(f'{X_(i):.1f},{Yy(p["now"]):.1f}' for i,p in enumerate(P_)); ago_=' '.join(f'{X_(i):.1f},{Yy(p["ago"]):.1f}' for i,p in enumerate(P_) if p['ago'] is not None)
    lab=''.join(f'<text x="{X_(i):.1f}" y="140" text-anchor="middle">{p["t"]}</text>' for i,p in enumerate(P_))
    dots=''.join(f'<circle cx="{X_(i):.1f}" cy="{Yy(p["now"]):.1f}" r="2.6"/>' for i,p in enumerate(P_))
    i10=next((i for i,p in enumerate(P_) if p['t']=='10y'),None)
    tag=f'<text x="{X_(i10):.1f}" y="{Yy(P_[i10]["now"])-9:.1f}" text-anchor="middle" class="tg">{P_[i10]["now"]:.2f}%</text>' if i10 is not None else ''
    svg=f'<svg viewBox="0 0 320 148" class="cv" role="img" aria-label="US Treasury yield curve today and one month ago"><line x1="0" y1="120" x2="320" y2="120" class="bl"/><polyline points="{ago_}" class="ago"/><polyline points="{now_}" class="now"/><g class="dt">{dots}</g>{tag}<g class="tx">{lab}</g></svg>'
    s2=C_['s2s10']; s2t=(f'<b class="{"lime" if s2>0 else "red"}">{s2:+d}bp</b>' if s2 is not None else '')
    S_.append(card('curve','Yield curve',f'US Treasuries, {fdate(C_["asof"],False)}',f'<p class="sl2">Today against one month ago · 2s10s {s2t}</p>{svg}<div class="lg"><span><i class="ly"></i>Today</span><span><i class="lc2"></i>One month ago</span></div>'))
V_=MAC.get('vol')
if V_:
    mx=max(V_['vix9d'],V_['vix'],V_['vix3m'])*1.08
    bars=''.join(f'<div class="vb"><b>{v:.1f}</b><i style="height:{v/mx*100:.0f}%" class="{c}"></i><span>{l}</span></div>' for v,l,c in ((V_['vix9d'],'9 days','a'),(V_['vix'],'30 days','b'),(V_['vix3m'],'3 months','c')))
    stc='red' if V_['state'].startswith('Inverted') else 'lime'
    note=(f'SKEW {V_["skew"]:.0f} · ' if V_.get('skew') else '')+('Short-dated fear above longer-dated.' if V_['state'].startswith('Inverted') else 'Longer-dated volatility above short-dated, the usual calm shape.')
    S_.append(card('vol','Volatility',f'<b class="{stc}">{V_["state"]}</b>','<p class="sl2">VIX term structure</p><div class="vbs">'+bars+'</div>',note))
SCREENS=''.join(S_)
def pc(v): return f'<span class="{"u" if v>0 else "d" if v<0 else ""}">{v:+.1f}%</span>'
WEI=''.join(f'<div class="wr"><span class="wn">{e(w["n"])}</span><span class="num">{w["last"]:,.0f}</span>{pc(w["d1"])}{pc(w["d5"])}{pc(w["d20"])}<span class="wd">{fdate(w["date"],False)}</span></div>' for w in MAC.get('wei',[]))
def cotbars(ser):
    v=[x[1] for x in ser[-12:]]; m=max([abs(x) for x in v]+[1])
    return '<span class="cb">'+''.join(f'<i><b style="height:{max(abs(x)/m*50,2):.0f}%;{"bottom" if x>=0 else "top"}:50%" class="{"lime" if x>=0 else "red"}"></b></i>' for x in v)+'</span>'
COTR=''
for k,c in MAC.get('cot',{}).items():
    if k=='brent' or not c: continue
    ser=c['series']; last=ser[-1][1]; chg=last-ser[-2][1] if len(ser)>1 else 0
    COTR+=f'<div class="kr"><span class="wn">{e(c["name"])}<small>{e(c["who"])}</small></span><span class="num {"u" if last>0 else "d"}">{last:+.1f}%</span><span class="num {"u" if chg>0 else "d" if chg<0 else ""}">{chg:+.1f}</span>{cotbars(ser)}<span class="wd">{fdate(ser[-1][0],False)}</span></div>'
EV_=[x for x in CAL.get('events',[]) if _dt.date.fromisoformat(x['date'])>=TODAY][:12]
EC=MAC.get('eco',{})
def last_fig(n):
    if n=='US jobs report' and EC.get('jobs'): return f'Last {EC["jobs"]["change_k"]:+,}k'
    if n=='US CPI' and EC.get('cpi'): return f'Last {EC["cpi"]["yoy"]:.1f}% a year'
    return ''
def inn(iso):
    d=(_dt.date.fromisoformat(iso)-TODAY).days; return 'Today' if d==0 else ('Tomorrow' if d==1 else f'{d} days')
ECO=''.join(f'<div class="er{" hi" if x["importance"]=="High" else ""}"><span class="ed">{fdate(x["date"])}</span><span class="en">{e(x["name"])}<small>{e(x["region"])}{(" · "+x["time"]+" London") if x.get("time") else ""}{(" · "+last_fig(x["name"])) if last_fig(x["name"]) else ""}</small></span><span class="ei">{inn(x["date"])}</span></div>' for x in EV_)
def ats(ts):
    d=_dt.datetime.fromisoformat(ts.replace('Z','+00:00')).astimezone(_Z('Europe/London')); return d.strftime('%a ')+d.strftime('%-I:%M %p')
AL=''.join(f'<div class="ar"><span><b>{e(x["asset"])}</b> {e(x["text"])}</span><span class="wd">{ats(x["ts"])}</span></div>' for x in reversed(ALOG[-8:])) or '<p class="nt2">No changes yet. Each state change, score crossing ±4 and change of tone will be listed here.</p>'
# board reading five trading days ago, from the saved history
B5=''
try:
    by={}
    for k,v in HIST.items():
        for d,m,c in v: by.setdefault(d,[]).append(m+c)
    ds=sorted(d for d,v in by.items() if len(v)==len(A))
    if len(ds)>=6: B5=' · Five trading days ago '+mi(round(sum(by[ds[-6]])/len(by[ds[-6]])/2))
except Exception: B5=''
DATA=json.dumps({'px':MAC.get('px',{}),'hist':HIST,'cot':MAC.get('cot',{})},separators=(',',':')).replace('</','<\\/')
CSS=open(K+'v5.css').read()
JS=open(K+'v5.js').read()
TPL=open(K+'v5.html').read()
rep={'%CSS%':CSS,'%JS%':JS,'%TICKER%':TKH+TKH,'%ASOF%':e(B['asof'].replace(', ',' · ')),'%TONE%':tone,'%LINE%':e(line),
'%NS%':str(ns),'%NL%':str(nl),'%NM%':str(nm),'%NA%':str(len(A)),'%BOARD%':mi(board),'%AVGM%':f"{avgM:+.1f}".replace('-','−'),'%AVGC%':f"{avgC:+.1f}".replace('-','−'),
'%BOARDP%':f"{(board+10)*5}%",'%MAP%':MAP,'%NEWS%':cards,'%NNEWS%':str(len(NEWS)),'%REGIME%':regime,'%TILES%':tiles,'%ROWS%':rows,'%DETS%':dets,'%ISO%':META['asof_iso'],'%SCREENS%':SCREENS,'%WEI%':WEI,'%COT%':COTR,'%ECO%':ECO,'%ALERTS%':AL,'%B5%':B5,'%DATA%':DATA,'%SOURCES%':e(META['sources']),'%PULL%':pull_board()}
for k,v in rep.items(): TPL=TPL.replace(k,v)
open(K+'out/index.html','w').write(TPL)
print(len(TPL), tone, line, board)
