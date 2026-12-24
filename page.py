"""Builds docs/index.html from site.html, and docs/data.json, from the record, the latest reading and the log of past ones."""
import datetime, hashlib, html, json, math, os, re
import model as M

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, 'docs')
RAW = ('data', 'why_terms', 'why_odds', 'cases', 'party_picture', 'jobs_picture', 'watch', 'pushes', 'road', 'party_parts', 'jobs_parts', 'vote_parts', 'columns', 'marks', 'when', 'look_miss', 'look_near', 'look_right')      # these are markup already
EDGES = (43, 61)                                         # the Republican share of the vote at the bottom and the top of the chart of past estimates
safe = lambda s: html.escape(str(s), quote=True)
number = lambda s: 0.0 if s in ('None', 'No effect') else float(s.replace('\u2212', '-').rstrip('%'))          # "−0.4" back to a number


def parts(ps): return ''.join(f'<div><dt>{safe(p[0])}</dt><dd><b>{safe(p[1])}</b> {safe(p[2])}</dd></div>' for p in ps)


# ---------------------------------------------------------------- the lawn: why one side is favored
def column(p):
    """A pillar, filled as high as its chance of holding; whole once it held, and in pieces once it broke."""
    top, foot = '<path d="M1 1h84v16H1z" class="wall"/><path d="M1 13h84v4H1z" class="low"/>', '<path d="M1 143h84v16H1z" class="wall"/><path d="M1 155h84v4H1z" class="low"/>'; tall = 126 * p['chance']
    if p['known'] is False: shaft = f'<path d="M12 98l14 16 12-22 14 20 12-18 10 12v37H12z" class="flute"/><g transform="translate(-3 14) rotate(-13 43 40)">{top}<path d="M12 17h62v36l-10-12-12 18-14-20-12 22-14-16z" class="flute"/></g>'
    elif p['known']: shaft = top + '<path d="M12 17h62v126H12z" class="flute"/>'
    else: shaft = f'{top}<path d="M13.5 18.5h59v123h-59z" class="gap"/><rect x="12" y="{143 - tall:.1f}" width="62" height="{tall:.1f}" class="flute rise"/>'
    return f'<svg viewBox="-4 0 94 160" aria-hidden="true">{shaft}{foot}</svg>'


