"""python -m unittest discover tests"""
import datetime, gzip, io, json, os, re, shutil, sys, tempfile, unittest, urllib.error
from contextlib import redirect_stdout
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import model as M, page, update as U

ROWS, SWINGS, ECO = M.elections(), M.midterm_swings(), M.Economy(); NOMS = M.nominations(ROWS, SWINGS); DAY = datetime.date(2026, 12, 22)
LOOK, UNITE, SEEN = M.look_back, M.unite, {}
def look_once(rows, noms, swings, eco, t, settled=False, maps=None):
    """The past does not change from test to test, and going over it takes a while: each distance is worked out once."""
    if (t, settled) not in SEEN:
        now, M.unite = M.unite, UNITE                      # one test puts something else in its place
        try: SEEN[t, settled] = LOOK(rows, noms, swings, eco, t, settled, maps)
        finally: M.unite = now
    return SEEN[t, settled]
M.look_back = look_once
CALM = [('2026-11', -0.03, 4.0)]; GAP = {'low': 0.53, 'now': 1.2, 'date': '2026-12-18'}
ODDS = [['J.D. Vance', 0.32], ['Marco Rubio', 0.24], ['Ron DeSantis', 0.15]]
LADDER = {'JD Vance': (.25, .22), 'Marco Rubio': (.18, .16), 'Ron DeSantis': (.10, .09)}
MARKETS = {'names': ODDS, 'ladder': LADDER, 'spread': .1}
OPEN = {'united': None, 'why': '', 'markets': MARKETS, 'delegates': None}


def y2028(*jumps): return CALM + [(f'2028-{i + 1:02d}', j, 4.2) for i, j in enumerate(jumps)]
def later(jobs):
    """The monthly table carried on to the last month of `jobs`, at a calm rate, so that a reading can be taken then."""
    rows = M.table(os.path.join(ROOT, 'data', 'monthly.csv')); rows = [r for r in rows if r['month'] <= '2026-11']; i = M.index('2026-12')
    while M.month(i) <= jobs[-1][0]: rows.append({'month': M.month(i), 'unemployment': '4.1', 'ten_year': '5.0', 'three_month': '3.7'}); i += 1
    made = {q: v for q, v in M.outputs().items() if q <= 4 * 2026 + 2}; q = 4 * 2026 + 3
    while q <= M.index(jobs[-1][0]) // 3 - 1: made[q] = made[q - 1] * 1.004; q += 1
    return M.Economy(rows, None, made)
def saved(name): return U.text_of(os.path.join(ROOT, 'tests', 'pages', name))
TOLD = U.text_of(os.path.join(ROOT, 'methodology.html'))      # the methodology page as it is written: the figures typed there have to be the ones the tests find
def green(name): return U.green(gzip.open(os.path.join(ROOT, 'tests', 'pages', f'green_{name}.html.gz'), 'rt', encoding='utf-8', errors='replace').read())


class Record(unittest.TestCase):
    def test_counts(self):
        r = M.record(ROWS)
        self.assertEqual([r[k] for k in ('new', 'old', 'all', 'vote_new', 'vote_old', 'vote_all')], [(18, 19), (20, 23), (38, 42), (18, 19), (22, 23), (40, 42)])
        self.assertEqual([r[k] for k in ('stood', 'broke', 'stood_new', 'broke_new', 'stood_vote', 'split', 'jumped')], [(21, 23), (2, 19), (8, 9), (0, 10), (23, 23), (0, 5), (0, 7)])
        self.assertEqual(r['missed'], [1876, 1880, 1888, 2000]); self.assertEqual(r['missed_vote'], [1880, 2016])

    def test_the_line_decides_the_economy_since_1952(self):
        for e in ROWS:
            if e['jump'] is not None: self.assertEqual(e['steady'], e['jump'] < M.LINE, e['year']); self.assertEqual(e['jump_month'] is None, e['steady'], e['year'])

    def test_time_in_office_does_not_help(self):
        with_it = lambda e: M.held(e) and e['years'] == 4
        self.assertEqual(sum(with_it(e) == e['won'] for e in ROWS if e['year'] >= 1952), 18); self.assertEqual(sum(with_it(e) == e['won'] for e in ROWS if e['year'] < 1952), 12)

    def test_the_2024_map(self):
        self.assertEqual(sum(v for _, v, _ in M.states()), 538); self.assertEqual(sum(v for _, v, lead in M.states() if lead + M.NATION > 0), 226)
        d = [M.electoral_votes(x / 2)[0] for x in range(-40, 41)]; self.assertEqual(d, sorted(d)); self.assertTrue(220 < M.electoral_votes(M.NATION)[0] < 250); self.assertTrue(255 < M.electoral_votes(0)[0] < 270)

    def test_the_past_maps(self):
        maps = M.past_maps(); self.assertEqual([round(maps[y][2]) for y in range(1972, 2025, 4)], [17, 297, 49, 13, 112, 370, 379, 267, 252, 365, 332, 232, 306, 226])
        for y, (votes, lead, _) in maps.items(): self.assertEqual((sum(votes.values()), len(lead)), (538, 56), y)
        now = {s: lead for s, _, lead in M.states()}; self.assertLess(max(abs(now[s] - v) for s, v in maps[2024][1].items() if s in now), .3)

    def test_every_miss_is_explained(self):
        for e in ROWS: self.assertEqual(bool(e['note']), M.held(e) != e['won'] or M.held(e) != (e['vote'] > 0), e['year'])
        for e in ROWS: self.assertTrue(e['united'] or e['why'], e['year'])


class Party(unittest.TestCase):
    def test_the_two_tables_agree(self):
        mine = {(e['year'], e['party']): e for e in ROWS}; races = M.table(os.path.join(ROOT, 'data', 'open_races.csv')); self.assertEqual(len(races), 18); self.assertEqual(len(NOMS), 56)
        for r in races:
            e = mine.get((int(r['year']), r['party'])); self.assertTrue(r['united'] == '1' or r['note'])
            if e: self.assertEqual((e['united'], e['president_ran']), (r['united'] == '1', False), r['year'])

    def test_midterms(self):
        self.assertAlmostEqual(SWINGS[2028, 'R'], -10.34, places=2); self.assertAlmostEqual(SWINGS[2000, 'D'], .92, places=2)
        self.assertEqual([y for y in range(1860, 2029, 4) if not any((y, p) in SWINGS for p in 'RD')], []); self.assertNotIn((1868, 'R'), SWINGS)      # the president in 1866 was not a Republican

    def test_history(self):
        p = M.unite(NOMS, 2028, 'R', True, SWINGS[2028, 'R']); self.assertAlmostEqual(p, .668, places=2)
        self.assertGreater(M.unite(NOMS, 2028, 'R', True, 0), p); self.assertGreater(p, M.unite(NOMS, 2028, 'D', True, SWINGS[2028, 'R'])); self.assertGreater(M.unite(NOMS, 2028, 'R', False, SWINGS[2028, 'R']), p)

    def test_when_races_were_settled(self):          # not in the forecast; the methodology page says why
        how = {(d['year'], d['party']): d['united'] for d in NOMS}; races = M.table(os.path.join(ROOT, 'research', 'race_ends.csv')); late = [(int(r['year']), how[int(r['year']), r['party']]) for r in races if int(r['over'][5:7]) >= 5]; early = [how[int(r['year']), r['party']] for r in races if int(r['over'][5:7]) < 5]
        self.assertEqual((sum(early), len(early), sum(u for _, u in late), len(late)), (11, 11, 3, 10)); self.assertEqual({y for y, u in late if u}, {1976, 1980, 1992}); self.assertIn('Of the 21 hard-fought nominations since 1972, all 11 that were settled by the end of April ended in a united party, and 3 of the 10 that went on into May.', TOLD)
        for r in races: self.assertEqual(r['over'][:4], r['year']); self.assertGreaterEqual(int(r['year']), 1972)

    def test_the_steps(self):                        # what the main page shows under "Where the 70% comes from"
        at = 2028, 'R', True, SWINGS[2028, 'R']; steps = M.unite_steps(NOMS, *at); self.assertAlmostEqual(steps[-1], M.unite(NOMS, *at), places=12); usual, ran, midterm, rules = steps; self.assertGreater(usual, ran); self.assertGreater(ran, midterm); self.assertGreater(rules, midterm)
        self.assertAlmostEqual(usual, sum(d['united'] for d in NOMS) / len(NOMS), delta=.03)      # "about 7 in 10"
        p = self.pillar(); self.assertEqual([s[0] for s in p['steps']], ['The usual chance', 'No president running', 'A big midterm loss', 'Republican rules', 'Betting on delegates']); self.assertEqual(p['steps'][-1][1], p['chance']); self.assertAlmostEqual(p['steps'][3][1], p['history'])
        text = str(p['steps']); mine = [d for d in NOMS if d['power']]; self.assertEqual(len(mine), 42)
        for words in ('About 7 in 10 parties', "Trump can't run again", 'only 8 of 17 united', 'Republicans lost 45 House seats in 2026'): self.assertIn(words, text)
        self.assertEqual([(sum(d['united'] for d in k), len(k)) for k in ([d for d in mine if d['open']], [d for d in mine if not d['open']])], [(8, 17), (21, 25)])

    def test_most_big_losses_came_before_primaries(self):
        what, spot, note = self.pillar()['past'][0]; self.assertEqual((sum(u for _, u in spot), len(spot), sum(y < 1972 for y, _ in spot)), (3, 10, 9)); self.assertEqual(note, 'Nine of these 10 came before 1972, when conventions, not primaries, picked the nominee.')
    def pillar(self): return M.party_pillar(NOMS, SWINGS, OPEN)

    def test_delegate_markets(self):
        c = M.clear_winner(LADDER, dict(ODDS)); self.assertAlmostEqual(c, (.235 + .17 + .095) / .71 * .9, places=6)      # "JD Vance" and "J.D. Vance" are one person
        self.assertIsNone(M.clear_winner({}, dict(ODDS))); self.assertIsNone(M.clear_winner(LADDER, {'Somebody Else': .9})); self.assertLessEqual(M.clear_winner({'A': (.9, .9)}, {'A': .5}), .97)
        self.assertAlmostEqual(M.NO_SPLIT, .9); races = M.table(os.path.join(ROOT, 'data', 'open_races.csv')); self.assertGreaterEqual(sum(r['united'] == '1' for r in races), 13)
        move = [M.with_markets(.67, .9, s) for s in (.01, .05, .1, .15, .2, .4)]; self.assertEqual(move, sorted(move, reverse=True)); self.assertAlmostEqual(move[0], M.expit((M.logit(.67) + M.logit(.9)) / 2)); self.assertAlmostEqual(move[-1], .67); self.assertAlmostEqual(move[-2], .67)
        self.assertEqual(M.with_markets(.67, None, .1), .67); self.assertLess(M.with_markets(.67, .4, .05), .67)

    def test_delegates_on_past_contests(self):          # the count when the primaries were over, against what the first ballot did
        for name, rules, two_thirds in (('2016_R', True, True), ('2016_D', False, False), ('2020_D', False, True), ('2024_R', True, True)):
            g = green(name); year, party = int(name[:4]), name[-1]; p = M.with_delegates(M.unite(NOMS, year, party, True, SWINGS.get((year, party))), g['won'], g['awarded'], g['total'], rules)
            self.assertEqual(p > .5, two_thirds, name); self.assertEqual(g['ballot'][1] / g['total'] >= 2 / 3, two_thirds, name)

    def test_delegates_start_where_the_odds_leave_off(self):
        self.assertAlmostEqual(M.with_delegates(.7, 1, 1, 2480), .7, delta=.03); self.assertGreater(M.with_delegates(.7, 1700, 1800, 2480), .99); self.assertLess(M.with_delegates(.7, 900, 2400, 2480), .1)


