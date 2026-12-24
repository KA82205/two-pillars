"""Keeps the site up to date: once a month, when the jobs report comes out, everything the page depends on is read, checked
and put together again.

  unemployment     the Sahm rule as reported each month (FRED, SAHMREALTIME) and the unemployment rate (FRED, UNRATE). If FRED
                   cannot be read, the rate comes from the Bureau of Labor Statistics and the jump is worked out from it
  interest rates   ten-year and three-month Treasury rates: by the month (FRED, GS10 and TB3MS), and by the day for the month
                   that is not over (DGS10 and DTB3)
  output           real GDP per person, by the quarter (FRED, A939RX0Q048SBEA)
  forecasts        unemployment and growth as the Survey of Professional Forecasters expects them (Federal Reserve Bank of
                   Philadelphia, four times a year), from the copy that Misery and Momentum keeps and checks
  betting odds     who wins the party's nomination, on Polymarket and Kalshi: the average of the two, or the one that answers.
                   From Kalshi also how many delegates each candidate will win, and who wins each state's primary
  popular vote     Kalshi's market on the margin of the popular vote: the middle of what bettors expect
  recession odds   Kalshi's market on a recession in the year ahead. The page only shows it, so nothing waits for it
  delegates        The Green Papers' count for the party, and the convention's first ballot once it has voted

It runs a few times a day, but only to ask whether the report is out; if not, it stops there. From July of the election year
it also asks whether the convention has voted, and updates the page the day it has. A figure that fails a check is not used:
the page keeps the last good one (odds only for a week), and that source is asked again on the next runs. data/by_hand.json
is the one thing entered by hand: if the party fights in the open even though its nominee has two-thirds of the delegates,
write what happened in "open_split" and the party pillar breaks; "united" (true or false) settles the pillar if the
convention's vote cannot be read.

    python update.py             update if the month's jobs report is out, or the convention has voted
    python update.py --force     update whatever the day
"""
import csv, datetime, html, io, json, os, re, sys, time, urllib.error, urllib.request
from zoneinfo import ZoneInfo
import model as M, page

HERE = os.path.dirname(os.path.abspath(__file__))
FRED = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id={}&cosd={}'
BLS = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'
POLYMARKET = f'https://gamma-api.polymarket.com/events?slug={M.ADJ[M.PARTY].lower()}-presidential-nominee-{M.YEAR}'
KALSHI = 'https://api.elections.kalshi.com/trade-api/v2/events?limit=100&status=open&with_nested_markets=true&series_ticker='
NOMINEE, COUNTS, STATES, MARGIN, RECESSION = f'KXPRESNOM{M.PARTY}', f'KX{M.PARTY}PRESDELCOUNT', f'KX{M.PARTY}PRESPRIMARY', 'POPVOTEMOV', 'KXRECSSNBER'
SURVEY = 'https://raw.githubusercontent.com/KA82205/misery-and-momentum/main/data/economy/spf.csv'
GREEN = f'https://www.thegreenpapers.com/P{M.YEAR % 100}/{M.PARTY}'
AGENT = {'User-Agent': 'Mozilla/5.0 (compatible; two-pillars/1.0; +https://github.com/KA82205/two-pillars)'}
KEEP_FROM = '2025-01'                                    # the months kept in data/jobs.csv
PATIENCE = 3                                             # days a source may be out of reach before a run is marked as failed
CONVENTIONS = datetime.date(M.YEAR, 7, 1)                # from this day on every run asks whether the convention has voted
STALE = 7                                                # days after which old odds are left out
KEPT = 45                                                # and days after which the bet on the popular vote is: long enough to stand until the next update


class Held(Exception):
    """A figure that failed a check. It is not used."""


def text_of(path):
    with open(path, encoding='utf-8') as f: return f.read()


def write(path, text):
    with open(path, 'w', encoding='utf-8') as f: f.write(text)


def get(url, data=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=dict(AGENT, **({'Content-Type': 'application/json'} if data else {})))
            with urllib.request.urlopen(req, timeout=30) as r: return r.read().decode('utf-8-sig', 'replace')
        except urllib.error.HTTPError as err:
            if (err.code < 500 and err.code != 429) or i == tries - 1: raise
        except OSError:
            if i == tries - 1: raise
        time.sleep(3 * 2 ** i)