def why(d, r):
    """The answer in one line: the party in power needs both pillars, so the two chances are taken together, and that makes the odds.
    Gives the heading, what it says, the two pillars and what they come to, what follows from it, the odds and a note on them."""
    name, us, both, sides = M.NAME, d['party'], d['both'], d['pillars']; one, two = sides['party'], sides['jobs']; them = M.OTHER[us]; done = d['kind'] == 'called'; known = [one['known'], two['known']]; since = f"since {r['first']}"
    won, lost = f"{r['stood'][0]} of {r['stood'][1]}", f"{r['broke'][0]} of {r['broke'][1]}"; ahead = max((them, us), key=lambda s: d['chance'][s])
    head = f'Why the call is {name[d["call"]]}' if done else 'Why it is so close' if d['kind'] == 'even' else f'Why {name[ahead]} are favored'
    if done: say = f'{name[us]} needed both pillars to hold, and ' + ('both did.' if both else 'both broke.' if known == [False, False] else 'one broke.')
    elif True in known: say = f'{name[us]} need both pillars to hold. One already has, and the chance that the other does too is {both}%.'
    elif min(one['chance'], two['chance']) > .5 and both < 50: say = f'{name[us]} need both pillars to hold. Each one probably will, but the chance that both do is only {both}%.'
    else: say = f"{name[us]} need both pillars to hold, and the chance of that is {'only ' if both < 50 else ''}{both}%."
    word = lambda p: p['answer'] if p['known'] is None else 'Held' if p['known'] else 'Broke'; pick = lambda p, *w: w[0] if p['known'] is None else w[1] if p['known'] else w[2]
    term = lambda drawing, value, label, last='': f'<div class="term{last}">{drawing}<p><b>{value}</b>{label}</p></div>'
    total = ('Held', 'Both pillars held') if done and both else ('Broke', 'Both pillars broke' if known == [False, False] else 'One pillar broke') if done else (f'{both}%', 'Both pillars hold')
    terms = term(column(one), word(one), pick(one, f'{name[us]} unite', f'{name[us]} united', f'{name[us]} split')) + f'<span class="op">{"&times;" if known == [None, None] else "and"}</span>' + term(column(two), word(two), pick(two, 'Unemployment stays steady', 'Unemployment stayed steady', 'Unemployment jumped')) \
        + '<span class="op equals">=</span>' + term(f'<svg viewBox="0 0 54 40" aria-hidden="true"><use href="#hut-{"down" if done and not both else "up"}"/></svg>', *total, ' all')
    if done: then = f'When both held before, the party in power won {won} times {since}. So the odds are:' if both else f'When one broke before, the party in power won only {lost} times {since}. So the odds are:'
    elif d['kind'] == 'even': then = f'When both hold, the party in power almost always wins ({won} times {since}). When one breaks, it almost always loses ({lost}). So the odds are:'
    elif ahead == us: then = f'When both hold, the party in power almost always wins: {won} times {since}. So the odds are:'
    else: then = f'When a pillar breaks, the party in power almost always loses. It won only {lost} times {since}. So the odds are:'
    odds = ''.join(f'<div class="{s}" style="--p:{d["chance"][s]}"><b>{d["chance"][s]}%</b>{name[s]} win</div>' for s in 'DR')
    little = M.listed((['no president is running'] if M.OPEN else []) + (['the party has had only one term'] if M.YEARS == 4 else ['the party has had more than one term'])); mine = d['chance'][us]
    note = 'No call is certain, because the pillars are sometimes wrong.' if done else f"{name[us]} are at {mine}% and not {both}% because the pillars are sometimes wrong, and because it counts a little that {little}." if mine != both else f'The odds also count that the pillars are sometimes wrong, and a little that {little}. Right now that evens out.'
    return {'why_so': head, 'why_say': say, 'why_terms': terms, 'why_then': then, 'why_odds': odds, 'why_note': note}


# ---------------------------------------------------------------- the pillars
def party_picture(p):
    """How parties in the same spot did, as standing and broken pillars, and the race: the odds before anyone votes, the delegates after."""
    if p['known'] is not None: return f'<p class="result">{safe(p["why"])}</p>'
    out = []
    for what, years, note in p['past']:
        out.append(f'<div class="past"><p>{safe(what)}: <b>{sum(u for _, u in years)} of {len(years)} united</b></p><ol>' + ''.join(f'<li><svg viewBox="0 0 22 40" role="img" aria-label="{"united" if u else "split"}"><use href="#{"up" if u else "down"}"/></svg>{y}</li>' for y, u in years) + '</ol>' + (f'<p class="small">{safe(note)}</p>' if note else '') + '</div>')
    c = p['count']
    if c:
        out.append(f'<div class="race"><p>Delegates so far: <b>{safe(c["leader"])} has {c["won"]:,} of {c["awarded"]:,}</b></p><div class="count" role="img" aria-label="{c["won"]:,} of the {c["need"]:,} needed for two-thirds"><i style="width:{100 * c["won"] / c["total"]:.1f}%"></i><b style="left:{100 * c["need"] / c["total"]:.1f}%"><span>Two-thirds: {c["need"]:,}</span></b></div></div>')
    elif p['odds']: out.append(f'<div class="race"><p>Betting on the nominee: <b>{safe(p["race"][0].lower() + p["race"][1:] if p["race"].startswith("No ") else p["race"])}</b></p>' + ''.join(f'<div><span>{safe(n)}</span><i style="--w:{v}%"></i><b>{v}%</b></div>' for n, v in p['odds']) + '</div>')
    else: out.append('<div class="race"><p>Betting on the nominee cannot be read right now.</p></div>')
    return ''.join(out)


