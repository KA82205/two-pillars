"""python -m unittest discover tests"""
import datetime, io, json, os, re, shutil, sys, tempfile, unittest
from contextlib import redirect_stdout
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import model as M, page, update as U

ROWS = M.elections(); DAY = datetime.date(2026, 12, 22)
NOBODY = {'united': None, 'nominee': None, 'why': 'Not known yet. There is no nominee.'}
CALM = [('2026-11', -0.03, 4.0)]


def y2028(*jumps): return CALM + [(f'2028-{i + 1:02d}', j, 4.2) for i, j in enumerate(jumps)]
def primaries(state='not yet', value=None, evidence='', name=None, year=2028):
    return json.dumps({'year': year, 'nominees': {'Republican': {'name': name}}, 'keys': {'E04': {'state': state, 'value': value, 'evidence': evidence}}})


class Record(unittest.TestCase):
    def test_counts(self):
        r = M.record(ROWS)
        self.assertEqual([r[k] for k in ('new', 'old', 'all', 'vote_new', 'vote_old', 'vote_all')], [(18, 19), (20, 23), (38, 42), (18, 19), (22, 23), (40, 42)])
        self.assertEqual([r[k] for k in ('stood', 'broke', 'stood_new', 'broke_new', 'stood_vote', 'split', 'jumped', 'open')], [(21, 23), (2, 19), (8, 9), (0, 10), (23, 23), (0, 5), (0, 7), (8, 17)])
        self.assertEqual(r['missed'], [1876, 1880, 1888, 2000]); self.assertEqual(r['missed_vote'], [1880, 2016])

    def test_the_line_decides_the_economy_since_1952(self):
        for e in ROWS:
            if e['jump'] is not None: self.assertEqual(e['steady'], e['jump'] < M.LINE, e['year']); self.assertEqual(e['jump_month'] is None, e['steady'], e['year'])

    def test_time_in_office_does_not_help(self):
        with_it = lambda e: M.held(e) and e['years'] == 4
        self.assertEqual(sum(with_it(e) == e['won'] for e in ROWS if e['year'] >= 1952), 18); self.assertEqual(sum(with_it(e) == e['won'] for e in ROWS if e['year'] < 1952), 12)

    def test_the_2024_map(self):
        self.assertEqual(M.electoral_votes(M.NATION_2024), (226, 312)); self.assertEqual(sum(v for _, v, _ in M.states()), 538)

    def test_every_miss_is_explained(self):
        for e in ROWS: self.assertEqual(bool(e['note']), M.held(e) != e['won'] or M.held(e) != (e['vote'] > 0), e['year'])
        for e in ROWS: self.assertTrue(e['united'] or e['why'], e['year'])


class Reading(unittest.TestCase):
    def read(self, party=NOBODY, jobs=CALM, day=DAY): return M.reading(ROWS, party, jobs, day)

    def test_today(self):
        d = self.read(); self.assertEqual((d['headline'], d['kind'], d['call'], d['chance_words']), ('Leaning Democratic', 'lean', 'D', '2 in 3'))
        self.assertEqual(d['estimates']['broke'], {'party': 'D', 'margin': 2.4, 'votes': 308, 'other': 230}); self.assertEqual(d['estimates']['stood'], {'party': 'R', 'margin': 4.8, 'votes': 316, 'other': 222})

    def test_either_break_calls_it(self):
        for party, jobs in (({'united': False, 'nominee': 'A', 'why': ''}, CALM), (NOBODY, y2028(.1, .5)), ({'united': True, 'nominee': 'A', 'why': ''}, y2028(.1, .2, .6, .2))):
            d = self.read(party, jobs); self.assertEqual((d['kind'], d['call'], d['headline']), ('called', 'D', 'The call: Democrats'))

    def test_a_jump_before_the_year_does_not_count(self):
        d = self.read(jobs=[('2027-06', .8, 5.0)]); self.assertEqual(d['kind'], 'lean'); self.assertIn('only 2028 counts', d['answer_jobs']); self.assertFalse(d['steady_now'])

    def test_a_jump_after_october_does_not_count(self):
        d = self.read({'united': True, 'nominee': 'A', 'why': ''}, y2028(*[.1] * 10) + [('2028-11', .9, 5.0)]); self.assertEqual((d['kind'], d['call']), ('called', 'R'))

    def test_republicans_only_at_the_end(self):
        u = {'united': True, 'nominee': 'A', 'why': ''}
        for n in range(1, 10): self.assertEqual(self.read(u, y2028(*[.1] * n))['kind'], 'lean')
        self.assertEqual(self.read(u, y2028(*[.1] * 10))['headline'], 'The call: Republicans')

    def test_chances_move_the_right_way(self):
        p = [M.chances(ROWS, True, False, n)[1] for n in range(11)]; self.assertEqual(p, sorted(p)); self.assertLess(p[-1], .9)


