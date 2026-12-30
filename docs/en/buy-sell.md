# Buy/sell analysis

> **Language**: answer in the user's language. If the request is not in Korean, read `references/language.md` first and use its terms, headings and data sources.

**Frontmatter description**: Used to show one stock on one card: growth, price lines and where the price stands (P/TBV band or reverse DCF), the industry cycle, and Larry Williams style three-stage buy (fear) and sell (euphoria) signals.

Shows where the price stands under the rules. Speak of it as **a check against the user's own rules**, not a recommendation to buy. Use plain words and explain each term the first time (TBV = tangible book value = equity minus goodwill and intangibles).

- **`quantitative-analysis` decides what price is cheap. This card checks whether that price has arrived today.** If a `lines.json` was handed over, use it as is. If there is none, or a newer report has come out since, calculate the lines first with the rules in section 4.
- There is one buy condition: **close ≤ buy line**. Cycles, news and fear signals never change it.
- The card doesn't say how to split purchases.
- Scripts only calculate. Missing data is written `not verified`, never invented.

## 1. Required return and yardstick
- The user sets the required return r. With no answer, use the example value 12% and say so.
- Use the yardstick chosen by `qualitative-analysis`. If there is none, choose here.
  - **P/TBV**: financial companies, or companies without a moat whose tangible assets produce the profit.
  - **Reverse DCF**: companies with a moat, whose profit comes from outside the balance sheet (brand, patents, licenses, store network).
  - When in doubt, ask who sets the price. The company: reverse DCF. The market (sold at the going rate whoever made it): P/TBV, even with a cost advantage.
  - With neither a moat nor tangible assets, draw no price lines and say why.
  - **Sales**: the company sets its price, had fewer than 5 profitable years in the last 10, and sales are growing. Follow "Companies measured by sales" below. Financial companies and those whose price the market sets use P/TBV even at a loss.
- Don't use P/TBV if TBV per share has been zero or negative for several years.
- If the two methods disagree widely, write "The two methods disagree. Main one: ___" on the card.

## 2. First, why is it cheap?
If the price is below the buy line, check the result of `quantitative-analysis` 16-1 (why is it cheap). If there is none, calculate it with `capital_allocation.py`. Without data, write "why it is cheap: not verified" on the card. For a `possible value trap`, put a warning at the top.

## 3. Data
Follow `references/sources.md` of `quantitative-analysis` for where each number comes from and which share to measure. In the card's `sources`, give the name and date of each document.
- **Prices**: `python3 scripts/fetch_prices.py <symbol> --market <VIX or index symbol> --out data/` → `daily.json`, `monthly.json`, `market.json`. This is unofficial Yahoo data and can be blocked or wrong. Symbols: US `ABC`, KOSPI `000000.KS`, KOSDAQ `000000.KQ`.
- **Market fear**: US `^VIX` (`--market vix`), Korea KODEX 200 `069500.KS`, China CSI 300 `000300.SS` (both `--market index`).
- **US filings**: SEC companyfacts (`https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json`). The User-Agent header must carry the user's contact details.
- **Korean filings**: DART annual reports. Get the free OpenAPI key (opendart.fss.or.kr) from the user and never leave it in a file or a reply.
- **TBV per share** = (equity attributable to owners − goodwill − intangibles) ÷ (shares issued − treasury shares). For financial companies also subtract hybrid capital securities. Restate everything to today's share count for splits and bonus issues. Use 15 years if possible, otherwise what exists. Leave missing years empty; don't fill them in. Add the latest quarter with `quarter: true`. To measure growth on a trailing twelve-month basis, also add the same quarter of past years with the dividends of the twelve months before it.

