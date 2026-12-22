"""Reads the two things the page depends on, checks them, and rebuilds the site if anything is new.

  unemployment   the Sahm rule as reported each month (FRED, SAHMREALTIME) and the unemployment rate (FRED, UNRATE). If FRED
                 cannot be read, the rate comes from the Bureau of Labor Statistics and the jump is worked out from it
  the party      whether the nominee won two-thirds of the delegates, as Misery and Momentum reads it from The Green Papers
                 and Wikipedia (data/primaries.json there, key E04)

A figure that fails a check is not used: the page keeps the last good one, and the run says so. data/by_hand.json is the one
thing entered by hand: if the party fights in the open even though its nominee has two-thirds of the delegates, write what
happened in "open_split" and the party pillar breaks.

    python update.py             read, and save if there is something new or the day has changed
    python update.py --force     read and rebuild whatever happens
"""
import csv, datetime, io, json, os, re, sys, time, urllib.error, urllib.request
from zoneinfo import ZoneInfo
import model as M, page

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data')
FRED = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id={}&cosd={}'
BLS = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'
PARTY = 'https://raw.githubusercontent.com/KA82205/misery-and-momentum/main/data/primaries.json'
AGENT = {'User-Agent': 'Mozilla/5.0 (compatible; two-pillars/1.0; +https://github.com/KA82205/two-pillars)'}
KEEP_FROM = '2025-01'                                    # the months kept in data/jobs.csv
PATIENCE = 3                                             # days a source may be out of reach before the run is marked as failed


def text_of(path):
    with open(path, encoding='utf-8') as f: return f.read()


def write(path, text):
    with open(path, 'w', encoding='utf-8') as f: f.write(text)


class Held(Exception):
    """A figure that failed a check. It is not used."""


def get(url, data=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=dict(AGENT, **({'Content-Type': 'application/json'} if data else {})))
            with urllib.request.urlopen(req, timeout=30) as r: return r.read().decode('utf-8-sig')
        except urllib.error.HTTPError as err:
            if (err.code < 500 and err.code != 429) or i == tries - 1: raise
        except OSError:
            if i == tries - 1: raise
        time.sleep(3 * 2 ** i)


# ---------------------------------------------------------------- unemployment
def series(text, name):
    """{YYYY-MM: value} from a FRED download. A missing month is left out, never read as zero."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or len(rows[0]) != 2 or rows[0][1].strip() != name: raise Held(f'{name}: the download is not a table of this series')
    out = {}
    for r in rows[1:]:
        if len(r) == 2 and r[1].strip() not in ('', '.'):
            datetime.date.fromisoformat(r[0]); out[r[0][:7]] = float(r[1])
    if not out: raise Held(f'{name}: the download is empty')
    return out


def step(m, n):
    i = int(m[:4]) * 12 + int(m[5:7]) - 1 + n
    return f'{i // 12}-{i % 12 + 1:02d}'


def jumps(rate):
    """The Sahm rule from the unemployment rate: the three-month average less its lowest value of the twelve months before.
    A month that was never published is skipped; an average needs at least two of its three months."""
    avg = {}
    for m in rate:
        k = [rate[x] for x in (m, step(m, -1), step(m, -2)) if x in rate]
        if len(k) >= 2: avg[m] = sum(k) / len(k)
    out = {}
    for m in avg:
        before = [avg[step(m, -i)] for i in range(1, 13) if step(m, -i) in avg]
        if len(before) >= 10: out[m] = round(avg[m] - min(before) + 1e-9, 2)
    return out


def from_fred(read=get):
    jump = series(read(FRED.format('SAHMREALTIME', '1959-12-01')), 'SAHMREALTIME')
    rate = series(read(FRED.format('UNRATE', '2023-01-01')), 'UNRATE')
    return jump, rate


def from_bls(today, read=get):
    body = json.dumps({'seriesid': ['LNS14000000'], 'startyear': str(today.year - 2), 'endyear': str(today.year)}).encode()
    got = json.loads(read(BLS, body))
    if got.get('status') != 'REQUEST_SUCCEEDED' or not got.get('Results', {}).get('series'): raise Held('the Bureau of Labor Statistics gave no figures')
    rate = {}
    for o in got['Results']['series'][0].get('data') or []:
        if re.fullmatch(r'M(0[1-9]|1[0-2])', o.get('period') or ''):
            try: rate[f"{o['year']}-{o['period'][1:]}"] = float(o['value'])
            except (TypeError, ValueError): pass
    return jumps(rate), rate


def check_jobs(jump, rate, old, today):
    """The kept months as [(month, jump, rate)], after the checks."""
    new = [(m, jump[m], rate[m]) for m in sorted(jump) if m >= KEEP_FROM and m in rate]
    if not new: raise Held('unemployment: no month has both figures')
    for m, j, r in new:
        if not -8 <= j <= 15 or not 1 <= r <= 25: raise Held(f'unemployment: {m} reads {r:g}% and a jump of {j:g}, which cannot be right')
    had = {m: (j, r) for m, j, r in old}
    for m, j, r in new:
        if m in had and (abs(had[m][0] - j) > 0.15 or abs(had[m][1] - r) > 0.35): raise Held(f'unemployment: {m} read {had[m][1]:g}% ({had[m][0]:g}) and now reads {r:g}% ({j:g}), a larger change than these figures get')
    if old and new[-1][0] < old[-1][0]: raise Held(f'unemployment: the download stops at {new[-1][0]}, before the month already held')
    if new[-1][0] < step(today.isoformat()[:7], -4): raise Held(f'unemployment: nothing newer than {new[-1][0]}')
    return new


def check_history(jump, rows):
    """The jumps in data/elections.csv against the whole published series: what is typed there must be what was reported."""
    wrong = []
    for e in rows:
        if e['year'] < 1960: continue
        year = [(m, jump[f"{e['year']}-{m:02d}"]) for m in M.MONTHS if f"{e['year']}-{m:02d}" in jump]
        if len(year) < 10: continue
        peak = max(j for _, j in year); first = next((m for m, j in year if j >= M.LINE), None)
        if abs(max(peak, 0) - e['jump']) > 0.011 or first != e['jump_month']: wrong.append(f"{e['year']} is {e['jump']:g} (month {e['jump_month']}) in the table and {peak:g} (month {first}) in the series")
    return wrong


# ---------------------------------------------------------------- the party
def read_party(text):
    """{'united', 'nominee', 'why'} from Misery and Momentum's reading of the delegates."""
    d = json.loads(text)
    if d.get('year') != M.YEAR or not isinstance(d.get('keys', {}).get('E04'), dict): raise Held('the delegate reading is not for this election')
    key = d['keys']['E04']; who = (d.get('nominees', {}).get(M.ADJ[M.PARTY]) or {}).get('name'); state, value = key.get('state'), key.get('value')
    if state in ('settled', 'provisional') and value is not None:
        share = re.search(r'(\d{1,3}(?:\.\d)?)%', key.get('evidence') or ''); name = who or 'The nominee'
        won = f'won {share.group(1)}% of the delegates' if share else ('won at least two-thirds of the delegates' if value else 'got under two-thirds of the delegates')
        return {'united': bool(value), 'nominee': who, 'why': f"{'Yes' if value else 'No'}. {name} {won}."}
    if state == 'failed': raise Held('the delegate count could not be read')
    if state == 'conflict': return {'united': None, 'nominee': who, 'why': 'Not settled. The sources on the delegate count disagree.'}
    return {'united': None, 'nominee': who, 'why': f'Not known yet. {who} has a majority of the delegates, but the count is not final.' if who else 'Not known yet. There is no nominee.'}