# ---------------------------------------------------------------- unemployment
def by_day(text, name):
    """{YYYY-MM-DD: value} from a FRED download. A missing day or month is left out, never read as zero."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or len(rows[0]) != 2 or rows[0][1].strip() != name: raise Held(f'{name}: the download is not a table of this series')
    out = {}
    for r in rows[1:]:
        if len(r) == 2 and r[1].strip() not in ('', '.'): out[datetime.date.fromisoformat(r[0]).isoformat()] = float(r[1])
    if not out: raise Held(f'{name}: the download is empty')
    return out


def series(text, name): return {d[:7]: v for d, v in by_day(text, name).items()}


def from_fred(read=get):
    return series(read(FRED.format('SAHMREALTIME', '1959-12-01')), 'SAHMREALTIME'), series(read(FRED.format('UNRATE', '1948-01-01')), 'UNRATE')


def from_bls(today, read=get):
    body = json.dumps({'seriesid': ['LNS14000000'], 'startyear': str(today.year - 2), 'endyear': str(today.year)}).encode()
    got = json.loads(read(BLS, body))
    if got.get('status') != 'REQUEST_SUCCEEDED' or not got.get('Results', {}).get('series'): raise Held('the Bureau of Labor Statistics gave no figures')
    rate = {}
    for o in got['Results']['series'][0].get('data') or []:
        if re.fullmatch(r'M(0[1-9]|1[0-2])', o.get('period') or ''):
            try: rate[f"{o['year']}-{o['period'][1:]}"] = float(o['value'])
            except (TypeError, ValueError): pass
    return M.jumps(rate), rate


def step(m, n): return M.month(M.index(m) + n)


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


# ---------------------------------------------------------------- interest rates
def from_treasury(today, read=get):
    """(ten-year by month, three-month by month, {day: ten-year less three-month} for the last months)"""
    since = (today.replace(day=1) - datetime.timedelta(days=70)).isoformat()
    ten, bill = by_day(read(FRED.format('DGS10', since)), 'DGS10'), by_day(read(FRED.format('DTB3', since)), 'DTB3')
    return series(read(FRED.format('GS10', '1953-04-01')), 'GS10'), series(read(FRED.format('TB3MS', '1948-01-01')), 'TB3MS'), {d: round(ten[d] - bill[d], 2) for d in ten if d in bill}


# ---------------------------------------------------------------- output
def from_output(read=get):
    """Real GDP per person, {'YYYYQn': dollars}"""
    return {f'{m[:4]}Q{(int(m[5:]) + 2) // 3}': v for m, v in series(read(FRED.format('A939RX0Q048SBEA', '1947-01-01')), 'A939RX0Q048SBEA').items()}


def check_output(new, old, today):
    """The quarters as [(quarter, dollars)], after the checks. The whole series is restated every few years, in the dollars of a
    later year, so what is compared with the kept one is growth."""
    num = lambda q: 4 * int(q[:4]) + int(q[5]) - 1; rows = sorted(new.items()); had = {q: float(v) for q, v in old}
    if len(rows) < 300 or [num(q) for q, _ in rows] != list(range(num(rows[0][0]), num(rows[0][0]) + len(rows))): raise Held('output: quarters are missing')
    for (_, a), (q, b) in zip(rows, rows[1:]):
        if a <= 0 or not 0.85 < b / a < 1.15: raise Held(f'output: {q} cannot be right')
    for (p, a), (q, b) in zip(rows[:-16], rows[8:-8]):
        if p in had and q in had and abs(b / a - had[q] / had[p]) > 0.03: raise Held(f'output: growth up to {q} has changed by more than it should')
    if old and num(rows[-1][0]) < num(old[-1][0]): raise Held(f'output: the download stops at {rows[-1][0]}, before the quarter already held')
    if M.index(today.isoformat()) // 3 - num(rows[-1][0]) > 2: raise Held(f'output: nothing newer than {rows[-1][0]}')
    return [(q, f'{v:g}') for q, v in rows]


def merge(old, what, new, most, least):
    """The monthly table with one column renewed: {month: {column: value}}. Nothing already held may change by more than `most`,
    and the series may not come back short."""
    bad = [m for m, v in new.items() if not -1 <= v <= 25]
    if bad: raise Held(f'{what}: {bad[0]} reads {new[bad[0]]:g}, which cannot be right')
    had = {m: r[what] for m, r in old.items() if r.get(what) is not None}
    if len(new) < max(least, len(had) if least else 0): raise Held(f'{what}: only {len(new)} months came back')
    for m, v in new.items():
        if m in had and abs(had[m] - v) > most: raise Held(f'{what}: {m} read {had[m]:g} and now reads {v:g}, a larger change than these figures get')
    out = {m: dict(r) for m, r in old.items()}
    for m, v in new.items(): out.setdefault(m, {})[what] = v
    return out


COLUMNS = ('unemployment', 'ten_year', 'three_month')
def load_monthly(path): return {r['month']: {c: float(r[c]) if r[c] else None for c in COLUMNS} for r in M.table(path)} if os.path.exists(path) else {}
def monthly_rows(t): return [{'month': m, **{c: '' if t[m].get(c) is None else f'{t[m][c]:g}' for c in COLUMNS}} for m in sorted(t)]


def gap_now(eco, daily, today):
    """{'low', 'now', 'date'}: the smallest monthly gap of the twelve months that end with this one, and the latest day's. Days
    stand in for the months the Treasury has no average for yet."""
    gap = dict(eco.gap); after = {}
    for d, v in daily.items():
        if M.index(d) > max(gap): after.setdefault(M.index(d), []).append(v)
    gap.update({i: sum(v) / len(v) for i, v in after.items()}); here = min(max(gap), M.index(today.isoformat())); low = M.lowest(gap, here)
    if low is None: raise Held('interest rates: fewer than six of the last twelve months are known')
    day = max(daily) if daily else None
    return {'low': round(low, 2), 'now': daily[day] if day else round(gap[here], 2), 'date': day or M.month(here)}


# ---------------------------------------------------------------- betting odds
NOBODY = re.compile(r'(?i)^(other|another|someone else|no one|nobody|none|field|any other|(person|candidate|individual|option) \w{1,2})\b')


def price(bid, ask, *rest, widest=0.1):
    """Halfway between the best offer to buy and to sell. If the two are far apart or one is missing, the last price, kept between them."""
    number = lambda x: float(x) if x not in (None, '') else 0.0
    bid, ask = number(bid), number(ask)
    if 0 < bid < ask < 1 and ask - bid < widest + 1e-6: return (bid + ask) / 2
    last = next((number(x) for x in rest if 0 < number(x) < 1), None)
    return None if last is None else max(bid, min(last, ask if 0 < ask < 1 else 1))


def polymarket(text):
    out = {}
    for e in json.loads(text):
        for m in e.get('markets') or []:
            name = (m.get('groupItemTitle') or '').strip()
            if not name or NOBODY.match(name) or m.get('closed') or m.get('archived') or m.get('active') is False: continue
            try: last = json.loads(m.get('outcomePrices') or '[]')[0]
            except (ValueError, IndexError): last = None
            p = price(m.get('bestBid'), m.get('bestAsk'), last, m.get('lastTradePrice'))
            if p: out[name] = p
    return out


def kalshi_events(text, widest=0.1):
    """[(ticker, title, {name on the ballot line: (price, space between buyers and sellers)})] for the open markets of one series"""
    out = []; number = lambda x: float(x) if x not in (None, '') else 0.0
    for e in json.loads(text).get('events') or []:
        lines = {}
        for m in e.get('markets') or []:
            name = (m.get('yes_sub_title') or '').strip(); bid, ask = number(m.get('yes_bid_dollars')), number(m.get('yes_ask_dollars'))
            if not name or NOBODY.match(name) or m.get('status') not in ('active', 'open', None): continue
            p = price(bid, ask, m.get('last_price_dollars'), widest=widest)
            if p: lines[name] = (p, ask - bid if 0 < ask < 1 else 1.0)
        out.append((str(e.get('event_ticker') or ''), str(e.get('title') or ''), lines))
    return out


def kalshi(text): return {n: p for ticker, _, lines in kalshi_events(text) if ticker.endswith(f'-{M.YEAR % 100}') for n, (p, _) in lines.items()}


def delegate_steps(text):
    """({name: (chance of a majority of the delegates, chance of 60% of them)}, the usual space between buyers and sellers) from
    Kalshi's markets on how many pledged delegates each candidate will win. Few people trade them, so a wide space is let through
    here; the chance made from them counts for less the wider it is."""
    out, gaps = {}, []
    for ticker, title, lines in kalshi_events(text, 0.2):
        who = re.search(r'will (.+?) win', title); steps = {int(re.sub(r'\D', '', n)): v for n, v in lines.items() if re.search(r'\d', n)}
        if not who or not steps or f'-{M.YEAR % 100}' not in ticker: continue
        near = lambda part: min(steps, key=lambda s: abs(s - part * M.DELEGATES)); half, sixty = near(0.5), near(0.6)
        if half == sixty or abs(half / M.DELEGATES - 0.5) > 0.02 or abs(sixty / M.DELEGATES - 0.6) > 0.03: continue
        (a, x), (b, y) = steps[half], steps[sixty]; out[who.group(1)] = (round(a, 3), round(min(a, b), 3)); gaps += [x, y]
    if not out: raise Held('Kalshi: no market on delegate counts')
    return out, round(sum(gaps) / len(gaps), 3)


def state_leaders(text):
    """[name, primaries led, primaries, the usual price of a leader] from Kalshi's market for each state and territory."""
    top = [max(lines.items(), key=lambda t: t[1][0]) for _, _, lines in kalshi_events(text) if len(lines) >= 3]
    if len(top) < 20: raise Held(f'Kalshi: only {len(top)} state primaries have a market')
    names = [n for n, _ in top]; who = max(set(names), key=names.count)
    return [who, names.count(who), len(top), round(sum(v[0] for _, v in top) / len(top), 3)]