class Jobs(unittest.TestCase):
    def test_the_monthly_table(self):
        self.assertGreater(len(ECO.jump), 900); self.assertAlmostEqual(ECO.jump[M.index('2009-06')], 4.0, delta=.3); self.assertLess(ECO.low[M.index('2023-06')], -1); self.assertGreater(ECO.low[M.index('2010-06')], 2.5)

    def test_steady(self):
        t = M.index('2026-11'); at = lambda lead, jump, low, expected=.2: ECO.steady(t, lead, 10, jump, low, expected)
        self.assertTrue(.5 < at(14, 0, .53) < .65); self.assertLess(at(14, 0, -1), at(14, 0, .53) - .1); self.assertGreater(at(14, 0, 2.5), at(14, 0, .53)); self.assertEqual(at(14, 0, 2.5), at(14, 0, 1.5))      # the curve, far ahead
        self.assertLess(at(1, .45, .5), at(1, 0, .5) - .1); self.assertGreater(at(1, 0, 1.2, 0), .85)                                 # the jump, close by
        far = [at(14, 0, .53, e) for e in (-.5, 0, .2, .5, 1)]; self.assertEqual(far, sorted(far, reverse=True)); self.assertGreater(far[0], far[2] + .1); self.assertLess(far[-1], far[2] - .1)        # the forecasters

    def test_interest_rates_alone(self):              # the three small pillars under "Why do interest rates matter?"
        t = M.index('2026-11'); far = ECO.by_rates(t, 14, 10); self.assertEqual([round(100 * k / n) for k, n in far], [92, 56, 10]); self.assertGreater(min(n for _, n in far), 60)
        for lead in (1, 6, 14, 20): share = [k / n for k, n in ECO.by_rates(t, lead, 10)]; self.assertEqual(share, sorted(share, reverse=True), lead)          # the closer they came, the worse it went
        both = [ECO.by_rates(t, 14, 10, c) for c in (True, False)]; self.assertEqual(sum(n for k in both for _, n in k), len(ECO.past(t, 14, 10))); self.assertEqual(sum(k for g in both for k, _ in g), sum(y for _, y in ECO.past(t, 14, 10)))

    def test_the_steps(self):                        # what the main page shows under "Where the 57% comes from"
        t = M.index('2026-11'); steps = ECO.steps(t, 14, 10, -.03, .53, .2); self.assertEqual(len(steps), 4); self.assertEqual(steps[-1], ECO.steady(t, 14, 10, -.03, .53, .2)); self.assertGreater(steps[1], steps[2]); self.assertGreater(steps[2], steps[3])
        past = ECO.past(t, 14, 10); self.assertAlmostEqual(steps[0], sum(y for _, y in past) / len(past), delta=.05); self.assertEqual(M.Economy(forecasts=[]).steps(t, 14, 10, 0, .53)[2:][0], M.Economy(forecasts=[]).steps(t, 14, 10, 0, .53)[3])      # without a forecast the last step moves nothing
        for low, words in ((1.3, 'rates stayed wide in the past year. That is a good sign.'), (.53, 'rates got small in the past year. That is an early warning'), (-.1, 'went above long-term ones in the past year. That is the classic warning')):
            p = M.jobs_pillar(ECO, CALM, dict(GAP, low=low)); self.assertEqual([s[0] for s in p['steps']], ['The usual chance', 'Unemployment now', 'Interest rates', 'What forecasters expect']); self.assertIn(words, p['steps'][2][2]); self.assertEqual(p['steps'][2][1] > p['steps'][1][1], low > 1); self.assertEqual(p['steps'][-1][1], p['chance'])

    def test_the_early_warning(self):
        for low, now in ((1.3, 0), (.53, 1), (0, 1), (-.1, 2)): self.assertEqual(M.jobs_pillar(ECO, CALM, dict(GAP, low=low))['rates']['now'], now)
        r = M.jobs_pillar(ECO, CALM, GAP)['rates']; self.assertEqual((r['low'], r['calm'], r['cases']), (.53, True, ECO.by_rates(M.index('2026-11'), 14, 10))); self.assertAlmostEqual(r['usual'], 1.4, delta=.1)
        early = y2028(.1, .1); r = M.jobs_pillar(later(early), early, GAP)['rates']; self.assertIsNone(r['cases']); self.assertIsNone(M.jobs_pillar(later(y2028(.1, .6)), y2028(.1, .6), GAP)['rates'])          # the counts are for a whole year ahead; nothing is left to warn of once it has jumped

    def test_recession_odds_are_left_out(self):      # the methodology page says what came of them
        kept = M.table(os.path.join(ROOT, 'research', 'recession_odds.csv')); self.assertEqual([tuple(r.values()) for r in kept], [('2023', '46', '0'), ('2024', '40', '0'), ('2025', '25', '0'), ('2026', '25', '0')]); self.assertIn('stood at 46%, 40%, 25% and 25% in late December of 2022 to 2025, and none came.', TOLD)
        for name in ('model.py', 'update.py', 'page.py'): self.assertNotIn('recession_odds', U.text_of(os.path.join(ROOT, name))); self.assertNotIn('KXRECSS', U.text_of(os.path.join(ROOT, name)))

    def test_forecasters(self):
        s = {x[0]: x for x in ECO.surveys}; self.assertGreater(len(s), 230); last = s['2026Q4']; self.assertEqual((M.month(last[1]), last[2], last[3], last[4][2028]), ('2026-11', 4.1, 4.3, 4.2))
        self.assertAlmostEqual(ECO.expected[M.index('2026-11')], .2); self.assertAlmostEqual(ECO.expected[M.index('2026-10')], s['2026Q3'][3] - s['2026Q3'][2])      # a survey counts from the month it comes out
        old = [(p, y) for p, y in ECO.past(ECO.last, 14, 10) if p[2] is not None]; rose = [y for p, y in old if .1 <= p[2] < .6]; fell = [y for p, y in old if p[2] < -.2]
        self.assertLess(sum(rose) / len(rose), .5); self.assertGreater(sum(fell) / len(fell), .85)                                    # "a small rise has often ended in a jump"
        self.assertIsNone(M.Economy(forecasts=[]).expected[M.index('2026-11')]); self.assertTrue(.5 < M.Economy(forecasts=[]).steady(M.index('2026-11'), 14, 10, 0, .53) < .75)      # and it can do without them

    def test_the_economy_since_the_midterms(self):
        m = ECO.since_midterms(1984, M.index('1984-10')); self.assertAlmostEqual(m['growth'][0], 5.4, places=1); self.assertAlmostEqual(m['rise'][0], -2.8, places=1); self.assertEqual((m['growth'][1], m['rise'][1]), (0, 0))      # all known
        self.assertEqual((ECO.quarter(M.index('2026-11')), ECO.quarter(M.index('2026-12')), ECO.quarter(M.index('2025-01'))), (4 * 2026 + 2, 4 * 2026 + 2, 4 * 2024 + 3))
        g, r = (ECO.since_midterms(2028, M.index('2026-11'))[k] for k in ('growth', 'rise')); self.assertTrue(1 < g[0] < 2.2); self.assertTrue(-.3 < r[0] < .5); self.assertLess(g[1], -1); self.assertGreater(r[1], 1)      # and what a jump would do to them
        miss = {k: [abs(ECO.since_midterms(y, M.index(f'{y - k}-12'))['rise'][0] - ECO.since_midterms(y, M.index(f'{y}-12'))['rise'][0]) for y in range(1976, 2025, 4)] for k in (2, 1)}; self.assertLess(sum(miss[1]), sum(miss[2]))      # a year on, it is better known

    def test_look_back(self):
        def look(when, settled=False):
            L = M.look_back(ROWS, NOMS, SWINGS, ECO, M.index(when), settled); self.assertEqual([l[0] for l in L], list(range(1976, 2025, 4))); r = M.tested(L); return r['right'], r['miss'], r['near'], r['votes_miss']
        found = [look(*w) for w in (('2026-11',), ('2027-06',), ('2027-11',), ('2028-03',), ('2028-10', True))]; self.assertEqual(found, [(10, 2.1, 8, 63), (11, 1.7, 8, 48), (10, 1.4, 8, 46), (11, 1.4, 9, 43), (12, 1.1, 12, 27)])
        for name, (right, miss, near, votes) in zip(('Two years before', 'June of the year before', 'One year before', 'March of the year', 'Right before'), found): self.assertRegex(TOLD, f'>{name}</th><td>{right} of 13</td><td>{miss}(?: points)?</td><td>{near} of 13</td><td>{votes}</td>')

    def test_nothing_after_the_fact_is_used(self):      # a reading for 1988 must not change if everything since is wiped out
        cut = [r for r in M.table(os.path.join(ROOT, 'data', 'monthly.csv')) if r['month'] <= '1986-11']; t = M.index('1986-11'); old = M.Economy(cut, [s for s in M.surveys() if s[1] <= t], {q: v for q, v in M.outputs().items() if q <= 4 * 1986 + 2})
        self.assertAlmostEqual(old.steady(t, 14, 10), ECO.steady(t, 14, 10), places=9)
        for k in ('growth', 'rise'): self.assertAlmostEqual(old.since_midterms(1988, t)[k][0], ECO.since_midterms(1988, t)[k][0], places=9); self.assertAlmostEqual(old.since_midterms(1988, t)[k][1], ECO.since_midterms(1988, t)[k][1], places=9)
        before = [d for d in NOMS if d['year'] < 1988]; self.assertAlmostEqual(M.unite(before, 1988, 'R', True, -1.1), M.unite(NOMS, 1988, 'R', True, -1.1), places=9)
        past = [e for e in ROWS if e['year'] < 1988]; self.assertAlmostEqual(M.extra(past, 1988, False, True), M.extra(ROWS, 1988, False, True), places=9)
        for a, b in zip(M.worth(past, old, 1988), M.worth(ROWS, ECO, 1988)): self.assertAlmostEqual(a, b, places=9)


