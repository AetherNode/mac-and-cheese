# Cheese Pull: chart setups found in hourly prices, checked against the Mac and Cheese scores.
# Reads out/board.json and out/history.json, fetches Yahoo hourly bars, writes out/setups.json.
# Standard library only. Optional step: if it fails, the page is built without Cheese Pull.
import json, os, sys, math, time, datetime, urllib.request, urllib.parse
K = os.path.dirname(os.path.abspath(__file__)) + '/'
UA = {'User-Agent': 'mac-and-cheese/1.0 (+https://aethernode.github.io/mac-and-cheese/)'}
SYM = {'gold': 'GC=F', 'silver': 'SI=F', 'wti': 'CL=F', 'brent': 'BZ=F', 'sp': '^GSPC', 'ndx': '^NDX', 'dow': '^DJI',
       'rut': '^RUT', 'uk': '^FTSE', 'de': '^GDAXI', 'eu': '^STOXX50E', 'jp': '^N225', 'eurusd': 'EURUSD=X',
       'gbpusd': 'GBPUSD=X', 'usdjpy': 'JPY=X', 'audusd': 'AUDUSD=X', 'btc': 'BTC-USD'}
LONDON = None
try:
    from zoneinfo import ZoneInfo
    LONDON = ZoneInfo('Europe/London')
except Exception:
    pass


# ---------- data ----------
def fetch(sym):
    u = ('https://query1.finance.yahoo.com/v8/finance/chart/' + urllib.parse.quote(sym, safe='') +
         '?range=120d&interval=60m&includePrePost=false')
    err = None
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                res = json.loads(r.read().decode())['chart']['result'][0]
            q = res['indicators']['quote'][0]
            rows = [(t, o, h, l, c) for t, o, h, l, c in zip(res.get('timestamp') or [], q['open'], q['high'], q['low'], q['close'])
                    if None not in (o, h, l, c) and h >= l]
            if len(rows) < 150: raise RuntimeError('too few hourly bars')
            return rows
        except Exception as e:
            err = e; time.sleep(2)
    raise RuntimeError(f'{sym}: {err}')


def load_test(path):  # local testing: CSV with Date,open,high,low,close
    rows = []
    for ln in open(path).read().strip().split('\n')[1:]:
        p = ln.split(',')
        t = int(datetime.datetime.fromisoformat(p[0]).replace(tzinfo=datetime.timezone.utc).timestamp())
        rows.append((t, float(p[1]), float(p[2]), float(p[3]), float(p[4])))
    return rows


# ---------- maths ----------
def atr_series(H, L, C, n=14):
    out = []; tr = []
    for i in range(len(C)):
        t = H[i] - L[i] if i == 0 else max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
        tr.append(t); w = tr[-n:]; out.append(sum(w) / len(w))
    return out


def zigzag(H, L, A, mult):
    """Swing points; each carries the bar where it became confirmed, so nothing looks ahead."""
    piv = []; d = 0; ei = 0; ep = None; lo_i = hi_i = 0
    for i in range(len(H)):
        th = mult * A[i]
        if d == 0:
            if H[i] >= H[hi_i]: hi_i = i
            if L[i] <= L[lo_i]: lo_i = i
            if H[hi_i] - L[lo_i] >= th:
                if hi_i > lo_i: piv.append((lo_i, L[lo_i], 'L', i)); d = 1; ei = hi_i
                else: piv.append((hi_i, H[hi_i], 'H', i)); d = -1; ei = lo_i
            continue
        if d == 1:
            if H[i] >= H[ei]: ei = i
            elif H[ei] - L[i] >= th: piv.append((ei, H[ei], 'H', i)); d = -1; ei = i
        else:
            if L[i] <= L[ei]: ei = i
            elif H[i] - L[ei] >= th: piv.append((ei, L[ei], 'L', i)); d = 1; ei = i
    return piv


def fit(pts):
    n = len(pts); mx = sum(p[0] for p in pts) / n; my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    if sxx == 0: return None
    m = sum((p[0] - mx) * (p[1] - my) for p in pts) / sxx
    return m, my - m * mx


def clamp10(x): return max(1, min(10, int(round(x))))


