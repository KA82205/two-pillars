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

**Recession odds are shown, not counted.** Until the election year begins, the page shows what bettors on Kalshi give for a recession in the year ahead (two quarters in a row of falling output), beside what they gave in late December for each of the four years before: 46%, 40%, 25% and 25% (`data/recession_odds.csv`). No recession came in any of them. The market on 2022 paid out, but it only opened that July.

Four years are too few to judge the odds by. So the test used what professional forecasters have given every quarter since 1968 for falling output in the next one (`research/recession_odds.py`). Beside the three signs above, that made the chance worse at nearly every distance (the average log loss, lower is better):

| Months before the election year | 20 | 14 | 11 | 8 | 5 | 2 |
|---|---|---|---|---|---|---|
| The three signs | 0.50 | 0.43 | 0.38 | 0.32 | 0.33 | 0.26 |
| With the odds as a fourth | 0.52 | 0.44 | 0.39 | 0.32 | 0.33 | 0.27 |
| Averaged half and half with the odds | 0.55 | 0.46 | 0.41 | 0.33 | 0.32 | 0.30 |

Kalshi also takes bets on the unemployment rate itself, at the end of 2027 and of 2028, but hardly anyone trades them yet: from October to December 2026 the price of "above 4.5% at the end of 2027" went from 75% to 20% to 43%, on about 1,100 contracts in all. For 2026 it had a market on the Sahm rule itself. One for 2028 would be the closest bet to this pillar.

**The chance of winning**

It starts from how often parties won when both pillars held (21 of 23) and when one broke (2 of 19). Two more facts then move it a little:

| Since 1952 | The party in power won |
|---|---|
| No president running | 1 of 8 |
| The president not allowed to run again (1960, 1988, 2000, 2008, 2016) | 1 of 5 |
| One term in office | 7 of 10 |
| Two terms or more | 1 of 9 |

Both at once, as in 2028, has happened twice since 1860: in 1896 and 2024. The party in power lost both times. The two facts are weighed on every election since 1860 and used at half strength. That made the chance closer at every distance tested, but the evidence is thin: shuffled at random, they did as well 9% of the time. For the vote share only one combination helped, a president running again after one term, so that is the one used there.

## The vote share and the electoral votes

**Two-party vote.** The pillars say who is favored. The economy since the midterms says by how much. Five numbers, for the party in power:

| | Worth in December 2026 |
|---|---|
| Start: what it gets when nothing pushes either way | 50.3% |
| Pillars: both hold, or one breaks | +0.5 or -0.5 |
| Growth: output per person from the midterms to the election, for every point a year above 2% | +0.7 |
| Unemployment: its change from the midterms to the election, for every point it falls | +0.8 |
| A president running again after one term | +0.5 |

They are learned from every election since 1948. Recent ones count more (the weight halves every 12 years), and each number is pulled toward zero, so that a few elections cannot make it large. Until the pillars are settled, their part leans to the likelier side; the full size is reached when the chance is about 60%.

Growth and unemployment are expectations until the numbers are in. What professional forecasters expect for the next year and the gap between long and short interest rates are turned into an expectation for the whole stretch, by what followed in the past. Two years ahead that misses growth by 1.3 points a year, where the plain average misses by 1.6, and the change in unemployment by 1.2 points, against 1.5. If both pillars hold there was no jump, so that case expects a better economy; if one breaks, a worse one.

**Betting on the popular vote.** Those five numbers give the site's own estimate. Then it moves part of the way toward what bettors expect: the middle bet on Kalshi's market on the margin (the lead that half of the money expects to be beaten). How far is not a guess. It is the share that would have brought the estimate closest to the result at the same distance from past elections, going by the Iowa Electronic Markets, where people have bet on each party's share of the vote since 1988:

| Months before the vote | Elections with a record that month | Betting counts for |
|---|---|---|
| 23 (December 2026) | 1, and 4 three months later | 33% |
| 18 | 3 | 29% |
| 12 | 6 | 21% |
| 6 | 5 | 10% |
| 3 | 10 | 18% |
| At the end | 10 | 28% |

