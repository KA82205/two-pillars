"""Two Pillars: who keeps the White House, from two questions about the party that holds it.

  1  Is it united behind its nominee?   Key 2 of Allan Lichtman's 13 Keys: two-thirds of the delegates on the first
                                        ballot, and no deep split in the open
  2  Is unemployment steady?            the Sahm rule, as it read at the time: the three-month average has not climbed
                                        0.50 above its low of the past year, in any month from January to October

Both hold: the party keeps the White House. Either breaks: it loses. Nothing in the two rules was changed or fitted.

Two estimates go with the call, and neither one can change it:
  the popular vote       the average margin of past elections where the pillars did the same, recent ones counting more
                         (the weight halves every eight years)
  the electoral votes    the last map, with every state moved by as much as the popular vote

    python model.py      print the record and the reading
"""
import calendar, csv, datetime, os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data')
YEAR, PARTY, LAST_MAP = 2028, 'R', 'map_2024.csv'        # the election called, the party in power, the map it starts from
LINE = 0.50                                              # the Sahm rule's own line
MONTHS = range(1, 11)                                    # January to October: what is out before the vote
HALF = 8                                                 # years in which an election's weight halves in the popular vote estimate
NAME = {'R': 'Republicans', 'D': 'Democrats'}
ADJ = {'R': 'Republican', 'D': 'Democratic'}
OTHER = {'R': 'D', 'D': 'R'}


def table(path):
    with open(path, encoding='utf-8', newline='') as f: return list(csv.DictReader(f))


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
            'open': (sum(e['united'] for e in rows if not e['president_ran']), sum(not e['president_ran'] for e in rows)),
            'steady_years': (sum(e['steady'] for e in new), len(new)),
            'missed': [e['year'] for e in rows if held(e) != e['won']], 'missed_vote': [e['year'] for e in rows if held(e) != (e['vote'] > 0)]}


def vote_estimate(rows, stands, year=YEAR):
    """The popular vote margin of the party in power, from past elections where the pillars did the same."""
    past = [(0.5 ** ((year - e['year']) / HALF), e['vote']) for e in rows if held(e) == stands and e['year'] < year]
    return sum(w * v for w, v in past) / sum(w for w, _ in past)


def states(path=os.path.join(D, LAST_MAP)):
    return [(r['state'], int(r['electoral_votes']), float(r['democratic_margin'])) for r in table(path)]


NATION_2024 = -1.50                                      # the Democratic margin in the 2024 popular vote, two-party


def electoral_votes(democratic_margin, last=None):
    """(Democratic, Republican) electoral votes if every state moves from the last map by as much as the nation."""
    last = last or states(); move = democratic_margin - NATION_2024
    d = sum(v for _, v, m in last if m + move > 0)
    return d, sum(v for _, v, _ in last) - d


def share(k, n): return (k + 0.5) / (n + 1)              # a past share, with half a yes and half a no added


def chances(rows, united=None, broken=False, seen=0):
    """The chance that both pillars hold, and that the party in power wins. `united` is None until it is known; `seen` is
    the last month of the election year whose unemployment figure is out (0 before the year starts)."""
    r = record(rows); new = [e for e in rows if e['year'] >= 1952]
    p_united = share(*r['open']) if united is None else float(united)
    left = [e for e in new if e['jump_month'] is None or e['jump_month'] > seen]          # no jump by this month
    p_steady = 0.0 if broken else 1.0 if seen >= MONTHS[-1] else share(sum(e['steady'] for e in left), len(left))
    both = p_united * p_steady
    return both, both * share(*r['stood']) + (1 - both) * share(*r['broke'])


FRACTIONS = [(1 / 2, '1 in 2'), (3 / 5, '3 in 5'), (2 / 3, '2 in 3'), (3 / 4, '3 in 4'), (4 / 5, '4 in 5'), (9 / 10, '9 in 10')]
def words(p): return min(FRACTIONS, key=lambda f: abs(f[0] - p))[1]
def tenths(p): return f'{min(9, max(1, round(p * 10)))} in 10'
def points(m): return f'{abs(m):.0f}' if abs(m) >= 0.5 else 'less than 1'
def month_name(m): return f'{calendar.month_name[int(m[5:7])]} {m[:4]}'
def day_name(d): return f'{calendar.month_name[d.month]} {d.day}, {d.year}'
def signed(x): return f'{x:.2f}'.replace('-', '\u2212')