def by_hand(party, path=os.path.join(D, 'by_hand.json')):
    try: split = str(json.loads(text_of(path)).get('open_split') or '').strip()
    except FileNotFoundError: split = ''
    return dict(party, united=False, why='No. ' + split) if split else party


# ---------------------------------------------------------------- keeping and saving
def load_jobs(path=os.path.join(D, 'jobs.csv')):
    return [(r['month'], float(r['jump']), float(r['rate'])) for r in csv.DictReader(io.StringIO(text_of(path)))] if os.path.exists(path) else []


def save_jobs(jobs, path=os.path.join(D, 'jobs.csv')):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['month', 'jump', 'rate']); w.writerows([m, f'{j:.2f}', f'{r:.1f}'] for m, j, r in jobs)


def out(key, value):
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f: f.write(f'{key}={value}\n')


def main(argv, now=None, fred=from_fred, bls=from_bls, party_text=lambda: get(PARTY), root=HERE):
    now = now or datetime.datetime.now(datetime.timezone.utc); today = now.astimezone(ZoneInfo('America/New_York')).date()
    data = lambda *p: os.path.join(root, 'data', *p); rows = M.elections(data('elections.csv'))
    status = json.loads(text_of(data('status.json'))) if os.path.exists(data('status.json')) else {}
    old = load_jobs(data('jobs.csv')); jobs, trouble, news, wrong = old, {}, [], []
    try:
        jump, rate = fred(); wrong = check_history(jump, rows); jobs = check_jobs(jump, rate, old, today)
    except Exception as first:
        try: jobs = check_jobs(*bls(today), old, today); print(f'FRED: {first}. The Bureau of Labor Statistics was read instead.')
        except Exception as second: trouble['unemployment'] = f'{first}; then {second}'
    before = status.get('party') or {'united': None, 'nominee': None, 'why': 'Not known yet. There is no nominee.'}; party = before
    try: party = read_party(party_text())
    except Exception as err: trouble['delegates'] = str(err)
    if not jobs: raise SystemExit('No unemployment figure has ever been read; nothing can be shown.')
    if jobs != old: news.append('unemployment for ' + M.month_name(jobs[-1][0]) if not old or jobs[-1][0] != old[-1][0] else 'unemployment, revised')
    if party != before: news.append('the nomination')
    if wrong: trouble['history'] = '; '.join(wrong)
    since = {k: (status.get('trouble', {}).get(k) or {}).get('since', today.isoformat()) for k in trouble}
    late = [k for k, d in since.items() if k == 'history' or (today - datetime.date.fromisoformat(d)).days >= PATIENCE]
    if status.get('saved') != today.isoformat(): news.append('daily check')
    if '--force' in argv and not news: news.append('rebuilt by hand')
    for k, v in trouble.items(): print(f'NOT READ  {k}: {v}')
    if news:
        shown = M.reading(rows, by_hand(party, data('by_hand.json')), jobs, today)
        shown.update(checked=now.strftime('%Y-%m-%dT%H:%MZ'), trouble=sorted(trouble))
        save_jobs(jobs, data('jobs.csv'))
        write(data('status.json'), json.dumps({'saved': today.isoformat(), 'checked': shown['checked'], 'party': party,
                                               'trouble': {k: {'since': since[k], 'what': v} for k, v in trouble.items()}}, ensure_ascii=False, indent=1) + '\n')
        page.build(rows, shown, docs=os.path.join(root, 'docs'))
        print('Saved:', ', '.join(news), '|', shown['headline'], '|', shown['text'])
    else: print('Nothing new.')
    out('changed', 'true' if news else 'false'); out('what', ', '.join(news)); out('alert', 'true' if late else 'false')
    return news, trouble, late


if __name__ == '__main__': main(sys.argv[1:])
