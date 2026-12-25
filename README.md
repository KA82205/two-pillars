# Two Pillars

Who keeps the White House, from two questions about the party that holds it.

**Site:** https://ka82205.github.io/two-pillars/<br>
**Methodology:** https://ka82205.github.io/two-pillars/methodology.html

1. **Is it united behind its nominee?** Key 2 of Allan Lichtman's 13 Keys: the nominee wins at least two-thirds of the delegates on the first ballot, and there is no deep split in the open.
2. **Is unemployment steady?** The Sahm rule: the three-month average of the unemployment rate has not climbed 0.50 points above its low of the past year, in any month from January to October.

If both hold, the party keeps the White House. If either breaks, it loses. Neither rule was changed or fitted.

| | White House | Popular vote |
|---|---|---|
| Since 1952 | 18 of 19 (missed 2000) | 18 of 19 (missed 2016) |
| 1860 to 1948 | 20 of 23 (missed 1876, 1880, 1888) | 22 of 23 (missed 1880) |
| All | 38 of 42 | 40 of 42 |

The two rules were put together in 2026, when every one of these results was known. 2028 is the first real test.

## The two pages

- **The main page** (`site.html`) shows only what the forecast uses, in plain words.
- **The methodology page** (`methodology.html`) has the rest: how every number is made, how it did on past elections, the checks, and everything that was tested and left out. Anything new of that kind goes there.

## How it updates

Once a month, when the jobs report comes out (8:30 in the morning, Eastern, usually on the first Friday), everything is read again: the report, the forecasts, interest rates, the odds and, once people vote, the delegates. The one other update comes on the day the convention votes, because that settles the party's pillar. Between updates the numbers stand still.

`.github/workflows/update.yml` does it on GitHub, with nothing else needed. It runs four times a day to ask whether the report is out, and stops there if it is not. GitHub starts such runs late and skips many, so an update can come a day or so after the report. A change pushed to the repository, or a run started by hand, updates the page too.

If GitHub's timer does not start them at all, the outside clock of the sister sites can ask as well ("The outside clock" in [The Margin's `RUNBOOK.md`](https://github.com/KA82205/the-margin/blob/main/RUNBOOK.md)): one more job like the other three, once a day, to `https://api.github.com/repos/KA82205/two-pillars/actions/workflows/update.yml/dispatches`, and this repository added to the clock's token. It sends the same request as they do, which only asks and rebuilds nothing.

- **Unemployment:** FRED (`SAHMREALTIME`, `UNRATE`). If FRED cannot be read, the rate comes from the Bureau of Labor Statistics and the jump is worked out from it.
- **Interest rates:** FRED (`GS10`, `TB3MS`, and `DGS10`, `DTB3` for the month that is not over).
- **Output per person:** FRED (`A939RX0Q048SBEA`), a new quarter every three months.
- **Forecasts:** the [Survey of Professional Forecasters](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters) (Federal Reserve Bank of Philadelphia, four times a year), from the copy that [Misery and Momentum](https://github.com/KA82205/misery-and-momentum) keeps and checks.
- **Betting odds:** who wins the nomination, on Polymarket and Kalshi, averaged; if only one answers, it is used alone. The delegate counts come from Kalshi (`KXRPRESDELCOUNT`). Odds older than a week are left out. The bet on the popular vote is Kalshi's `POPVOTEMOV`; if it cannot be read, the last one stands for 45 days.
- **Delegates:** [The Green Papers](https://www.thegreenpapers.com/).
- A figure that fails a check is not used. The page keeps the last good one and that source is asked again on the next runs. If that goes on for three days, or the report is not there by the 25th, Monday's runs are marked as failed.
- Each run also compares the past jumps in `data/elections.csv` with the whole published series.

**By hand, only if it happens** (`data/by_hand.json`): if the party fights in the open even though its nominee has two-thirds of the delegates, write what happened in `open_split`. The party pillar then breaks. If the first ballot cannot be read, `"united": true` or `false` settles it.

## Files

| | |
|---|---|
| `model.py` | the rules, the record, the chances, the estimates and the 2028 reading |
| `update.py` | reads the sources, checks them and rebuilds the site |
| `site.html`, `methodology.html`, `style.css` | the two pages, and the styles both use |
| `page.py` | fills them in |
| `data/elections.csv` | all 42 elections: both pillars, the jump, the result and the popular vote |
| `data/midterms.csv`, `data/open_races.csv` | House seats before and after each midterm; every open nomination since 1972 |
| `data/monthly.csv` | unemployment, ten-year and three-month rates by month |
| `data/output.csv` | real output per person, every quarter since 1947 |
| `data/survey.csv` | what professional forecasters expected for unemployment and growth, every quarter since 1968 |
| `data/vote_bets.csv`, `data/bet_weights.csv` | what bettors expected of the popular vote before the elections since 1988, by the month (read off Iowa's daily price charts and tables), and how much that counts (`python model.py --weights`) |
| `data/map_2024.csv`, `data/past_maps.csv` | the 2024 result in every state; the results in every state since 1972 |
| `data/live.json`, `data/history.csv` | the last odds, rates and delegates read; one line for every update |
| `research/cross_checks.py` | the other ways of working out the two chances (needs numpy and a copy of [The Margin](https://github.com/KA82205/the-margin)) |
| `research/recession_odds.py`, `research/anxious_index.csv` | the test of recession odds as part of the unemployment pillar, and the forecasters' odds it uses |
| `research/recession_odds.csv` | what Kalshi gave for a recession in each year since 2023, late in the December before, and whether it came |
| `research/race_ends.csv` | when each hard-fought nomination since 1972 was settled |
| `docs/` | the site, and `docs/data.json`, the current reading |
| `tests/` | `python -m unittest discover tests` |

## Sources

They are listed on the [methodology page](https://ka82205.github.io/two-pillars/methodology.html#sources). For the last months before the elections of 1992 to 2004 the Iowa prices came by way of the [PollyVote](https://www.pollyvote.com/). New York's results from 1976 to 2016 are from [The Economist's table](https://github.com/TheEconomist/us-potus-model), because there a candidate's votes are spread over several party lines. Fonts: Alfa Slab One and Public Sans, under the SIL Open Font License (`docs/fonts`).