class Estimate(unittest.TestCase):
    def test_the_two_extra_facts(self):
        f = M.extra_facts(ROWS); self.assertEqual(f, {'open': [1, 8], 'barred': [1, 5], 'one_term': [7, 10], 'longer': [1, 9], 'both': [[1896, False], [2024, False]]})
        for y in M.BARRED: self.assertFalse(next(e for e in ROWS if e['year'] == y)['president_ran'])
        worth = [M.extra(ROWS, 2028, one, race) for one, race in ((False, True), (True, True), (False, False), (True, False))]; self.assertEqual(worth, sorted(worth)); self.assertLess(worth[1], 0); self.assertGreater(worth[2], 0)
        pillars, p = M.chance(ROWS, .4); self.assertTrue(0 < pillars - p < .06); self.assertAlmostEqual(M.chance(ROWS, 1)[0], 21.5 / 24); self.assertAlmostEqual(M.chance(ROWS, 0)[0], 2.5 / 20)

    def test_what_the_vote_is_made_of(self):
        b = M.worth(ROWS, ECO); self.assertEqual(len(b), 5); self.assertTrue(all(x > 0 for x in b), b)               # every push works the way it should
        x = [M.lean(ROWS, M.chance(ROWS, k / 20)[0]) for k in range(21)]; self.assertEqual(x, sorted(x)); self.assertEqual((x[0], x[-1]), (-1, 1))
        up = lambda **k: M.vote_share(b, *dict(dict(pillars=0, growth=2, rise=0, again=False), **k).values()); self.assertGreater(up(growth=3), up()); self.assertGreater(up(rise=-1), up()); self.assertGreater(up(pillars=1), up()); self.assertGreater(up(again=True), up()); self.assertEqual(up(growth=9), up(growth=5))

    def test_the_numbers_agree(self):
        for one in (.5, .56, .6, .64, .7, .8):                                        # never more electoral votes for the side with the smaller chance
            was = M.unite; M.unite = lambda *a: one
            try: d = M.reading(ROWS, ECO, dict(OPEN, markets=None), [('2026-11', -.03, 4.0)], {'low': 1.5, 'now': 1.5, 'date': '2026-12-18'}, DAY)
            finally: M.unite = was
            top = max('RD', key=lambda s: d['chance'][s]); self.assertGreaterEqual(d['votes'][top], 270 if d['chance'][top] > 50 else 0); self.assertEqual(sum(d['votes'].values()), 538); self.assertEqual('a tie' in d['text'], d['vote']['D'] == 50)
            self.assertEqual('lean different ways' in d['how'], d['vote'][top] < 50)
            number = lambda s: 0.0 if s in ('None', 'No effect') else float(s.replace('\u2212', '-').rstrip('%')); self.assertAlmostEqual(sum(number(p[1]) for p in d['vote_parts']), d['vote']['R'], places=1)      # the parts add up to the estimate
            self.assertGreater(d['cases']['stood']['vote']['R'], 50.5); self.assertGreater(d['cases']['broke']['vote']['D'], 50.5); self.assertGreater(d['cases']['stood']['votes']['R'], 270); self.assertGreater(d['cases']['broke']['votes']['D'], 270)


class Betting(unittest.TestCase):
    def test_the_middle_bet(self):
        text = saved('kalshi_popular_vote.json'); self.assertEqual(U.middle_bet(text), 5.8); e = json.loads(text); m = e['events'][0]['markets']
        def with_prices(f):
            x = json.loads(text); [w.update(yes_bid_dollars=f'{p - .005:.4f}', yes_ask_dollars=f'{p + .005:.4f}', last_price_dollars=f'{p:.4f}') for w in x['events'][0]['markets'] for p in [f(w['yes_sub_title'])]]; return json.dumps(x)
        self.assertEqual(U.middle_bet(with_prices(lambda n: .05)), 0.0); self.assertEqual(U.middle_bet(with_prices(lambda n: .62 if n.startswith('Republican by 2') else .02)), -2.4)
        for bad in (json.dumps({'events': []}), json.dumps(dict(e, events=[dict(e['events'][0], markets=m[:12])])), with_prices(lambda n: .2), with_prices(lambda n: .62 if 'or more' in n and n[0] == 'D' else .02), text.replace('-28NOV07', '-32NOV02')):
            with self.assertRaises(U.Held): U.middle_bet(bad)
        self.assertEqual(U.check_bet(5.8, None), 5.8); self.assertEqual(U.check_bet(5.8, {'lead': -1.0}), 5.8)
        with self.assertRaises(U.Held): U.check_bet(5.8, {'lead': -3.0})

    def test_the_weights(self):
        kept = [M.bet_weight(n) for n in range(24)]; made = M.bet_weights(ROWS, NOMS, SWINGS, ECO)
        for n, w in enumerate(kept): self.assertAlmostEqual(w, made[n], delta=.03)                          # what is kept is what the record gives
        self.assertEqual((kept[23], kept[12], kept[6], kept[0]), (.33, .21, .10, .28)); self.assertEqual(M.bet_weight(40), kept[23]); self.assertEqual([M.to_go(M.index(m)) for m in ('2026-11', '2027-10', '2028-09', '2028-10', '2028-11')], [23, 12, 1, 0, 0])

    def test_it_helps_on_elections_it_has_not_seen(self):
        record, maps = M.bets(), M.past_maps(); self.assertEqual((len(record), {y for y, _ in record}), (127, set(range(1988, 2025, 4)))); without, mixed = {}, {}; own = {n: {l[0]: l for l in M.look_back(ROWS, NOMS, SWINGS, ECO, M.index('2028-11') - n - 1, n <= 2, maps)} for n in range(24)}
        for y in range(1988, 2025, 4):
            w = M.bet_weights(ROWS, NOMS, SWINGS, ECO, leave=y)
            for (year, n), share in record.items():
                if year == y: l = own[n][y]; s = share if l[1] == 'D' else 100 - share; without[y, n], mixed[y, n] = abs(l[3] - l[4]), abs(l[3] + w[n] * (s - l[3]) - l[4])
        def miss(d, low, high): return round(sum(sum(v) / len(v) for v in by.values()) / len(by), 1) if (by := {y: [v for (z, n), v in d.items() if z == y and low <= n <= high] for y in {y for y, n in d if low <= n <= high}}) else None
        self.assertEqual([(miss(without, *k), miss(mixed, *k)) for k in ((13, 23), (4, 12), (0, 3), (0, 23))], [(1.5, 1.1), (1.6, 1.7), (1.2, 1.1), (1.4, 1.2)]); self.assertEqual(len({y for y, n in without if n >= 13}), 6)
        for name, a, b in (('13 to 23 months before', '1.5 points', 1.1), ('4 to 12 months before', 1.6, 1.7), ('The last 3 months', 1.2, 1.1), ('All two years', 1.4, 1.2)): self.assertIn(f'>{name}</th><td>{a}</td><td>{b}</td>', TOLD)

    def test_it_moves_the_estimate(self):
        read = lambda bet, day='2026-11': M.reading(ROWS, ECO, OPEN, CALM, GAP, DAY, bet=bet); none, dem, rep = read(None), read(5.8), read(-4.0)
        self.assertAlmostEqual(none['vote']['D'] + .33 * (52.9 - none['vote']['D']), dem['vote']['D'], delta=.11); self.assertGreater(none['vote']['D'], rep['vote']['D']); self.assertEqual(none['chance'], dem['chance'])          # the chance of winning does not hang on it
        self.assertEqual([p[:2] for p in (none['vote_parts'][-1], read(0.2)['vote_parts'][-1])], [['Betting', 'None'], ['Betting', '+0.1']]); self.assertIn('Democrats by about 6. It counts for 33%', dem['vote_parts'][-1][2]); self.assertIn('Republicans by about 4', rep['vote_parts'][-1][2]); self.assertIn('is a tie', read(0.2)['vote_parts'][-1][2])
        for d in (none, dem, rep): self.assertAlmostEqual(sum(0.0 if p[1] in ('None', 'No effect') else float(p[1].replace('\u2212', '-').rstrip('%')) for p in d['vote_parts']), d['vote']['R'], places=1)
        for k in ('stood', 'broke'): self.assertGreater(dem['cases'][k]['vote']['D'], none['cases'][k]['vote']['D'])