Each month's weight rests on the months less than five away and is pulled toward the best single weight for all of them (23%). They were worked out in December 2026 and are kept (`data/bet_weights.csv`). Tested by leaving out one election at a time and learning the weights from the others:

| Average miss on the vote share | Without betting | With it |
|---|---|---|
| 13 to 23 months before | 1.5 points | 1.1 |
| 4 to 12 months before | 1.6 | 1.7 |
| The last 3 months | 1.2 | 1.1 |
| All two years | 1.4 | 1.2 |

Most of the gain comes early, and only six elections have a record that early. Four of them came closer (2004, 2008, 2016 and 2020), 2012 barely changed, and 2024 came out worse. A plain pull toward 50% would not have done it. Iowa's markets were small and jumpy; Kalshi's is much larger, but new. The betting moves the vote and the electoral votes, not the chance of winning.

**Electoral votes.** Every state moves with the nation from the 2024 map. Each state's votes are split by the chance that either side carries it, with an error of 4 points in the margin, so close states count for both. The side with the better chance of winning never gets fewer than 270.

Run the same way before each election since 1976, with only numbers from before that point and without any betting or the delegates:

| | Winners picked | Vote share missed by | Within 2 points | Electoral votes missed by |
|---|---|---|---|---|
| Two years before | 10 of 13 | 2.1 points on average | 8 of 13 | 63 on average |
| June of the year before | 11 of 13 | 1.7 | 8 of 13 | 48 |
| One year before | 10 of 13 | 1.4 | 8 of 13 | 46 |
| March of the year | 11 of 13 | 1.4 | 9 of 13 | 43 |
| Right before | 12 of 13 | 1.1 | 12 of 13 | 27 |

Guessing a tie every time misses by 3.0. The one big miss right before the vote is 2000 (4.1 points). The economic numbers are today's, corrected since, and the method was chosen in 2026, knowing these results, so expect bigger misses from now on.

**What growth and unemployment added.** At first the vote went by the pillars alone. Right before the vote that missed by 1.8 points; now it misses by 1.1 and is closer in 9 of 13 elections. Two years before, nobody knows the economy yet, and the gain is small: 2.2 to 2.1, closer in 6 of 13. Shuffled at random among the elections, growth did as well in 0.5% of tries, and the two together in 0.1%.

## What was tried and left out