def recession_picture(r, chance):
    """What bettors give for a recession, beside what they gave for past years one year ahead. The pillar's chance does not use it."""
    now, came = M.whole(r['odds']), [str(y) for y, _, c in r['before'] if c]; rows = [(y, v, '') for y, v, _ in r['before']] + [(r['year'], now, ' class="on"')]
    past = f"Kalshi's odds each December for the year ahead, and now for {r['year']}. " + (f'A recession came in {M.listed(came)}.' if came else f"No recession came in the first {M.NUMBERS[len(r['before'])].lower()} years.") if r['before'] else "Kalshi's odds right now."
    return f'<div class="race bust"><p>Betting on a recession in {r["year"]}: <b>{now}%</b></p>' + ''.join(f'<div{on}><span>{y}</span><i style="--w:{v}%"></i><b>{v}%</b></div>' for y, v, on in rows) + f'<p class="small">{past} The odds are not part of the {M.whole(chance)}%.</p></div>'


def jobs_picture(j, year):
    """Unemployment so far, what forecasters expect, and the line it must not cross in the months that count."""
    line = [(M.index(m), v) for m, v in j['line']]; last, now = line[-1]; first, end = M.index(f'{year - 3}-01'), M.index(f'{year}-12'); a, z = M.index(f'{year}-01'), M.index(f'{year}-10'); stop = j['breaks']
    ahead = [(M.index(f'{y}-07'), v) for y, v in j['views'] if M.index(f'{y}-07') > last]; ahead = [(last, now)] + ahead + [(z, ahead[-1][1])] if ahead and j['known'] is None else []
    seen = [v for _, v in line + ahead] + [stop]; low, high = math.floor(2 * min(seen) - .5) / 2, math.ceil(2 * max(seen) + .5) / 2; drawn = []
    for size, W, H in (('wide', 560, 330), ('slim', 360, 280)):                                   # drawn twice, for a wide column and a narrow one
        x = lambda i: 34 + (W - 42) * (i - first) / (end - first); y = lambda v: 32 + (H - 60) * (high - v) / (high - low); at = lambda ps: ' '.join(f'{x(i):.1f},{y(v):.1f}' for i, v in ps); left, right = x(a - .5), x(z + .5); ticks = [low + k / 2 for k in range(round(2 * (high - low)) + 1)]
        s = f'<rect x="{left:.1f}" y="{y(high):.1f}" width="{right - left:.1f}" height="{y(low) - y(high):.1f}" class="count"/><rect x="{left:.1f}" y="{y(high):.1f}" width="{right - left:.1f}" height="{y(stop) - y(high):.1f}" class="over"/>'
        s += ''.join(f'<path d="M34 {y(v):.1f}H{W - 8}" class="grid"/><text x="28" y="{y(v) + 5:.1f}" text-anchor="end">{v:g}%</text>' for v in ticks) + ''.join(f'<text x="{x(M.index(f"{q}-06") + .5):.1f}" y="{H - 6}" text-anchor="middle">{q}</text>' for q in range(year - 3, year + 1)) + ''.join(f'<path d="M{x(M.index(f"{q}-01") - .5):.1f} {y(low):.1f}v6" class="grid"/>' for q in range(year - 2, year + 1))
        s += f'<text x="{right:.1f}" y="20" text-anchor="end">Counts from January to October {year}</text><path d="M{x(max(first, last - 12)):.1f} {y(stop):.1f}H{right:.1f}" class="stop"/><text x="{left - 8:.1f}" y="{y(stop) - 8:.1f}" text-anchor="end">Half a point above the low: {stop:.1f}%</text><text x="{(left + right) / 2:.1f}" y="{(y(high) + y(stop)) / 2 + 5:.1f}" text-anchor="middle" class="on">Breaks</text>'
        climbs = len(line) > 3 and now - line[-4][1] > .04          # then the line comes from below, and the number goes above it
        if ahead:
            under = [y(v) for i, v in ahead if x(i) >= right - 105] + [y(a_ + (b_ - a_) * (f - x(i)) / (x(k) - x(i))) for (i, a_), (k, b_) in zip(ahead, ahead[1:]) for f in (right - 105,) if x(i) < f < x(k)]          # how low the dotted line comes where its name goes
            s += f'<polyline points="{at(ahead)}" class="ahead"/><text x="{right:.1f}" y="{max(under) + 21:.1f}" text-anchor="end">Forecast: {ahead[-1][1]:.1f}%</text>'
        s += f'<polyline points="{at(line)}" class="line"/><circle cx="{x(last):.1f}" cy="{y(now):.1f}" r="6"/><text x="{x(last) - (11 if climbs else 0):.1f}" y="{y(now) + (-9 if climbs else 25):.1f}" text-anchor="{"end" if climbs else "middle"}" class="big">{now:.1f}%</text>'
        drawn.append(f'<svg class="{size}" viewBox="0 0 {W} {H}" role="img" aria-label="Unemployment, three-month average: {now:.1f}% in {j["month"]}. The pillar breaks above about {stop:.1f}% in any month from January to October {year}.' + (f' Forecasters expect {ahead[-1][1]:.1f}%.' if ahead else '') + f'">{s}</svg>')
    return ('' if j['known'] is None else f'<p class="result">{safe(j["parts"][0][2])}</p>') + '<div class="line-chart"><p>Unemployment, <b>three-month average</b></p>' + ''.join(drawn) + '</div>' + (recession_picture(j['recession'], j['chance']) if j.get('recession') else '')