def check_odds(p, who):
    if len(p) < 3 or not 0.6 <= sum(p.values()) <= 1.8: raise Held(f'{who}: {len(p)} names adding up to {sum(p.values()):.2f}')
    return p


def join_odds(markets):
    """[[name, chance]] from the favorite down: the average over the markets that were read. A name one of them does not list counts as nothing there."""
    names, prices = {}, {}
    for p in markets.values():
        for n, v in p.items(): names.setdefault(M.plain(n), n); prices.setdefault(M.plain(n), []).append(v)
    return sorted(([names[k], round(sum(v) / len(markets), 3)] for k, v in prices.items()), key=lambda t: -t[1])[:8]


def middle_bet(text):
    """The Democratic lead in the popular vote, in points, that half of the money on Kalshi expects to be beaten. The market has a
    line for every point of either party's lead, from 0 to 9 or more."""
    for ticker, _, lines in kalshi_events(text):
        if f'-{M.YEAR % 100}' not in ticker: continue
        steps = {}
        for name, (p, _) in lines.items():
            m = re.match(r'(Democratic|Republican) by (\d+)(?:\.\d+)?%', name)
            if m: steps[int(m[2]) if m[1][0] == 'D' else -int(m[2]) - 1] = p                    # each line by its lower end, seen from the Democrats
        total = sum(steps.values())
        if len(steps) < 16 or not {-10, -1, 0, 9} <= set(steps) or not 0.8 < total < 1.4: raise Held(f'popular vote: {len(steps)} lines that add up to {total:.2f}, which cannot be right')
        run = 0.0
        for low, p in sorted(steps.items()):
            if run + p >= total / 2: break
            run += p
        if low in (-10, 9): raise Held('popular vote: the middle bet is off the end of the scale')
        return round(low + (total / 2 - run) / p, 1)
    raise Held('popular vote: no market on the margin')


