"""Would the odds of a recession make the unemployment pillar's chance better? Tried on December 24, 2026. They would not. methodology.html,
"Tested and left out", says what came out.

    python research/recession_odds.py

Kalshi has bet on recessions for only a few years, so the test uses what professional forecasters have said every quarter since 1968: the
chance that output falls in the next quarter (research/anxious_index.csv, the "anxious index" of the Survey of Professional Forecasters,
Federal Reserve Bank of Philadelphia). Every third month from 1975 on is read from earlier months only, the way the site would have read it
then, in three ways: by the site's three signs, by those and the odds as a fourth, and by the three signs averaged with the odds alone.
The score is the average of minus the log of the chance given to what happened, so lower is better.
"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import model as M


def odds_by_month(eco):
    """The newest survey's odds in every month, for up to half a year after it came out."""
    said = [(int(r['survey'][:4]) * 12 + 3 * int(r['survey'][5]) - 2, float(r['chance'])) for r in M.table(os.path.join(HERE, 'anxious_index.csv'))]
    return {i: next((v for at, v in reversed(said) if at <= i <= at + 5), None) for i in eco.jump}


def past(eco, odds, t, lead):
    """As Economy.past, with the odds as a fourth sign, and by month."""
    out = {}
    for i in eco.jump:
        if i + lead + 9 > t or eco.low[i] is None: continue
        ahead = [eco.jump[i + lead + k] for k in range(10) if i + lead + k in eco.jump]
        if len(ahead) >= 9: out[i] = eco.signs(i) + (odds[i],), float(max(ahead) < M.LINE)
    return out


def steady(known, here, use):
    """As Economy.steady, by the signs in `use`."""
    scale = []
    for k in use:
        v = [s[k] for s, _ in known if s[k] is not None]
        if len(v) < 60: scale.append(None); continue
        mean = sum(v) / len(v); scale.append((mean, math.sqrt(sum((x - mean) ** 2 for x in v) / len(v)) or 1))
    at = lambda s: [1.0] + [0.0 if s[k] is None else (s[k] - c[0]) / c[1] for k, c in zip(use, scale) if c]
    n = len(at(here)); b = M.fit([at(s) for s, _ in known] + [[1.0] + [0.0] * (n - 1)] * 2, [h for _, h in known] + [1.0, 0.0], [1 / 12] * len(known) + [0.5, 0.5], [1e-6] + [1 / 3] * (n - 1))
    return M.expit(sum(x * c for x, c in zip(at(here), b)))


def main():
    eco = M.Economy(); odds = odds_by_month(eco); miss = lambda p, held: -math.log(max(1e-3, p if held else 1 - p)); print('months before the election year | months tested | three signs | odds as a fourth | half and half')
    for lead in (20, 14, 11, 8, 5, 2):
        full, score = past(eco, odds, eco.last, lead), []
        for t in range(M.index('1975-01'), eco.last + 1, 3):
            if t not in full or odds[t] is None: continue
            known = list(past(eco, odds, t, lead).values())
            if len(known) < 100: continue
            here, held = full[t]; three, four, alone = (steady(known, here, use) for use in ((0, 1, 2), (0, 1, 2, 3), (3,)))
            score.append([miss(p, held) for p in (three, four, M.expit((M.logit(three) + M.logit(alone)) / 2))])
        print(f'{lead:2d} | {len(score)} | ' + ' | '.join(f'{sum(s[k] for s in score) / len(score):.3f}' for k in range(3)))


if __name__ == '__main__': main()
