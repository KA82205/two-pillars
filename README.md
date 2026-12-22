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

## The chances

Until the answers are in, each pillar has a chance of holding. Nobody picks an answer; every number is read and worked out again once a month.

**Will the party unite?**

1. **Past races.** Every nomination of the party in power since 1860, and every open race of the other party since 1972 (56 in all), compared by three things: whether a president is running, how many House seats the party won or lost in the midterms, and whether its rules hand most states' delegates to the winner (Republicans since 1972).
2. **Delegate markets.** Kalshi takes bets on how many delegates each candidate will win. Together with the odds on the nomination, those prices give the chance that whoever wins will win big enough: a nominee with 60% of the delegates from the primaries has had two-thirds on the first ballot, and one with 50 to 60% about half the time. Of the 14 who got there in open races since 1972, 13 had no open split. That chance is averaged with the one from past races. It counts for half when buyers and sellers are close together and for nothing when they are 20 cents apart (they are 10 cents apart in December 2026, so it counts for a third). These markets are new, so this step has no record to test it against.
3. **Delegates.** Once people vote, the count from The Green Papers takes over: what the leader has, the usual share of what is left, and the part of the rivals' delegates that usually moves over.
4. **The result.** The first ballot at the convention settles it.

**Will unemployment stay steady?**

Every month since the 1950s that stood as far from an election year as this one, compared by three things:

- how far unemployment had climbed by then,
- the smallest gap between ten-year and three-month Treasury rates in the year before (counted between -0.5 and 1.5 points, because beyond that it says nothing more),
- how much professional forecasters expected unemployment to change over the next year (the median of the Survey of Professional Forecasters, since 1968).

Tested month by month from 1975 on, each time using only earlier months, this beat the plain average at every distance, and the forecasters made it better in both halves of that time. The forecast only counts until the real numbers are in. A jump in the election year settles the pillar at once; otherwise October's figure does.

**The chance of winning**

It starts from how often parties won when both pillars held (21 of 23) and when one broke (2 of 19). Two more facts then move it a little:

| Since 1952 | The party in power won |
|---|---|
| No president running | 1 of 8 |
| The president not allowed to run again (1960, 1988, 2000, 2008, 2016) | 1 of 5 |
| One term in office | 7 of 10 |
| Two terms or more | 1 of 9 |

Both at once, as in 2028, has happened twice since 1860: in 1896 and 2024. The party in power lost both times. The two facts are weighed on every election since 1860 and used at half strength. That made the chance closer at every distance tested, but the evidence is thin: shuffled at random, they did as well 9% of the time. They made the vote share worse, so they are not used there.

## The vote share and the electoral votes

- **Two-party vote.** It starts from a tie and moves toward the side that the pillars favor. It stops at the size of a usual win: past margins when the pillars did the same, with recent ones counting more (the weight halves every 12 years), mixed with three tied elections. That trims a usual win from 52.0% to 51.1%, because trimmed estimates came closer in the past. The full size is reached when the chance is about 60%. It never gives the vote to one party and the White House to the other.
- **Electoral votes.** The 2024 map with every state moved by as much as the nation, once for a usual win and once for a usual loss. The estimate stands between the two as far as the vote does.

Run the same way before each election since 1976, from what was known then and without the betting markets or the delegates:

| | Winners picked | Vote share missed by |
|---|---|---|
| Two years before | 10 of 13 | 2.2 points on average |
| June of the year before | 11 of 13 | 2.0 |
| The December before | 10 of 13 | 1.9 |
| March of the year | 11 of 13 | 1.6 |
| Both answers in | 12 of 13 | 1.8 |

Guessing a tie every time misses by 3.0. The method was chosen in 2026, knowing these results, so expect bigger misses from now on.

## What was tried and left out

- **Time in office as a third pillar.** Making the party be in its first term fixes 2000 but breaks 1988 (still 18 of 19), and drops the older test from 20 of 23 to 12. It only moves the chance a little, as above.
- **The favorite's odds.** In the 18 open races since 1972, the size of an early lead did not tell which parties would unite. The page shows the odds, but only the delegate markets count.
- **Other factors.** Of 44 tested, a united party and no recession were the only two that held up both before and after 1950.
- **Growth, unemployment change and the rest in the vote share.** Adding the change in unemployment helped the average, but only by fixing 1976, 1984 and 2008; it was better in 7 of 17 elections, so it was left out.

## How it updates

Once a month, when the jobs report comes out (8:30 in the morning, Eastern, usually on the first Friday), everything is read again: the report, the forecasts, interest rates, the odds and, once people vote, the delegates. The one other update comes on the day the convention votes, because that settles the party's pillar. Between updates the numbers stand still.

`.github/workflows/update.yml` does it on GitHub, with nothing else needed. It runs four times a day to ask whether the report is out, and stops there if it is not. GitHub starts such runs late and skips many, so an update can come a day or so after the report. A change pushed to the repository, or a run started by hand, updates the page too.

- **Unemployment:** FRED (`SAHMREALTIME`, `UNRATE`). If FRED cannot be read, the rate comes from the Bureau of Labor Statistics and the jump is worked out from it.
- **Interest rates:** FRED (`GS10`, `TB3MS`, and `DGS10`, `DTB3` for the month that is not over).
- **Forecasts:** the [Survey of Professional Forecasters](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters) (Federal Reserve Bank of Philadelphia, four times a year), from the copy that [Misery and Momentum](https://github.com/KA82205/misery-and-momentum) keeps and checks.
- **Betting odds:** who wins the nomination, on Polymarket and Kalshi, averaged; if only one answers, it is used alone. The delegate counts and the state primaries come from Kalshi (`KXRPRESDELCOUNT`, `KXRPRESPRIMARY`). Odds older than a week are left out.
- **Delegates:** [The Green Papers](https://www.thegreenpapers.com/).
- A figure that fails a check is not used. The page keeps the last good one and that source is asked again on the next runs. If that goes on for three days, or the report is not there by the 25th, Monday's runs are marked as failed.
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
| `data/survey.csv` | the professional forecasters' unemployment forecasts, every quarter since 1968 |
| `data/map_2024.csv` | the 2024 result in every state |
| `data/live.json`, `data/history.csv` | the last odds, rates and delegates read; one line for every update |
| `docs/` | the site, and `docs/data.json`, the current reading |
| `tests/` | `python -m unittest discover tests` |

## Sources

[Lichtman's ratings](https://en.wikipedia.org/wiki/The_Keys_to_the_White_House), the [Sahm rule as reported at the time](https://fred.stlouisfed.org/series/SAHMREALTIME) (Claudia Sahm, FRED), the [unemployment rate](https://fred.stlouisfed.org/series/UNRATE) (Bureau of Labor Statistics), [Treasury rates](https://fred.stlouisfed.org/series/GS10) (Federal Reserve), the [Survey of Professional Forecasters](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters) (Federal Reserve Bank of Philadelphia), [midterm results](https://en.wikipedia.org/wiki/United_States_midterm_election), [Polymarket](https://polymarket.com/event/republican-presidential-nominee-2028), [Kalshi](https://kalshi.com/category/elections/2028/overview), [The Green Papers](https://www.thegreenpapers.com/), and the [popular vote before 1952](https://en.wikipedia.org/wiki/Tipping-point_state). Fonts: Alfa Slab One and Public Sans, under the SIL Open Font License (`docs/fonts`).