class Reading(unittest.TestCase):
    def read(self, party=OPEN, jobs=CALM, day=DAY, gap=GAP): return M.reading(ROWS, later(jobs), party, jobs, gap, day)

    def test_today(self):
        d = self.read(); self.assertEqual((d['headline'], d['call']), ('Leaning Democratic', 'D')); self.assertEqual(sum(d['chance'].values()), 100); self.assertAlmostEqual(sum(d['vote'].values()), 100); self.assertEqual(sum(d['votes'].values()), 538)
        self.assertTrue(50 < d['vote']['D'] < 51.5); self.assertTrue(265 < d['votes']['D'] < 308); self.assertIn(f"Estimated vote: Democrats {d['vote']['D']}%, Republicans {d['vote']['R']}%.", d['text']); self.assertEqual([p[0] for p in d['vote_parts']], ['Start', 'Pillars', 'Growth', 'Unemployment', 'President', 'Betting']); self.assertIn('Expected: ', d['vote_parts'][2][2]); self.assertIn('No president is running', d['vote_parts'][4][2])
        self.assertEqual([s['when'] for s in d['look_back']['sets']], ['Two years before', 'One year before', 'Right before']); self.assertEqual(d['look_back']['tie'], 3.0); self.assertGreater(d['pillars_only'], d['chance']['R'])

    def test_either_break_calls_it(self):
        for party, jobs in ((dict(OPEN, united=False, why='Split.'), CALM), (OPEN, y2028(.1, .5)), (dict(OPEN, united=True, why='Yes.'), y2028(.1, .2, .6, .2))):
            d = self.read(party, jobs); self.assertEqual((d['kind'], d['headline']), ('called', 'The call: Democrats')); self.assertEqual(d['chance'], {'R': 11, 'D': 89}); self.assertGreater(d['vote']['D'], 50); self.assertGreaterEqual(d['votes']['D'], 270)

    def test_a_jump_before_the_year_does_not_count(self):
        d = self.read(jobs=[('2027-06', .8, 5.0)]); self.assertNotEqual(d['kind'], 'called'); self.assertIn('only 2028 counts', str(d['pillars']['jobs']['parts'])); self.assertLess(d['pillars']['jobs']['chance'], .5)

    def test_a_jump_after_october_does_not_count(self):
        d = self.read(dict(OPEN, united=True, why='Yes.'), y2028(*[.1] * 10) + [('2028-11', .9, 5.0)]); self.assertEqual((d['kind'], d['call']), ('called', 'R')); self.assertEqual([s['when'] for s in d['look_back']['sets']], ['Right before']); self.assertNotIn('Expected', str(d['vote_parts'][2:4]))

    def test_republicans_are_called_only_at_the_end(self):
        u = dict(OPEN, united=True, why='Yes.'); p = []
        for n in range(1, 10): d = self.read(u, y2028(*[.1] * n)); self.assertNotEqual(d['kind'], 'called'); p.append(d['chance']['R'])
        self.assertGreater(p[-1], p[0]); d = self.read(u, y2028(*[.1] * 10)); self.assertEqual(d['headline'], 'The call: Republicans'); self.assertEqual(d['pillars']['jobs']['answer'], 'Yes')

    def test_words(self):
        self.assertEqual([M.family(n) for n in ('J.D. Vance', 'Donald Trump Jr.', 'Marco Rubio')], ['Vance', 'Trump Jr.', 'Rubio']); self.assertEqual([M.an(n) for n in (8, 11, 18, 43, 81)], ['an 8%', 'an 11%', 'an 18%', 'a 43%', 'an 81%']); self.assertEqual(M.signed(-.003), '0.00')
        self.assertEqual([M.far(n) for n in (24, 23, 12, 1)], ['Two years', '23 months', 'One year', 'One month'])
        now = str(self.read()['pillars']); [self.assertIn(w, now) for w in ('Vance 32%, Rubio 24%, DeSantis 15%', 'What the 56 past nominations say about one with no president running, a big midterm loss and Republican rules.', 'It counts for less than past races', '4.2%', 'forecasters in November 2026', 'They expect a small rise from here. When they did before, a jump came 5')]
        far = self.read(dict(OPEN, markets={'names': [['Marco Rubio', .97], ['J.D. Vance', .02], ['A B', .01]], 'spread': .02}, delegates={'leader': 'Marco Rubio', 'won': 1700, 'awarded': 1900, 'total': 2480}), y2028(.1)); text = str(far['pillars']['party']['parts'])
        for w in ('Rubio 97%', '1,700 of 1,900', 'already two-thirds'): self.assertIn(w, text)
        self.assertNotIn('Delegate markets', text); self.assertEqual([s[0] for s in far['pillars']['party']['steps']][3:], ['Republican rules', 'Delegates so far'])


