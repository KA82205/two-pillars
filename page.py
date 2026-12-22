"""Builds docs/index.html from site.html, and docs/data.json, from the record, the latest reading and the log of past ones."""
import hashlib, html, json, os, re
import model as M

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, 'docs')
RAW = ('data', 'party_parts', 'jobs_parts', 'chart', 'fit_rows', 'marks', 'vote_parts', 'when', 'look_miss', 'look_near', 'look_right')      # these are markup already
EDGES = (44, 60)                                         # the Republican share of the vote at the two ends of the chart of past estimates
ENOUGH = 3                                               # updates in the log before the line of past readings is drawn
safe = lambda s: html.escape(str(s), quote=True)


def parts(ps): return ''.join(f'<div><dt>{safe(a)}</dt><dd><b>{safe(b)}</b>{safe(c)}</dd></div>' for a, b, c in ps)


def chart(log, party):
    """The chance of the party in power at every update, as a line on a chart from 0 to 100%. Drawn twice, wide and for a phone."""
    if len(log) < ENOUGH: return ''
    who = M.NAME[party]; days = [M.datetime.date.fromisoformat(r[0]) for r in log]; p = [int(r[1]) if party == 'R' else 100 - int(r[1]) for r in log]; span = max(1, (days[-1] - days[0]).days)
    short = lambda d: f'{M.calendar.month_abbr[d.month]} {d.day}, {d.year}'; drawn = []
    for W, H in ((1000, 240), (380, 210)):
        x = lambda d: 46 + (W - 106) * (d - days[0]).days / span; y = lambda v: 12 + (H - 44) * (1 - v / 100)
        grid = ''.join(f'<path d="M46 {y(v):.1f}H{W - 60}" class="{"mid" if v == 50 else "grid"}"/><text x="40" y="{y(v) + 5:.1f}" text-anchor="end">{v}%</text>' for v in (0, 25, 50, 75, 100))
        drawn.append(f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{who} went from {p[0]}% on {M.day_name(days[0])} to {p[-1]}% on {M.day_name(days[-1])}.">{grid}<polyline points="{" ".join(f"{x(d):.1f},{y(v):.1f}" for d, v in zip(days, p))}"/>'
                     + (''.join(f'<circle cx="{x(d):.1f}" cy="{y(v):.1f}" r="4"/>' for d, v in zip(days, p)) if len(p) <= 30 else '') + f'<circle cx="{x(days[-1]):.1f}" cy="{y(p[-1]):.1f}" r="6"/><text x="{x(days[-1]) + 11:.1f}" y="{y(p[-1]) + 7:.1f}" class="now">{p[-1]}%</text><text x="46" y="{H - 4}">{short(days[0])}</text><text x="{W - 60}" y="{H - 4}" text-anchor="end">{short(days[-1])}</text></svg>')
    return f'<div class="moved"><h3>How the chance for {who} has moved</h3>{"".join(drawn)}</div>'


MARKS = ((45, 'D 55%'), (50, '50%'), (55, 'R 55%'), (60, '60%'))
def place(share): return 100 * (min(max(share, EDGES[0]), EDGES[1]) - EDGES[0]) / (EDGES[1] - EDGES[0])


def each(texts): return safe(texts[0]) if len(set(texts)) == 1 else ''.join(f'<span class="s{k}">{safe(t)}</span>' for k, t in enumerate(texts))          # one text for every distance; the page shows the one that is picked


def fit_rows(sets):
    """One row for every past election, the newest first: where the estimate was at each distance, where the result came out, how far apart they were."""
    out = []; words = lambda x: f"{M.NAME['R' if x >= 50 else 'D']} {max(x, 100 - x):.1f}%"
    for same in sorted(zip(*(s['lines'] for s in sets)), reverse=True):
        year, party, _, _, got, *_ = same[0]; r = lambda x: x if party == 'R' else 100 - x; b = place(r(got)); css, text = [], []
        for k, line in enumerate(same):
            a = place(r(line[3])); css.append(f'--g{k}:{a:.1f}%;--l{k}:{min(a, b):.1f}%;--n{k}:{abs(a - b):.1f}%'); text.append(f'Estimate: {words(r(line[3]))}.')
        out.append(f'<tr><th scope="row">{year}</th><td><div class="plot" style="{";".join(css)}"><span class="seen">{each(text)} Result: {words(r(got))}.</span><i></i><b class="dot g"></b><b class="dot {"R" if r(got) > 50 else "D"}" style="left:{b:.1f}%"></b></div></td><td>{each([f"{abs(l[3] - got):.1f}" for l in same])}</td></tr>')
    return ''.join(out)


def when(sets):
    """The choice of how long before the vote, as a row of buttons."""
    if len(sets) < 2: return ''
    return '<fieldset class="when"><legend class="seen">How long before the vote</legend>' + ''.join(f'<label><input type="radio" name="when" id="w{k}"{"" if k else " checked"}>{safe(s["when"])}</label>' for k, s in enumerate(sets)) + '</fieldset>'


