"""Other ways of working out the two chances, tried on December 24, 2026. The forecast uses none of them: they only check it.
methodology.html, "Checked other ways", says what came out.

    python research/cross_checks.py ../the-margin

It needs numpy, and a copy of https://github.com/KA82205/the-margin beside this one for its record of primary polls since 1972.
The figures typed in below are the ones of that day, with their sources on that page.
"""
import collections, csv, datetime, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import model as M

DAY = '2026-11'                                          # the last jobs report then
POLLS = {'Vance': 31.1, 'Rubio': 29.4, 'DeSantis': 11.3, 'Trump Jr.': 8.3, 'Kennedy': 3.3, 'Haley': 3.0, 'Carlson': 3.0, 'Massie': 3.0, 'Cruz': 2.6, 'McEntee': 2.0, 'Youngkin': 1.5, 'McCormick': 1.0, 'Hawley': 1.0}      # national polls of the last 60 days
ODDS = {'Vance': 30.2, 'Rubio': 19.7, 'DeSantis': 11.7, 'McEntee': 8.8, 'Massie': 3.6, 'Carlson': 2.6, 'Cruz': 2.4, 'McCormick': 2.3, 'Youngkin': 2.1, 'Hawley': 2.1, 'Kennedy': 1.0, 'Haley': 1.0, 'Trump Jr.': 0.5}      # to be nominated
RUNS = {'Vance': .785, 'Rubio': .575, 'McEntee': .55, 'DeSantis': .70, 'Cruz': .5, 'Massie': .5, 'Youngkin': .5, 'McCormick': .5, 'Haley': .4, 'Hawley': .4, 'Carlson': .3, 'Trump Jr.': .25, 'Kennedy': .25}      # to run: bets for the first three, a guess for the rest
BOTH = .40                                               # Vance and Rubio both run: between .36 and .45, given their two chances
RECESSION = {'Kalshi': .29, 'Goldman Sachs': .20, "New York Fed's model": .157}          # within a year
RECESSIONS = ['1948-11', '1953-07', '1957-08', '1960-04', '1969-12', '1973-11', '1980-01', '1981-07', '1990-07', '2001-03', '2007-12', '2020-02']      # first months, by the National Bureau of Economic Research
HIKES = ['1965-09', '1967-07', '1972-02', '1977-01', '1980-07', '1983-02', '1988-03', '1993-12', '1999-01', '2004-06', '2015-10', '2022-03']      # when each round of Fed rate hikes began: Blinder (2023), and 2022
HIKE = '2026-09'                                         # and this one


# ---------------------------------------------------------------- the party: only the nominations since primaries took over
def since_1972(noms):
    """The site's way of reading past nominations, on all of them and on those since 1972 alone; and how close each came (the average
    of minus the log of the chance given to what happened, so lower is better) on every nomination since 1972, left out in turn."""
    swing = M.midterm_swings()[M.YEAR, M.PARTY]; new = [d for d in noms if d['year'] >= 1972]; out = {}
    pull = [0.3, 1.0, 1.0, 1.0]; row = lambda d: M.nomination_facts(d['year'], d['party'], d['open'], d['swing'])
    def said(past, d): b = M.fit([row(p) for p in past], [float(p['united']) for p in past], [1.0] * len(past), pull); return M.expit(sum(x * c for x, c in zip(row(d), b)))
    for name, past in (('since 1860', noms), ('since 1972', new)):
        miss = [-math.log(p if d['united'] else 1 - p) for d in new for p in [said([x for x in past if x is not d], d)]]
        out[name] = said(past, {'year': M.YEAR, 'party': M.PARTY, 'open': M.OPEN, 'swing': swing}), sum(miss) / len(miss)
    return out


