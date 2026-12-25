"""Two Pillars: who keeps the White House, from two questions about the party that holds it.

  1  Is it united behind its nominee?   Key 2 of Allan Lichtman's 13 Keys: two-thirds of the delegates on the first
                                        ballot, and no deep split in the open
  2  Is unemployment steady?            the Sahm rule, as it read at the time: the three-month average has not climbed
                                        0.50 above its low of the past year, in any month from January to October

Both hold: the party keeps the White House. Either breaks: it loses. Nothing in the two rules was changed or fitted.

Until the answers are in, each pillar has a chance of holding, worked out again on every update:

  the party       past nominations (data/elections.csv, data/open_races.csv), read by three facts: is a president running,
                  how did the party do in the midterms, and do its rules hand most states' delegates to the winner. The
                  betting markets on how many delegates each candidate will win are averaged in, the delegates won take
                  over once people vote, and the convention's first ballot settles it
  unemployment    every month since the 1950s (data/monthly.csv) that stood as far from an election year as this one: how
                  often there was no jump, given three things: the jump then, the smallest gap between ten-year and
                  three-month interest rates in the year before, and how much professional forecasters expected
                  unemployment to change (data/survey.csv). A jump settles it at once; otherwise October does

Out of the two comes the chance of winning: how often parties won when both held, and when one broke. Two more facts then
move it, by half of what they were worth in the past: whether a president is running, and whether the party has been in
office for just one term.

The size of the win is a second question. The two-party vote starts from which way the pillars point, and then asks how
much the economy grows and how far unemployment moves from the midterms to the election (expected, until the numbers are
in), and whether a president is running again after one term. What each is worth is learned from every election since 1948.
Betting on the popular vote then moves it part of the way: by the share that fit best at the same distance in past elections
(data/vote_bets.csv, data/bet_weights.csv). The electoral votes follow from the vote, state by state.

    python model.py      print the record and the reading
"""
import calendar, csv, datetime, math, os
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data')
YEAR, PARTY, LAST_MAP = 2028, 'R', 'map_2024.csv'        # the election called, the party in power, the map it starts from
OPEN, YEARS = True, 4                                    # no president is running for the party's nomination; years the party will have held the White House
DELEGATES = 2520                                         # at the party's convention; 1,261 win it
NATION = -1.50                                           # the Democratic margin in the last popular vote, two-party
LINE = 0.50                                              # the Sahm rule's own line
MONTHS = range(1, 11)                                    # January to October: what is out before the vote
HALF, PULL = 12, 3.0                                     # the vote: years in which an election's weight halves, and how hard each number is held to zero
NEUTRAL = 2.0                                            # yearly growth per person that neither helps nor hurts: about the average since 1950
STATE = 4.0                                              # how far a state's margin usually strays from the nation's move, in points
CURVE = (-0.5, 1.5)                                       # points between which the interest rate gap counts: a deeper dip or a wider gap says nothing more
ODDS = 0.5                                               # the weight of the betting markets beside past races, when their prices are tight
EXTRA = 0.5                                              # how much of what one term and no president running were worth is used
NEAR, HOLD = 5, 3                                        # betting on the vote: a month's weight rests on the months less than five away, and on the best single weight as if it were three more
CALM = 0.10                                              # a jump no bigger than this is no climb
LEAN = 4                                                 # how fast the pillars' part of the vote goes from nothing to all of it as their chance leaves 50%
SPREAD = 0.20                                            # how far the leader's share of the delegates still to come usually lands from what is expected
NAME = {'R': 'Republicans', 'D': 'Democrats'}
ADJ = {'R': 'Republican', 'D': 'Democratic'}
OTHER = {'R': 'D', 'D': 'R'}
RAN_UNTIL = {2024: '2024-07'}                            # presidents who left the race late: until then their party had a president running


def table(path):
    with open(path, encoding='utf-8', newline='') as f: return list(csv.DictReader(f))


# ---------------------------------------------------------------- the record
def elections(path=os.path.join(D, 'elections.csv')):
    out = []
    for r in table(path):
        out.append({'year': int(r['year']), 'party': r['party'], 'nominee': r['nominee'], 'opponent': r['opponent'],
                    'president_ran': r['president_ran'] == '1', 'united': r['united'] == '1', 'steady': r['steady'] == '1', 'jump': float(r['jump']) if r['jump'] else None,
                    'jump_month': int(r['jump_month']) if r['jump_month'] else None, 'years': int(r['years_in_office']),
                    'won': r['won_white_house'] == '1', 'vote': float(r['popular_vote_margin']), 'why': r['about_the_party'], 'note': r['note']})
    return out


def held(e): return e['united'] and e['steady']


def record(rows):
    """How often the call was right, for the White House and for the popular vote, and how each pillar did."""
    new = [e for e in rows if e['year'] >= 1952]; old = [e for e in rows if e['year'] < 1952]
    right = lambda es: sum(held(e) == e['won'] for e in es)
    right_vote = lambda es: sum(held(e) == (e['vote'] > 0) for e in es)
    wins = lambda es: (sum(e['won'] for e in es), len(es))
    votes = lambda es: (sum(e['vote'] > 0 for e in es), len(es))
    stood = lambda es: [e for e in es if held(e)]; broke = lambda es: [e for e in es if not held(e)]
    first = min(e['year'] for e in rows)
    return {'first': first, 'new': (right(new), len(new)), 'old': (right(old), len(old)), 'all': (right(rows), len(rows)),
            'vote_new': (right_vote(new), len(new)), 'vote_old': (right_vote(old), len(old)), 'vote_all': (right_vote(rows), len(rows)),
            'stood_new': wins(stood(new)), 'broke_new': wins(broke(new)), 'stood_old': wins(stood(old)), 'broke_old': wins(broke(old)),
            'stood': wins(stood(rows)), 'broke': wins(broke(rows)), 'stood_vote': votes(stood(rows)), 'broke_vote': votes(broke(rows)),
            'split': wins([e for e in new if not e['united']]), 'jumped': wins([e for e in new if not e['steady']]),
            'missed': [e['year'] for e in rows if held(e) != e['won']], 'missed_vote': [e['year'] for e in rows if held(e) != (e['vote'] > 0)]}


# ---------------------------------------------------------------- the arithmetic
def fit(X, y, w, pull):
    """Logistic regression: the weights that best explain a yes or no, each pulled toward zero by its own amount."""
    n = len(pull); b = [0.0] * n
    for _ in range(60):
        g = [-pull[i] * b[i] for i in range(n)]; H = [[pull[i] if i == j else 0.0 for j in range(n)] for i in range(n)]
        for x, t, v in zip(X, y, w):
            z = expit(sum(a * c for a, c in zip(x, b))); e, q = v * (t - z), v * z * (1 - z) + 1e-12
            for i in range(n):
                g[i] += e * x[i]
                for j in range(i, n): H[i][j] += q * x[i] * x[j]
        for i in range(n):
            for j in range(i): H[i][j] = H[j][i]
        d = solve(H, g); b = [a + c for a, c in zip(b, d)]
        if max(map(abs, d)) < 1e-9: break
    return b


