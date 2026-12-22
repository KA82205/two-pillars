# Two Pillars

Who keeps the White House, from two questions about the party that holds it.

**Site:** https://ka82205.github.io/two-pillars/

1. **Is it united behind its nominee?** Key 2 of Allan Lichtman's 13 Keys: the nominee wins at least two-thirds of the delegates on the first ballot, and there is no deep split in the open.
2. **Is unemployment steady?** The Sahm rule: the three-month average of the unemployment rate has not climbed 0.50 points above its low of the past year, in any month from January to October.

If both hold, the party keeps the White House. If either breaks, it loses. Neither rule was changed or fitted.

## The record

| | White House | Popular vote |
|---|---|---|
| Since 1952 | 18 of 19 (missed 2000) | 18 of 19 (missed 2016) |
| 1860 to 1948 | 20 of 23 (missed 1876, 1880, 1888) | 22 of 23 (missed 1880) |
| All | 38 of 42 | 40 of 42 |

When both pillars held, the party in power won 21 of 23 elections, and the popular vote all 23 times. When one broke, it won 2 of 19.

**What to keep in mind.** The two rules were put together in 2026, when every one of these results was known. 2028 is the first real test. Before 1952 there is no usable monthly unemployment rate, so the older test uses Lichtman's own recession ratings, which he made in hindsight.

## The two estimates

Neither one can change the call.

- **Popular vote:** the average margin of past elections where the pillars did the same, with recent ones counting more (the weight halves every eight years).
- **Electoral votes:** the 2024 map, with every state moved by as much as the popular vote.

Tested on elections since 1984, each guessed only from earlier ones, the popular vote was off by 4.7 points on average and the electoral votes by 55.

## What was tried and left out

- **Time in office.** Making the party be in its first term fixes 2000 but breaks 1988 (still 18 of 19), and drops the older test from 20 of 23 to 12.
- **Other factors.** Of 44 tested, a united party and no recession were the only two that held up both before and after 1950.

## How it updates

`.github/workflows/update.yml` runs every three hours, on GitHub, with nothing else needed.

- **Unemployment:** FRED (`SAHMREALTIME`, `UNRATE`). If FRED cannot be read, the rate comes from the Bureau of Labor Statistics and the jump is worked out from it.
- **The party:** the delegate count as [Misery and Momentum](https://github.com/KA82205/misery-and-momentum) reads it from The Green Papers and Wikipedia.
- A figure that fails a check is not used. The page keeps the last good one, and the run is marked as failed if that goes on for three days.
- Each run also compares the past jumps in `data/elections.csv` with the whole published series.

**By hand, only if it happens:** if the party fights in the open even though its nominee has two-thirds of the delegates, write what happened in `open_split` in `data/by_hand.json`. The party pillar then breaks.

## Files

| | |
|---|---|
| `model.py` | the rules, the record, the estimates and the 2028 reading |
| `update.py` | reads the sources, checks them and rebuilds the site |
| `page.py`, `site.html` | the page and what fills it in |
| `data/elections.csv` | all 42 elections: both pillars, the jump, the result and the popular vote |
| `data/map_2024.csv` | the 2024 result in every state |
| `docs/` | the site, and `docs/data.json`, the current reading |
| `tests/` | `python -m unittest discover tests` |

## Sources

[Lichtman's ratings](https://en.wikipedia.org/wiki/The_Keys_to_the_White_House), the [Sahm rule as reported at the time](https://fred.stlouisfed.org/series/SAHMREALTIME) (Claudia Sahm, FRED), the [unemployment rate](https://fred.stlouisfed.org/series/UNRATE) (Bureau of Labor Statistics), and the [popular vote before 1952](https://en.wikipedia.org/wiki/Tipping-point_state). Fonts: Alfa Slab One and Public Sans, under the SIL Open Font License (`docs/fonts`).