# ---------------------------------------------------------------- the party: the primaries, state by state
# state, stage, delegates, rule, least share that counts. Rules and order of 2024, because those of 2028 are not set: P by share, T all to a
# majority or else by share, W all to the winner, M most to the winner, C a convention that follows the leader.
STATES = """IA 1 40 P 0|NH 2 22 P .10|NV 3 26 P .04|VI 3 4 W 0|SC 4 50 M 0|MI 5 55 T .12|ID 6 32 T .15|MO 6 54 T .15|DC 6 19 T .15|ND 6 29 T .20|AL 7 50 T .20|AK 7 29 P .13|AR 7 40 T .15|AS 7 9 C 0|CA 7 169 T .20|CO 7 37 P .20|ME 7 20 T .20|MA 7 40 T .20|MN 7 39 P .20|NC 7 74 P 0|OK 7 43 T .15|TN 7 58 P .20|TX 7 161 T .20|UT 7 40 T .15|VT 7 17 T .20|VA 7 48 T 0|GA 8 59 T .20|HI 8 19 P 0|MS 8 40 T .15|WA 8 43 T .20|MP 8 9 W 0|GU 8 9 C 0|AZ 9 43 W 0|FL 9 125 W 0|IL 9 64 M 0|KS 9 39 W 0|OH 9 79 W 0|LA 9 47 T .20|CT 10 28 T .20|DE 10 16 W 0|NY 10 91 T .20|RI 10 19 P .10|WI 10 41 M 0|WY 11 29 C 0|PR 11 23 T .20|PA 11 67 M 0|NM 11 22 P .15|IN 12 58 M 0|SD 12 29 C 0|MD 13 37 M 0|NE 13 36 W 0|WV 13 32 W 0|MT 13 31 C 0|KY 14 46 P .15|OR 14 31 P 0|NJ 15 12 W 0"""
STATES = [(s, int(d), int(n), k, float(t)) for s, d, n, k, t in (x.split() for x in STATES.split('|'))]; TOTAL = sum(s[2] for s in STATES)      # stages: 7 Super Tuesday, 9 late March, 11 late April, 12 early May
REGION = {s: i for i, group in enumerate(('SC AL AR TN TX VA GA MS NC OK FL LA KY WV', 'IA MI MO ND MN IL KS OH WI IN NE SD', 'NH DC ME MA VT CT DE NY RI PA MD NJ PR VI', 'NV ID AK CA CO UT HI WA AZ WY NM MT OR MP GU AS')) for s in group.split()}
HOME = {'OH': [('Vance', .7)], 'FL': [('Rubio', .5), ('DeSantis', .6)], 'TX': [('Cruz', .7)], 'KY': [('Massie', .9)], 'PA': [('McCormick', .7)], 'VA': [('Youngkin', .8)], 'SC': [('Haley', .6)], 'MO': [('Hawley', .8)]}


def shares(U, on):
    e = np.where(on, U, -1e9); e = np.exp(e - e.max(1, keepdims=True)) * on; return e / e.sum(1, keepdims=True)