# ---------------------------------------------------------------- what to watch
def case(chance, value, words, now=False):
    """One way it can go: a small pillar filled as high as parties or jobs held up when it went that way before, and how often that was."""
    top = 70 - 59 * chance; left = f'<path d="M7 {top:.1f}V11h30v{top - 11:.1f}" class="empty"/>' if top > 14 else ''
    return f'<li><div><svg viewBox="0 0 44 80" aria-hidden="true"><path d="M1 1h42v8H1zM1 71h42v8H1z"/>{left}<path d="M6 {top:.1f}h8V71H6zM18 {top:.1f}h8V71h-8zM30 {top:.1f}h8V71h-8z"/></svg>{"<em>Now</em>" if now else ""}</div><p><b>{value}</b>{words}</p></li>'


def watch(d):
    """What to watch for each pillar while it is open."""
    race, rates = (d['pillars'][k].get('watch') for k in ('party', 'jobs')); out = []
    if race:
        (a, n), (b, m) = race
        out.append(f'<div><h4>How soon the race is settled</h4><ol class="ways">{case(a / n, f"{a} of {n}", "united when it was settled by the end of April")}{case(b / m, f"{b} of {m}", "united when it went on into May")}</ol>'
                   '<p class="small">Hard-fought nominations since 1972. A race is settled when someone has a majority of the delegates, or when the last serious rival quits.</p></div>')
    if rates and all(n for _, n in rates['cases']):
        say = ('steady when they stayed a point or more below ten-year rates', 'steady when they came within a point', 'steady when they went above')
        out.append('<div><h4>Three-month interest rates</h4><ol class="ways three">' + ''.join(case(k / n, f'{M.whole(k / n)}%', w, i == rates['now']) for i, ((k, n), w) in enumerate(zip(rates['cases'], say)))
                   + f'</ol><p class="small">Every month since the 1950s when unemployment was {"not" if rates["calm"] else "already"} climbing, as now, by how close the two rates had come in the year before. Fed rate hikes push three-month rates up.</p></div>')
    return f'<div class="watch"><h3>What to watch</h3><div class="pair">{"".join(out)}</div></div>' if out else ''


# ---------------------------------------------------------------- the vote
def cases(d):
    """What the vote and the electoral votes come to if both pillars hold and if one breaks, while that is open."""
    if d['kind'] == 'called': return ''
    out = []
    for k, words, hut in (('stood', 'If both pillars hold', 'up'), ('broke', 'If a pillar breaks', 'down')):
        vote, votes = d['cases'][k]['vote'], d['cases'][k]['votes']; s = max('DR', key=lambda x: (vote[x], votes[x])); out.append(f'<li><svg viewBox="0 0 54 40" aria-hidden="true"><use href="#hut-{hut}"/></svg><span>{words}<b>{M.NAME[s]} {vote[s]:.1f}%, {votes[s]} electoral votes</b></span></li>')
    return '<ul class="cases">' + ''.join(out) + '</ul>'