def check_bet(lead, old):
    if old and abs(lead - old['lead']) > 8: raise Held(f"popular vote: the middle bet went from {old['lead']:g} to {lead:g}")
    return lead


def recession_bet(text, today):
    """{'year', 'odds'}: the chance that bettors on Kalshi give of a recession, two quarters in a row of falling output, in the year ahead:
    this one until June, then the next one if its market is open."""
    price_of = {2000 + int(ticker[-2:]): p for ticker, _, lines in kalshi_events(text) if re.search(r'-\d\d$', ticker) and len(lines) == 1 for p, _ in lines.values()}
    for year in ([today.year + 1] if today.month > 6 else []) + [today.year]:
        if year in price_of: return {'year': year, 'odds': round(price_of[year] + 1e-6, 2)}
    raise Held('no market on the year ahead')


def from_markets(read=get):
    """({'names', 'markets', 'ladder', 'spread', 'states'}, {what could not be read: why}). Whatever answers is given back."""
    got, why, out = {}, {}, {}
    for who, url, parse in (('Polymarket', POLYMARKET, polymarket), ('Kalshi', KALSHI + NOMINEE, kalshi)):
        try: got[who] = check_odds(parse(read(url)), who)
        except Exception as err: why[who] = str(err)
    if got: out.update(names=join_odds(got), markets={w: dict(sorted(((n, round(v, 3)) for n, v in p.items()), key=lambda t: -t[1])[:6]) for w, p in sorted(got.items())})
    try: out['ladder'], out['spread'] = delegate_steps(read(KALSHI + COUNTS))
    except Exception as err: why['delegate markets'] = str(err)
    try: out['states'] = state_leaders(read(KALSHI + STATES))
    except Exception as err: why['state primaries'] = str(err)
    return out, why