def solve(A, b):
    A = [row[:] + [v] for row, v in zip(A, b)]; n = len(b)
    for i in range(n):
        k = max(range(i, n), key=lambda r: abs(A[r][i])); A[i], A[k] = A[k], A[i]
        for r in range(i + 1, n):
            f = A[r][i] / A[i][i]
            for c in range(i, n + 1): A[r][c] -= f * A[i][c]
    x = [0.0] * n
    for i in reversed(range(n)): x[i] = (A[i][n] - sum(A[i][c] * x[c] for c in range(i + 1, n))) / A[i][i]
    return x


def line_fit(X, y, w, pull):
    """A weighted straight-line fit, each number held to zero by its pull."""
    k = len(X[0]); A = [[sum(wi * r[i] * r[j] for r, wi in zip(X, w)) + (pull[i] if i == j else 0.0) for j in range(k)] for i in range(k)]
    return solve(A, [sum(wi * r[i] * v for r, v, wi in zip(X, y, w)) for i in range(k)])


def expit(z): return 1 / (1 + math.exp(-max(-700, min(700, z))))
def logit(p): p = min(max(p, 1e-6), 1 - 1e-6); return math.log(p / (1 - p))
def share(k, n): return (k + 0.5) / (n + 1)              # a past share, with half a yes and half a no added
def plain(name): return ''.join(c for c in name.lower() if 'a' <= c <= 'z')          # "JD Vance" in one market is "J.D. Vance" in another


# ---------------------------------------------------------------- pillar one: will the party unite?
def midterm_swings(path=os.path.join(D, 'midterms.csv')):
    """{(election year, party): House seats the party in power won or lost in the midterms before it, in percent of the House}"""
    return {(int(r['year']) + 2, r['party']): 100 * (int(r['seats_after']) - int(r['seats_before'])) / int(r['house']) for r in table(path)}


def nominations(rows, swings, races=None):
    """Every nomination the history is read from: the party in power since 1860, and the other party's open races since 1972."""
    out = [{'year': e['year'], 'party': e['party'], 'open': not e['president_ran'], 'swing': swings.get((e['year'], e['party'])), 'united': e['united'], 'power': True} for e in rows]
    mine = {(d['year'], d['party']) for d in out}
    for r in races if races is not None else table(os.path.join(D, 'open_races.csv')):
        if (int(r['year']), r['party']) not in mine: out.append({'year': int(r['year']), 'party': r['party'], 'open': True, 'swing': None, 'united': r['united'] == '1', 'power': False})
    return sorted(out, key=lambda d: (d['year'], d['party']))


USUAL = -6                                               # the usual midterm loss, in percent of the House
def nomination_facts(year, party, open_race, swing):
    """1, is no president running, do the rules favor the winner (Republicans since 1972), and the midterm against a usual one."""
    return [1.0, float(open_race), float(party == 'R' and year >= 1972), 0.0 if swing is None else (swing - USUAL) / 10]


def unite(noms, year, party, open_race, swing):
    """The chance from history that the party unites, from the nominations before `year`."""
    past = [d for d in noms if d['year'] < year]
    b = fit([nomination_facts(d['year'], d['party'], d['open'], d['swing']) for d in past], [float(d['united']) for d in past], [1.0] * len(past), [0.3, 1.0, 1.0, 1.0])
    return expit(sum(a * c for a, c in zip(nomination_facts(year, party, open_race, swing), b)))


def unite_steps(noms, year, party, open_race, swing):
    """The same chance built up one fact at a time, for the page: what is usual, then who is running, then the midterms, then the rules."""
    past = [nomination_facts(d['year'], d['party'], d['open'], d['swing']) for d in noms if d['year'] < year]; here = nomination_facts(year, party, open_race, swing)
    b = fit(past, [float(d['united']) for d in noms if d['year'] < year], [1.0] * len(past), [0.3, 1.0, 1.0, 1.0]); usual = [sum(x) / len(past) for x in zip(*past)]; z = sum(a * c for a, c in zip(usual, b)); out = [expit(z)]
    for k in (1, 3, 2): z += b[k] * (here[k] - usual[k]); out.append(expit(z))
    return out


def clear_winner(ladder, odds):
    """What the betting markets say about unity: the chance that whoever is nominated wins big enough. ladder is {name: (chance
    of a majority of the delegates, chance of 60% of them)} and odds {name: chance of the nomination}. In the four contests kept
    in tests/pages, the two nominees with 60% from the primaries had two-thirds on the first ballot, and of the two between
    50 and 60% one did and one did not; so the space between counts for half. What is left is the risk of an open split."""
    price = {plain(n): p for n, p in odds.items()}; names = [n for n in ladder if price.get(plain(n))]; total = sum(price[plain(n)] for n in names)
    if not names or total < 0.3: return None
    return min(0.97, sum(sum(ladder[n]) / 2 for n in names) / total) * NO_SPLIT


NO_SPLIT = share(13, 14)                                 # of 14 open races since 1972 with two-thirds on the first ballot, all but 2016 were without an open split
def with_markets(p, clear, spread):
    """The chance from history averaged with the markets', which count for less the wider the gap between buyers and sellers."""
    if clear is None: return p
    w = ODDS * max(0.0, min(1.0, (0.2 - spread) / 0.15)); return expit((1 - w) * logit(p) + w * logit(clear))


def with_delegates(p, won, awarded, total, rules=True):
    """The same, once delegates are won: the chance that the leader's share of the first ballot reaches two-thirds. It adds up
    what the leader has, the usual share of what is still to come, and the part of the rivals' delegates that moves over
    before the convention. Rivals who quit early release nearly all of theirs; rivals who fight to the end keep most, and
    under Democratic rules nearly all. These sizes are set by eye from recent contests, not fitted."""
    have, left, theirs = won / total, (total - awarded) / total, (awarded - won) / total
    middle = 2 / 3 + SPREAD * NormalDist().inv_cdf(min(max(p, 0.02), 0.98)); moves = max(0.1, 1 - 1.7 * theirs) if rules else 0.1
    if not rules: middle = left * middle + (1 - left) * won / awarded          # delegates handed out by share of the vote keep coming in as they have
    return NormalDist().cdf((have + left * middle + theirs * moves - 2 / 3) / (SPREAD * (left + theirs) + 0.01))


# ---------------------------------------------------------------- pillar two: will unemployment stay steady?
def index(m): return int(m[:4]) * 12 + int(m[5:7]) - 1
def month(i): return f'{i // 12}-{i % 12 + 1:02d}'


def averages(rate):
    """The three-month average of the unemployment rate, {month: value}, by the number of its last month. A month that was never
    published is skipped; an average needs at least two of its three months."""
    v = {index(m): x for m, x in rate.items()}; avg = {}
    for i in v:
        k = [v[j] for j in (i, i - 1, i - 2) if j in v]
        if len(k) >= 2: avg[i] = sum(k) / len(k)
    return avg