def primaries(polls, runs, n=40000, seed=1, tilt=None, home=None, pair=None):
    """The nomination played out n times. Support drifts until the first contest by as much as it did in past races (.65 in logs, 1.05 for
    small names, and two names nobody expects), then states vote in turn; whoever falls behind quits, at a pace set so that past Republican
    races end when they did. On the first ballot a rival who quit early releases nearly all delegates; one who fought into May holds on to them
    in 55% of tries. The party is united if the nominee has two-thirds, no big rival holds out, and nothing else splits it (7%)."""
    rng = np.random.default_rng(seed); names = list(polls) + ['Nobody expects 1', 'Nobody expects 2']; k = len(names); at = np.arange(n); s = np.array([polls.get(x, 0.0) for x in names])
    U = np.log(s + 1) + np.array([(tilt or {}).get(x, 0.0) for x in names]) + rng.standard_normal((n, k)) * np.where(s >= 8, .65, 1.05); on = rng.random((n, k)) < np.array([runs.get(x, .6) for x in names])
    if pair: a, b, (pa, pb, both) = names.index(pair[0]), names.index(pair[1]), pair[2]; u = rng.random(n); on[:, a] = u < pa; on[:, b] = (u < both) | ((u >= pa) & (u < pa + pb - both))
    on[~on.any(1), int(np.argmax(s))] = True; ran, region, won, quit_ = on.copy(), rng.standard_normal((n, 4, k)) * .25, np.zeros((n, k)), np.full((n, k), 99)
    for stage in range(1, 16):
        before, got, weight = shares(U, on), np.zeros((n, k)), 0
        for state, _, size, rule, least in (x for x in STATES if x[1] == stage):
            lean = region[:, REGION[state]] + rng.standard_normal((n, k)) * .28
            for who, more in (home or {}).get(state, []): lean[:, names.index(who)] += more
            v = shares(U + lean, on); top = v.argmax(1); best = v[at, top]; give = np.zeros((n, k))
            if rule == 'W': give[at, top] = size
            elif rule == 'M': d = np.maximum(v, 1e-12) ** 4; give = .6 * size * d / d.sum(1, keepdims=True); give[at, top] += .4 * size
            elif rule == 'C': give = .3 * size * before; give[at, (won + 1e-6 * before).argmax(1)] += .7 * size
            else:
                d = np.where(v >= np.minimum(least, best[:, None]), v, 0); give = size * d / d.sum(1, keepdims=True)
                if rule == 'T': m = best >= .5; give[m] = 0; give[at[m], top[m]] = size
            won += give; got += v * size; weight += size
        got /= weight; U = U + .5 * (got - before) * on + rng.standard_normal((n, k)) * .12          # doing better than expected helps a little in the next states
        first = won.argmax(1); lead = won[at, first]; r = won / np.maximum(lead, 1)[:, None]; now = shares(U, on)
        if stage == 1: h = np.where(got < .05, .55, np.where(got < .10, .15, 0))
        elif stage == 2: h = np.where(got < .08, .65, np.where(got < .12, .25, 0))
        elif stage in (3, 5, 6): h = np.where(now < .05, .35, 0)
        elif stage == 4: h = np.where(now < .10, .65, np.where(now < .15, .25, .02))
        elif stage == 7: h = .5 * np.where(r < .10, .8, np.where(r < .25, .45, np.where(r < .45, .18, .02)))
        else: h = .5 * np.where(r < .15, .6, np.where(r < .3, .35, np.where(r < .5, .15, .03)))
        h = np.where((lead > TOTAL / 2)[:, None], .95, h); gone = on & (rng.random((n, k)) < h); gone[at, first] = False; on = on & ~gone; quit_[gone] = stage
    first = won.argmax(1); part = won / TOTAL; most = part[at, first] > .5; big = part >= .12
    hold = np.where(quit_ >= 12, .55, np.where(quit_ >= 8, .12, .04)); hold = np.where(~most[:, None], np.maximum(hold, .8), hold); hold = rng.random((n, k)) < np.where(big, hold, .10); hold[at, first] = False
    kept = np.where(hold, .85, .05) * part; kept[at, first] = 0; two = 1 - kept.sum(1) >= 2 / 3; united = two & ~(hold & big).any(1) & (rng.random(n) >= .07)
    rival = ran & (part >= .03); rival[at, first] = False; end = np.where(rival, quit_, 0).max(1)
    return {'names': names, 'first': np.bincount(first, minlength=k) / n, 'united': united.mean(), 'two': two.mean(), 'by_march': (end <= 9).mean(), 'ends': {w: united[m].mean() for w, m in (('by April', end <= 11), ('later', end >= 12))}, 'later': (end >= 12).mean()}


def to_the_odds(polls, runs, odds, pair, home):
    """How much to move each name so that the nominee comes out as often as the betting odds say."""
    rest = (100 - sum(odds.values())) / 2; goal = dict(odds, **{'Nobody expects 1': rest, 'Nobody expects 2': rest}); tilt = dict.fromkeys(goal, 0.0)
    for i in range(24):
        r = primaries(polls, runs, 10000, 100 + i, tilt, home, pair)
        for x, f in zip(r['names'], r['first']): tilt[x] += .6 * math.log((goal[x] + .3) / (100 * f + .3))
    return tilt


def past_races(folder):
    """The open Republican races since 1980, each from its polls a year before the first contest."""
    first = {1980: '1980-01-21', 1988: '1988-02-08', 1996: '1996-02-12', 2000: '2000-01-24', 2008: '2008-01-03', 2012: '2012-01-03', 2016: '2016-02-01', 2024: '2024-01-15'}; seen = collections.defaultdict(list)
    cut = lambda text: {p.strip().rsplit(' ', 1)[0]: float(p.strip().rsplit(' ', 1)[1]) for p in text.split(';') if p.strip()}
    with open(os.path.join(folder, 'polls.csv'), encoding='utf-8') as f: [seen[int(r['year'])].append((int(r['days_before']), cut(r['shares']))) for r in csv.DictReader(f) if r['party'] == 'R']
    with open(os.path.join(folder, 'extra_polls.csv'), encoding='utf-8') as f: [seen[int(r['year'])].append(((datetime.date.fromisoformat(first[int(r['year'])]) - datetime.date.fromisoformat(r['end'])).days, cut(r['shares']))) for r in csv.DictReader(f) if r['party'] == 'R']
    for year in first:
        w = [s for days, s in seen[year] if 300 <= days <= 420]; w = [s for s in w if len(s) >= 3] or w; all_ = collections.defaultdict(list); [all_[x].append(v) for s in w for x, v in s.items()]
        polls = {x: sum(v) / len(v) for x, v in all_.items() if len(v) > len(w) / 2}; total = sum(polls.values()); polls = {x: 100 * v / total for x, v in polls.items()}
        yield year, primaries(polls, {x: .69 if v >= 8 else .5 for x, v in polls.items()}, 20000, year)