- **Time in office as a third pillar.** Making the party be in its first term fixes 2000 but breaks 1988 (still 18 of 19), and drops the older test from 20 of 23 to 12. It only moves the chance a little, as above.
- **The favorite's odds.** In the 18 open races since 1972, the size of an early lead did not tell which parties would unite. The page shows the odds, but only the delegate markets count.
- **Recession odds.** They made the unemployment pillar's chance no better, so the page only shows them ([the test](#the-chances)).
- **Other factors.** Of 44 tested, a united party and no recession were the only two that held up both before and after 1950.
- **Other facts for the vote share.** Approval ratings, inflation, consumer sentiment, stock prices and the last election's result added little or nothing once growth and unemployment were in. The midterm vote for the House helped a little two years ahead and hurt closer in.
- **Lichtman's six objective keys** (midterm gains, no nomination fight, a president running, no big third party, no recession, long-term growth). Calling a win with four or more of them gets 17 of 19 since 1952, the same as all 13, and 36 of 41 since 1864; the pillars get 18 and 37. For the vote share the count is little use, because it says who wins and not by how much: five keys held in 1964 (61.4%) and in 2000 (50.2%). Run the same way as above and with its best settings, it misses by 2.3 points right before the vote and by 3.0 two years before, as much as a tie every time. Added to the five numbers above, it made them worse at every distance.
- **Tipping Point's national vote.** On the five elections it can be tested on (2008 to 2024) [that forecast](https://github.com/KA82205/tipping-point) misses by 1.0 point, and is final in August of the election year. The estimate here misses by 0.8 in that August, on elections that were known when its method was chosen, so the two are about level. Half of each did no better. It also runs on polls, and those say little this early: since 1976, the president's approval in the midterm year has had almost nothing to do with the vote two years later (a correlation of 0.1, against 0.8 for approval in June of the election year).
- **Polymarket and the PollyVote, for the vote share.** Polymarket has no market on the 2028 popular vote yet, and the only past one found is from 2024, so there is nothing to set a weight by. (The evening before that vote it gave Trump a 27% chance of winning the popular vote, and he won it.) Iowa has none on 2028 yet either. The [PollyVote](https://www.pollyvote.com/) averages other forecasts (polls, models, experts, Iowa's prices and more) and has none for 2028 yet. Its last forecasts of 2004 to 2024 missed by 0.8 points on average. Right before the vote the estimate here, betting included, misses the same six by 0.7, and half of each also by 0.7. The PollyVote's were made before the votes were counted, so that is a tie at best. Over the last three months of the seven elections with a daily record (1992 to 2012, and 2024), mixing it in came out slightly worse on elections left out of the fit (1.2 to 1.3).
- **Asking people who they think will win.** This is the best single part of the PollyVote. Mixed into the estimate without betting, over the last three months of those seven elections, it cuts the miss from 1.3 points to 0.7, but most of that is 2000. On a longer record, one reading a month before each of 17 elections (1952 to 1988 from the [national election studies](https://www.brookings.edu/wp-content/uploads/2016/06/01-voter-expectations-wolfers.pdf), later ones from the PollyVote), it adds nothing: 2.2 points with it or without.
- **Anything else known early.** The misses are largest two years out, so 24 facts that are known by the midterms were set against them: the midterm vote and seats, approval, the last result, growth, unemployment and prices so far, stocks, building permits, consumer mood, interest rates, credit, oil, and how ruling parties abroad were doing. None explains them better than luck. The strongest match is the last election's vote, and among 24 facts chance alone finds one as strong 43% of the time. The same goes for 43 factors and what is still missed right before the vote, the New Hampshire primary included.
- **The stock market.** With the S&P 500's move over the past year, the forecast of unemployment gets 7 to 9% sharper from about eight months before the election year on. The vote estimate gets only 2 to 3% closer (stock years put in the wrong order did as well in 3 of 40 tries), and the chance of winning came out slightly worse on the 13 elections. Too little for one more moving part.

## What to watch

The page shows one sign for each pillar, while it is open. Neither moves the chances.

**How soon the race is settled.** Of the 21 hard-fought nominations since 1972, all 11 that were settled by the end of April ended in a united party, and 3 of the 10 that went on into May (`data/race_ends.csv`). A race is settled when one candidate has a majority of the delegates or the last serious rival quits. The dates are [FiveThirtyEight's](https://ca.news.yahoo.com/could-shortest-presidential-primary-ever-212335873.html) for 1976 to 2020; [in 1972](https://smartpolitics.lib.umn.edu/2024/02/21/a-brief-review-of-last-standing-presidential-challengers/) rivals stayed until the convention in July, and [in 2024](https://www.nbcnews.com/politics/2024-election/live-blog/super-tuesday-primaries-delegates-live-updates-rcna141233) the last one quit on March 6. The line between April and May was drawn with these results in view, but it does not hang on it: a month earlier it would be 8 of 8 and 6 of 13, and a month later 13 of 14 and 1 of 7. It is shown until May of the election year. It is not in the forecast because it is only known when it happens, and by then the delegates say the same.

**Three-month interest rates.** How often unemployment stayed steady, by how close they had come to ten-year rates in the year before. This is one of the three signs the unemployment pillar is read by, taken alone. It is worked out again every month for the distance that is left, from the months when unemployment was calm if it is calm now (a jump of 0.10 or less), and is shown until the election year begins.

## Checked other ways

On December 24, 2026, when the page said 70% and 57%, each chance was worked out again in ways that the forecast does not use (`research/cross_checks.py`).

| Will Republicans unite? | |
|---|---|
| Nominations since 1972 only | 80% |
| Betting on delegates alone | 74% |
| The primaries played out state by state, from the polls | 77% |
| The same, from the betting odds | 67% |

| Will unemployment stay steady? | |
|---|---|
| Every calm month since 1948 | 69% |
| Recession odds of 20% ([Goldman Sachs](https://www.fool.com/investing/2026/12/24/recession-odds-in-2027-are-increasing-heres-what-history-says-investors-should-do/)) and 16% ([the New York Fed's model](https://whatisarecession.com/current-probability-2026)) | 63% and 68% |
| Recession odds of 29% ([Kalshi](https://kalshi.com/economics/recession-odds), for 2027) | 52% |
| Rounds of Fed rate hikes since 1965 that had not broken the rule this early | 11 of 12 |

- **Nominations since 1972 only.** Before then conventions picked the nominee, not primaries. A big midterm loss used to go with a split party: up to 1968 the party in power united after 10 of 19 of them, and in 7 of 8 other years. It has not since: 5 of 6 after one and 6 of 8 without, though a president was running again in 5 of those 6. On the 28 nominations since 1972, each left out in turn, the two versions come about equally close (an average log loss of 0.61 with all of them and 0.63 with the recent ones alone), so all of them are kept.
- **The primaries, state by state.** Support drifts until the first contest by as much as it did in past races, and then the states vote in turn. They follow the rules of 2024, because those of 2028 are not set: the party [gave later states more room](https://www.gop.com/press-release/republican-national-committee-finalizes-2028-presidential-primary-calendar/) in September 2026, and states have until the end of September 2027 to choose. The pace at which rivals quit is set so that past Republican races end when they did, and what happens on the first ballot rests on few cases, so part of it is judgment. Other settings that fit the past about as well give 72% to 81% from the polls and 58% to 78% from the odds. Run from the polls a year before each open Republican race since 1980, it gives 79% on average, where 7 of 8 united, and its lowest chance, 61%, goes to the one that split, 2016. It matters little whether the two front-runners both enter (about 5 points), and much when it ends: the party unites in almost 9 of 10 tries that are over by April, and in 2 of 10 that are not.
- **Recession odds.** Each of the 12 recessions since 1948 broke the rule 1 to 8 months after it began and kept it broken for a year or more, so one that begins by February 2028 would break this pillar. Without one it breaks now and then anyway: 2024 is the only one of 13 such election years, and 10% is counted for it. Kalshi's bet is on two quarters in a row of falling output.
- **Fed rate hikes.** From the start of each round ([Alan Blinder's dates](https://www.aeaweb.org/articles?id=10.1257/jep.37.1.101), and 2022) to the next break took 16 to 92 months. This round began in September 2026, so October 2028 is month 25. Only the one of 1980 broke the rule that soon. Four more did in the six months after. Added to the three signs the pillar is read by, the time since the first hike did not help (0.54 against 0.52, with each round left out in turn).

Most of these lean a little more Republican than the page. The ones that could be tested came no closer than what is used, so none is mixed in.

## How it updates

Once a month, when the jobs report comes out (8:30 in the morning, Eastern, usually on the first Friday), everything is read again: the report, the forecasts, interest rates, the odds and, once people vote, the delegates. The one other update comes on the day the convention votes, because that settles the party's pillar. Between updates the numbers stand still.

`.github/workflows/update.yml` does it on GitHub, with nothing else needed. It runs four times a day to ask whether the report is out, and stops there if it is not. GitHub starts such runs late and skips many, so an update can come a day or so after the report. A change pushed to the repository, or a run started by hand, updates the page too.

If GitHub's timer does not start them at all, the outside clock of the sister sites can ask as well ("The outside clock" in [The Margin's `RUNBOOK.md`](https://github.com/KA82205/the-margin/blob/main/RUNBOOK.md)): one more job like the other three, once a day, to `https://api.github.com/repos/KA82205/two-pillars/actions/workflows/update.yml/dispatches`, and this repository added to the clock's token. It sends the same request as they do, which only asks and rebuilds nothing.

- **Unemployment:** FRED (`SAHMREALTIME`, `UNRATE`). If FRED cannot be read, the rate comes from the Bureau of Labor Statistics and the jump is worked out from it.
- **Interest rates:** FRED (`GS10`, `TB3MS`, and `DGS10`, `DTB3` for the month that is not over).
- **Output per person:** FRED (`A939RX0Q048SBEA`), a new quarter every three months.
- **Forecasts:** the [Survey of Professional Forecasters](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters) (Federal Reserve Bank of Philadelphia, four times a year), from the copy that [Misery and Momentum](https://github.com/KA82205/misery-and-momentum) keeps and checks.
- **Betting odds:** who wins the nomination, on Polymarket and Kalshi, averaged; if only one answers, it is used alone. The delegate counts and the state primaries come from Kalshi (`KXRPRESDELCOUNT`, `KXRPRESPRIMARY`). Odds older than a week are left out. The bet on the popular vote is Kalshi's `POPVOTEMOV`; if it cannot be read, the last one stands for 45 days.
- **Recession odds:** Kalshi's `KXRECSSNBER`, for this year until June and then for the next. They are only shown, so no run waits for them; if they cannot be read, the last ones stand for 45 days.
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
| `data/race_ends.csv` | when each hard-fought nomination since 1972 was settled |
| `data/monthly.csv` | unemployment, ten-year and three-month rates by month |
| `data/output.csv` | real output per person, every quarter since 1947 |
| `data/survey.csv` | what professional forecasters expected for unemployment and growth, every quarter since 1968 |
| `data/vote_bets.csv`, `data/bet_weights.csv` | what bettors expected of the popular vote before the elections since 1988, by the month (read off Iowa's daily price charts and tables), and how much that counts (`python model.py --weights`) |
| `data/recession_odds.csv` | what Kalshi gave for a recession in each year since 2023, late in the December before, and whether it came |
| `data/map_2024.csv`, `data/past_maps.csv` | the 2024 result in every state; the results in every state since 1972 |
| `data/live.json`, `data/history.csv` | the last odds, rates and delegates read; one line for every update |
| `research/cross_checks.py` | the other ways of working out the two chances (needs numpy and a copy of [The Margin](https://github.com/KA82205/the-margin)) |
| `research/recession_odds.py`, `research/anxious_index.csv` | the test of recession odds as part of the unemployment pillar, and the forecasters' odds it uses |
| `docs/` | the site, and `docs/data.json`, the current reading |
| `tests/` | `python -m unittest discover tests` |

## Sources

[Lichtman's ratings](https://en.wikipedia.org/wiki/The_Keys_to_the_White_House), the [Sahm rule as reported at the time](https://fred.stlouisfed.org/series/SAHMREALTIME) (Claudia Sahm, FRED), the [unemployment rate](https://fred.stlouisfed.org/series/UNRATE) (Bureau of Labor Statistics), [output per person](https://fred.stlouisfed.org/series/A939RX0Q048SBEA) (Bureau of Economic Analysis), [Treasury rates](https://fred.stlouisfed.org/series/GS10) (Federal Reserve), the [Survey of Professional Forecasters](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters) (Federal Reserve Bank of Philadelphia), [midterm results](https://en.wikipedia.org/wiki/United_States_midterm_election), [Polymarket](https://polymarket.com/event/republican-presidential-nominee-2028), [Kalshi](https://kalshi.com/category/elections/2028/overview) and its [recession odds](https://kalshi.com/economics/recession-odds), the [Iowa Electronic Markets](https://iemweb.biz.uiowa.edu/markets/historical-data/) (for the last months before the elections of 1992 to 2004 by way of the [PollyVote](https://www.pollyvote.com/)), [The Green Papers](https://www.thegreenpapers.com/), the [popular vote before 1952](https://en.wikipedia.org/wiki/Tipping-point_state), and past results by state from [The Margin](https://github.com/KA82205/the-margin), with New York from 1976 to 2016 taken from [The Economist's table](https://github.com/TheEconomist/us-potus-model), because there a candidate's votes are spread over several party lines. Fonts: Alfa Slab One and Public Sans, under the SIL Open Font License (`docs/fonts`).