def renew(old, new, stamp, today):
    """The odds as read now. A part that did not answer is kept from before, for a week."""
    out, at = {}, {}
    for part in ('names', 'markets', 'ladder', 'spread', 'states'):
        if part in new: out[part], at[part] = new[part], stamp
        elif part in (old or {}) and part in old.get('at', {}) and (today - datetime.date.fromisoformat(old['at'][part][:10])).days <= STALE: out[part], at[part] = old[part], old['at'][part]
    return dict(out, at=at) if 'names' in out else None


# ---------------------------------------------------------------- the forecasters
FORECASTS = ('survey', 'last_quarter', 'five_quarters_on', 'this_year', 'next_year', 'in_two_years', 'in_three_years', 'growth')
def survey_rows(text, old, today):
    """The lines of data/survey.csv from the survey's file: every median forecast of unemployment, and of growth over the next year, since 1968."""
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        if not re.fullmatch(r'\d{4}Q[1-4]', r.get('survey') or ''): raise Held('forecasts: the file is not the one expected')
        v = [r[c] for c in ('UNEMP1', 'UNEMP6', 'UNEMPA', 'UNEMPB', 'UNEMPC', 'UNEMPD')]
        if any(x and not 1 <= float(x) <= 25 for x in v): raise Held(f"forecasts: {r['survey']} has a rate that cannot be right")
        a, b, c = (float(r[k]) if r[k] else None for k in ('RGDP1', 'RGDP2', 'RGDP6')); grow = 100 * (c / b - 1) if b and c else 80 * (c / a - 1) if a and c else None      # early surveys sometimes lack the quarter they were taken in
        if grow is not None and not -10 < grow < 15: raise Held(f"forecasts: {r['survey']} has a growth that cannot be right")
        rows.append([r['survey'], *('' if not x else f'{float(x):g}' for x in v), '' if grow is None else f'{grow:.2f}'])
    had = {r[0]: r for r in old}
    if len(rows) < max(200, len(old)): raise Held(f'forecasts: only {len(rows)} surveys came back')
    for r in rows:
        if r[0] in had and any(a and b and abs(float(a) - float(b)) > 0.06 for a, b in zip(r[1:], had[r[0]][1:])): raise Held(f'forecasts: the {r[0]} survey has changed')
    y, q = int(rows[-1][0][:4]), int(rows[-1][0][5])                                       # a new one comes out every three months
    if M.index(today.isoformat()) - (12 * y + 3 * q - 2) > 4: raise Held(f'forecasts: nothing newer than {rows[-1][0]}')
    return rows


# ---------------------------------------------------------------- the delegates
NOT_A_PERSON = ('uncommitted', '(', 'available', 'total', 'abstention', 'present', 'no preference', 'scatter', 'write-in', 'blank', 'other', 'none of these', 'uninstructed', 'ceasefire', 'cease fire', 'misc.', 'void', 'not announced')
def cells(text):
    """A page's tables as rows of cells, tags and scripts gone."""
    t = re.sub(r'<script.*?</script>|<style.*?</style>', '', text, flags=re.S | re.I); clean = lambda c: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip()
    return [[clean(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, flags=re.S | re.I)] for r in re.split(r'</?tr[^>]*>', t, flags=re.I)]


def full_name(name):
    """'Trump, Donald John, Sr.' in the order people write it, without the middle name."""
    m = re.match(r'([^,]+),\s*([^,]+?)(?:,\s*(Jr|Sr|II|III|IV)\.?)?$', re.sub(r'"[^"]*"|\([^)]*\)', ' ', name).strip())
    if not m: return name
    first = m.group(2).split(); return f"{first[0]} {m.group(1)}" + (f' {m.group(3)}.' if m.group(3) == 'Jr' else '')