# ---------- pattern finders ----------
def lines_pattern(i, H, L, C, A, piv):
    """Channels, rectangles, triangles and wedges from the most recent swing points known at bar i."""
    P = [p for p in piv if p[3] <= i][-8:]
    best = None
    for k in range(4, min(8, len(P)) + 1):
        S = P[-k:]; hs = [(p[0], p[1]) for p in S if p[2] == 'H']; ls = [(p[0], p[1]) for p in S if p[2] == 'L']
        if len(hs) < 2 or len(ls) < 2: continue
        fu, fl = fit(hs), fit(ls)
        if not fu or not fl: continue
        a = A[i]; x0 = S[0][0]; span = i - x0
        if span < 20 or span > 220: continue
        up = lambda x: fu[0] * x + fu[1]; lo = lambda x: fl[0] * x + fl[1]
        if max(abs(p[1] - up(p[0])) for p in hs) > 0.7 * a or max(abs(p[1] - lo(p[0])) for p in ls) > 0.7 * a: continue
        w0, w1 = up(x0) - lo(x0), up(i) - lo(i)
        if w0 <= 1.2 * a or w1 <= 0.6 * a: continue
        su, sl = fu[0] / a, fl[0] / a; conv = w1 / w0; flat = 0.012
        if 0.72 <= conv <= 1.38:
            if su > flat and sl > flat: name = 'Rising channel'
            elif su < -flat and sl < -flat: name = 'Falling channel'
            elif abs(su) <= flat and abs(sl) <= flat: name = 'Rectangle'
            else: continue
        elif conv < 0.72:
            if su < -flat and sl > flat: name = 'Triangle'
            elif abs(su) <= flat and sl > flat: name = 'Ascending triangle'
            elif su < -flat and abs(sl) <= flat: name = 'Descending triangle'
            elif su > 0 and sl > 0: name = 'Rising wedge'
            elif su < 0 and sl < 0: name = 'Falling wedge'
            else: continue
        else: continue
        lastp = S[-1][0]
        # breakout: first close beyond a line after the last swing point
        bo = None
        for j in range(lastp + 1, i + 1):
            if C[j] > up(j) + 0.25 * A[j]: bo = (j, 1); break
            if C[j] < lo(j) - 0.25 * A[j]: bo = (j, -1); break
        if bo and i - bo[0] > 12: continue  # broke out too long ago: old news
        # initial trend: the move into the pattern over the same length as the pattern
        js = max(0, x0 - span); init = C[x0] - C[js]; idir = 1 if init > 0 else -1
        height = w0
        win = [j for j in range(x0, (bo[0] if bo else i) + 1)]
        inside = sum(1 for j in win if H[j] <= up(j) + 0.3 * A[j] and L[j] >= lo(j) - 0.3 * A[j]) / max(1, len(win))
        clar = clamp10(10 * (inside - 0.55) / 0.45)
        tp = sorted(p[0] for p in S); gaps = [b - a_ for a_, b in zip(tp, tp[1:])]
        mg = sum(gaps) / len(gaps); cv = (sum((g - mg) ** 2 for g in gaps) / len(gaps)) ** 0.5 / mg if mg else 1
        unif = clamp10(10 * (1 - min(cv, 1)))
        initq = clamp10(3 * abs(init) / height)
        c = C[i]; pos = (c - lo(i)) / (up(i) - lo(i))
        if bo:
            d = bo[1]; done = True
            brk = clamp10(5 * abs(C[bo[0]] - (up(bo[0]) if d > 0 else lo(bo[0]))) / A[bo[0]] + 3)
            edge = up(bo[0]) if d > 0 else lo(bo[0])
            target = edge + d * height; invalid = (up(i) if d > 0 else lo(i)) - d * 1.0 * a
        else:
            done = False; brk = None
            if name in ('Rising channel', 'Falling channel', 'Rectangle'):
                if name == 'Rising channel' and pos < 0.35: d = 1
                elif name == 'Falling channel' and pos > 0.65: d = -1
                elif name == 'Rectangle' and pos < 0.25: d = 1
                elif name == 'Rectangle' and pos > 0.75: d = -1
                else: continue
                target = up(i) if d > 0 else lo(i); invalid = (lo(i) if d > 0 else up(i)) - d * 0.75 * a
            else:
                d = {'Ascending triangle': 1, 'Descending triangle': -1, 'Rising wedge': -1, 'Falling wedge': 1}.get(name, idir)
                edge = up(i) if d > 0 else lo(i)
                target = edge + d * 0.7 * height; invalid = (lo(i) if d > 0 else up(i)) - d * 0.5 * a
        if d * (target - c) <= 0.5 * a or d * (c - invalid) <= 0.2 * a: continue
        q = [clar, unif, initq] + ([brk] if brk else [])
        cand = dict(family='pattern', name=name, dir=d, done=done, start=x0, end=i, lines=[(x0, up(x0), i, up(i)), (x0, lo(x0), i, lo(i))],
                    target=target, invalid=invalid, height=height, change='Continuation' if d == idir else 'Reversal',
                    q=dict(clarity=clar, uniformity=unif, initial=initq, breakout=brk), overall=round(sum(q) / len(q)), found=bo[0] if bo else lastp)
        if not best or cand['overall'] > best['overall']: best = cand
    return best