## 4. Price lines: `scripts/price_lines.py`
### P/TBV
- Three reference lines: **near the low** = 10-year low P/TBV × 1.1, **record low** = × 1.0, **under the low** = × 0.9. "Record" means the last 10 years; if the history is shorter, say how long it is. The card heading says **which line the price is under** (near the low / at a record low; the line itself is then named "Previous low"), not the distance to a buy line. One vertical ruler shows all three, and which line to act on is the user's decision. Buy lines are never numbered; use names that say what they mean (the same goes for reverse DCF). Sell 1, 2, 3 = 10-year high × 0.9, 1.0, 1.1. Multiply by the latest TBV per share.
- **Companies that earn from factories, farms or ships use the three lines only.** Nearly all of them are cyclical. In a downturn recent growth looks slowest, so a growth-adjusted line would fall just when it is time to buy, and rise in a boom. Growth is therefore left out. For calculations the buy line is "near the low" and the sell line is Sell 1. Use the cycle part of the card to judge where the bottom is.
- **Only banks, insurers and brokers use the growth-adjusted lines (`--financial`).** Their assets build up steadily, so a fast grower never returns to its old low. Here the growth-adjusted lines are the actual buy and sell lines, and the card says `growth-adjusted buy line`, shown as a dashed purple "Growth line" on the ruler. The calculation:
  - Growth in a year = (year-end TBV per share + dividends per share that year) ÷ previous year-end TBV per share − 1. Buybacks are already inside TBV per share, so don't add them.
  - The big number in part ① of the card is this growth including dividends. Small text splits it into asset growth and dividends. The bar chart draws TBV per share only.
  - Compare the latest quarter with the same quarter of past years (trailing twelve months). Without that history, compare year-ends. Never mix different times of year, such as September and December.
  - **Cyclical companies** (chips, banks, insurance, shipping, steel, chemicals, construction and so on) use 3-year averages at both ends (`--cyclical`). This keeps one boom year from lifting the buy line, though a boom lasting several years still raises the average. Most P/TBV companies belong here.
  - Current growth g = average of the 10-year and 5-year growth rates, never higher than the 10-year rate.
  - Growth-adjusted multiple = P/TBV ÷ the 5-year growth rate (%) public at that time. Months with growth of 2% or less are dropped.
  - Buy line = lowest growth-adjusted multiple × g. It never goes below the "under the low" line or above the middle of the band.
  - **With under five years (60 months) of growth-adjusted multiples, the growth-adjusted line is shown for reference only.** The buy line is then "near the low" and the sell line is Sell 1, because a line built on a few recent years just follows the recent price. Look for older filings to fill the record first. With 3-year averages, using the line at all (five years of multiples) takes about 13 years of TBV per share, and a full ten years of multiples takes about 17.
  - Sell line = highest growth-adjusted multiple × g. It never goes below Sell 1 or above Sell 3.
- For a financial company whose share count fell more than 3% a year over five years, don't let the buy line drop below the "near the low" line (expensive buybacks make TBV growth look low).
- **One-off gains** (a tax benefit, a gain on selling a business) that lifted TBV per share: check the amount in the filing and enter it per share as `one_off` on that year's row in `tbv.json`. When comparing the same quarter across years, enter it on the quarterly row that contains it too; if only the year-end row has it, year-ends are compared instead. It is left out of the growth rate only; TBV per share stays as reported. Say on the card what was left out and why.
- **The average price the company paid for its own shares** (`--buyback`) is only for companies that buy back regularly. Take dollars spent ÷ shares bought from the filing for the latest quarter, or the last four quarters if buying is uneven. Insiders know the business best, but many companies overpay, so show it next to the other lines and never let it change the buy line. Leave it out if there were no recent purchases.
- **Two book-value warnings** come from `price_lines.py` as `alerts` and appear at the top of the card by themselves. They never move the buy line. Don't remove them or switch them on by hand.
  - **Book is shrinking**: TBV per share is more than 1% lower than at the same time a year earlier. The buy lines are "multiple × book", so they fall with it. Check the filing for the reason (losses, a large dividend, expensive buybacks) and give it in one line outside the card.
  - **Boom profits have piled up** (not for financial companies): over the last year book grew at least 1.5 times as fast as usual (the median of the last 10 years) and at least 5 points faster. When boom profits swell book, the same price looks cheap. The 1.5 and 5 points are chosen values, and the warning can also appear for a company that really is growing fast.
- After a merger, split-off or accounting change, build a separate band from later data and show both.