def reading(rows, party, jobs, today):
    """Everything the page shows about the next election.
    party   {'united': None, True or False, 'nominee': name or None, 'why': a sentence or ''}
    jobs    [(YYYY-MM, jump, unemployment rate)], oldest first"""
    r = record(rows); them, rival = NAME[PARTY], NAME[OTHER[PARTY]]
    year = [(int(m[5:7]), j) for m, j, _ in jobs if m[:4] == str(YEAR) and int(m[5:7]) in MONTHS]
    seen = max((m for m, _ in year), default=0); peak = max((j for _, j in year), default=None)
    broken = peak is not None and peak >= LINE; over = seen >= MONTHS[-1]
    month, jump, rate = jobs[-1]; united = party.get('united'); who = party.get('nominee')
    both, p = chances(rows, united, broken, seen)
    est = {}
    for key, stands in (('stood', True), ('broke', False)):
        m = vote_estimate(rows, stands); d, rep = electoral_votes(m if PARTY == 'D' else -m)
        side = PARTY if m > 0 else OTHER[PARTY]
        est[key] = {'party': side, 'margin': round(abs(m), 1), 'votes': d if side == 'D' else rep, 'other': rep if side == 'D' else d}
    size = lambda k: f"{NAME[est[k]['party']]} by about {points(est[k]['margin'])} in the popular vote, with about {est[k]['votes']} electoral votes"

    if united is None: a1 = party.get('why') or ('Not known yet. There is no nominee.' if not who else f'Not known yet. {who} leads, but the delegate count is not settled.')
    elif united: a1 = party.get('why') or f"Yes. {who or 'The nominee'} won at least two-thirds of the delegates."
    else: a1 = party.get('why') or f"No. {who or 'The nominee'} got under two-thirds of the delegates."
    if broken: a2 = f'No. It jumped {signed(peak)}.'
    elif over: a2 = f'Yes. The biggest jump was {signed(max(peak, 0))}.'
    elif seen: a2 = f'Yes so far. The biggest jump this year is {signed(max(peak, 0))}.'
    elif jump >= LINE: a2 = f'Not right now. It has jumped {signed(jump)}, but only {YEAR} counts.'
    else: a2 = f'Yes so far. It was {rate:.1f}% in {month_name(month)}.'

    if united is False or broken:
        kind, side = 'called', OTHER[PARTY]; head = f'The call: {NAME[side]}'
        what = f'{them} split' if united is False and not broken else 'unemployment jumped' if united is not False else f'{them} split and unemployment jumped'
        text = f"A pillar broke: {what}. When that happened, the party in power won only {r['broke'][0]} of {r['broke'][1]} elections since {r['first']}. The estimate is {size('broke')}."
    elif united and over:
        kind, side = 'called', PARTY; head = f'The call: {NAME[side]}'
        text = f"Both pillars held. When that happened, the party in power won {r['stood'][0]} of {r['stood'][1]} elections since {r['first']}. The estimate is {size('stood')}."
    else:
        side = PARTY if p > 0.5 else OTHER[PARTY]; top = max(p, 1 - p)
        kind = 'even' if top < 0.53 else 'lean'; head = 'Too close to call' if kind == 'even' else f'Leaning {ADJ[side]}'
        why = f'{them} have no nominee yet, so nobody knows if they will unite.' if united is None and not who else \
              f'Nobody knows yet if {them} will unite.' if united is None else f'{them} are united. Now unemployment has to stay steady through October.'
        text = (f'It is close to even for {YEAR}, as of {day_name(today)}. ' if kind == 'even' else f'About a {words(top)} chance for {YEAR}, as of {day_name(today)}. ') + why
    if united is None and not seen and not broken:
        odds = f"Parties with no president running unite about half the time ({r['open'][0]} of {r['open'][1]} since {r['first']}), and unemployment stayed steady in {r['steady_years'][0]} of the last {r['steady_years'][1]} election years. Both holding is about a {tenths(both)} chance."
    else:
        odds = f'It comes from how often parties in this spot united and how often unemployment stayed steady from this point on. Both holding is about a {tenths(both)} chance now.'
    return {'year': YEAR, 'party': PARTY, 'date': today.isoformat(), 'date_words': day_name(today), 'kind': kind, 'call': side, 'headline': head, 'text': text,
            'chance': round(max(p, 1 - p), 3), 'chance_words': words(max(p, 1 - p)), 'chance_note': odds, 'united': united, 'steady': None if not seen else not broken,
            'steady_now': not broken and (bool(seen) or jump < LINE), 'answer_party': a1, 'answer_jobs': a2, 'both_words': tenths(both), 'broke_words': tenths(1 - both),
            'estimates': est, 'jump': jump, 'jump_words': signed(jump), 'jump_month': month_name(month), 'rate': rate, 'peak': peak, 'seen': seen}


if __name__ == '__main__':
    rows = elections(); r = record(rows)
    for k, v in r.items(): print(f'{k:14s}', v)
    print('popular vote estimate: both hold', round(vote_estimate(rows, True), 1), ' one breaks', round(vote_estimate(rows, False), 1))
    print(reading(rows, {'united': None}, [('2026-11', -0.03, 4.0)], datetime.date(2026, 12, 22)))