def green(text):
    """The Green Papers' page for a party: {'leader', 'won', 'awarded', 'total', 'ballot': [name, votes, all votes cast] or None}, or None if
    it has no count yet. "Hard" delegates are those won in the primaries and caucuses; the cell beside them is the convention's roll call."""
    number = lambda c: int(re.match(r'([\d,]+)', c).group(1).replace(',', '')) if re.match(r'[\d,]+', c or '') else 0
    share = lambda c: number(c) if re.match(r'[\d,]+\s+[\d.]+%', c or '') else 0
    on, hard, floor, loose, cast, total = False, {}, {}, 0, 0, 0
    for r in cells(text):
        if len(r) >= 2 and r[0].lower() == 'candidate' and 'delegate' in ' '.join(r[1:]).lower(): on = True; continue
        if not on or not r or not r[0]: continue
        if r[0].lower() == 'total': total = next((number(c) for c in r[1:] if number(c)), 0); break
        low = r[0].lower(); won, votes = share(r[1]) if len(r) > 1 else 0, share(r[2]) if len(r) > 2 else 0; cast += votes
        if low.startswith('uncommitted'): loose += won; continue
        if any(low.startswith(x) for x in NOT_A_PERSON): continue
        if won: hard[r[0]] = won
        if votes: floor[r[0]] = votes
    if not total or not (hard or floor): return None
    top = max(hard, key=hard.get) if hard else None; voted = max(floor, key=floor.get) if floor else None
    return {'leader': full_name(top) if top else None, 'won': hard.get(top, 0), 'awarded': sum(hard.values()) + loose, 'total': total, 'ballot': [full_name(voted), floor[voted], cast] if voted and floor[voted] > total / 2 else None}


def from_green(read=get):
    """The Green Papers' page, or nothing while it has not opened a page for this election."""
    try: return read(GREEN)
    except urllib.error.HTTPError as err:
        if err.code == 404: return ''
        raise


def check_count(got, old, today):
    if got is None:
        if today >= datetime.date(M.YEAR, 3, 1): raise Held('delegates: no count could be read from The Green Papers')
        if old: raise Held('delegates: the count that was there is gone')
        return None
    if not 1500 <= got['total'] <= 6000 or got['awarded'] > got['total'] or got['won'] > got['awarded']: raise Held(f"delegates: {got['won']} of {got['awarded']} of {got['total']} cannot be right")
    if old and got['awarded'] < 0.9 * old['awarded']: raise Held(f"delegates: {old['awarded']} had been awarded and now {got['awarded']}")
    return got


def settle(count, hand):
    """(united, why): None until the convention's first ballot has voted, or the file kept by hand says otherwise."""
    split = str(hand.get('open_split') or '').strip()
    if split: return False, split
    if hand.get('united') is not None: return bool(hand['united']), 'The nominee won at least two-thirds of the delegates on the first ballot.' if hand['united'] else 'The nominee got under two-thirds of the delegates on the first ballot.'
    if not count or not count.get('ballot'): return None, ''
    who, votes, cast = count['ballot']; part = votes / count['total']
    if part < 2 / 3 and cast < 0.95 * count['total']: return None, ''                       # the states are still voting
    return part >= 2 / 3, f"{who} won {'' if part >= 2 / 3 else 'only '}{100 * part:.0f}% of the delegates on the first ballot." + ('' if part >= 2 / 3 else ' United takes two-thirds.')


# ---------------------------------------------------------------- keeping and saving
def load_jobs(path): return [(r['month'], float(r['jump']), float(r['rate'])) for r in M.table(path)] if os.path.exists(path) else []