### Companies measured by sales (no buy line)
1. `python3 scripts/sales_growth.py sales.json --r <required return> --out result.json` picks the route and works out the three growth rates needed and how long the cash lasts. If it answers `P/TBV` or `역DCF` (reverse DCF), go back to that method.
2. `python3 scripts/render_sales_card.py card.json card.html` makes the card. Don't pass this company to `render_card.py`.
- There are no buy or sell lines, so leave out the three fear stages. Don't write "cheap" or "buy here". Show the growth needed next to the growth achieved and leave the judgment to the user.
- Put convertibles and options in either debt or shares, never both, by the rule at the top of the script. Restate past share counts for splits and bonus issues.
- Make the card for `잴 수 없음` (can't be measured) too: no price part, just the reason.
- Say in one line that once 5 years are profitable, the next analysis switches to reverse DCF.

### Reverse DCF
- C0 = Greenwald owner earnings per share. **Use the value handed over from `quantitative-analysis` 6-1.** If there is none, or a newer report has come out, calculate 6-1 and section 2 there first. If it is zero or negative, don't calculate.
- The company's record growth = average of 10-year EPS growth (first 3-year average → last 3-year average) and 5-year growth, never higher than the 10-year rate. With losses or a short record, use sales growth and say so.
- **Three lines**: the price that yields r if the company grows at the speed below for ten years and 3% forever after (or the user's value, `--terminal`). Reinvestment needed for growth (g ÷ ROIC) is subtracted.
  | Name | Growth over ten years | Meaning |
  |---|---|---|
  | **Record pace** | the company's own record | right only if it keeps growing as it has |
  | **Slowing down** | starts at the record and falls by equal steps to 3% in year 10 (the idea of the Fuller and Hsia H-model, 1984) | a price that allows fast growth to cool |
  | **Inflation only** | 3%. If the record is slower than 3%, all three are the same | a price that needs growth only at the pace of inflation |
  **All three are buy lines. The user decides which one to buy at.** The skill never picks one or calls one "the real buy line". In calculations and signals `buy_line` only means the record-pace line, the first line the price reaches. If growth has slowed far below the record, say so with the numbers in one line so the user can choose.
  If "record pace" and "slowing down" are far apart, say in one line that the price leans heavily on fast growth. A company growing at 0% or less isn't a price-line problem: say it "should be screened out before valuing it".
- Sell 1, 2, 3 = 10-year high of the P/E on normal earnings × 0.9, 1.0, 1.1 × current normal EPS. Normal EPS = that year's sales × 10-year average net margin ÷ shares. With fewer than five profitable years, draw no sell line.
- **Is net income real money?** Growth is measured on net income, so also show how much of every 100 of net income was actually left. Cash left = operating cash flow − purchases of property and intangibles − lease principal − stock compensation. Put the 5-year total and the latest year in `cash` in `card.json`.
  - The chart in part ① draws yearly **EPS** (split-adjusted), with **owner earnings per share** for the same years (`growth.oe_rows`) as bars on the same scale below it. If a quarterly report is newer than the annual one, add the last twelve months (`growth.ttm`) as a TTM bar after the final year. It overlaps that year by some months, so it isn't used for growth or the buy line.
  - Below that, `growth.compare` shows the yearly growth of both over 10 and 5 years (owner earnings per share = cash left ÷ that year's shares). Average both ends the same way as for record growth. If an end average is zero or negative, use null.
  - With a null, render_card.py measures 10-year owner earnings again from the **median** of the three years at each end and says so on the card. It also shows how much of 100 of net income was left over all years, because one year of heavy spending hardly shows in a median. If the median is also zero or negative, it gives no growth rate and says no money was left.
  - If there were loss years, start the chart where the unbroken profits begin.
  - If owner earnings grow much more slowly than net income, say why in one line (capital spending, inventory, stock compensation).
  - A 5-year figure under 50 gets a ⚠ (50 is just a chosen threshold). Money spent to grow is also subtracted, so a low number doesn't make a bad company. Write one line on whether that spending raised profit. The buy line doesn't change.
  - Not used for P/TBV companies or financial companies. If total net income is zero or negative, write `can't be judged`.
- If growth is at or above ROIC, the script refuses to calculate. Recheck the record or the ROIC.

## 5. Industry cycle
**A reverse-DCF company gets no main cycle but up to three added ones.** Pick them with the three questions in "Cycles for a reverse-DCF company" in `references/cycles.md`, and put first the one that touches the largest share of sales (that country's sales, or that cost, divided by total sales). The rest of this part is for P/TBV companies.

Only for companies that ride a cycle. Where there is no clear industry cycle, leave this part out. Find the industry in the table in `references/cycles.md`, **set the stage from one headline number** (computed by `scripts/cycle_stage.py`, never by hand), then check it with the signals and the supply clock. If other cycles matter too, add up to two from the table "Cycles to watch alongside" as `cycle.also`. Look up fresh numbers each time, but never change what is looked at or where. Use the source in the "Where to look" column first. For an industry not in the table, pick the cycles yourself as "Industries not in the table" in `references/cycles.md` says. It is the same logic as the rows in the table: **the main cycle is the market price of what the company mainly sells** (an official price index from `references/cycle-items.md`), and the added ones come from input cost (read in reverse; several raw materials are blended into one line by purchase share, and cost always goes first), demand, and the exchange rate (export share minus the share of raw materials bought in dollars). Never pick by counting the years a series matched company profit. Mark an automatically chosen row with ⚗ and say "no supply signals". Don't ask the user to write the row. Put the year-on-year change of the main headline number in `cycle.yoy` and of each added cycle in the sixth value of `also`.
- Split financial companies into banks (by country, and large or small in the US), property and casualty, life, reinsurance and brokers. Say so when a row marked ⚗ is still on trial.
- For P/TBV companies always include the ten-year chart of the headline number (`cycle.chart`; use what exists if the record is shorter, at least two years) and what would move it to the next stage (`cycle.next`).

## 6. Three stages to buy and sell: `scripts/signals.py`
| | Buy | Sell (looked at only above the sell line) |
|---|---|---|
| Stage 1, price | close ≤ buy line | close ≥ sell line |
| Stage 2, emotion | two of: fear in the stock, fear in the market, −20% from the 22-day high | two of: euphoria in the stock, euphoria in the market, +20% from the 22-day low |
| Stage 3, turn | stage 2 occurred in the last 10 trading days and fear has begun to fade | stage 2 occurred in the last 10 trading days and euphoria has begun to cool |

- The fear line is the lower of "20-day average plus two standard deviations" and "85% of the 50-day high". The same line is used for switching on and for fading.
- The ±20% test is confirmed at the end of a week. Once confirmed it stays on into the next week for as long as the gap holds.
- For a company with a sector index, such as a bank, also pass the sector ETF with `--extra`. Fear in either the market or the sector counts as fear in the market.

Stages 2 and 3 only show the current mood. Uptrends can last a long time, so euphoria signals are not looked at below the sell line. `null` means there wasn't enough market data to check. Never predict dates.

## Writing for a first-time reader
Assume the reader is new to this company and to investing terms. Keep the card's layout and calculations; make the words on and around it easy.
- Write three sentences right before or after the card: ① is the price cheap under the rules ② why ③ what would change that view.
- Explain terms the first time: P/TBV (how many times its assets minus debts you pay), reverse DCF (working backwards to how much profit must grow to justify today's price), buy line (the price the rules call cheap), sell line (the price the rules call expensive), cycle (how business swings between good and bad), one-dollar test (did each dollar kept create more than a dollar of value), incremental ROE (what newly kept money earned).
- Don't use names like VIX Fix, Williams %R, g or C0 on the card or in the reply. Say what they mean: "are people scared", "how fast the company grows in a year".
- Don't use bare stage numbers. Add the question: has the price arrived, are people scared, has it begun to calm.
- Every cycle signal needs one line on why it matters to this company.
- Write distance with a direction: "it would have to fall another 52% to reach the buy line".
- Say once that being below the buy line doesn't mean "buy".

## 7. Card
`python3 scripts/render_card.py card.json card.html --open`. The input format is at the top of the script. Save `price_lines.py … --out lines.json` and `signals.py … --out signals.json` first, and put only those file names in `card.json`; the 10-year chart and the fear bars need them. For English, add `"lang": "en"` and write your own text in English. `assets/card_template.html` sets the design, so don't redraw or edit it. Always give market cap (`mcap`) including preferred shares, or "not verified".
- **Claude Code (terminal)**: terminals can't show pictures. Paste the text card the script prints into the reply, and open the picture card in the browser with `--open`. If no browser opens, give the file location.
- **Claude app or web**: build it without `--open` and show the HTML file in the chat. If that isn't possible, use the text card only.

Up to three news items go outside the card: what happened, the key number, the effect on book value, earnings or shareholder returns, and a link. Leave it out if there is nothing.

**What buying now earns** (`rote`): for P/TBV companies, put the `rote.json` saved by `rote.py` in `quantitative-analysis` into `rote` in `card.json`. The price part then opens with bars for what your money would earn a year at today's multiple, in a usual year and on the last 12 months. The card doesn't calculate it separately. It never moves the buy line, sell line or signals, and never makes a stock "cheap" or "expensive". Use it only to compare companies in the same industry. Without the file, leave the line out.

**What was checked first** (`steps`) appears right under the price. Three rows, each `[question, one-line reason, verdict, color]`: `Is it a good company?` (Good g / Average o / Weak r / Not checked n), `Which yardstick?` (P/TBV or Reverse DCF, b), `Is it a trap?` from 16-1 (Not a trap g / Rough patch o / Verdict unstable o / Possible trap r / Can't be judged n; if it is above the buy line, `Not applicable` n with "not cheap"). Keep each reason to one short sentence.