def key_level(i, H, L, C, A, piv):
    """Horizontal levels touched three or more times; flags a fresh break or an approach."""
    P = [p for p in piv if p[3] <= i and i - p[0] <= 400]
    if len(P) < 3: return None
    a = A[i]; tol = 0.35 * a; best = None
    used = set()
    for k, p in enumerate(P):
        if k in used: continue
        grp = [q for q in P if abs(q[1] - p[1]) <= tol]
        if len(grp) < 3: continue
        for q in grp: used.add(P.index(q))
        lvl = sum(q[1] for q in grp) / len(grp); c = C[i]
        brk = None
        for j in range(max(grp[-1][0] + 1, i - 5), i + 1):
            if C[j] > lvl + 0.3 * A[j] and C[j - 1] <= lvl + 0.3 * A[j]: brk = (j, 1)
            if C[j] < lvl - 0.3 * A[j] and C[j - 1] >= lvl - 0.3 * A[j]: brk = (j, -1)
        if brk:
            d = brk[1]; done = True; name = 'Key level break'
            target = c + d * 2.5 * a; invalid = lvl - d * 1.0 * a
        elif abs(c - lvl) <= 0.6 * a:
            d = 1 if c >= lvl else -1  # price sitting on the level from above = support, from below = resistance
            done = False; name = 'Key level · support' if d > 0 else 'Key level · resistance'
            target = c + d * 2.0 * a; invalid = lvl - d * 0.75 * a
        else: continue
        idx = sorted(q[0] for q in grp); gaps = [b - a_ for a_, b in zip(idx, idx[1:])]
        mg = sum(gaps) / len(gaps); cv = (sum((g - mg) ** 2 for g in gaps) / len(gaps)) ** 0.5 / mg if mg else 1
        clar = clamp10(2 + 2 * len(grp)); unif = clamp10(10 * (1 - min(cv, 1)))
        initq = clamp10(abs(C[i] - C[max(0, i - 24)]) / a * 1.5)
        bq = clamp10(5 * abs(C[brk[0]] - lvl) / A[brk[0]] + 2) if brk else None
        q = [clar, unif, initq] + ([bq] if bq else [])
        cand = dict(family='level', name=name, dir=d, done=done, start=idx[0], end=i, lines=[(idx[0], lvl, i, lvl)], level=lvl, touches=len(grp),
                    target=target, invalid=invalid, height=2 * a, change='Continuation' if brk else 'Reversal',
                    q=dict(clarity=clar, uniformity=unif, initial=initq, breakout=bq), overall=round(sum(q) / len(q)), found=brk[0] if brk else i)
        if not best or cand['overall'] > best['overall']: best = cand
    return best


def fib(i, H, L, C, A, big):
    """Pullback into the 50 to 61.8% zone of the last big swing, while it still holds below 78.6%."""
    P = [p for p in big if p[3] <= i]
    if len(P) < 2: return None
    a0, b0 = P[-2], P[-1]; leg = b0[1] - a0[1]; a = A[i]
    if abs(leg) < 6 * a or i - b0[0] > 120: return None
    d = 1 if leg > 0 else -1; c = C[i]; r = (b0[1] - c) / leg
    ext = min(L[b0[0]:i + 1]) if d > 0 else max(H[b0[0]:i + 1])
    if (b0[1] - ext) / leg > 0.786: return None
    if not 0.5 <= r <= 0.66: return None
    lv = {f: b0[1] - f * leg for f in (0.382, 0.5, 0.618, 0.786)}
    counter = sum(1 for j in range(b0[0] + 1, i + 1) if (C[j] - C[j - 1]) * d > 0)
    clar = clamp10(10 - 12 * counter / max(1, i - b0[0]))
    t1, t2 = b0[0] - a0[0], i - b0[0]; unif = clamp10(10 - 8 * abs(math.log(max(t2, 1) / max(t1, 1))))
    initq = clamp10(abs(leg) / a)
    q = [clar, unif, initq]
    return dict(family='fib', name='Fibonacci pullback', dir=d, done=False, start=a0[0], end=i,
                lines=[(b0[0], v, i, v) for v in lv.values()], fibs=lv, target=b0[1], invalid=lv[0.786] - d * 0.25 * a, height=abs(leg),
                change='Continuation', q=dict(clarity=clar, uniformity=unif, initial=initq, breakout=None), overall=round(sum(q) / len(q)), found=i)