def jumps(rate):
    """The Sahm rule from the unemployment rate: the three-month average less its lowest value of the twelve months before."""
    avg = averages(rate); out = {}
    for i in avg:
        before = [avg[i - k] for k in range(1, 13) if i - k in avg]
        if len(before) >= 10: out[month(i)] = round(avg[i] - min(before) + 1e-9, 2)
    return out


def lowest(gap, i):
    """The smallest gap in the twelve months that end with month i, or None if fewer than half of them are known."""
    k = [gap[j] for j in range(i - 11, i + 1) if j in gap]
    return min(k) if len(k) >= 6 else None


def surveys(path=os.path.join(D, 'survey.csv')):
    """The Survey of Professional Forecasters, oldest first: [(survey, first month it counts, unemployment last quarter, five
    quarters on, {year: its average}, growth over the next year)]. A survey comes out in the middle of its quarter and counts
    from that month."""
    out = []; number = lambda x: float(x) if x not in ('', None) else None
    for r in table(path):
        y, q = int(r['survey'][:4]), int(r['survey'][5]); years = {y + k: number(r[c]) for k, c in enumerate(('this_year', 'next_year', 'in_two_years', 'in_three_years'))}
        out.append((r['survey'], y * 12 + (q - 1) * 3 + 1, number(r['last_quarter']), number(r['five_quarters_on']), {k: v for k, v in years.items() if v is not None}, number(r['growth'])))
    return sorted(out, key=lambda t: t[1])


def outputs(path=os.path.join(D, 'output.csv')):
    """Real output (GDP) per person: {quarter: dollars}, quarters counted from the year 0, so that month i lies in quarter i // 3"""
    return {4 * int(r['quarter'][:4]) + int(r['quarter'][5]) - 1: float(r['gdp_per_person']) for r in table(path)}


