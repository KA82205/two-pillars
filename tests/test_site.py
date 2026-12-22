"""python -m unittest discover tests"""
import datetime, gzip, io, json, os, re, shutil, sys, tempfile, unittest, urllib.error
from contextlib import redirect_stdout
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import model as M, page, update as U

ROWS, SWINGS, ECO = M.elections(), M.midterm_swings(), M.Economy(); NOMS = M.nominations(ROWS, SWINGS); DAY = datetime.date(2026, 12, 22)
CALM = [('2026-11', -0.03, 4.0)]; GAP = {'low': 0.53, 'now': 1.2, 'date': '2026-12-18'}
ODDS = [['J.D. Vance', 0.32], ['Marco Rubio', 0.24], ['Ron DeSantis', 0.15]]
OPEN = {'united': None, 'why': '', 'odds': ODDS, 'delegates': None}


def y2028(*jumps): return CALM + [(f'2028-{i + 1:02d}', j, 4.2) for i, j in enumerate(jumps)]
def later(jobs):
    """The monthly table carried on to the last month of `jobs`, at a calm rate, so that a reading can be taken then."""
    rows = M.table(os.path.join(ROOT, 'data', 'monthly.csv')); rows = [r for r in rows if r['month'] <= '2026-11']; i = M.index('2026-12')
    while M.month(i) <= jobs[-1][0]: rows.append({'month': M.month(i), 'unemployment': '4.1', 'ten_year': '5.0', 'three_month': '3.7'}); i += 1
    return M.Economy(rows)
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
        self.assertEqual(M.electoral_votes(M.NATION), (226, 312)); self.assertEqual(sum(v for _, v, _ in M.states()), 538)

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

    def test_odds_move_it_a_little(self):
        p = [M.with_odds(.67, t) for t in (.1, .3, .5, .7, .9, .99)]; self.assertEqual(p, sorted(p)); self.assertAlmostEqual(p[2], .67); self.assertGreater(p[0], .5); self.assertLess(p[-1], .87); self.assertEqual(M.with_odds(.67, None), .67)

    def test_delegates_on_past_contests(self):          # the count when the primaries were over, against what the first ballot did
        for name, rules, top, two_thirds in (('2016_R', True, .95, True), ('2016_D', False, .97, False), ('2020_D', False, .98, True), ('2024_R', True, .98, True)):
            g = green(name); year, party = int(name[:4]), name[-1]; p = M.with_delegates(M.with_odds(M.unite(NOMS, year, party, True, SWINGS.get((year, party))), top), g['won'], g['awarded'], g['total'], rules)
            self.assertEqual(p > .5, two_thirds, name); self.assertEqual(g['ballot'][1] / g['total'] >= 2 / 3, two_thirds, name)

    def test_delegates_start_where_the_odds_leave_off(self):
        self.assertAlmostEqual(M.with_delegates(.7, 1, 1, 2480), .7, delta=.03); self.assertGreater(M.with_delegates(.7, 1700, 1800, 2480), .99); self.assertLess(M.with_delegates(.7, 900, 2400, 2480), .1)


class Jobs(unittest.TestCase):
    def test_the_monthly_table(self):
        self.assertGreater(len(ECO.jump), 900); self.assertAlmostEqual(ECO.jump[M.index('2009-06')], 4.0, delta=.3); self.assertLess(ECO.low[M.index('2023-06')], -1); self.assertGreater(ECO.low[M.index('2010-06')], 2.5)

    def test_steady(self):
        t = M.index('2026-11'); at = lambda lead, jump, low: ECO.steady(t, lead, 10, jump, low)
        self.assertTrue(.55 < at(14, 0, .53) < .75); self.assertLess(at(14, 0, -1), .3); self.assertGreater(at(14, 0, 2.5), .85); self.assertEqual(at(14, 0, 2.5), at(14, 0, 1.5))      # the curve, far ahead
        self.assertLess(at(1, .45, .5), at(1, 0, .5) - .2); self.assertGreater(at(1, 0, 1.2), .85)                                    # the jump, close by

    def test_look_back(self):
        early = M.look_back(ROWS, NOMS, SWINGS, ECO, M.index('2026-11')); self.assertEqual(early[1], 13); self.assertTrue(8 <= early[0] <= 10); self.assertTrue(2.2 < early[2] < 3)
        end = M.look_back(ROWS, NOMS, SWINGS, ECO, M.index('2028-10'), True); self.assertEqual(end[0], 12); self.assertLess(end[2], 2)

    def test_nothing_after_the_fact_is_used(self):      # a reading for 1988 must not change if everything since is wiped out
        cut = [r for r in M.table(os.path.join(ROOT, 'data', 'monthly.csv')) if r['month'] <= '1986-11']; t = M.index('1986-11')
        self.assertAlmostEqual(M.Economy(cut).steady(t, 14, 10), ECO.steady(t, 14, 10), places=9)
        before = [d for d in NOMS if d['year'] < 1988]; self.assertAlmostEqual(M.unite(before, 1988, 'R', True, -1.1), M.unite(NOMS, 1988, 'R', True, -1.1), places=9)
        self.assertAlmostEqual(M.size([e for e in ROWS if e['year'] < 1988], 1988), M.size(ROWS, 1988), places=9)