def pushes(ps, party, total):
    """The vote estimate step by step: where a party in power starts, and what each thing adds or takes away."""
    steps, at = [], 0.0
    for name, text, _, note in ps:
        if number(text): steps.append((name, text, note, at, at + number(text))); at += number(text)
    ends = [e for *_, e in steps] + [50.0, total]; low, high = min(ends) - .25, max(ends) + .25; place = lambda v: 100 * (v - low) / (high - low); out = []
    for k, (name, text, note, a, b) in enumerate(steps):
        side = party if b > a else M.OTHER[party]; where = f'--s:{place(a if k else b):.1f}%;--e:{place(b):.1f}%;' + (f'--l:{place(b):.1f}%' if not k else f'--l:{place(min(a, b)):.1f}%;--w:{100 * abs(b - a) / (high - low):.1f}%')
        out.append(f'<li><span><b>{safe(name)}</b> {safe(note)}</span><div class="lane" style="{where}"><i class="{"at" if not k else side}"></i></div><strong>{safe(text)}</strong></li>')
    return f'<ol class="pushes" style="--m:{place(50):.1f}%">' + ''.join(out) + f'<li class="sum"><span><b>Estimate</b></span><div class="lane" style="--s:{place(at):.1f}%;--l:{place(total):.1f}%"><i class="at"></i></div><strong>{total:.1f}%</strong></li><li class="axis" aria-hidden="true"><span></span><div class="lane"><small>50%</small></div></li></ol>'


# ---------------------------------------------------------------- the road to the election
def vote_day(year):
    """The Tuesday after the first Monday in November."""
    first = datetime.date(year, 11, 1); return first + datetime.timedelta(days=(7 - first.weekday()) % 7 + 1)


def road(log, d):
    """A stone for every monthly update from the first to the election, with the chance of the party in power above the ones that are
    done, and under them the months that decide each pillar."""
    us, year, end = d['party'], d['year'], vote_day(d['year']); them = M.NAME[us]; seen = {}
    for day, chance in ((r[0], int(r[1])) for r in log): seen[min(M.index(day), M.index(f'{year}-11'))] = chance if us == 'R' else 100 - chance          # the last update of a month stands for it
    seen = seen or {M.index(d['date']): d['chance'][us]}; months = sorted(seen); first, last, now, stop = months[0], months[-1], seen[months[-1]], M.index(f'{year}-11'); drawn = []
    for size, W, H in (('wide', 1160, 306), ('mid', 740, 306), ('slim', 360, 306)):
        big = size != 'slim'; L, R = (62, W - 96) if big else (58, W - 46); step = (R - L) / max(1, stop - first); x = lambda i: L + step * (i - first); y = lambda v: 12 + 124 * (1 - v / 100); stone = min(17, .38 * step)
        s = ''.join(f'<path d="M{L - 14} {y(v):.1f}H{R + 14}" class="{"half" if v == 50 else "grid"}"/><text x="{L - 22}" y="{y(v) + 5:.1f}" text-anchor="end">{v}%</text>' for v in (0, 50, 100))
        s += ''.join(f'<ellipse cx="{x(i):.1f}" cy="172" rx="{stone:.1f}" ry="{.56 * stone:.1f}" class="{"done" if i <= last else "to-go"}"/>' for i in range(first, stop + 1)) + ''.join(f'<text x="{x(M.index(f"{q}-01")):.1f}" y="203" text-anchor="middle">{"January " if big else ""}{q}</text>' for q in range(year - 1, year + 1) if first < M.index(f'{q}-01'))
        s += f'<svg x="{R + (22 if big else 12)}" y="{136 if big else 152}" width="{70 if big else 34}" height="{52 if big else 25}" viewBox="0 0 54 40"><use href="#hut-up"/></svg><text x="{W}" y="203" text-anchor="end" class="big">{M.calendar.month_abbr[end.month]} {end.day}</text>'
        for k, (who, a, b, words, few) in enumerate((('party', '01', '08', 'The party pillar: from the first votes to the convention', 'Party: first votes to convention'), ('jobs', '02', '11', 'The unemployment pillar: these ten jobs reports, for January to October', 'Unemployment: these ten reports'))):
            known = d['pillars'][who]['known']; a, b, h = x(M.index(f'{year}-{a}')) - stone, x(M.index(f'{year}-{b}')) + stone, 218 + 48 * k; s += f'<path d="M{a:.1f} {h}v8H{b:.1f}v-8" class="span"/><text x="{b:.1f}" y="{h + 26}" text-anchor="end">{(words if big else few) if known is None else ("The party pillar " if k == 0 else "The unemployment pillar ") + ("held" if known else "broke")}</text>'
        if len(months) > 1: s += f'<polyline points="{" ".join(f"{x(i):.1f},{y(seen[i]):.1f}" for i in months)}"/>'
        near = x(last) > R - 60; rose = len(months) < 2 or seen[months[-2]] <= now; s += ''.join(f'<circle cx="{x(i):.1f}" cy="{y(seen[i]):.1f}" r="{4 if big else 2.5}"/>' for i in months[:-1]) + f'<circle cx="{x(last):.1f}" cy="{y(now):.1f}" r="{8 if big else 7}"/><text x="{x(last) + (-14 if near else 15):.1f}" y="{y(now) + ((-13 if rose else 27) if near else 19 if now < 50 else 1):.1f}" class="now"{" text-anchor=" + chr(34) + "end" + chr(34) if near else ""}>{now}%</text>'
        then = f"{seen[first]}% in {M.month_name(M.month(first))}, " if len(months) > 1 else ''
        drawn.append(f'<svg class="{size}" viewBox="0 0 {W} {H}" role="img" aria-label="The chance that {them} keep the White House: {then}{now}% in {M.month_name(M.month(last))}. Election Day is {M.day_name(end)}.">{s}</svg>')
    return f'<p class="what">The chance that {them} keep the White House</p>' + ''.join(drawn)