class Reads(unittest.TestCase):
    def test_series(self):
        self.assertEqual(U.series('observation_date,UNRATE\n2026-10-01,4.1\n2026-11-01,.\n', 'UNRATE'), {'2026-10': 4.1})
        for bad in ('<html>', 'observation_date,OTHER\n2026-10-01,4.1\n', 'observation_date,UNRATE\n'):
            with self.assertRaises(U.Held): U.series(bad, 'UNRATE')

    def test_jump_is_the_sahm_rule(self):                 # the rates as first reported; the rule read 0.53 that July
        rate = {U.step('2023-01', i): v for i, v in enumerate([3.4, 3.6, 3.5, 3.4, 3.7, 3.6, 3.5, 3.8, 3.8, 3.9, 3.7, 3.7, 3.7, 3.9, 3.8, 3.9, 4.0, 4.1, 4.3])}
        self.assertAlmostEqual(M.jumps(rate)['2024-07'], .53, places=2)

    def test_checks(self):
        ok = lambda j, r, old=CALM: U.check_jobs({'2026-11': -.03, '2026-12': j}, {'2026-11': 4.0, '2026-12': r}, old, datetime.date(2027, 1, 9))
        self.assertEqual(ok(.03, 4.1)[-1], ('2026-12', .03, 4.1))
        with self.assertRaises(U.Held): ok(.03, 41)
        with self.assertRaises(U.Held): U.check_jobs({'2026-11': .6}, {'2026-11': 4.0}, CALM, DAY)
        with self.assertRaises(U.Held): U.check_jobs({'2026-05': .1}, {'2026-05': 4.0}, [], DAY)

    def test_merge(self):
        old = {'2026-10': {'unemployment': 4.1, 'ten_year': 4.9, 'three_month': 3.7}}
        self.assertEqual(U.merge(old, 'ten_year', {'2026-10': 4.9, '2026-11': 5.0}, .3, 0)['2026-11'], {'ten_year': 5.0}); self.assertEqual(old['2026-10']['ten_year'], 4.9)
        for bad in ({'2026-10': 6.0}, {'2026-10': 49}):
            with self.assertRaises(U.Held): U.merge(old, 'ten_year', bad, .3, 0)
        with self.assertRaises(U.Held): U.merge(old, 'ten_year', {'2026-10': 4.9}, .3, 600)

    def test_gap(self):
        rows = [{'month': M.month(i), 'unemployment': '4.0', 'ten_year': '4.5', 'three_month': '3.7'} for i in range(M.index('2024-01'), M.index('2026-11') + 1)]
        g = U.gap_now(M.Economy(rows), {'2026-11-30': 2.0, '2026-12-17': .2, '2026-12-18': .4}, DAY); self.assertEqual(g, {'low': .3, 'now': .4, 'date': '2026-12-18'})      # December so far averages 0.30; a day of a month already published is not used twice
        self.assertEqual(U.gap_now(M.Economy(rows), {}, DAY)['low'], .8)

    def test_markets(self):
        market = lambda n, b, a, last='0.5', **k: dict({'groupItemTitle': n, 'bestBid': b, 'bestAsk': a, 'outcomePrices': json.dumps([last, '0.5']), 'active': True, 'closed': False}, **k)
        poly = json.dumps([{'markets': [market('J.D. Vance', .31, .33), market('Marco Rubio', .2, .4, '0.25'), market('Ron DeSantis', .14, .16), market('Person A', .1, .12), market('Other', .1, .12), market('Robert F. Kennedy Jr.', .4, .42, archived=True)]}])
        p = U.polymarket(poly); self.assertEqual({k: round(v, 2) for k, v in p.items()}, {'J.D. Vance': .32, 'Marco Rubio': .25, 'Ron DeSantis': .15})
        kal = json.dumps({'events': [{'event_ticker': 'KXPRESNOMR-28', 'markets': [{'yes_sub_title': n, 'yes_bid_dollars': b, 'yes_ask_dollars': a, 'last_price_dollars': '0.3000', 'status': 'active'} for n, b, a in (('JD Vance', '0.3300', '0.3500'), ('Marco Rubio', '0.2500', '0.2700'), ('Ron DeSantis', '0.1500', '0.1700'), ('Nikki Haley', '0.0100', '0.0200'))]}, {'event_ticker': 'KXPRESNOMR-24', 'markets': [{'yes_sub_title': 'Old', 'yes_bid_dollars': '0.9', 'yes_ask_dollars': '0.95'}]}]})
        k = U.kalshi(kal); self.assertNotIn('Old', k); joined = U.join_odds({'Polymarket': p, 'Kalshi': k}); self.assertEqual(joined[0], ['J.D. Vance', .33]); self.assertEqual([n for n, _ in joined], ['J.D. Vance', 'Marco Rubio', 'Ron DeSantis', 'Nikki Haley'])
        self.assertEqual([U.price(.3, .34), U.price(0, .15, .4), U.price(.2, .5, .3), U.price(None, None, .3), U.price(.2, .5)], [.32, .15, .3, .3, None])
        self.assertEqual(U.join_odds({'a': {'J.D. Vance': .3, 'Only Here': .08}, 'b': {'JD Vance': .4}}), [['J.D. Vance', .35], ['Only Here', .04]])
        with self.assertRaises(U.Held): U.check_odds({'A': .3, 'B': .1}, 'x')
        with self.assertRaises(U.Held): U.check_odds({'A': .1, 'B': .1, 'C': .1}, 'x')
        def one(url):
            if 'polymarket' in url: raise OSError('down')
            return kal
        got, why = U.from_markets(one); self.assertEqual((list(got['markets']), sorted(why)), (['Kalshi'], ['Polymarket', 'delegate markets'])); self.assertEqual(got['markets']['Kalshi']['Marco Rubio'], .26); self.assertEqual(got['names'][0][0], 'JD Vance')
        self.assertEqual(U.from_markets(self.nothing)[0], {}); self.assertEqual(len(U.from_markets(self.nothing)[1]), 3)
    def nothing(self, url): raise OSError('down')

    def test_kalshi_on_the_delegates(self):
        ladder, spread = U.delegate_steps(saved('kalshi_delegates.json')); self.assertEqual((ladder, spread), ({'J.D. Vance': (.25, .22), 'Marco Rubio': (.18, .16), 'Ron DeSantis': (.1, .09)}, .1))
        with self.assertRaises(U.Held): U.delegate_steps(saved('kalshi_delegates.json').replace('At least 1,', 'At least 9,'))      # the steps that matter are gone

    def test_a_part_that_does_not_answer_is_kept_for_a_week(self):
        day = lambda n: datetime.date(2026, 12, n); old = U.renew(None, dict(MARKETS), '2026-12-10T12:00Z', day(10)); some = {'names': ODDS[:2]}
        self.assertEqual(U.renew(old, some, '2026-12-16T12:00Z', day(16))['ladder'], LADDER); self.assertEqual(U.renew(old, some, 'x', day(16))['names'], ODDS[:2]); self.assertNotIn('ladder', U.renew(old, some, 'x', day(19))); self.assertIsNone(U.renew(old, {}, 'x', day(19))); self.assertIsNone(U.renew({'names': ODDS}, {}, 'x', day(10)))

    def test_the_survey(self):
        head = 'survey,date,UNEMP1,UNEMP6,UNEMPA,UNEMPB,UNEMPC,UNEMPD,RGDP1,RGDP2,RGDP6\n'; lines = [f'{y}Q{q},x,4.1,4.3,4.2,4.26,,,99,100,102.15' for y in range(1969, 2027) for q in range(1, 5)]; text = head + '\n'.join(lines) + '\n'
        rows = U.survey_rows(text, [], DAY); self.assertEqual(rows[-1], ['2026Q4', '4.1', '4.3', '4.2', '4.26', '', '', '2.15']); self.assertEqual(len(rows), 232); self.assertEqual(U.survey_rows(text, rows, datetime.date(2027, 3, 1)), rows)
        for bad, had, when in ((text.replace('4.3', '43'), [], DAY), (head + lines[0], [], DAY), (text.replace('2026Q4,x,4.1', '2026Q4,x,4.6'), rows, DAY), (text.replace('102.15', '142.15'), [], DAY), (text, rows + rows[:1], DAY), (text, rows, datetime.date(2027, 4, 1)), ('<html>\nno\n', [], DAY)):
            with self.assertRaises(Exception): U.survey_rows(bad, had, when)

    def test_output(self):
        old = [tuple(r.values()) for r in M.table(os.path.join(ROOT, 'data', 'output.csv')) if r['quarter'] <= '2026Q3']; new = {q: float(v) for q, v in old}; self.assertEqual(U.check_output(new, old, DAY), [(q, f'{float(v):g}') for q, v in old])
        U.check_output({q: v * 1.13 for q, v in new.items()}, old, DAY)                                            # restated in the dollars of a later year
        got = U.from_output(lambda url: 'observation_date,A939RX0Q048SBEA\n2026-04-01,71212\n2026-07-01,71909\n'); self.assertEqual(got, {'2026Q2': 71212, '2026Q3': 71909})
        for bad, when in (({q: v for q, v in new.items() if q != '1990Q1'}, DAY), (dict(new, **{'2020Q1': 90000}), DAY), ({q: v for q, v in new.items() if q < '2026Q3'}, DAY), (new, datetime.date(2027, 5, 7)), ({q: v * 1.006 ** i for i, (q, v) in enumerate(new.items())}, DAY)):
            with self.assertRaises(U.Held): U.check_output(bad, old, when)

    def test_delegate_pages(self):
        self.assertEqual(green('2016_R'), {'leader': 'Donald Trump', 'won': 1441, 'awarded': 2472, 'total': 2472, 'ballot': ['Donald Trump', 1725, 2472]}); self.assertIsNone(U.green('<html>nothing yet</html>'))
        self.assertEqual(U.settle(green('2016_D'), {})[0], False); self.assertEqual(U.settle(green('2024_R'), {}), (True, 'Donald Trump won 98% of the delegates on the first ballot.')); self.assertEqual(U.settle(None, {}), (None, ''))
        self.assertEqual(U.settle(green('2016_R'), {'open_split': 'His main rival would not endorse him.'}), (False, 'His main rival would not endorse him.')); self.assertEqual(U.settle(None, {'united': True})[0], True)
        voting = lambda votes, cast: U.settle({'leader': 'A', 'won': 1300, 'awarded': 2480, 'total': 2480, 'ballot': ['A B', votes, cast]}, {})[0]; self.assertEqual([voting(1300, 1500), voting(1700, 1800), voting(1300, 2470)], [None, True, False])      # a roll call still under way settles nothing until two-thirds is reached
        with self.assertRaises(U.Held): U.check_count(None, None, datetime.date(2028, 3, 2))
        with self.assertRaises(U.Held): U.check_count({'won': 10, 'awarded': 20, 'total': 2480}, {'won': 500, 'awarded': 900, 'total': 2480}, datetime.date(2028, 3, 2))
        self.assertIsNone(U.check_count(None, None, DAY))
        def missing(url): raise urllib.error.HTTPError(url, 404, 'Not Found', None, None)
        def broken(url): raise urllib.error.HTTPError(url, 500, 'Server error', None, None)
        self.assertIsNone(U.green(U.from_green(missing)))
        with self.assertRaises(urllib.error.HTTPError): U.from_green(broken)

    def test_history_is_checked(self):
        s = {f"{e['year']}-{m:02d}": (e['jump'] if m == (e['jump_month'] or 3) else 0.0) for e in ROWS if e['year'] >= 1960 for m in range(1, 11)}
        self.assertEqual(U.check_history(s, ROWS), []); s['2004-05'] = .6; self.assertEqual(len(U.check_history(s, ROWS)), 1)