class Economy:
    """The figures by month: the unemployment rate, its jump, the gap between ten-year and three-month interest rates, and what
    professional forecasters expected. Output per person comes by the quarter."""
    def __init__(self, rows=None, forecasts=None, output=None):
        rows = rows if rows is not None else table(os.path.join(D, 'monthly.csv')); number = lambda x: float(x) if x not in ('', None) else None; self.surveys = surveys() if forecasts is None else forecasts
        self.rate = {r['month']: number(r['unemployment']) for r in rows if number(r['unemployment']) is not None}
        self.gap = {index(r['month']): number(r['ten_year']) - number(r['three_month']) for r in rows if number(r['ten_year']) is not None and number(r['three_month']) is not None}
        self.jump = {index(m): j for m, j in jumps(self.rate).items()}; self.last = max(self.jump); self.average = averages(self.rate)
        self.low = {i: lowest(self.gap, i) for i in self.jump}; self.expected = {i: self.change(i) for i in self.jump}
        self.output = outputs() if output is None else output; self.at = {index(m): r for m, r in self.rate.items()}; self.known = {}

    def survey(self, i): return next((s for s in reversed(self.surveys) if s[1] <= i), None)          # the newest survey out by month i
    def change(self, i):
        s = self.survey(i); return None if s is None or s[2] is None or s[3] is None else s[3] - s[2]

    def signs(self, i, jump=None, low=None, expected=None):
        """The three signs a month is compared by. The gap only counts between two points (CURVE), and a jump only up to 1."""
        jump, low, expected = self.jump[i] if jump is None else jump, self.low.get(i) if low is None else low, self.expected.get(i) if expected is None else expected
        return min(max(jump, 0), 1), None if low is None else min(max(low, CURVE[0]), CURVE[1]), expected

    def past(self, t, lead, length):
        """Every month whose answer was known by month t: (its signs, no jump in the `length` months that began `lead` months later)."""
        out = []
        for i in self.jump:
            if i + lead + length - 1 > t or self.low[i] is None: continue
            ahead = [self.jump[i + lead + k] for k in range(length) if i + lead + k in self.jump]
            if len(ahead) >= max(1, length - 1): out.append((self.signs(i), float(max(ahead) < LINE)))      # October 2025 was never published
        return out

    def steady(self, *at):
        """The chance of no jump in the `length` months that begin `lead` months after month t."""
        return self.steps(*at)[-1]

    def steps(self, t, lead, length, jump=None, low=None, expected=None):
        """That chance built up one sign at a time: what is usual, then with the jump so far, then the interest rates, then the forecast."""
        past = self.past(t, lead, length); here = self.signs(t, jump, low, expected); scale = []
        for k in range(3):
            v = [p[k] for p, _ in past if p[k] is not None]
            if len(v) < 60: scale.append(None); continue                            # too few surveys yet
            mean = sum(v) / len(v); scale.append((mean, math.sqrt(sum((x - mean) ** 2 for x in v) / len(v)) or 1))
        at = lambda p: [1.0] + [0.0 if x is None else (x - c[0]) / c[1] for x, c in zip(p, scale) if c]          # a sign that was not there stands at the average
        k = len(at(here)); X = [at(p) for p, _ in past] + [[1.0] + [0.0] * (k - 1)] * 2; y = [a for _, a in past] + [1.0, 0.0]; w = [1 / 12] * len(past) + [0.5, 0.5]      # neighboring months share most of their future: twelve count as one
        b = fit(X, y, w, [1e-6] + [1 / 3] * (k - 1))
        push = iter([a * c for a, c in zip(at(here), b)]); z = next(push); out = [expit(z)]
        for c in scale: z += next(push) if c else 0.0; out.append(expit(z))
        return out

    def by_rates(self, t, lead, length, calm=True):
        """How often there was no jump, counted from the months when unemployment was calm (or, if not `calm`, already climbing), by how
        close three-month rates had come to ten-year rates in the year before: [times steady, months] for the months when they had stayed a
        point or more below, had come within a point, and had gone above."""
        out = [[0, 0], [0, 0], [0, 0]]
        for (jump, low, _), held_ in self.past(t, lead, length):
            if (jump <= CALM) == calm: k = 0 if low >= 1 else 1 if low >= 0 else 2; out[k][0] += int(held_); out[k][1] += 1
        return out


    # ---- how much the economy moves from the midterms to the election
    def facts(self, i):
        """What forecasters expect of growth and of unemployment over the next year, and the smallest interest rate gap of the past one."""
        if i not in self.known:
            s = self.survey(i); low = lowest(self.gap, i); self.known[i] = s[5] if s else None, self.change(i), None if low is None else min(max(low, CURVE[0]), CURVE[1])
        return self.known[i]

    def quarter(self, i): return min(i // 3 - 1, max(self.output))                                   # the last quarter whose output is out once the unemployment rate for month i is

    def ahead(self, i, n, what):
        """What to expect over the n quarters (yearly growth per person) or n months (change in unemployment) after month i, from
        every stretch as long that was over by then, by the three facts; and how much worse than expected the stretches went that
        had a jump in what would be the election year, against those that did not."""
        if (i, n, what) in self.known: return self.known[i, n, what]
        grows = what == 'growth'; past = []
        for j in range(index('1955-01'), i, 3):
            if grows:
                a = j // 3 - 1; end = 3 * (a + n) + 2
                if a + n > self.quarter(i): break
                v = min(max(100 * ((self.output[a + n] / self.output[a]) ** (4 / n) - 1), -3), 7)
            else:
                end = j + n
                if end > i: break
                if j not in self.at or end not in self.at: continue
                v = min(max(self.at[end] - self.at[j], -3), 3)
            year = [self.jump[k] for k in range(end - 8, end + 2) if k in self.jump and k <= i]; past.append((self.facts(j), v, max(year) >= LINE if year else False))
        scale = []
        for k in range(3):
            x = [p[k] for p, *_ in past if p[k] is not None]
            if len(x) < 2: scale.append((0.0, 1.0)); continue
            mean = sum(x) / len(x); scale.append((mean, math.sqrt(sum((v - mean) ** 2 for v in x) / len(x)) or 1.0))
        z = lambda f: [0.0 if v is None else (v - c) / d for v, (c, d) in zip(f, scale)]; usual = sum(v for _, v, _ in past) / len(past); w = 1 / (n if grows else max(1.0, n / 3))      # stretches that overlap share most of what happened
        b = line_fit([z(f) for f, _, _ in past], [v - usual for _, v, _ in past], [w] * len(past), [5.0] * 3); guess = lambda f: usual + sum(p * q for p, q in zip(b, z(f)))
        off = {True: [], False: []}; [off[j].append(v - guess(f)) for f, v, j in past]; worse = sum(off[True]) / len(off[True]) - sum(off[False]) / len(off[False]) if off[True] and off[False] else 0.0
        self.known[i, n, what] = guess(self.facts(i)), worse; return self.known[i, n, what]

    def since_midterms(self, year, i):
        """{'growth': yearly growth per person, 'rise': change in unemployment} from the summer of the midterm year to the summer of
        the election year, as known in month i and expected for what is left of it; each with what a jump would add to it."""
        a, b, k = 4 * year - 6, 4 * year + 2, self.quarter(i); out = {}                       # third quarter to third quarter
        if a not in self.output and k >= a: out['growth'] = NEUTRAL, 0.0                                 # 1948: output is not counted that far back
        elif k >= b: out['growth'] = 100 * ((self.output[b] / self.output[a]) ** (4 / (b - a)) - 1), 0.0
        else:
            left = b - max(k, a); g, worse = self.ahead(i, b - k, 'growth'); done = math.log(self.output[k] / self.output[a]) if k > a else 0.0
            out['growth'] = 100 * (math.exp((done + left / 4 * math.log(1 + g / 100)) * 4 / (b - a)) - 1), worse * left / (b - a)
        a, b = 12 * year - 16, 12 * year + 8; here = max((m for m in self.at if m <= i), default=None)          # September to September
        if a not in self.at and i >= a: out['rise'] = 0.0, 0.0
        elif i >= b: out['rise'] = self.at[b] - self.at[a], 0.0
        else: u, worse = self.ahead(here, b - here, 'rise'); out['rise'] = u + (self.at[here] - self.at[a] if here > a else 0.0), worse
        return out


# ---------------------------------------------------------------- the two together
def wins(rows, year=YEAR):
    """How often the party in power won, before `year`, when both pillars held and when one broke."""
    past = [e for e in rows if e['year'] < year]; of = lambda s: [e['won'] for e in past if held(e) == s]
    return share(sum(of(True)), len(of(True))), share(sum(of(False)), len(of(False)))


def extra(rows, year=YEAR, one_term=None, open_race=None):
    """What a party's one term in office and a race without the president were worth before `year`, as a move of the log-odds."""
    past = [e for e in rows if e['year'] < year]; y = [float(e['won']) for e in past]; w = [1.0] * len(past)
    if one_term is None: one_term, open_race = YEARS == 4, OPEN
    b = fit([[1.0, float(e['years'] == 4), float(not e['president_ran'])] for e in past], y, w, [0.3, 1.0, 1.0]); usual = fit([[1.0]] * len(past), y, w, [0.3])[0]
    return b[0] + b[1] * one_term + b[2] * open_race - usual


def chance(rows, both, year=YEAR, one_term=None, open_race=None):
    """(chance from the pillars alone, chance with the two extra facts) that the party in power wins, given the chance that both hold"""
    a, b = wins(rows, year); p = both * a + (1 - both) * b; return p, expit(logit(p) + EXTRA * extra(rows, year, one_term, open_race))


def lean(rows, pillars, year=YEAR):
    """Which way the pillars point, from -1 (a loss) through 0 (even) to 1 (a win), given the chance they alone give."""
    a, b = wins(rows, year); return max(-1.0, min(1.0, LEAN * 2 * (pillars - 0.5) / (a - b)))


FIRST_VOTE = 1948                                        # the vote is learned from here on: the first election with monthly unemployment
def pushes(pillars, growth, rise, again):
    """What the vote is worked out from: a constant, which way the pillars point, growth above or below neutral, falling
    unemployment, and a president running again after one term. A boom, a slump or a leap counts only up to a point."""
    return [1.0, pillars, min(max(growth, -1.0), 5.0) - NEUTRAL, -min(max(rise, -2.0), 2.0), float(again)]


def worth(rows, eco, year=YEAR):
    """What each of the pushes was worth, in points of the vote, in the elections before `year`. Recent ones count more."""
    past = [e for e in rows if FIRST_VOTE <= e['year'] < year]; X = []
    for e in past:
        m = eco.since_midterms(e['year'], index(f"{e['year']}-12")); X.append(pushes(1.0 if held(e) else -1.0, m['growth'][0], m['rise'][0], e['years'] == 4 and e['president_ran']))
    return line_fit(X, [e['vote'] / 2 for e in past], [0.5 ** ((year - e['year']) / HALF) for e in past], [PULL] * 5)


def vote_share(b, *facts): return 50 + sum(p * q for p, q in zip(b, pushes(*facts)))              # of the party in power, in percent of the two parties' vote


def states(path=os.path.join(D, LAST_MAP)):
    """The last map: [(state, electoral votes, its Democratic margin less the nation's)]"""
    return [(r['state'], int(r['electoral_votes']), float(r['democratic_margin']) - NATION) for r in table(path)]


def past_maps(path=os.path.join(D, 'past_maps.csv')):
    """{year: ({state: electoral votes}, {state: its Democratic margin less the nation's}, Democratic electoral votes)} since 1972. The
    electoral votes are the ones the states cast by their vote, without the few electors who broke ranks."""
    out = {}
    for r in table(path):
        v, lead, d = out.setdefault(int(r['year']), ({}, {}, [0.0])); n, s = float(r['electoral_votes']), float(r['democratic_share']); v[r['state']] = n; lead[r['state']] = 2 * (s - float(r['nation'])); d[0] += n * (s > 50)
    return {y: (v, lead, d[0]) for y, (v, lead, d) in out.items()}


def electoral_votes(democratic_margin, last=None):
    """(Democratic, Republican) electoral votes to expect if every state moves with the nation from the last map. A state close to
    the line counts for both sides, by how often it would fall to each when states stray by the usual amount (STATE)."""
    last = last or states(); total = sum(v for _, v, _ in last); d = round(sum(v * NormalDist().cdf((lead + democratic_margin) / STATE) for _, v, lead in last)); return d, round(total) - d


FIRST_LOOK = 1976                                        # the first election with enough months before it to read
def look_back(rows, noms, swings, eco, t, settled=False, maps=None):
    """The same reading, as far ahead of each election since 1976 as this one is of its own, from what came before it. The
    betting markets and the delegate count are not in it: there is no long record of either. One line an election: year,
    party in power, its chance, the share of the vote guessed for it and the share it got, did it win, the electoral votes
    guessed for it and the ones it got."""
    out = []; maps = maps or past_maps()
    for e in (e for e in rows if e['year'] >= FIRST_LOOK):
        y = e['year']; at = t - 12 * (YEAR - y); start = index(f'{y}-01'); seen = max(0, min(len(MONTHS), at - start + 1))
        if e['jump_month'] and e['jump_month'] <= seen: p2 = 0.0
        elif seen == len(MONTHS): p2 = 1.0
        else: p2 = eco.steady(at, max(1, start - at), len(MONTHS) - seen)
        ran = e['president_ran'] or month(at) < RAN_UNTIL.get(y, '')
        both = p2 * (float(e['united']) if settled else unite(noms, y, e['party'], not ran, swings.get((y, e['party']))))
        pillars, p = chance(rows, both, y, e['years'] == 4, not e['president_ran']); m = eco.since_midterms(y, at)
        v = vote_share(worth(rows, eco, y), lean(rows, pillars, y), m['growth'][0], m['rise'][0], e['years'] == 4 and ran); sign = 1 if e['party'] == 'D' else -1
        now, before = maps[y], maps[y - 4]; d, r = electoral_votes(sign * 2 * (v - 50), [(s, n, before[1][s]) for s, n in now[0].items() if s in before[1]]); got = now[2] if sign == 1 else sum(now[0].values()) - now[2]
        out.append([y, e['party'], round(p, 3), round(v, 1), round(50 + e['vote'] / 2, 1), e['won'], d if sign == 1 else r, round(got)])
    return out


# ---------------------------------------------------------------- words
def whole(p): return min(99, max(1, round(100 * p)))     # a chance in whole percent; never none and never certain
def day_name(d): return f'{calendar.month_name[d.month]} {d.day}, {d.year}'
def month_name(m): return f'{calendar.month_name[int(m[5:7])]} {m[:4]}'
def an(n): return f"{'an' if str(n)[0] == '8' or n in (11, 18) else 'a'} {n}%"
def ahead(lead): return 'a tie' if abs(lead) < 0.5 else f"{NAME['D' if lead > 0 else 'R']} by about {abs(lead):.0f}"          # who leads by how much, from the Democratic lead
def plus(x): return 'No effect' if abs(x) < 0.05 else ('+' if x > 0 else '\u2212') + f'{abs(x):.1f}'
def signed(x, places=2): return f'{0.0 if abs(x) < 0.5 * 10 ** -places else x:.{places}f}'.replace('-', '\u2212')
def far(n):
    """So many months, the way people say it."""
    return {1: 'One month', 12: 'One year', 24: 'Two years'}.get(n, f'{n} months')
NUMBERS = ['None', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine'] + [str(n) for n in range(10, 100)]
def listed(words): return words[0] if len(words) == 1 else ', '.join(words[:-1]) + ' and ' + words[-1]


def family(name):
    parts = name.replace(',', '').split(); keep = parts[-2:] if len(parts) > 2 and parts[-1].rstrip('.').lower() in ('jr', 'sr', 'ii', 'iii', 'iv') else parts[-1:]
    return ' '.join(keep)


def party_pillar(noms, swings, party):
    """The first pillar: its chance, the answer once there is one, and what went into it, in words."""
    them = NAME[PARTY]; swing = swings.get((YEAR, PARTY)); history = unite(noms, YEAR, PARTY, OPEN, swing); m = party.get('markets') or {}; odds = m.get('names') or []; count = party.get('delegates'); united = party.get('united')
    clear = clear_winner(m.get('ladder') or {}, dict(odds)); bet = with_markets(history, clear, m.get('spread', 0.1)); p = bet; parts = []
    spot = [[d['year'], d['united']] for d in noms if d['open'] and d['swing'] is not None and d['swing'] <= -5]; new = [[d['year'], d['united']] for d in noms if d['open'] and d['party'] == PARTY and d['year'] >= 1972]
    old = sum(y < 1972 for y, _ in spot); early = f'{NUMBERS[old]} of these {len(spot)} came before 1972, when conventions, not primaries, picked the nominee.' if 2 * old > len(spot) else ''
    parts.append(['Past races', f'{whole(history)}%', f"What the {len(noms)} past nominations say about one with {'no' if OPEN else 'a'} president running, {'a big midterm loss' if swing <= -5 else 'this midterm result'} and {ADJ[PARTY]} rules."])
    if odds: parts.append(['Betting odds', ', '.join(f'{family(n)} {whole(v)}%' for n, v in odds[:3]), 'Who wins the nomination. The delegate markets are weighed by these.'])
    else: parts.append(['Betting odds', 'Not readable right now', 'They are left out until they can be read again.'])
    if clear is not None:
        parts.append(['Delegate markets', f'{whole(clear)}%', 'The chance that the nominee wins big enough to unite the party, going by betting on delegate counts. ' + (f'It moves {whole(history)}% to {whole(bet)}%.' if whole(bet) != whole(history) else f'It leaves the {whole(history)}% where it is.')
                      + (' It counts for less than past races because few people trade it.' if m.get('spread', 0.1) > 0.05 else '')])
    if count:
        won, awarded, total = count['won'], count['awarded'], count['total']; p = with_delegates(bet, won, awarded, total, PARTY == 'R'); need = (2 / 3 * total - won) / max(1, total - awarded)
        parts.append(['Delegates', f"{family(count['leader'])} {won:,} of {awarded:,} so far", f'That is already two-thirds of all {total:,}.' if need <= 0 else 'Two-thirds now depends on rivals releasing theirs.' if need > 1 else f'It takes {whole(need)}% of the rest to reach two-thirds of all {total:,}.'])
    else: parts.append(['Delegates', 'None yet', f'Voting starts in early {YEAR}. The real count takes over then, and the first ballot at the convention settles it.'])
    if united is not None: parts, steps = [['The result', 'United' if united else 'Split', party.get('why') or '']], []; p = float(united)
    else:
        p = min(0.98, max(0.02, p)); usual, a, b, _ = unite_steps(noms, YEAR, PARTY, OPEN, swing); of = lambda open_race: [d['united'] for d in noms if d['power'] and d['open'] == open_race]; ran, alone = of(False), of(True)
        last = next(r for r in table(os.path.join(D, 'midterms.csv')) if int(r['year']) == YEAR - 2); lost = int(last['seats_before']) - int(last['seats_after'])
        steps = [['The usual chance', usual, f"About {round(10 * sum(d['united'] for d in noms) / len(noms))} in 10 parties have lined up behind their nominee since {noms[0]['year']}."],
                 ['No president running' if OPEN else 'A president running', a, (f"{family(last['president'])} can't run again, so rivals fight for the job. " if OPEN else '') + (f'Without a president running, only {sum(alone)} of {len(alone)} united.' if OPEN else f'With a president running, {sum(ran)} of {len(ran)} united.')],
                 ['A big midterm loss' if swing <= -5 else 'The midterms', b, f"{them} {'lost' if lost > 0 else 'won'} {abs(lost)} House seats in {YEAR - 2}. " + ('A beaten party argues about what to change.' if swing <= -5 else 'A party that does well has less to argue about.')],
                 [f'{ADJ[PARTY]} rules', history, 'Most states give their winner most of the delegates, so a leader pulls away fast.' if PARTY == 'R' else 'Delegates are split by share of the vote, so rivals can hang on.']]
        if clear is not None: steps.append(['Betting on delegates', bet, f'On Kalshi, people bet on the delegate count. They see {an(whole(clear))} chance of a clear winner.'])
        if count: steps.append(['Delegates so far', p, f"{family(count['leader'])} has {won:,} of the {awarded:,} given out. " + (f'That is already two-thirds of all {total:,}.' if need <= 0 else 'Two-thirds now depends on rivals releasing theirs.' if need > 1 else f'It takes {whole(need)}% of the rest to reach two-thirds.')])
        steps[-1][1] = p
    return {'chance': p, 'known': united, 'history': history, 'markets': clear, 'steps': steps, 'why': party.get('why') or '', 'count': dict(count, leader=family(count['leader']), need=math.ceil(2 * count['total'] / 3)) if count else None,
            'past': [['With no president running, after a big midterm loss', spot, early], [f'When {them} picked someone new, since 1972', new, '']], 'question': f'Did {them} unite?' if united is not None else f'Will {them} unite?', 'answer': ('Yes' if united else 'No') if united is not None else f'{whole(p)}%', 'parts': parts}


def jobs_pillar(eco, jobs, gap):
    """The second pillar. jobs is [(YYYY-MM, jump as reported, unemployment rate)], oldest first; gap is {'low', 'now', 'date'}."""
    year = [(int(m[5:7]), j) for m, j, _ in jobs if m[:4] == str(YEAR) and int(m[5:7]) in MONTHS]; seen = len(year); peak = max((j for _, j in year), default=None)
    m, jump, rate = jobs[-1]; t = index(m); broken = peak is not None and peak >= LINE; over = seen >= len(MONTHS); known = False if broken else True if over else None
    last = eco.surveys[-1] if eco.surveys else None; expected = last[3] - last[2] if last and last[2] is not None and last[3] is not None else None
    left, lead = len(MONTHS) - seen, max(1, index(f'{YEAR}-01') - t); p = float(known) if known is not None else min(0.98, max(0.02, eco.steady(t, lead, left, jump, gap['low'], expected))); steps, rates = [], None
    when = f'{calendar.month_name[int(m[5:7])]} {m[:4]}'; how = 'It is not climbing.' if jump < 0.2 else f'It has climbed {signed(jump)} from its low.' if jump < LINE else f'It has already jumped {signed(jump)}, but only {YEAR} counts.'
    parts = [['Now', f'{rate:.1f}% in {when}', f'{how} The pillar breaks if it climbs {LINE:.2f} above its low in any month from January to October {YEAR}.' if seen == 0 else f'{how} {seen} of the 10 months that count are in, and the biggest jump is {signed(max(peak, 0))}. It breaks at {LINE:.2f}.']]
    ahead = last[4].get(YEAR) if last else None
    if ahead is not None:
        view = 'little change' if expected is None or -0.2 < expected < 0.1 else 'a fall' if expected <= -0.2 else 'a small rise' if expected < 0.6 else 'a big rise'
        alike = [y for s, y in eco.past(t, lead, left) if s[2] is not None and (abs(s[2] - expected) <= 0.15 or 0.6 <= min(expected, s[2]))] if expected is not None and known is None else []
        before = f' When they did before, a jump came {whole(1 - sum(alike) / len(alike))}% of the time.' if len(alike) >= 24 else ''
        parts.append([f'Forecast for {YEAR}', f'{ahead:.1f}%', f'The middle guess of professional forecasters in {month_name(month(last[1]))}. They expect {view} from here.{before} Real numbers replace the forecast as they come in.'])
    low, now = gap['low'], gap.get('now'); meaning = 'Ten-year rates minus three-month rates' + ('. ' if now is not None else ', at their closest in the past year. ')
    parts.append(['Interest rates', f"{signed(now if now is not None else low, 1)}-point gap", meaning + (f'The gap went as low as {signed(low, 1)} in the past year, and below zero is the classic early warning of a jump.' if low < 0 else f'The lowest in the past year was {signed(low, 1)}. Below zero is the classic early warning of a jump.' if now is not None else 'Below zero is the classic early warning of a jump.')])
    parts.append(['Put together', f'{whole(p)}%', 'How often unemployment stayed steady from a point like this one, going by every month since the 1950s.'])
    if known is None:
        usual, a, b, _ = eco.steps(t, lead, left, jump, gap['low'], expected); early = abs(whole(a) - whole(usual)) < 2
        steps = [['The usual chance', usual, 'How often it has stayed steady over a stretch like this since the 1950s.'],
                 ['Unemployment now', a, (f"{seen} of the 10 months that count are in, and the biggest climb is {signed(max(peak, 0))}. " if seen else '') + f"It is at {eco.average.get(t, rate):.1f}% and {'not climbing' if jump < 0.2 else f'up {signed(jump)} from its low'}. "
                  + (f'This early, that says little about {YEAR}.' if early else 'A jump usually starts with a slow climb, and there is none.' if jump < 0.2 else 'A climb tends to feed itself: people who lose jobs spend less, and that costs more jobs.')],
                 ['Interest rates', b, 'Short-term rates went above long-term ones in the past year. That is the classic warning of layoffs.' if low < 0 else 'The gap between long-term and short-term rates got small in the past year. That is an early warning of layoffs.' if low < 1 else 'The gap between long-term and short-term rates stayed wide in the past year. That is a good sign.']]
        if ahead is not None: steps.append(['What forecasters expect', p, f'Professional forecasters expect {ahead:.1f}% in {YEAR}, {view} from here.' + (f' When they expected that before, a jump came {whole(1 - sum(alike) / len(alike))}% of the time.' if before else '')])
        steps[-1][1] = p; calm = max(jump, 0) <= CALM; rates = {'low': low, 'usual': sum(eco.gap.values()) / len(eco.gap), 'calm': calm, 'now': 0 if low >= 1 else 1 if low >= 0 else 2, 'cases': eco.by_rates(t, lead, len(MONTHS), calm) if not seen else None}
    line = [[month(i), round(eco.average[i], 2)] for i in range(index(f'{YEAR - 3}-01'), t + 1) if i in eco.average]; low = min(v for k, v in eco.average.items() if t - 12 <= k <= t)
    if known is not None: parts = [['The result', 'Jumped' if broken else 'Steady', f'It jumped {signed(peak)} in {YEAR}, past the {LINE:.2f} line.' if broken else f'The biggest jump from January to October was {signed(max(peak, 0))}, under the {LINE:.2f} line.']]
    return {'chance': p, 'known': known, 'question': 'Did unemployment stay steady?' if known is not None else 'Will unemployment stay steady?', 'answer': ('Yes' if known else 'No') if known is not None else f'{whole(p)}%', 'parts': parts,
            'steps': steps, 'rates': rates, 'jump': jump, 'rate': rate, 'month': month_name(m), 'peak': peak, 'seen': seen, 'forecast': ahead, 'line': line, 'breaks': round(low + LINE, 2), 'views': [[y, last[4][y]] for y in (YEAR - 1, YEAR) if last and y in last[4]]}


def to_go(t): return max(0, index(f'{YEAR}-11') - t - 1)                                         # months left to the vote when the jobs report for month t is out
def bets(path=os.path.join(D, 'vote_bets.csv')):
    """What bettors expected before past elections: {(year, months before the vote): the Democratic share of the two parties' vote}"""
    return {(int(r['year']), int(r['months_before'])): float(r['democratic_share']) for r in table(path)}


def bet_weights(rows, noms, swings, eco, leave=None):
    """How much the betting counts, by the months left to the vote: the share of it that brings the estimate closest to the past
    results (the smallest squared misses). Every month counts the same however many elections have a record of it. `leave` keeps
    one election out, to test the weights on it."""
    record, maps, with_it, alone = bets(), past_maps(), {}, {}; months = sorted({n for _, n in record})
    for n in months:
        pairs = []
        for y, party, _, guess, got, *_ in look_back(rows, noms, swings, eco, index(f'{YEAR}-11') - n - 1, n <= 2, maps):
            if (y, n) in record and y != leave: s = record[y, n] if party == 'D' else 100 - record[y, n]; pairs.append((s - guess, got - guess))
        if pairs: with_it[n], alone[n] = sum(a * b for a, b in pairs) / len(pairs), sum(a * a for a, _ in pairs) / len(pairs)
    best = sum(with_it.values()) / sum(alone.values()); held = HOLD * sum(alone.values()) / len(alone); out = {}
    for n in months:
        k = {m: max(0, 1 - abs(m - n) / NEAR) for m in alone}
        out[n] = min(1.0, max(0.0, (sum(k[m] * with_it[m] for m in k) + held * best) / (sum(k[m] * alone[m] for m in k) + held)))
    return out


def bet_weight(n, path=os.path.join(D, 'bet_weights.csv')):
    """The weight for n months before the vote, as worked out in December 2026 and kept: python model.py --weights writes them again."""
    kept = {int(r['months_before']): float(r['weight']) for r in table(path)}; return kept[min(n, max(kept))]


def both_shown(one, two):
    """The chance that both pillars hold, in whole percent: the two chances as the page shows them, multiplied, so that the sum there checks out"""
    a, b = (100 if p['known'] else whole(p['chance']) for p in (one, two)); return min(99, max(1, round(a * b / 100)))


def vote_now(rows, eco, t, both, steady, pillars, bet=None, shown=None):
    """The vote of the party in power: (its share now, its share if both pillars hold, its share if one breaks, where the first
    comes from, how far the betting moved it). If both hold there was no jump, so the economy did better than expected; if one
    breaks it likely did worse. bet is the Democratic lead that bettors expect, in points; it moves all three alike. shown is
    the chance that both hold as the page words it."""
    shown = shown or whole(both); b = worth(rows, eco); x = lean(rows, pillars); m = eco.since_midterms(YEAR, t); (g, dg), (u, du) = m['growth'], m['rise']; again = YEARS == 4 and not OPEN
    calm = [v - (1 - steady) * d for v, d in m.values()]; rough = [(v - both * c) / (1 - both) if both < 0.999 else v + d for (v, d), c in zip(m.values(), calm)]
    now, stood, broke = vote_share(b, x, g, u, again), vote_share(b, 1.0, *calm, again), vote_share(b, -1.0, *rough, again)
    w = bet_weight(to_go(t)); move = 0.0 if bet is None else w * (50 + (bet if PARTY == 'D' else -bet) / 2 - now); now, stood, broke = now + move, stood + move, broke + move
    _, _, grow, fall, _ = pushes(x, g, u, again); worths = [round(b[1] * x, 1), round(b[2] * grow, 1), round(b[3] * fall, 1), round(b[4] * again, 1), round(move, 1)]; soon = eco.quarter(t) < 4 * YEAR + 2; due = 'Expected: ' if soon else ''
    yet = ' expected' if soon else ''
    parts = [['Start', f'{round(now, 1) - sum(worths):.1f}%', 'What the party in power gets when nothing pushes either way.', 'What a party in power gets when nothing pushes either way'],
             ['Pillars', plus(worths[0]), f'{an(shown).capitalize()} chance that both hold. Holding adds {b[1]:.1f}, breaking takes off {b[1]:.1f}, and the estimate leans to the likelier one.' if 0 < both < 1 else 'Both held.' if both else 'One broke.', f'There is {an(shown)} chance that both hold' if 0 < both < 1 else 'Both held' if both else 'One broke'],
             ['Growth', plus(worths[1]), f"{due}{signed(g, 1)}% a year per person from the midterms to the election. About {NEUTRAL:.0f}% is neutral.", f'Voters reward rising incomes. {signed(g, 1)}% a year{yet}, and {NEUTRAL:.0f}% is neutral'],
             ['Unemployment', plus(worths[2]), due + ('about the same' if abs(u) < 0.05 else f"{abs(u):.1f} points {'higher' if u > 0 else 'lower'}") + (' at the election as at the midterms.' if abs(u) < 0.05 else ' at the election than at the midterms.'), 'Voters punish lost jobs. ' + ('About the same' + yet if abs(u) < 0.05 else f"{abs(u):.1f} points {'higher' if u > 0 else 'lower'}{yet}")],
             ['President', plus(worths[3]) if again else 'None', f'Running again after one term adds {b[4]:.1f}.' + ('' if again else ' No president is running this time.'), 'Running again after one term' if again else 'None is running'],
             ['Betting', plus(worths[4]) if bet is not None else 'None', f'On Kalshi the middle bet is {ahead(bet)}. It counts for {whole(w)}%, the share that fit best this far out in past elections.' if bet is not None else 'It cannot be read right now, so it is left out.', f'Bettors on Kalshi expect {ahead(bet)}. That counts for {whole(w)}%' if bet is not None else 'Not readable right now']]
    return now, stood, broke, parts, move


def tested(lines):
    """The record of one set of past readings."""
    n = len(lines); mean = lambda v: sum(v) / n
    return {'lines': lines, 'of': n, 'right': sum((l[2] > 0.5) == l[5] for l in lines), 'missed': [l[0] for l in lines if (l[2] > 0.5) != l[5]], 'miss': round(mean([abs(l[3] - l[4]) for l in lines]), 1), 'near': sum(abs(l[3] - l[4]) <= 2 for l in lines), 'votes_miss': round(mean([abs(l[6] - l[7]) for l in lines]))}


def reading(rows, eco, party, jobs, gap, today, swings=None, noms=None, bet=None):
    """Everything the page shows about the next election.
    party   {'united': None, True or False, 'why': a sentence, 'markets': None or {'names': [[name, chance of the nomination]] from
            the favorite down, 'ladder': {name: (chance of a majority of the delegates, of 60%)}, 'spread': the usual space between
            buyers and sellers there}, 'delegates': None or {'leader', 'won', 'awarded', 'total'}}
    jobs    [(YYYY-MM, jump, unemployment rate)], oldest first
    gap     {'low': the smallest gap of the past twelve months, 'now': the latest, 'date': its day}
    bet     None or the lead that bettors expect the Democrats to have in the popular vote, in points"""
    swings = swings or midterm_swings(); noms = noms or nominations(rows, swings); r = record(rows); us, rival = PARTY, OTHER[PARTY]; t = index(jobs[-1][0])
    one, two = party_pillar(noms, swings, party), jobs_pillar(eco, jobs, gap); both, shown = one['chance'] * two['chance'], both_shown(one, two); pillars, p = chance(rows, both)
    now, stood, broke, vote_parts, move = vote_now(rows, eco, t, both, two['chance'], pillars, bet, shown); sign = 1 if PARTY == 'D' else -1
    shares = lambda v: {us: round(v, 1), rival: round(100 - round(v, 1), 1)}; seats = lambda v: dict(zip('DR', electoral_votes(sign * 2 * (v - 50))))
    cases = {k: {'vote': shares(v), 'votes': seats(v)} for k, v in (('stood', stood), ('broke', broke))}; vote, votes = shares(now), seats(now); total = sum(votes.values())
    odds = {us: whole(p)}; odds[rival] = 100 - odds[us]; side = max('RD', key=lambda s: odds[s]); top = odds[side]
    if top > 50: votes[side] = max(votes[side], total // 2 + 1); votes[OTHER[side]] = total - votes[side]          # never more electoral votes for the side with the smaller chance
    called = one['known'] is False or two['known'] is False or (one['known'] and two['known'])
    kind = 'called' if called else 'even' if top < 55 else 'lean' if top < 70 else 'likely'
    head = {'called': f'The call: {NAME[side]}', 'even': 'Too close to call', 'lean': f'Leaning {ADJ[side]}', 'likely': f'Likely {ADJ[side]}'}[kind]
    if called and one['known'] and two['known']: text = f"Both pillars held. When that happened, the party in power won {r['stood'][0]} of {r['stood'][1]} elections since {r['first']}."
    elif called:
        what = listed([w for w, k in ((f'{NAME[us]} split', one), ('unemployment jumped', two)) if k['known'] is False])
        text = f"A pillar broke: {what}. When that happened, the party in power won only {r['broke'][0]} of {r['broke'][1]} elections since {r['first']}."
    else: text = f"{NAME[side]} have {an(top)} chance of winning the White House in {YEAR}, and {NAME[OTHER[side]]} have {100 - top}%."
    say = text; text += f" Estimated vote: {NAME[side]} {vote[side]:.1f}%, {NAME[OTHER[side]]} {vote[OTHER[side]]:.1f}%." if vote['D'] != vote['R'] else ' Estimated vote: a tie.'
    how = 'Both pillars held.' if called and one['known'] and two['known'] else 'A pillar has broken.' if called else f'There is {an(shown)} chance that both pillars hold.'
    note = 'The vote and the White House lean different ways here, which can happen when a race is this close.' if max('RD', key=lambda s: vote[s]) != side and vote['D'] != vote['R'] else ''; how = f'{how} {note}'.strip()
    ahead, settled = index(f'{YEAR}-11') - t, one['known'] is not None; past = lambda i, s: tested(look_back(rows, noms, swings, eco, i, s))
    looks = [dict(past(t, settled), when=f'{far(ahead)} before' if ahead > 1 else 'Right before')] + ([dict(past(index(f'{YEAR - 1}-11'), False), when='One year before')] if ahead > 14 else []) + ([dict(past(index(f'{YEAR}-10'), True), when='Right before')] if ahead > 1 else [])
    return {'year': YEAR, 'party': PARTY, 'date': today.isoformat(), 'date_words': day_name(today), 'kind': kind, 'call': side, 'headline': head, 'text': text, 'say': say, 'note': note, 'chance': odds, 'vote': vote, 'votes': votes, 'cases': cases,
            'both': shown if not called else round(100 * both), 'how': how, 'pillars_only': whole(pillars), 'facts': extra_facts(rows), 'pillars': {'party': one, 'jobs': two}, 'gap': gap, 'vote_parts': vote_parts, 'bet': {'lead': bet, 'weight': bet_weight(to_go(t)), 'moved': round(move, 2)},
            'look_back': {'first': FIRST_LOOK, 'ahead': ahead, 'tie': round(sum(abs(50 - l[4]) for l in looks[0]['lines']) / looks[0]['of'], 1), 'sets': looks}}


BARRED = (1960, 1988, 2000, 2008, 2016)                  # the president could not run again: the 22nd Amendment
def extra_facts(rows):
    """How parties did without the president running, when he was not allowed to, after one term in office and after more, as
    [won, elections] since 1952, and [year, won] for every election since 1860 with both one term and no president running."""
    new = [e for e in rows if e['year'] >= 1952]; count = lambda es: [sum(e['won'] for e in es), len(es)]
    return {'open': count([e for e in new if not e['president_ran']]), 'barred': count([e for e in new if e['year'] in BARRED]), 'one_term': count([e for e in new if e['years'] == 4]), 'longer': count([e for e in new if e['years'] > 4]),
            'both': [[e['year'], e['won']] for e in rows if e['years'] == 4 and not e['president_ran']]}


if __name__ == '__main__':
    import json, sys
    rows = elections(); eco = Economy()
    if '--weights' in sys.argv:
        swings = midterm_swings(); w = bet_weights(rows, nominations(rows, swings), swings, eco); n = {m: sum(k[1] == m for k in bets()) for m in w}
        with open(os.path.join(D, 'bet_weights.csv'), 'w', encoding='utf-8', newline='') as f: out = csv.writer(f, lineterminator='\n'); out.writerow(('months_before', 'elections', 'weight')); out.writerows((m, n[m], f'{w[m]:.2f}') for m in sorted(w))
        raise SystemExit('Written: data/bet_weights.csv')
    for k, v in record(rows).items(): print(f'{k:14s}', v)
    last = month(eco.last); d = reading(rows, eco, {'united': None}, [(last, eco.jump[eco.last], eco.rate[last])], {'low': eco.low[eco.last]}, datetime.date.today())
    print(json.dumps(d, indent=1, ensure_ascii=False))