# ---------------------------------------------------------------- the past estimates of the vote
MARKS = ((60, 'R 60%'), (55, 'R 55%'), (50, '50%'), (45, 'D 55%'))
def place(share): return 100 * (EDGES[1] - min(max(share, EDGES[0]), EDGES[1])) / (EDGES[1] - EDGES[0])          # how far down the chart, from the top


def each(texts): return safe(texts[0]) if len(set(texts)) == 1 else ''.join(f'<span class="s{k}">{safe(t)}</span>' for k, t in enumerate(texts))          # one text for every distance; the page shows the one that is picked


def columns(sets):
    """One column for every past election: where the estimate was at each distance, where the result came out, how far apart they were."""
    out = []; words = lambda x: f"{M.NAME['R' if x >= 50 else 'D']} {max(x, 100 - x):.1f}%"
    for same in sorted(zip(*(s['lines'] for s in sets))):
        year, party, _, _, got, *_ = same[0]; r = lambda x: x if party == 'R' else 100 - x; b = place(r(got)); css, text = [], []
        for k, line in enumerate(same):
            a = place(r(line[3])); css.append(f'--g{k}:{a:.1f}%;--t{k}:{min(a, b):.1f}%;--h{k}:{abs(a - b):.1f}%'); text.append(f'Estimate: {words(r(line[3]))}.')
        out.append(f'<li style="{";".join(css)}"><span class="seen">{year}. {each(text)} Result: {words(r(got))}. Missed by </span><div class="tall"><i></i><b class="dot g"></b><b class="dot {"R" if r(got) > 50 else "D"}" style="top:{b:.1f}%"></b></div><span class="by">{each([f"{abs(l[3] - got):.1f}" for l in same])}</span><span class="y" aria-hidden="true"><i>{str(year)[:2]}</i>{str(year)[2:]}</span></li>')
    return ''.join(out)


def when(sets):
    """The choice of how long before the vote, as a row of buttons."""
    if len(sets) < 2: return ''
    return '<fieldset class="pick when"><legend class="seen">How long before the vote</legend>' + ''.join(f'<label><input type="radio" name="when" id="w{k}"{"" if k else " checked"}>{safe(s["when"])}</label>' for k, s in enumerate(sets)) + '</fieldset>'