# ---------------------------------------------------------------- unemployment
def breaks_after(eco, start):
    """When the rule next broke after a month, and the last month it stayed broken."""
    i = start
    while not (eco.jump.get(i, 0) >= M.LINE and eco.jump.get(i - 1, 0) < M.LINE): i += 1
    end = i
    while any(eco.jump.get(end + k, 0) >= M.LINE for k in (1, 2, 3)): end += 1
    return i, end


def from_recession(eco, chance, false=.10):
    """The chance that the rule holds from January to October, given the chance of a recession within a year. Each of the 12 recessions since
    1948 broke it within 1 to 8 months and kept it broken for a year or more; without one it breaks now and then anyway (`false`), as in 2024."""
    now, a, b = M.index(DAY), M.index(f'{M.YEAR}-01'), M.index(f'{M.YEAR}-10'); spells = [[x - M.index(r) for x in breaks_after(eco, M.index(r))] for r in RECESSIONS]; each = 1 - (1 - chance) ** (1 / 12); left, hit = 1.0, 0.0
    for r in range(now + 1, b + 1): hit += left * each * sum(r + s <= b and r + e >= a for s, e in spells) / len(spells); left *= 1 - each
    return (1 - hit) * (1 - false)


def main(margin):
    rows = M.elections(); noms = M.nominations(rows, M.midterm_swings()); eco = M.Economy(); now = M.index(DAY); lead = M.index(f'{M.YEAR}-01') - now; pct = lambda x: f'{100 * x:.0f}%'
    print('THE PARTY')
    for name, (p, miss) in since_1972(noms).items(): print(f'  nominations {name}: {pct(p)}   (on the {sum(d["year"] >= 1972 for d in noms)} since 1972, each left out in turn: {miss:.2f})')
    pair = ('Vance', 'Rubio', (RUNS['Vance'], RUNS['Rubio'], BOTH)); r = primaries(POLLS, RUNS, 80000, 5, None, HOME, pair); print(f'  the primaries, from the polls: {pct(r["united"])}   (over by April: {pct(r["ends"]["by April"])}; later: {pct(r["ends"]["later"])})')
    r = primaries(POLLS, RUNS, 80000, 5, to_the_odds(POLLS, RUNS, ODDS, pair, HOME), HOME, pair); print(f'  the primaries, from the betting odds: {pct(r["united"])}   (over by April: {pct(r["ends"]["by April"])}; later: {pct(r["ends"]["later"])})')
    past = list(past_races(os.path.join(margin, 'data', 'frontrunners'))); print('  the same on past open Republican races:', ', '.join(f'{y} {pct(r["united"])}' for y, r in past), f'| on average {pct(sum(r["united"] for _, r in past) / len(past))}; 7 of the 8 united, all but 2016')
    print('UNEMPLOYMENT'); print(f'  the site: {pct(eco.steady(now, lead, 10))}')
    calm = [max(a) < M.LINE for i in eco.jump if eco.jump[i] <= M.CALM and i + lead + 9 <= now for a in [[eco.jump[i + lead + k] for k in range(10) if i + lead + k in eco.jump]] if len(a) >= 9]; print(f'  every calm month since 1948: {pct(sum(calm) / len(calm))} of {len(calm)}')
    for who, p in RECESSION.items(): print(f'  a recession within a year at {pct(p)} ({who}): {pct(from_recession(eco, p))}')
    lag = [breaks_after(eco, M.index(h) + 1)[0] - M.index(h) for h in HIKES]; end = M.index(f'{M.YEAR}-10') - M.index(HIKE); print(f'  months from the first Fed hike to the next break: {lag}; {sum(x <= end for x in lag)} of {len(lag)} within the {end} months that count now, {sum(end < x <= end + 6 for x in lag)} more in the six after that')


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(HERE)), 'the-margin'))
