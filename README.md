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

## The live chances

Until the answers are in, each pillar has a chance of holding. Nobody picks an answer; every number is read and worked out again on each update.

**Will the party unite?**

1. **Past races.** Every nomination of the party in power since 1860, and every open race of the other party since 1972 (56 in all), compared by three things: whether a president is running, how many House seats the party won or lost in the midterms, and whether its rules hand most states' delegates to the winner (Republicans since 1972).
2. **Betting odds.** The favorite's chance on Polymarket and Kalshi moves that by a few points: down while nobody is an even bet, up as somebody runs away with it. The move is small on purpose. In the 18 open races since 1972, the size of an early lead did not tell which parties would unite.
3. **Delegates.** Once people vote, the count from The Green Papers takes over: what the leader has, the usual share of what is left, and the part of the rivals' delegates that usually moves over.
4. **The result.** The first ballot at the convention settles it.

**Will unemployment stay steady?**

Every month since the 1950s that stood as far from an election year as this one, compared by two things: how far unemployment had climbed by then, and the smallest gap between ten-year and three-month Treasury rates in the year before (counted between -0.5 and 1.5 points, because beyond that it says nothing more). Tested month by month from 1975 on, each time using only earlier months, this beat the plain average at every distance. A jump in the election year settles it at once; otherwise October's figure does.

**The chance of winning** puts the two together with how often parties won when both held (21 of 23) and when one broke (2 of 19).

## The vote share and the electoral votes

- **Two-party vote:** past margins when the pillars did the same, with recent ones counting more (the weight halves every 12 years), mixed with three tied elections because recent races have been close. That gives one estimate if both hold and one if a pillar breaks, and the page shows the two averaged by their chances.
- **Electoral votes:** the 2024 map with every state moved by as much as the nation, for each of the two cases, averaged the same way.

Run the same way before each election since 1976, from what was known then and without the odds or the delegates:

| | Winners picked | Vote share missed by |
|---|---|---|
| Two years before | 10 of 13 | 2.6 points on average |
| The December before | 10 of 13 | 2.3 |
| March of the year | 11 of 13 | 2.1 |
| Both answers in | 12 of 13 | 1.8 |

## What was tried and left out

- **Time in office.** Making the party be in its first term fixes 2000 but breaks 1988 (still 18 of 19), and drops the older test from 20 of 23 to 12.
- **Other factors.** Of 44 tested, a united party and no recession were the only two that held up both before and after 1950.
- **Growth, unemployment change and the rest in the vote share.** Adding the change in unemployment helped the average, but only by fixing 1976, 1984 and 2008; it was better in 7 of 17 elections, so it was left out.

## How it updates

`.github/workflows/update.yml` runs twice an hour, on GitHub, with nothing else needed. It saves when something the page shows has changed, and at least once a day. An open page looks for new numbers every five minutes.

- **Unemployment:** FRED (`SAHMREALTIME`, `UNRATE`). If FRED cannot be read, the rate comes from the Bureau of Labor Statistics and the jump is worked out from it.
- **Interest rates:** FRED (`GS10`, `TB3MS`, and `DGS10`, `DTB3` for the month that is not over).
- **Betting odds:** Polymarket and Kalshi, averaged. If only one answers, it is used alone. Odds older than a week are left out.
- **Delegates:** [The Green Papers](https://www.thegreenpapers.com/).
- A figure that fails a check is not used. The page keeps the last good one, and the run is marked as failed if that goes on for three days.
- Each run also compares the past jumps in `data/elections.csv` with the whole published series.

**By hand, only if it happens** (`data/by_hand.json`): if the party fights in the open even though its nominee has two-thirds of the delegates, write what happened in `open_split`. The party pillar then breaks. If the first ballot cannot be read, `"united": true` or `false` settles it.

## Files

| | |
|---|---|
| `model.py` | the rules, the record, the chances, the estimates and the 2028 reading |
| `update.py` | reads the sources, checks them and rebuilds the site |
| `page.py`, `site.html` | the page and what fills it in |
| `data/elections.csv` | all 42 elections: both pillars, the jump, the result and the popular vote |
| `data/midterms.csv`, `data/open_races.csv` | House seats before and after each midterm; every open nomination since 1972 |
| `data/monthly.csv` | unemployment, ten-year and three-month rates by month |
| `data/map_2024.csv` | the 2024 result in every state |
| `data/live.json`, `data/history.csv` | the last odds, rates and delegates read; one line for every day |
| `docs/` | the site, and `docs/data.json`, the current reading |
| `tests/` | `python -m unittest discover tests` |

## Sources

[Lichtman's ratings](https://en.wikipedia.org/wiki/The_Keys_to_the_White_House), the [Sahm rule as reported at the time](https://fred.stlouisfed.org/series/SAHMREALTIME) (Claudia Sahm, FRED), the [unemployment rate](https://fred.stlouisfed.org/series/UNRATE) (Bureau of Labor Statistics), [Treasury rates](https://fred.stlouisfed.org/series/GS10) (Federal Reserve), [midterm results](https://en.wikipedia.org/wiki/United_States_midterm_election), [Polymarket](https://polymarket.com/event/republican-presidential-nominee-2028), [Kalshi](https://kalshi.com/markets/kxpresnomr), [The Green Papers](https://www.thegreenpapers.com/), and the [popular vote before 1952](https://en.wikipedia.org/wiki/Tipping-point_state). Fonts: Alfa Slab One and Public Sans, under the SIL Open Font License (`docs/fonts`).