def save_table(path, head, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(head); w.writerows(rows)


LOG = ('date', 'republican_chance', 'both_hold', 'party_unites', 'unemployment_steady', 'democratic_vote', 'democratic_electoral_votes', 'favorite', 'favorite_odds', 'jump', 'lowest_gap', 'delegate_markets', 'unemployment_forecast', 'bet_on_the_vote')
def log(path, d, party, today):
    """data/history.csv: one line an update; a second one on the same day replaces the first."""
    rows = [[r.get(c) or '' for c in LOG] for r in M.table(path)] if os.path.exists(path) else []; top = ((party.get('markets') or {}).get('names') or [['', '']])[0]
    now = [today.isoformat(), d['chance']['R'], d['both'], M.whole(d['pillars']['party']['chance']), M.whole(d['pillars']['jobs']['chance']), d['vote']['D'], d['votes']['D'], *top, d['pillars']['jobs']['jump'], d['gap']['low'], '' if d['pillars']['party']['markets'] is None else M.whole(d['pillars']['party']['markets']), d['pillars']['jobs']['forecast'] or '', '' if d['bet']['lead'] is None else d['bet']['lead']]
    rows = [r for r in rows if r[0] != now[0]] + [now]; save_table(path, LOG, rows)
    return rows


def out(name, value):
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f: f.write(f'{name}={value}\n')


def overdue(last, today):
    """Is the report after month `last` missing? It comes out in the first days of the second month after it; by the 25th something is wrong."""
    return today >= datetime.date.fromisoformat(step(last, 2) + '-25')


def main(argv, now=None, fred=from_fred, bls=from_bls, treasury=from_treasury, markets=from_markets, delegates=from_green, forecasts=lambda: get(SURVEY), output=from_output, margin=lambda: get(KALSHI + MARGIN), recession=lambda: get(KALSHI + RECESSION), root=HERE):
    now = now or datetime.datetime.now(datetime.timezone.utc); local = now.astimezone(ZoneInfo('America/New_York')); today = local.date(); stamp = now.strftime('%Y-%m-%dT%H:%MZ')
    data = lambda *p: os.path.join(root, 'data', *p); docs = os.path.join(root, 'docs'); rows = M.elections(data('elections.csv')); swings = M.midterm_swings(data('midterms.csv'))
    load = lambda path: json.loads(text_of(path)) if os.path.exists(path) else {}
    live, shown, hand = load(data('live.json')), load(os.path.join(docs, 'data.json')), load(data('by_hand.json')); trouble, wrong, news = {}, [], []

    # the jobs report
    old = load_jobs(data('jobs.csv')); jobs, months = old, load_monthly(data('monthly.csv'))
    try:
        jump, rate = fred(); wrong = check_history(jump, rows); jobs = check_jobs(jump, rate, old, today); months = merge(months, 'unemployment', rate, 0.35, 0)
    except Exception as first:
        try: jump, rate = bls(today); jobs = check_jobs(jump, rate, old, today); months = merge(months, 'unemployment', rate, 0.35, 0); print(f'FRED: {first}. The Bureau of Labor Statistics was read instead.')
        except Exception as second: print(f'NOT READ  unemployment: {first}; then {second}')
    if not jobs or not months: raise SystemExit('No unemployment figure has ever been read; nothing can be shown.')
    if not old or jobs[-1][0] != old[-1][0]: news.append('unemployment for ' + M.month_name(jobs[-1][0]))

    # the convention
    count = live.get('delegates'); before = ((shown.get('pillars') or {}).get('party') or {}).get('known')
    def read_count():
        try: return check_count(green(delegates()), count, today)
        except Exception as err:
            if not (count or {}).get('ballot'): trouble['delegates'] = str(err)
            return count
    asked = before is None and today >= CONVENTIONS
    if asked: count = read_count()
    united, reason = settle(count, hand)
    if united is not None and before is None: news.append("the convention's vote")
    if '--force' in argv or not live: news = news or ['rebuilt by hand']

    # a source that did not answer at the last update is asked again; the rest is read only when there is an update
    behind = set(live.get('trouble') or {}) | ({'betting odds'} if (live.get('odds') or {}).get('missed') and (today - datetime.date.fromisoformat(live['saved'])).days <= PATIENCE else set())
    want = lambda source: bool(news) or source in behind
    if wrong: trouble['history'] = '; '.join(wrong)
    survey = [list(r.values()) for r in M.table(data('survey.csv'))]; gap, odds = live.get('gap'), live.get('odds')
    if want('forecasts'):
        try: survey = survey_rows(forecasts(), survey, today)
        except Exception as err: trouble['forecasts'] = str(err)
    save_table(data('survey.csv'), FORECASTS, survey); views = M.surveys(data('survey.csv')); made = [tuple(r.values()) for r in M.table(data('output.csv'))]
    if want('output'):
        try: made = check_output(output(), made, today)
        except Exception as err: trouble['output'] = str(err)
    save_table(data('output.csv'), ('quarter', 'gdp_per_person'), made); made = M.outputs(data('output.csv'))
    if want('interest rates'):
        try:
            ten, bill, daily = treasury(today); months = merge(merge(months, 'ten_year', ten, 0.3, 600), 'three_month', bill, 0.3, 600); gap = gap_now(M.Economy(monthly_rows(months), views, made), daily, today)
        except Exception as err: trouble['interest rates'] = str(err)
    eco = M.Economy(monthly_rows(months), views, made); gap = gap or {'low': round(eco.low[eco.last], 2), 'now': None, 'date': None}
    if want('delegates') and not asked: count = read_count(); united, reason = settle(count, hand)
    if united is None and want('betting odds'):              # the markets close once there is a nominee, and are not needed then
        try: new, why = markets()
        except Exception as err: new, why = {}, {'betting odds': str(err)}
        odds = renew(odds, new, stamp, today)
        if odds: odds['missed'] = sorted(why)
        if 'names' not in new: trouble['betting odds'] = '; '.join(why.values())
        else: [print(f'NOT READ  {k}: {v}') for k, v in why.items()]              # the page does without: one market is enough for the names, and past races for the chance
    bet = live.get('bet')
    if want('popular vote'):
        try: bet = {'lead': check_bet(middle_bet(margin()), bet), 'day': today.isoformat()}
        except Exception as err: trouble['popular vote'] = str(err)
    if bet and (today - datetime.date.fromisoformat(bet['day'])).days > KEPT: bet = None
    bust = live.get('recession')
    if news:
        try: bust = dict(recession_bet(recession(), today), day=today.isoformat())
        except Exception as err: print(f'NOT READ  recession odds: {err}')                    # shown, not counted: nothing waits for them
    if bust and (today - datetime.date.fromisoformat(bust['day'])).days > KEPT: bust = None
    if united is None and today >= datetime.date(M.YEAR, 9, 15): trouble['the convention'] = 'no first ballot could be read; write "united" in data/by_hand.json'
    for k, v in trouble.items(): print(f'NOT READ  {k}: {v}')

    missed = lambda o: len(o.get('missed') or []) if o else 99
    caught = [k for k in sorted(behind) if k not in trouble and (k != 'betting odds' or missed(odds) < missed(live.get('odds')))]
    if caught and not news: news.append('caught up on ' + M.listed(caught))
    since = {k: (live.get('trouble', {}).get(k) or {}).get('since', today.isoformat()) for k in trouble}
    late = [k for k, day in since.items() if k in ('history', 'the convention') or (today - datetime.date.fromisoformat(day)).days >= PATIENCE] + (['unemployment'] if overdue(jobs[-1][0], today) else [])
    if news:
        party = {'united': united, 'why': reason, 'markets': odds, 'delegates': count if count and count['leader'] else None}
        d = M.reading(rows, eco, party, jobs, gap, today, swings, M.nominations(rows, swings, M.table(data('open_races.csv'))), bet and bet['lead'], bust and {'year': bust['year'], 'odds': bust['odds']})
        d.update(checked=stamp, next=M.month_name(step(jobs[-1][0], 2)), trouble=sorted(trouble))
        save_table(data('jobs.csv'), ('month', 'jump', 'rate'), [(m, f'{j:.2f}', f'{r:.1f}') for m, j, r in jobs])
        save_table(data('monthly.csv'), ('month',) + COLUMNS, [r.values() for r in monthly_rows(months)])
        write(data('live.json'), json.dumps({'saved': today.isoformat(), 'checked': stamp, 'gap': gap, 'odds': odds, 'bet': bet, 'recession': bust, 'delegates': count, 'trouble': {k: {'since': since[k], 'what': v} for k, v in trouble.items()}}, ensure_ascii=False, indent=1) + '\n')
        page.build(rows, d, log(data('history.csv'), d, party, today), docs=docs)
        print('Saved:', ', '.join(news), '|', d['headline'], '|', d['text'])
    else: print(f'Nothing to do: the last report is for {M.month_name(jobs[-1][0])}.')
    if late: print('LATE  ' + ', '.join(late))
    out('changed', 'true' if news else 'false'); out('what', ', '.join(news)); out('alert', 'true' if late and today.weekday() == 0 else 'false')          # on Mondays only
    return news, trouble, late


if __name__ == '__main__': main(sys.argv[1:])