def fields(rows, d, log=()):
    """Every figure and sentence the page's own text uses, by the name it has in site.html."""
    r = M.record(rows); of = lambda k: f'{r[k][0]} of {r[k][1]}'; one, two = d['pillars']['party'], d['pillars']['jobs']; look = d['look_back']; sets = look['sets']
    f = {k: of(k) for k in ('new', 'old', 'all', 'vote_new', 'vote_all', 'stood_new', 'broke_new', 'stood_old', 'broke_old', 'stood', 'broke', 'stood_vote')}
    f.update(first=r['first'], new_right=r['new'][0], new_n=r['new'][1], splits=r['split'][1], jumps=r['jumped'][1], year=d['year'], headline=d['headline'], text=d['text'], date=d['date_words'], next=d.get('next', ''),
             sign=('lean ' if d['kind'] in ('lean', 'likely') else '') + (d['call'] if d['kind'] != 'even' else 'even'), flag='--rep' if d['party'] == 'R' else '--dem', party=M.NAME[d['party']], rival=M.NAME[M.OTHER[d['party']]], side=d['party'],
             how=d['how'], both=d['both'], broken=100 - d['both'], first_vote=M.FIRST_VOTE, bet_weight=f"{M.whole(d['bet']['weight'])}%", vote_us=f"{d['vote'][d['party']]:.1f}", look_of=sets[0]['of'], look_tie=f"{look['tie']:.1f}", look_first=look['first'], off_vote=f"{sets[0]['miss']:.1f} points", off_votes=sets[0]['votes_miss'], middle=f'{place(50):.2f}',
             jump=M.signed(max(two['jump'], 0) if abs(two['jump']) < 0.05 else two['jump']), jump_at=f"{min(1, max(0, two['jump'] / 0.6)) * 100:.1f}")
    for n, p in ((1, one), (2, two)):
        tall = 206 * p['chance']; state = 'a' if p['known'] is None else '' if p['known'] else 'b'
        f.update({f'q{n}': p['question'], f'answer{n}': p['answer'], f'fill{n}_y': f'{414 - tall:.1f}', f'fill{n}_h': f'{tall:.1f}', f'state{n}': f'{state}{n}' if state else ''})
    us, was, now = M.NAME[d['party']], d['pillars_only'], d['chance'][d['party']]
    f.update({k: f'{v[0]} of {v[1]}' for k, v in d['facts'].items() if k != 'both'}, nudge=f'Together, the two facts move {us} from {was}% to {now}%.' if was != now else f'Together, the two facts leave {us} at {now}%.')
    picked = lambda s: f"It picked {s['right']} of {s['of']} White House winners" + (f" and missed {M.listed([str(y) for y in s['missed']])}." if s['missed'] else '.')
    f.update(fit_rows=fit_rows(sets), when=when(sets), look_miss=each([f"{s['miss']:.1f}" for s in sets]), look_near=each([str(s['near']) for s in sets]), look_right=each([picked(s) for s in sets]))
    f.update(vote_parts=''.join(f'<div><dt>{safe(a)}</dt><dd>{safe(b)}</dd><dd>{safe(c)}</dd></div>' for a, b, c in d['vote_parts']), marks=''.join(f'<span style="left:{place(x):.2f}%">{w}</span>' for x, w in MARKS), party_parts=parts(one['parts']), jobs_parts=parts(two['parts']), chart=chart(log, d['party']))
    f.update(chance_d=d['chance']['D'], chance_r=d['chance']['R'], vote_d=f"{d['vote']['D']:.1f}", vote_r=f"{d['vote']['R']:.1f}", votes_d=d['votes']['D'], votes_r=d['votes']['R'], votes_w=f"{100 * d['votes']['D'] / sum(d['votes'].values()):.1f}")
    for k, c in d['cases'].items():
        s = max('DR', key=lambda x: c['vote'][x]); f.update({f'if_{k}_who': M.NAME[s], f'if_{k}_side': s, f'if_{k}_vote': f"{c['vote'][s]:.1f}", f'if_{k}_votes': c['votes'][s]})
    return {k: str(v) if k in RAW else safe(v) for k, v in f.items()}


def build(rows, d, log=(), docs=DOCS, template=os.path.join(HERE, 'site.html')):
    r = M.record(rows)
    with open(template, encoding='utf-8') as f: design = f.read()
    data = {'now': dict({k: d.get(k) for k in ('year', 'party', 'checked')}, page=hashlib.sha1(design.encode()).hexdigest()[:8]), 'record': {k: r[k] for k in ('stood', 'broke', 'first')},
            'elections': [[e['year'], e['party'], int(e['united']), int(e['steady']), int(e['won']), e['nominee'], e['opponent'], e['jump'], e['why'], e['note'], int(M.held(e) == (e['vote'] > 0))] for e in rows]}
    known = fields(rows, d, log); known['data'] = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    text = re.sub(r'\{\{(\w+)\}\}', lambda m: known[m.group(1)], design)
    os.makedirs(docs, exist_ok=True)
    for name, body in (('index.html', text), ('data.json', json.dumps(d, ensure_ascii=False, indent=1) + '\n')):
        with open(os.path.join(docs, name + '.new'), 'w', encoding='utf-8') as f: f.write(body)
        os.replace(os.path.join(docs, name + '.new'), os.path.join(docs, name))
    return text