class Whole(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, 'data'), os.path.join(self.root, 'data')); at = lambda n: os.path.join(self.root, 'data', n)
        for f in ('live.json', 'history.csv'):
            if os.path.exists(at(f)): os.remove(at(f))
        U.save_table(at('jobs.csv'), ('month', 'jump', 'rate'), CALM); rows = [r for r in M.table(at('monthly.csv')) if r['month'] <= '2026-11']
        for r in rows[-3:]: r['ten_year'], r['three_month'] = '4.9', '3.7'
        ahead = lambda r: ',,' if not r['growth'] else f",100,{100 + float(r['growth']):.4f}"
        self.survey = 'survey,UNEMP1,UNEMP6,UNEMPA,UNEMPB,UNEMPC,UNEMPD,RGDP1,RGDP2,RGDP6\n' + '\n'.join(','.join(list(r.values())[:7]) + ',' + ahead(r) for r in M.table(at('survey.csv'))) + '\n'
        self.output = {r['quarter']: float(r['gdp_per_person']) for r in M.table(at('output.csv')) if r['quarter'] <= '2026Q3'}; U.save_table(at('output.csv'), ('quarter', 'gdp_per_person'), [(q, f'{v:g}') for q, v in self.output.items()])
        U.save_table(at('monthly.csv'), rows[0].keys(), [r.values() for r in rows]); self.rows = rows; U.write(at('by_hand.json'), '{"open_split": ""}')
    def tearDown(self): shutil.rmtree(self.root)
    def down(self, *a): raise OSError('no answer')
    def go(self, day, jump=-.03, rate=4.0, month='2026-11', odds=ODDS, ladder=LADDER, count='', argv=(), **k):
        now = datetime.datetime.fromisoformat(day + 'T18:00:00+00:00'); more = {}; i = M.index('2026-12')
        while M.month(i) <= month: more[M.month(i)] = (jump, rate); i += 1
        good = lambda: ({'2026-11': -.03, **{m: v[0] for m, v in more.items()}}, {**{r['month']: float(r['unemployment']) for r in self.rows if r['unemployment']}, **{m: v[1] for m, v in more.items()}})
        column = lambda c, new: {**{r['month']: float(r[c]) for r in self.rows if r[c]}, **{m: new for m in more}}
        k = {'fred': good, 'bls': self.down, 'treasury': lambda today: (column('ten_year', 4.9), column('three_month', 3.7), {}), 'markets': lambda: (dict(MARKETS, names=odds, ladder=ladder), {}), 'delegates': lambda: count, 'forecasts': lambda: self.survey, 'output': lambda: self.made(day), 'margin': lambda: saved('kalshi_popular_vote.json'), **k}
        with redirect_stdout(io.StringIO()): return U.main(list(argv), now=now, root=self.root, **k)
    def made(self, day):
        out = dict(self.output); q = 4 * 2026 + 3
        while q <= M.index(day) // 3 - 1: out[f'{q // 4}Q{q % 4 + 1}'] = list(out.values())[-1] * 1.004; q += 1
        return out
    def page(self, name='index.html'): return U.text_of(os.path.join(self.root, 'docs', name))
    def nerdy(self): return self.page('methodology.html')
    def data(self): return json.loads(self.page('data.json'))

    def test_once_a_month(self):
        self.assertEqual(self.go('2026-12-22')[0], ['rebuilt by hand']); before = self.page('data.json'); rubio = [['Marco Rubio', .62], ['J.D. Vance', .2], ['Ron DeSantis', .1]]
        def none(*a): raise AssertionError('nothing but the jobs report is read between updates')
        for day in ('2026-12-22', '2026-12-23', '2027-01-07'): self.assertEqual(self.go(day, treasury=none, markets=none, delegates=none, forecasts=none, output=none, margin=none)[0], [])
        self.assertEqual(self.page('data.json'), before)
        self.assertEqual(self.go('2027-01-08', .03, 4.1, '2026-12', odds=rubio)[0], ['unemployment for December 2026']); self.assertIn('4.1% in December 2026', self.nerdy()); self.assertIn('Rubio 62%', self.nerdy()); self.assertIn('As of January 8, 2027', self.page()); self.assertIn('This is the update of January 8, 2027.', self.nerdy()); self.assertIn('Next: early February 2027.', self.page())
        self.assertEqual(self.go('2027-01-09', .03, 4.1, '2026-12', odds=ODDS)[0], []); self.assertIn('Rubio 62%', self.nerdy()); self.assertEqual(self.go('2027-01-09', .03, 4.1, '2026-12', argv=['--force'])[0], ['rebuilt by hand']); self.assertIn('Vance 32%', self.nerdy())
        self.assertEqual([r['date'] for r in M.table(os.path.join(self.root, 'data', 'history.csv'))], ['2026-12-22', '2027-01-08', '2027-01-09'])

    def test_a_report_that_does_not_come(self):
        self.go('2026-12-22'); self.assertEqual([self.go(day)[2] for day in ('2027-01-10', '2027-01-24', '2027-01-25')], [[], [], ['unemployment']]); self.assertEqual(self.go('2027-01-26', fred=self.down)[2], ['unemployment']); self.assertTrue(U.overdue('2028-09', datetime.date(2028, 11, 25)))
        self.assertEqual(self.go('2027-01-08', month='2026-12', rate=4.1, jump=.03, fred=self.down, bls=lambda today: ({'2026-11': -.03, '2026-12': .03}, {'2026-11': 4.0, '2026-12': 4.1}))[0], ['unemployment for December 2026'])

    def test_the_odds_move_the_page(self):
        self.go('2026-12-22'); before = self.data(); rubio = [['Marco Rubio', .62], ['J.D. Vance', .2], ['Ron DeSantis', .1]]; self.go('2026-12-22', odds=rubio, ladder={'Marco Rubio': (.58, .56), 'JD Vance': (.17, .16)}, argv=['--force']); after = self.data()
        self.assertGreater(after['pillars']['party']['chance'], before['pillars']['party']['chance']); self.assertGreater(after['chance']['R'], before['chance']['R']); self.assertIn('Rubio 62%, Vance 20%, DeSantis 10%', self.nerdy()); self.assertIn(f"Where the {after['pillars']['party']['answer']} comes from", self.page())
        rows = M.table(os.path.join(self.root, 'data', 'history.csv')); self.assertEqual(len(rows), 1); self.assertEqual((rows[0]['favorite'], rows[0]['unemployment_forecast']), ('Marco Rubio', '4.2')); self.assertGreater(int(rows[0]['delegate_markets']), 80)

    def test_a_new_survey(self):
        self.go('2026-12-22'); before = self.data(); self.survey += '2027Q1,4.0,5.0,4.5,4.9,4.8,4.6,,100,100.5\n'; self.assertEqual(self.go('2027-02-20')[0], []); self.go('2027-03-05', month='2027-02'); after = self.data()
        self.assertLess(after['pillars']['jobs']['chance'], before['pillars']['jobs']['chance']); self.assertIn('forecasters in February 2027. They expect a big rise from here. When they did before, a jump came ', self.nerdy()); self.assertIn('Professional forecasters expect 4.9% in 2028, a big rise from here. When they expected that before, a jump came ', self.page())

    def test_a_source_that_does_not_answer_is_asked_again(self):
        self.go('2026-12-22'); jan = dict(month='2026-12', rate=4.1, jump=.03); dead = dict(treasury=self.down, markets=self.down, delegates=self.down, forecasts=self.down, output=self.down, margin=self.down)
        news, trouble, late = self.go('2027-01-08', **jan, **dead); self.assertEqual((news, set(trouble), late), (['unemployment for December 2026'], {'interest rates', 'betting odds', 'delegates', 'forecasts', 'output', 'popular vote'}, [])); self.assertIn('4.1% in December 2026', self.nerdy()); self.assertIn('Not readable right now', self.nerdy()); self.assertNotIn('Betting on delegates', self.page())
        self.assertEqual(self.go('2027-01-09', **jan, **dead)[0], []); self.assertEqual(set(self.go('2027-01-11', **jan, **dead)[2]), {'interest rates', 'betting odds', 'delegates', 'forecasts', 'output', 'popular vote'})
        only = dict(dead, markets=lambda: (dict(MARKETS), {})); self.assertEqual(self.go('2027-01-12', **jan, **only)[0], ['caught up on betting odds']); self.assertIn('Vance 32%', self.nerdy()); self.assertIn('Betting on delegates', self.page())
        self.assertEqual(self.go('2027-01-12', **jan)[:2], (['caught up on delegates, forecasts, interest rates, output and popular vote'], {})); self.assertEqual(self.go('2027-01-12', **jan)[0], [])

    def test_the_bet_on_the_vote_is_kept_until_the_next_update(self):
        self.go('2026-12-22'); self.assertIn('Democrats by about 6', self.page()); with_it = self.data()['vote']['D']; self.assertEqual(M.table(os.path.join(self.root, 'data', 'history.csv'))[0]['bet_on_the_vote'], '5.8')
        self.assertIn('popular vote', self.go('2027-01-08', month='2026-12', margin=self.down)[1]); self.assertIn('Democrats by about 6', self.page()); self.assertEqual(self.go('2027-01-09', month='2026-12')[0], ['caught up on popular vote'])
        self.go('2027-03-20', month='2027-02', margin=self.down); self.assertIn('It cannot be read right now, so it is left out.', self.nerdy()); self.assertNotIn('Bettors on Kalshi', self.page()); self.assertLess(self.data()['vote']['D'], with_it)

    def test_a_market_that_does_not_answer_is_asked_again_for_three_days(self):
        self.go('2026-12-22'); half = {k: v for k, v in MARKETS.items() if k != 'ladder'}; jan = dict(month='2026-12', rate=4.1, jump=.03); poor = lambda: (dict(half), {'delegate markets': 'no answer'})
        self.go('2027-01-08', **jan, markets=poor); self.assertNotIn('Delegate markets', self.nerdy()); self.assertNotIn('Betting on delegates', self.page()); self.assertEqual(self.go('2027-01-09', **jan, markets=poor)[0], []); self.assertEqual(self.go('2027-01-10', **jan)[0], ['caught up on betting odds']); self.assertIn('Delegate markets', self.nerdy()); self.assertIn('Betting on delegates', self.page())
        feb = dict(month='2027-01', rate=4.1, jump=.03); self.go('2027-02-05', **feb, markets=poor); self.assertEqual(self.go('2027-02-09', **feb), ([], {}, []))      # after that it waits for the next report

    def test_the_first_ballot_settles_it(self):
        text = gzip.open(os.path.join(ROOT, 'tests', 'pages', 'green_2024_R.html.gz'), 'rt', encoding='utf-8', errors='replace').read(); july = dict(jump=.1, rate=4.2, month='2028-07')
        self.survey += ''.join(f'{y}Q{q},4.1,4.3,4.2,4.2,4.2,4.2,,100,102\n' for y in (2027, 2028) for q in (1, 2, 3, 4) if (y, q) < (2028, 4))
        still = {'leader': 'A B', 'won': 1700, 'awarded': 2400, 'total': 2429, 'ballot': None}; was = U.green; U.green = lambda t: dict(still) if t == 'counting' else was(t)
        try:
            self.assertEqual(self.go('2028-08-04', count='counting', **july)[0], ['unemployment for July 2028']); self.assertEqual(self.go('2028-08-20', count='counting', **july)[0], []); self.assertEqual(self.go('2028-08-30', count=text, **july)[0], ["the convention's vote"])
        finally: U.green = was
        p = self.data()['pillars']['party']; self.assertEqual((p['answer'], p['known']), ('Yes', True)); self.assertIn('won 98% of the delegates on the first ballot', self.page())
        self.assertEqual(self.go('2028-08-31', **july, markets=self.down, delegates=self.down)[:2], ([], {}))      # neither is needed any more
        self.assertEqual(self.go('2028-09-01', month='2028-08', jump=.1, rate=4.2, markets=self.down, delegates=self.down)[1], {})
        U.write(os.path.join(self.root, 'data', 'by_hand.json'), json.dumps({'open_split': 'The convention split in the open.'})); self.go('2028-09-02', month='2028-08', jump=.1, rate=4.2, count=text, argv=['--force']); self.assertIn('The call: Democrats', self.page())

    def test_a_convention_that_cannot_be_read(self):
        self.go('2026-12-22'); self.survey += ''.join(f'{y}Q{q},4.1,4.3,4.2,4.2,4.2,4.2,,100,102\n' for y in (2027, 2028) for q in (1, 2, 3, 4) if (y, q) < (2028, 4)); still = lambda: ({'leader': 'A B', 'won': 1700, 'awarded': 2400, 'total': 2429, 'ballot': None})
        was = U.green; U.green = lambda t: still()
        try: self.go('2028-09-01', month='2028-08', jump=.1, rate=4.2); self.assertIn('the convention', self.go('2028-09-18', month='2028-08', jump=.1, rate=4.2)[2])
        finally: U.green = was

    def test_the_main_page(self):
        self.go('2026-12-22'); t = self.page(); d = self.data(); one, two = d['pillars']['party'], d['pillars']['jobs']; self.assertNotIn('{{', t)
        for words in ('Right in 18 of the last 19 elections', 'it was right in 38 of 42 elections', 'the party in power split 5 times, and it lost all 5', 'it happened in 7 election years, and the party lost all 7', 'Two-party vote', 'Electoral votes', 'give or take 2.1 points', 'Why Democrats are favored', f"Each one probably will, but the chance that both do is only {d['both']}%.", 'It won only 2 of 19 times since 1860.', f"<b>{d['chance']['D']}%</b>Democrats win", f"<b>{d['chance']['R']}%</b>Republicans win", '&times;', f"The vote: Democrats by {d['vote']['D'] - d['vote']['R']:.1f} points", f"{d['vote']['D']}%", f"{d['votes']['D']}",
                      f"Where the {one['answer']} comes from", f"Where the {two['answer']} comes from", '<h3>No president running</h3>', '<h3>A big midterm loss</h3>', '<h3>Betting on delegates</h3>', '<h3>Interest rates</h3>', '<h3>What forecasters expect</h3>', 'Forecast: 4.2%', 'Bettors on Kalshi expect Democrats by about 6. That counts for 33%',
                      'Why do interest rates matter?', 'Higher rates work like a brake on the economy.', 'The Fed raises interest rates', 'Loans cost more', 'People buy less', 'Layoffs can follow', 'about 1.4 points more to borrow for ten years than for three months', 'the smallest it got was 0.5.', '<b>92%</b>when it stayed at 1 point or more', '<b>56%</b>when it got smaller than that', '<b>10%</b>when it went below zero', 'When will we know?', 'href="methodology.html"'): self.assertIn(words, t)
        self.assertEqual(t.count('<em>Now</em>'), 1); self.assertEqual(t.count('<h3>Why '), 1)
        for words in ('Rubio', 'DeSantis', 'recession in 2027', 'Recession odds', 'Sahm', 'Lichtman', 'log loss', 'hecked other ways', 'What to watch', 'Two years before</label>'): self.assertNotIn(words, t)          # what the forecast does not use, or only a few will want, is on the other page
        data = json.loads(re.search(r'id="data">(.*?)</script>', t, re.S).group(1)); self.assertEqual([e[0] for e in data['elections']], list(range(1952, 2025, 4))); self.assertEqual(data['now']['checked'], d['checked']); self.assertEqual(len(data['now']['page']), 8)
        self.assertEqual([e[0] for e in data['elections'] if not e[10]], [2016]); self.assertTrue(all(e[7] is not None for e in data['elections'])); self.assertEqual(sorted(re.findall(r'id="(\w+)" data-live', t)), ['est', 'fresh', 'jobs', 'lawn', 'party', 'scene', 'sign', 'when'])

    def test_the_methodology_page(self):
        self.go('2026-12-22'); t = self.nerdy(); self.assertNotIn('{{', t); r = M.record(ROWS)
        for words in ('fixes 2000 but breaks 1988', '23 of 23', '3 of 10 united', '7 of 8 united', 'Nine of these 10 came before 1972', 'Vance 32%, Rubio 24%, DeSantis 15%', 'None yet', 'On Kalshi the middle bet is Democrats by about 6', 'Two years before</label>', 'It picked 10 of 13 White House winners and missed 1988, 2016 and 2020.', 'If both pillars hold<b>Republicans 50.', 'If a pillar breaks<b>Democrats 5', 'Checked other ways', 'Tested and left out', '256 of 279 months', '89 of 158 months', '7 of 68 months'): self.assertIn(words, t)
        for label, (won, n) in (('No president running', (1, 8)), ('One term in office', (7, 10)), ('Two terms or more', (1, 9))): self.assertIn(f'>{label}</th><td>{won} of {n}</td>', t)
        self.assertEqual(t.count('<div class="tall">'), 13); table = re.search(r'<table class="every">(.*?)</table>', t, re.S).group(1); self.assertEqual([int(y) for y in re.findall(r'<th scope="row">(\d{4})</th>', table)], [e['year'] for e in ROWS]); self.assertEqual([int(y) for y in re.findall(r'<tr class=miss><th scope="row">(\d{4})', table)], r['missed'])
        ids = re.findall(r'<section id="([\w-]+)"', t); self.assertEqual(re.findall(r'<li><a href="#([\w-]+)"', t), ids); self.assertEqual(len(ids), 12)          # every section is in the contents, in order

    def test_the_road(self):
        line = lambda: re.findall(r'<polyline points="([^"]+)"/>', self.nerdy().split('<section id="so-far">')[1].split('</section>')[0])      # one drawing each for a wide, a middling and a narrow page
        self.go('2026-12-22'); self.assertEqual(line(), []); self.go('2027-01-08', month='2026-12'); self.assertEqual([len(p.split()) for p in line()], [2, 2, 2]); self.go('2027-01-20', month='2026-12', argv=['--force']); self.assertEqual([len(p.split()) for p in line()], [2, 2, 2])      # one point a month
        self.go('2027-02-05', month='2027-01'); self.assertEqual([len(p.split()) for p in line()], [3, 3, 3]); self.assertEqual(self.nerdy().count('class="done"'), 9); self.assertEqual(self.nerdy().count('class="to-go"'), 63); self.assertEqual(len(M.table(os.path.join(self.root, 'data', 'history.csv'))), 4)