def callable_(s):
    """Only confirmed setups become ideas: breakouts, key-level holds and Fibonacci pullbacks.
    Patterns still forming are shown as forming; tested on ten years of hourly FX and gold, guessing
    the breakout before it happens did no better than chance."""
    return s['done'] or s['family'] in ('level', 'fib')


def detect(i, H, L, C, A, piv, pivk, big, ideas_only=False):
    c = [x for x in (lines_pattern(i, H, L, C, A, piv), key_level(i, H, L, C, A, pivk), fib(i, H, L, C, A, big)) if x]
    if ideas_only: c = [x for x in c if callable_(x)]
    if not c: return None
    c.sort(key=lambda x: (x['overall'] + (1 if x['done'] else 0)), reverse=True)
    return c[0]


# ---------- scores, events, outcomes ----------
def agree_val(d, mac, cheese):
    """0 to 10. Above 5 when Mac and Cheese together lean the chart's way; capped at 4 when either one points against it."""
    v = max(0, min(10, int(round(5 + d * (mac + cheese) / 4))))
    return min(v, 4) if (d * mac < 0 or d * cheese < 0) else v


def score_at(hist, ts):
    day = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).date().isoformat()
    best = None
    for r in hist:
        if r[0] <= day: best = r
        else: break
    return (best[1], best[2]) if best else None


def zone(s, a):
    t = s['target']; return (min(t, t - s['dir'] * 0.3 * a), max(t, t - s['dir'] * 0.3 * a))


def outcome(s, i, H, L, A, hz):
    """From the bar after the idea: target zone reached first = hit, invalid first = miss, else open/expired."""
    d = s['dir']; z = zone(s, A[i]); near = z[0] if d > 0 else z[1]
    for j in range(i + 1, min(len(H), i + 1 + hz)):
        if (L[j] <= s['invalid']) if d > 0 else (H[j] >= s['invalid']): return 'miss', j
        if (H[j] >= near) if d > 0 else (L[j] <= near): return 'hit', j
    return ('open', None) if i + hz >= len(H) else ('expired', None)


def window(s): return max(8, min(96, int((s['end'] - s['start']) * 0.6)))


