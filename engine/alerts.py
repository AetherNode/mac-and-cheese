# alerts.py plan: compares this build with the last saved state and lists what changed (history/alerts_log.json,
#                  out/alerts_pending.json). Changes: an asset's state, a Mac or Cheese score crossing 4 either way,
#                  the board tone. First run only saves the state.
# alerts.py send:  posts the pending alerts to ntfy.sh. The topic comes from the NTFY_TOPIC secret, never the code.
import json, os, sys, datetime, urllib.request
K=os.path.dirname(os.path.abspath(__file__))+'/'; R=os.path.dirname(K.rstrip('/'))+'/'; HD=R+'history/'
os.makedirs(HD,exist_ok=True)
SF=HD+'alerts_state.json'; LF=HD+'alerts_log.json'; PF=K+'out/alerts_pending.json'
def load(p,d):
    try: return json.load(open(p))
    except Exception: return d
def short(n): return n.split(' (')[0].replace(' crude','')
def statetxt(a):
    d=lambda x:'short' if x<0 else 'long'
    return {'Aligned':f"Aligned {d(a['score'])}",'Conflict':'Conflict','Macro only':f"Mac only, {d(a['score'])}",'Trend only':f"Cheese only, {d(a['trend'])}",'Neutral':'No lean'}[a['state']]
def zone(v): return 1 if v>=4 else (-1 if v<=-4 else 0)
def sn(v): return f'+{v}' if v>0 else (f'−{-v}' if v<0 else '0')
def tone_of(A):
    avgM=sum(a['score'] for a in A)/len(A); avgC=sum(a['trend'] for a in A)/len(A); b=round((avgM+avgC)/2)
    return ('Risk-off' if b<=-3 else 'Risk-on' if b>=3 else 'Two-way'),b
if sys.argv[1:2]==['plan']:
    B=json.load(open(K+'out/board.json')); A=B['assets']
    old=load(SF,None); now=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    tone,bv=tone_of(A)
    new={'tone':tone,'assets':{a['key']:{'state':statetxt(a),'mac':a['score'],'cheese':a['trend']} for a in A}}
    out=[]
    if old:
        if old.get('tone')!=tone: out.append({'asset':'Board','text':f'Tone is now {tone} (reading {sn(bv)})','kind':'tone'})
        for a in A:
            o=old['assets'].get(a['key']); n=new['assets'][a['key']]
            if not o: continue
            nm=short(a['name']); sc=f"Mac {sn(n['mac'])}, Cheese {sn(n['cheese'])}"
            if o['state']!=n['state']: out.append({'asset':nm,'text':f"Now {n['state']} · {sc}",'kind':'state'}); continue
            for lab,k in (('Mac','mac'),('Cheese','cheese')):
                if zone(o[k])!=zone(n[k]):
                    z=zone(n[k]); t=f"{lab} crossed {'+4' if z>0 else '−4'}" if z else f"{lab} back inside ±4"
                    out.append({'asset':nm,'text':f"{t} · {sc}",'kind':'score'}); break
    for x in out: x['ts']=now
    log=load(LF,[])+out
    json.dump(log[-60:],open(LF,'w'),indent=1)
    json.dump(new,open(SF,'w'),indent=1)
    json.dump(out,open(PF,'w'),indent=1)
    print(f'alerts: {len(out)} new' if old else 'alerts: first run, state saved, nothing sent')
    if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'],'a').write(f"alerts={'1' if (out or not old) else '0'}\n")
elif sys.argv[1:2]==['send']:
    P=load(PF,[]); topic=os.environ.get('NTFY_TOPIC','').strip()
    if not P: print('alerts: nothing to send'); sys.exit(0)
    if not topic: print('alerts: NTFY_TOPIC secret not set; alerts logged on the page only'); sys.exit(0)
    msgs=P if len(P)<=5 else P[:4]+[{'asset':'Board','text':f'and {len(P)-4} more changes on the site'}]
    for x in msgs:
        try:
            req=urllib.request.Request('https://ntfy.sh/'+urllib.request.quote(topic,safe=''),data=f"{x['asset']}: {x['text']}".encode(),method='POST',
                headers={'Title':'Mac & Cheese','Click':'https://aethernode.github.io/mac-and-cheese/'})
            urllib.request.urlopen(req,timeout=20).read()
        except Exception as e: print('alerts: send failed:',str(e)[:120])
    print(f'alerts: sent {len(msgs)}')
else: sys.exit('usage: alerts.py plan|send')