class Reading(unittest.TestCase):
    def read(self, party=OPEN, jobs=CALM, day=DAY, gap=GAP): return M.reading(ROWS, later(jobs), party, jobs, gap, day)

    def test_today(self):
        d = self.read(); self.assertEqual((d['headline'], d['call']), ('Leaning Democratic', 'D')); self.assertEqual(sum(d['chance'].values()), 100); self.assertAlmostEqual(sum(d['vote'].values()), 100); self.assertEqual(sum(d['votes'].values()), 538)
        self.assertTrue(50 < d['vote']['D'] < 51); self.assertIn(f"Estimated vote: Democrats {d['vote']['D']}%, Republicans {d['vote']['R']}%.", d['text']); self.assertEqual(d['cases']['stood']['votes'], {'D': 226, 'R': 312}); self.assertEqual(d['cases']['broke']['votes'], {'D': 308, 'R': 230})

    def test_either_break_calls_it(self):
        for party, jobs in ((dict(OPEN, united=False, why='Split.'), CALM), (OPEN, y2028(.1, .5)), (dict(OPEN, united=True, why='Yes.'), y2028(.1, .2, .6, .2))):
            d = self.read(party, jobs); self.assertEqual((d['kind'], d['headline']), ('called', 'The call: Democrats')); self.assertEqual(d['chance'], {'R': 12, 'D': 88})

    def test_a_jump_before_the_year_does_not_count(self):
        d = self.read(jobs=[('2027-06', .8, 5.0)]); self.assertNotEqual(d['kind'], 'called'); self.assertIn('only 2028 counts', str(d['pillars']['jobs']['parts'])); self.assertLess(d['pillars']['jobs']['chance'], .5)

    def test_a_jump_after_october_does_not_count(self):
        d = self.read(dict(OPEN, united=True, why='Yes.'), y2028(*[.1] * 10) + [('2028-11', .9, 5.0)]); self.assertEqual((d['kind'], d['call']), ('called', 'R'))

    def test_republicans_are_called_only_at_the_end(self):
        u = dict(OPEN, united=True, why='Yes.'); p = []
        for n in range(1, 10): d = self.read(u, y2028(*[.1] * n)); self.assertNotEqual(d['kind'], 'called'); p.append(d['chance']['R'])
        self.assertGreater(p[-1], p[0]); d = self.read(u, y2028(*[.1] * 10)); self.assertEqual(d['headline'], 'The call: Republicans'); self.assertEqual(d['pillars']['jobs']['answer'], 'Yes')

    def test_words(self):
        self.assertEqual([M.family(n) for n in ('J.D. Vance', 'Donald Trump Jr.', 'Marco Rubio')], ['Vance', 'Trump Jr.', 'Rubio']); self.assertEqual([M.an(n) for n in (8, 11, 18, 43, 81)], ['an 8%', 'an 11%', 'an 18%', 'a 43%', 'an 81%']); self.assertEqual(M.signed(-.003), '0.00')
        far = self.read(dict(OPEN, odds=[['Marco Rubio', .97], ['J.D. Vance', .02], ['A B', .01]], delegates={'leader': 'Marco Rubio', 'won': 1700, 'awarded': 1900, 'total': 2480}), y2028(.1)); text = str(far['pillars']['party']['parts'])
        for w in ('Rubio is far ahead', 'before any delegates are counted', '1,700 of 1,900', 'already two-thirds'): self.assertIn(w, text)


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
        names, read, why = U.from_markets(one); self.assertEqual((list(read), len(why)), (['Kalshi'], 1)); self.assertEqual(read['Kalshi']['Marco Rubio'], .26); self.assertEqual(names[0][0], 'JD Vance')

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
        U.save_table(at('monthly.csv'), rows[0].keys(), [r.values() for r in rows]); self.rows = rows; U.write(at('by_hand.json'), '{"open_split": ""}')
    def tearDown(self): shutil.rmtree(self.root)
    def down(self, *a): raise OSError('no answer')
    def go(self, day, jump=-.03, rate=4.0, month='2026-11', odds=ODDS, count='', argv=(), **k):
        now = datetime.datetime.fromisoformat(day + 'T18:00:00+00:00'); more = {}; i = M.index('2026-12')
        while M.month(i) <= month: more[M.month(i)] = (jump, rate); i += 1
        good = lambda: ({'2026-11': -.03, **{m: v[0] for m, v in more.items()}}, {**{r['month']: float(r['unemployment']) for r in self.rows if r['unemployment']}, **{m: v[1] for m, v in more.items()}})
        column = lambda c, new: {**{r['month']: float(r[c]) for r in self.rows if r[c]}, **{m: new for m in more}}
        k = {'fred': good, 'bls': self.down, 'treasury': lambda today: (column('ten_year', 4.9), column('three_month', 3.7), {}), 'markets': lambda: (odds, {'Kalshi': dict(odds), 'Polymarket': dict(odds)}, []), 'delegates': lambda: count, **k}
        with redirect_stdout(io.StringIO()): return U.main(list(argv), now=now, root=self.root, **k)
    def page(self, name='index.html'): return U.text_of(os.path.join(self.root, 'docs', name))
    def data(self): return json.loads(self.page('data.json'))

    def test_days(self):
        self.assertEqual(self.go('2026-12-22')[0], ['the numbers moved', 'daily check']); self.assertEqual(self.go('2026-12-22')[0], []); self.assertEqual(self.go('2026-12-22', argv=['--force'])[0], ['rebuilt by hand'])
        self.assertIn('unemployment for December 2026', self.go('2027-01-08', .03, 4.1, '2026-12')[0]); self.assertIn('4.1% in December 2026', self.page())

    def test_the_odds_move_the_page(self):
        self.go('2026-12-22'); before = self.data(); self.assertEqual(self.go('2026-12-22', odds=[['Marco Rubio', .62], ['J.D. Vance', .2], ['Ron DeSantis', .1]])[0], ['the numbers moved']); after = self.data()
        self.assertGreater(after['pillars']['party']['chance'], before['pillars']['party']['chance']); self.assertGreater(after['chance']['R'], before['chance']['R']); self.assertIn('Rubio 62%, Vance 20%, DeSantis 10%', self.page())
        self.assertEqual(self.go('2026-12-22', odds=[['Marco Rubio', .6201], ['J.D. Vance', .2], ['Ron DeSantis', .1]])[0], [])      # a move too small to show is not saved
        rows = M.table(os.path.join(self.root, 'data', 'history.csv')); self.assertEqual(len(rows), 1); self.assertEqual(rows[0]['favorite'], 'Marco Rubio')

    def test_dead_sources_keep_the_last_figures(self):
        self.go('2026-12-22'); was = self.data(); dead = dict(fred=self.down, treasury=self.down, markets=self.down, delegates=self.down)
        news, trouble, late = self.go('2026-12-23', **dead); self.assertEqual(set(trouble), {'unemployment', 'interest rates', 'betting odds', 'delegates'}); self.assertEqual(late, []); self.assertEqual(self.data()['chance'], was['chance'])
        self.assertEqual(len(self.go('2026-12-26', **dead)[2]), 4); self.go('2027-01-02', **dead); self.assertIn('Not readable right now', self.page())
        self.assertEqual(self.go('2027-01-03', fred=self.down, bls=lambda today: ({'2026-11': -.03}, {'2026-11': 4.0}))[1], {}); self.assertIn('Vance 32%', self.page())

    def test_the_first_ballot_settles_it(self):
        text = gzip.open(os.path.join(ROOT, 'tests', 'pages', 'green_2024_R.html.gz'), 'rt', encoding='utf-8', errors='replace').read()
        self.go('2028-08-30', .1, 4.2, '2028-07', count=text); p = self.data()['pillars']['party']; self.assertEqual((p['answer'], p['known']), ('Yes', True)); self.assertIn('won 98% of the delegates on the first ballot', self.page())
        self.assertEqual(self.go('2028-08-30', .1, 4.2, '2028-07', markets=self.down, delegates=self.down)[1], {})      # neither is needed any more
        U.write(os.path.join(self.root, 'data', 'by_hand.json'), json.dumps({'open_split': 'The convention split in the open.'})); self.go('2028-08-31', .1, 4.2, '2028-07', count=text); self.assertIn('The call: Democrats', self.page())

    def test_the_page(self):
        self.go('2026-12-22'); t = self.page(); d = self.data(); self.assertNotIn('{{', t); self.assertNotIn('class="picks"', t)
        for words in ('Right in 18 of the last 19 elections', 'fixes 2000 but breaks 1988', 'Split 5 times', 'Jumped 7 times', '23 of 23', 'Two-party vote', 'Electoral votes', 'Vance 32%, Rubio 24%, DeSantis 15%', f"{d['vote']['D']}%", f"{d['chance']['R']}%", 'None yet'): self.assertIn(words, t)
        data = json.loads(re.search(r'id="data">(.*?)</script>', t, re.S).group(1)); self.assertEqual(len(data['elections']), 42); self.assertEqual(data['now']['checked'], d['checked'])
        self.assertEqual([e[0] for e in data['elections'] if not e[10]], M.record(ROWS)['missed_vote']); ids = re.findall(r'id="(\w+)" data-live', t); self.assertEqual(sorted(ids), ['est', 'fresh', 'gauge', 'lawn', 'scene', 'sign'])

    def test_the_line_of_past_readings(self):
        self.go('2026-12-22'); self.assertNotIn('has moved</h3>', self.page()); day = datetime.date(2026, 12, 23)
        for i in range(page.ENOUGH): self.go((day + datetime.timedelta(i)).isoformat())
        self.assertIn('How the chance for Republicans has moved', self.page()); self.assertEqual(len(M.table(os.path.join(self.root, 'data', 'history.csv'))), page.ENOUGH + 1)


if __name__ == '__main__': unittest.main()