# ---------------------------------------------------------------- the page
def fields(rows, d, log=()):
    """Every figure and sentence the page's own text uses, by the name it has in site.html."""
    r = M.record(rows); of = lambda k: f'{r[k][0]} of {r[k][1]}'; one, two = d['pillars']['party'], d['pillars']['jobs']; look = d['look_back']; sets = look['sets']; us, them = d['party'], M.OTHER[d['party']]; done = d['kind'] == 'called'; name = M.NAME
    f = {k: of(k) for k in ('new', 'old', 'all', 'vote_new', 'vote_all', 'stood_new', 'broke_new', 'stood', 'broke', 'stood_vote')}
    f.update(first=r['first'], new_right=r['new'][0], new_n=r['new'][1], splits=r['split'][1], jumps=r['jumped'][1], year=d['year'], headline=d['headline'], say=d['say'], date=d['date_words'], next=d.get('next', ''),
             sign=('lean ' if d['kind'] in ('lean', 'likely') else '') + (d['call'] if d['kind'] != 'even' else 'even'), flag='--rep' if us == 'R' else '--dem', party=name[us], rival=name[them], top_vote=f"{d['vote'][d['call']]:.1f}", top_votes=d['votes'][d['call']],
             first_vote=M.FIRST_VOTE, bet_weight=f"{M.whole(d['bet']['weight'])}%", vote_us=f"{d['vote'][us]:.1f}", look_of=sets[0]['of'], look_tie=f"{look['tie']:.1f}", look_first=look['first'], both=d['both'])
    for n, p in ((1, one), (2, two)):
        tall = 206 * p['chance']; state = 'a' if p['known'] is None else '' if p['known'] else 'b'
        f.update({f'q{n}': p['question'], f'answer{n}': p['answer'], f'fill{n}_y': f'{414 - tall:.1f}', f'fill{n}_h': f'{tall:.1f}', f'state{n}': f'{state}{n}' if state else ''})
    f.update(why(d, r), cases=cases(d), watch=watch(d))
    f.update(why_head='Did the pillars hold?' if one['known'] is not None and two['known'] is not None else 'How strong is each pillar?', road_next='' if one['known'] is not None and two['known'] is not None else f"Next update: early {d.get('next', '')}, when the jobs report comes out.")
    f.update(party_picture=party_picture(one), jobs_picture=jobs_picture(two, d['year']), party_parts=parts(one['parts']), jobs_parts=parts(two['parts']))
    lead = round(d['vote']['D'] - d['vote']['R'], 1); half = sum(d['votes'].values()) / 2; off, seats = sets[0]['miss'], sets[0]['votes_miss']; band = lambda at, miss: f'--a:{max(0, at - miss):.1f}%;--b:{min(100, at + miss) - max(0, at - miss):.1f}%'; share = 100 * d['votes']['D'] / (2 * half)
    f.update(vote_head=f"The vote: {name['D' if lead > 0 else 'R']} by {abs(lead):.1f} points" if lead else 'The vote: a tie', vote_d=f"{d['vote']['D']:.1f}", vote_r=f"{d['vote']['R']:.1f}", votes_d=d['votes']['D'], votes_r=d['votes']['R'], votes_w=f'{share:.1f}', vote_band=band(d['vote']['D'], off), votes_band=band(share, 100 * seats / (2 * half)), off_vote=f'{off:.1f} points', off_votes=seats, note=d['note'],
             pushes=pushes(d['vote_parts'], us, d['vote'][us]), vote_parts=parts(d['vote_parts']))
    f.update(road=road(log, d), road_say=(f"A pillar broke, so the call is made: {name[them]}." if d['both'] == 0 else f"Both pillars held, so the call is made: {name[us]}.") if done else f"One stone is one month: a new jobs report and new odds. If a pillar breaks, the call goes to the {name[them]} at once. The {name[us]} have to wait for the last stone.")
    was, now = d['pillars_only'], d['chance'][us]
    f.update({k: f'{v[0]} of {v[1]}' for k, v in d['facts'].items() if k != 'both'}, nudge=f'Together, the two facts move {name[us]} from {was}% to {now}%.' if was != now else f'Together, the two facts leave {name[us]} at {now}%.')
    picked = lambda s: f"It picked {s['right']} of {s['of']} White House winners" + (f" and missed {M.listed([str(y) for y in s['missed']])}." if s['missed'] else '.')
    f.update(columns=columns(sets), when=when(sets), look_miss=each([f"{s['miss']:.1f}" for s in sets]), look_near=each([str(s['near']) for s in sets]), look_right=each([picked(s) for s in sets]), marks=''.join(f'<span style="top:{place(x):.1f}%">{w}</span>' for x, w in MARKS), middle=f'{place(50):.1f}')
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