class Pictures(unittest.TestCase):
    """Every picture on the page, at every stage of the race."""
    COUNT = {'leader': 'Marco Rubio', 'won': 1050, 'awarded': 1500, 'total': 2480}
    STAGES = {'now': (OPEN, CALM), 'no odds': (dict(OPEN, markets=None), CALM), 'a jump the year before': (OPEN, CALM + [(f'2027-{m:02d}', .6, 4.7) for m in range(1, 10)]), 'voting': (dict(OPEN, delegates=COUNT), y2028(.05, .1)), 'united': (dict(OPEN, united=True, why='All of them.'), y2028(*[.1] * 7)),
              'split': (dict(OPEN, united=False, why='Two of them fought.'), y2028(*[.1] * 7)), 'jumped': (dict(OPEN, delegates=COUNT), y2028(.1, .3, .6)), 'both held': (dict(OPEN, united=True, why='All of them.'), y2028(*[.1] * 10)), 'the day after': (dict(OPEN, united=True, why='All of them.'), y2028(*[.1] * 11))}
    def test_why(self):
        """The heading, the two pillars, what they come to and the odds say the same thing at every stage."""
        for name, head, say, total in (('now', 'Why Democrats are favored', 'Each one probably will, but the chance that both do is only ', '%'), ('a jump the year before', 'Why Democrats are favored', 'and the chance of that is only ', '%'), ('voting', 'Why Republicans are favored', 'and the chance of that is ', '%'), ('united', 'Why Republicans are favored', 'One already has, and the chance that the other does too is ', '%'),
                                       ('split', 'Why the call is Democrats', 'and one broke.', 'Broke'), ('jumped', 'Why the call is Democrats', 'and one broke.', 'Broke'), ('both held', 'Why the call is Republicans', 'and both did.', 'Held')):
            with self.subTest(name):
                party, jobs = self.STAGES[name]; d = M.reading(ROWS, later(jobs), party, jobs, GAP, DAY, bet=5.8); w = page.why(d, M.record(ROWS)); self.assertEqual(w['why_so'], head); self.assertIn(say, w['why_say']); last = w['why_terms'].split('class="term all"')[1]; self.assertIn(f"{d['both']}%" if total == '%' else total, last)
                if total == '%':
                    self.assertIn(f"{d['both']}%", w['why_say']); a, b = (100 if p['known'] else int(p['answer'].rstrip('%')) for p in d['pillars'].values())
                    self.assertEqual(d['both'], round(a * b / 100)); self.assertIn(f"{d['both']}% chance that both hold", d['vote_parts'][1][3]); self.assertIn(f"{d['both']}% chance that both pillars hold", d['how'])
                self.assertEqual([int(n) for n in re.findall(r'--p:(\d+)', w['why_odds'])], [d['chance']['D'], d['chance']['R']]); self.assertEqual(w['why_terms'].count('class="term'), 3); self.assertEqual('and not ' in w['why_note'], total == '%' and d['both'] != d['chance']['R'])
        self.assertEqual(M.both_shown({'known': None, 'chance': .6948}, {'known': None, 'chance': .5696}), 39); self.assertEqual(M.both_shown({'known': True, 'chance': 1.0}, {'known': None, 'chance': .57}), 57)         # 69% x 57% is 39%, not the 40% that the unrounded chances give
        two = M.reading(ROWS, later(y2028(.1, .3, .6)), dict(OPEN, united=False, why='x'), y2028(.1, .3, .6), GAP, DAY); self.assertIn('both broke.', page.why(two, M.record(ROWS))['why_say'])

    def test_every_stage(self):
        for name, (party, jobs) in self.STAGES.items():
            with self.subTest(name):
                d = M.reading(ROWS, later(jobs), party, jobs, GAP, max(DAY, datetime.date.fromisoformat(jobs[-1][0] + '-28')), bet=5.8); d['next'] = 'some month'; f = page.fields(ROWS, d, [['2026-12-22', 39], [d['date'], d['chance']['R']]]); drawn = ''.join(f[k] for k in page.RAW if k in f); one, two = d['pillars']['party'], d['pillars']['jobs']
                self.assertEqual(f['cases'].count('<li>'), 0 if d['kind'] == 'called' else 2)
                self.assertEqual(f['road'].count('<ellipse'), 3 * 24); self.assertEqual(f['columns'].count('<li'), 13)                                  # a stone for every month from December 2026 to November 2028
                for bad in ('nan', 'inf', 'None<', '--w:-', '--h0:-', 'width="-', 'height="-', 'h46v-', '+0<', '\u22120<'): self.assertNotIn(bad, drawn.replace('<b>None', ''))
                for p, k in ((one, 'party_steps'), (two, 'jobs_steps')):          # the pushes add up to the answer, in whole percent, and there are none once it is known
                    self.assertEqual(f[k] == '', p['known'] is not None)
                    if f[k]: shown = [page.number(x) for x in re.findall(r'<b>([^<]+)</b>', f[k])]; self.assertEqual(sum(shown[:-1]), shown[-1]); self.assertEqual(shown[-1], page.number(p['answer'])); self.assertEqual(f[k].count('<li'), len(p['steps']) + 1); self.assertTrue(4 <= len(p['steps']) <= 6)
                self.assertEqual('class="result"' in f['party_now'], one['known'] is not None); self.assertEqual('class="count"' in f['party_now'], one['known'] is None and bool(party['delegates'])); self.assertEqual('class="result"' in f['jobs_now'], two['known'] is not None)
                self.assertEqual('Forecast: ' in f['jobs_chart'], two['known'] is None and jobs[-1][0] < '2028-07'); self.assertEqual('Why do interest rates matter?' in f['rates'], two['known'] is None); before = jobs[-1][0] < '2028-01'
                self.assertEqual((f['rates'].count('<em>Now</em>'), f['rate_table'].count('(now)')), (int(before), int(before))); self.assertEqual('already climbing' in f['rate_table'], name == 'a jump the year before')          # the three counts are for the year ahead, and end when it begins
                self.assertEqual(f['when_cards'].count('<h3>'), 3); self.assertEqual('Next: early some month' in f['when_cards'], None in (one['known'], two['known'])); self.assertEqual(('It held.' in f['when_cards'], 'It broke.' in f['when_cards']), (True in (one['known'], two['known']), False in (one['known'], two['known'])))

    def test_no_push_gets_lost_in_rounding(self):
        """The steps are shown in whole percent; whatever the chances, they still add up to the answer."""
        for a in range(3, 98, 5):
            rows = [['a', a / 100 + .004, ''], ['b', a / 100 + .006, ''], ['c', (100 - a) / 100 - .0049, '']]; shown = [page.number(x) for x in re.findall(r'<b>([^<]+)</b>', page.steps(rows, f'{M.whole(rows[-1][1])}%', ''))]; self.assertEqual(sum(shown[:-1]), shown[-1], a)
        self.assertEqual(page.steps([], 'Yes', ''), '')

    def test_the_steps_end_at_the_estimate(self):
        d = M.reading(ROWS, ECO, OPEN, CALM, GAP, DAY, bet=5.8); steps = re.findall(r'<strong>([^<]+)</strong>', page.pushes(d['vote_parts'], 'R', d['vote']['R'])); self.assertAlmostEqual(sum(page.number(x) for x in steps[:-1]), page.number(steps[-1]), places=1); self.assertEqual(page.number(steps[-1]), d['vote']['R'])

    def test_the_line_unemployment_must_not_cross(self):
        j = M.reading(ROWS, ECO, OPEN, CALM, GAP, DAY)['pillars']['jobs']; self.assertEqual(j['line'][0][0], '2025-01'); self.assertEqual(j['line'][-1], ['2026-11', 4.1]); self.assertAlmostEqual(j['breaks'], min(v for m, v in j['line'] if m >= '2025-11') + .5, places=2); self.assertEqual([y for y, _ in j['views']], [2027, 2028])
        for i in range(ECO.last - 60, ECO.last + 1):                                  # the chart and the rule are the same thing: half a point above the low is a jump of 0.50
            if i in ECO.jump: self.assertAlmostEqual(ECO.average[i] - min(ECO.average[k] for k in range(i - 12, i) if k in ECO.average), ECO.jump[i], places=2)

    def test_election_day(self):
        self.assertEqual([page.vote_day(y).isoformat() for y in (2020, 2024, 2028, 2032)], ['2020-11-03', '2024-11-05', '2028-11-07', '2032-11-02'])


if __name__ == '__main__': unittest.main()