class Reads(unittest.TestCase):
    def test_series(self):
        self.assertEqual(U.series('observation_date,UNRATE\n2026-10-01,4.1\n2026-11-01,.\n', 'UNRATE'), {'2026-10': 4.1})
        for bad in ('<html>', 'observation_date,OTHER\n2026-10-01,4.1\n', 'observation_date,UNRATE\n'):
            with self.assertRaises(U.Held): U.series(bad, 'UNRATE')

    def test_jump_is_the_sahm_rule(self):                 # the rates as first reported; the rule read 0.53 that July
        rate = {U.step('2023-01', i): v for i, v in enumerate([3.4, 3.6, 3.5, 3.4, 3.7, 3.6, 3.5, 3.8, 3.8, 3.9, 3.7, 3.7, 3.7, 3.9, 3.8, 3.9, 4.0, 4.1, 4.3])}
        self.assertAlmostEqual(U.jumps(rate)['2024-07'], .53, places=2)

    def test_checks(self):
        ok = lambda j, r, old=CALM: U.check_jobs({'2026-11': -.03, '2026-12': j}, {'2026-11': 4.0, '2026-12': r}, old, datetime.date(2027, 1, 9))
        self.assertEqual(ok(.03, 4.1)[-1], ('2026-12', .03, 4.1))
        with self.assertRaises(U.Held): ok(.03, 41)
        with self.assertRaises(U.Held): U.check_jobs({'2026-11': .6}, {'2026-11': 4.0}, CALM, DAY)
        with self.assertRaises(U.Held): U.check_jobs({'2026-05': .1}, {'2026-05': 4.0}, [], DAY)

    def test_party(self):
        self.assertEqual(U.read_party(primaries())['united'], None)
        d = U.read_party(primaries('settled', True, "Jane Doe won 71.4% of the delegates pledged to candidates.", 'Jane Doe')); self.assertEqual(d, {'united': True, 'nominee': 'Jane Doe', 'why': 'Yes. Jane Doe won 71.4% of the delegates.'})
        self.assertEqual(U.read_party(primaries('settled', False, 'Jane Doe won 58.0% of', 'Jane Doe'))['why'], 'No. Jane Doe won 58.0% of the delegates.')
        self.assertIn('disagree', U.read_party(primaries('conflict'))['why'])
        for bad in (primaries('failed'), primaries(year=2024), '{}'):
            with self.assertRaises(Exception): U.read_party(bad)

    def test_history_is_checked(self):
        s = {f"{e['year']}-{m:02d}": (e['jump'] if m == (e['jump_month'] or 3) else 0.0) for e in ROWS if e['year'] >= 1960 for m in range(1, 11)}
        self.assertEqual(U.check_history(s, ROWS), []); s['2004-05'] = .6; self.assertEqual(len(U.check_history(s, ROWS)), 1)


class Whole(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, 'data'), os.path.join(self.root, 'data'))
        for f in ('status.json',):
            if os.path.exists(os.path.join(self.root, 'data', f)): os.remove(os.path.join(self.root, 'data', f))
        U.save_jobs(CALM, os.path.join(self.root, 'data', 'jobs.csv'))
    def tearDown(self): shutil.rmtree(self.root)
    def go(self, day, jump=-.03, rate=4.0, month='2026-11', party=primaries(), fred=None, bls=None):
        now = datetime.datetime.fromisoformat(day + 'T18:00:00+00:00'); good = lambda: ({'2026-11': -.03, month: jump}, {'2026-11': 4.0, month: rate})
        def down(*a): raise OSError('no answer')
        with redirect_stdout(io.StringIO()): return U.main([], now=now, fred=fred or good, bls=bls or down, party_text=lambda: party, root=self.root)
    def page(self, name='index.html'): return U.text_of(os.path.join(self.root, 'docs', name))

    def test_days(self):
        self.assertEqual(self.go('2026-12-22')[0], ['daily check']); self.assertEqual(self.go('2026-12-22')[0], [])
        self.assertIn('unemployment for December 2026', self.go('2027-01-08', .03, 4.1, '2026-12')[0]); self.assertIn('It was 4.1% in December 2026', self.page())

    def test_a_dead_source_keeps_the_last_figure(self):
        def down(*a): raise OSError('no answer')
        self.go('2026-12-22'); news, trouble, late = self.go('2026-12-23', fred=down); self.assertIn('unemployment', trouble); self.assertEqual(late, []); self.assertIn('4.0% in November 2026', self.page())
        self.assertEqual(self.go('2026-12-26', fred=down)[2], ['unemployment'])
        self.assertEqual(self.go('2026-12-27', fred=down, bls=lambda today: ({'2026-11': -.03}, {'2026-11': 4.0}))[1], {})

    def test_by_hand(self):
        U.write(os.path.join(self.root, 'data', 'by_hand.json'), json.dumps({'open_split': 'The convention split in the open.'}))
        self.go('2028-08-30', .1, 4.2, '2028-07', primaries('settled', True, 'A won 70.0% of', 'A')); self.assertIn('The call: Democrats', self.page())

    def test_the_page(self):
        self.go('2026-12-22'); t = self.page(); self.assertNotIn('{{', t); r = M.record(ROWS)
        for words in ('Right in 18 of the last 19 elections', 'fixes 2000 but breaks 1988', 'Democrats by about 2', 'Dem. 308', 'Rep. 316', 'About 7 in 10 right now', 'Split 5 times', 'Jumped 7 times'): self.assertIn(words, t)
        data = json.loads(re.search(r'id="data">(.*?)</script>', t, re.S).group(1)); self.assertEqual(len(data['elections']), 42); self.assertEqual(json.loads(self.page('data.json'))['call'], 'D')
        self.assertEqual([e[0] for e in data['elections'] if not e[10]], r['missed_vote'])


if __name__ == '__main__': unittest.main()