def run(key, rows, a, hist):
    T = [r[0] for r in rows]; O = [r[1] for r in rows]; H = [r[2] for r in rows]; L = [r[3] for r in rows]; C = [r[4] for r in rows]
    n = len(C); A = atr_series(H, L, C)
    piv = zigzag(H, L, A, 2.0); pivk = zigzag(H, L, A, 1.5); big = zigzag(H, L, A, 4.0)
    # walk forward through the history with only what was known at each bar
    rec = []; busy = -1; step = 2
    for i in range(120, n - 1, step):
        if i <= busy: continue
        s = detect(i, H, L, C, A, piv, pivk, big, ideas_only=True)
        if not s: continue
        sc = score_at(hist, T[i]) if hist else None
        ag = agree_val(s['dir'], *sc) if sc else None
        hz = window(s); res, j = outcome(s, i, H, L, A, hz)
        if res == 'open': continue
        d = s['dir']; z = zone(s, A[i]); near = z[0] if d > 0 else z[1]
        risk = abs(C[i] - s['invalid']); rw = abs(near - C[i]) / risk if risk else 0
        if res == 'hit': R = rw
        elif res == 'miss': R = -1.0
        else: R = max(-1.0, min(rw, d * (C[min(n - 1, i + hz)] - C[i]) / risk)) if risk else 0
        rec.append(dict(fam=s['family'], name=s['name'], agree=ag, res=res, ts=T[i], R=round(R, 3)))
        busy = j if j else i + hz
    i = n - 1; s = detect(i, H, L, C, A, piv, pivk, big)
    # expected range from here
    ch = lambda h: sorted(abs(C[j] - C[j - h]) for j in range(max(h, n - 30 * 24), n))
    med = lambda v: v[len(v) // 2] if v else 0
    days = {}
    for t, h_, l_ in zip(T, H, L):
        dd = datetime.datetime.fromtimestamp(t, datetime.timezone.utc).date()
        x = days.setdefault(dd, [h_, l_]); x[0] = max(x[0], h_); x[1] = min(x[1], l_)
    dr = sorted(v[0] - v[1] for v in list(days.values())[-21:-1])
    vol = dict(h1=med(ch(1)), h4=med(ch(4)), day=med(dr))
    out = dict(key=key, bars=n, last=C[-1], last_ts=T[-1], first_ts=T[0], vol=vol, record=rec)
    # chart: the last 90 bars
    c0 = max(0, n - 90)
    out['chart'] = dict(o=O[c0:], h=H[c0:], l=L[c0:], c=C[c0:], t=T[c0:], start=c0)
    if s:
        sc = (a['score'], a['trend'])
        ag = agree_val(s['dir'], *sc)
        z = zone(s, A[i])
        out['setup'] = dict(name=s['name'], family=s['family'], dir=s['dir'], done=s['done'], change=s['change'], candles=s['end'] - s['start'],
                            found_ts=T[s['found']], lines=s['lines'], target=s['target'], zone=z, invalid=s['invalid'], window_h=window(s),
                            q=s['q'], overall=s['overall'], agree=ag, touches=s.get('touches'), callable=callable_(s))
    return out


def evrisk(a):
    ev = sorted(a.get('events') or [], key=lambda x: x[2])
    if not ev: return dict(v=1, label='No major events')
    d = ev[0][2]; v = 9 if d <= 1 else 7 if d <= 3 else 4 if d <= 7 else 2
    return dict(v=v, label=f"{ev[0][1]} {ev[0][0]}")


def main():
    B = json.load(open(K + 'out/board.json'))
    try: HIST = json.load(open(K + 'out/history.json'))
    except Exception: HIST = {}
    test = os.environ.get('MC_SETUPS_TEST')  # local testing only: folder of key.csv files
    res = {}; fails = []
    for a in B['assets']:
        k = a['key']
        try:
            rows = load_test(f"{test}/{k}.csv") if test else fetch(SYM[k])
            if test and not os.path.exists(f"{test}/{k}.csv"): raise RuntimeError('no test file')
            r = run(k, rows, a, HIST.get(k, []))
            r['event'] = evrisk(a)
            res[k] = r
        except Exception as e:
            fails.append(f'{k}: {e}')
            if len(fails) >= 4 and not res: break  # the source is down: stop early, the page builds without Cheese Pull
        if not test: time.sleep(0.8)
    if len(res) < 6: sys.exit('Cheese Pull: too few markets fetched; ' + '; '.join(fails))
    # track record across all markets
    allr = [r for v in res.values() for r in v['record']]
    tot = lambda xs: dict(n=len(xs), hit=sum(1 for x in xs if x['res'] == 'hit'), avgR=round(sum(x['R'] for x in xs) / len(xs), 2) if xs else 0)
    summary = dict(chart=tot(allr), agree=tot([r for r in allr if r['agree'] is not None and r['agree'] >= 6]),
                   against=tot([r for r in allr if r['agree'] is not None and r['agree'] <= 4]),
                   days=round((max(v['last_ts'] for v in res.values()) - min(v['first_ts'] for v in res.values())) / 86400))
    for v in res.values():
        rr = v['record']
        fam = v.get('setup', {}).get('family')
        v['rec'] = dict(asset=tot(rr), family=tot([r for r in rr if r['fam'] == fam]) if fam else None,
                        family_agree=tot([r for r in rr if r['fam'] == fam and r['agree'] is not None and r['agree'] >= 6]) if fam else None)
        first = min((r['ts'] for r in v['record']), default=None); v['rec_from'] = first
        del v['record']
    json.dump(dict(asof=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='minutes'), assets=res, summary=summary, fails=fails),
              open(K + 'out/setups.json', 'w'), separators=(',', ':'))
    print(f"Cheese Pull: {len(res)} markets, {sum(1 for v in res.values() if 'setup' in v)} setups; "
          f"track record {summary['chart']['hit']}/{summary['chart']['n']} all, {summary['agree']['hit']}/{summary['agree']['n']} with the score agreeing")
    if fails: print('Cheese Pull missing: ' + '; '.join(fails))


if __name__ == '__main__':
    main()
