# Company valuation

> **Language**: answer in the user's language. If the request is not in Korean, read `references/language.md` first and use its terms, headings and data sources.

**Frontmatter description**: Quantitative stock analysis from company filings. Calculates and checks owner earnings, ROE, ROIC, ROIIC, retained earnings, daily historical bands of P/E and P/TBV, reverse DCF (the user sets the required return), market growth versus market share, cost ratios and operating leverage, sales, profit and pay per employee, cash generation, excess cash and capital allocation, and owner earnings per share five years ahead.

The goal isn't to predict the future. It is to **check in the filings what drives cash generation, what growth the share price requires, and where the analysis could be wrong**.
Start with just a company name or ticker. **Reported numbers, formulas, periods and sources are the substance.** Don't state future value or trades as certain.

## Required return r
The user sets it at the start. If it isn't given, ask once. With no answer, use the **example value 12%** and write "required return 12% (example value)" at the top. Below, read 12% as r, and 10%, 12%, 14% as `r−2 points, r, r+2 points`.

## Priorities and conflicts
1. Always: **include 5-year ROIIC**, **check P/TBV for every company**, **prefer daily bands based on when filings were in effect**, **no normalized P/E**.
2. Keep the same financial definition, share class, currency, filing date and trading day. Separate consolidated from attributable to owners, single quarter from year-to-date, annual and TTM, and reported from calculated and assumed.
3. Get primary sources (SEC 10-K/10-Q, DART, KIND, exchanges, IR) and closing prices of the time, and calculate directly. No look-ahead: never apply the latest filing to past prices.
4. Without verified source data, don't produce the number. Try month-end, quarter-end, year-end or partial samples and state what was verified, over what range, and what is missing. If the web can't be reached, say clearly that the latest data isn't verified.
5. Beyond conditional reverse-DCF prices, give no definite price target or buy/sell opinion. That is for the user to judge. Never present made-up results as the company's actual figures.
6. Additional analysis (sources of growth, cost ratios, cash, capital allocation, 5-year outlook) is **added to the required output, not a replacement**. Don't cut the 5-year owner earnings table, 10-year ROE, 5-year ROIC or the P/TBV band. If the user asks about one item, go into detail on that item only.
7. Mark every number with date, currency, formula, source and grade of evidence: `A filings, IR / B authoritative market statistics / C own calculation / D assumption / not disclosed`.
8. Where numbers are verified, provide actual **charts** with a time axis. In text-only environments, show a horizontal band and compact table of observed values and mention the limitation.

## First: collect source data
- **Follow `references/sources.md` for where to get each number.** If the company is listed in several markets or has more than one share class, settle first which share is measured.
- **Set the industry and the peers with `scripts/industry.py` and `references/industries.md`.** Don't change peers after seeing the result.
- Legal name, ticker, exchange, share class, currency, as-of date, regular-session close, share count, treasury shares, market cap.
- Latest final consolidated balance sheet, income statement and cash flow statement, ten annual periods and recent quarters, notes, capex, lease principal, dividends, intangibles, operating invested capital.
- **Actual publication time** of periodic reports for 5 years (10 if possible), the financials available after each, daily closes and shares outstanding at the time, major corporate actions.
- If filings and vendor data differ, verify against the filing first and explain the conflict and the definition chosen.

## Key measures: raw material for the five parts
Date and price, latest ROE and 10-year trend, NOPAT, ROIC and return on net tangible operating capital, **5-year ROIIC**, direction of ROIC and ROIC−WACC (where it can be verified), **5-year owner earnings with average and per-share trend**, growth in net income and market cap against retained earnings, owner earnings yield, **TTM P/E and historical P/E band**, **current TBV and P/TBV or why it doesn't apply, with 5-year band**, growth required by reverse DCF at 10/12/14%. If ROIC is falling, add a row `cause / conditions for recovery / uncertainty`. If ROE or ROIC moved 3 points or more in three years, add one line on the main DuPont cause (1-1).

## Required analysis
### 1. ROE, ROIC, net tangible operating capital, ROIIC
- ROE (10 years): annual net income attributable to owners ÷ average of opening and closing equity attributable to owners.
- **For companies measured by P/TBV, ROTE is the headline number.** ROTE (return on tangible book) = net income attributable to owners ÷ average of opening and closing tangible book. `python3 scripts/rote.py US WFC --peers JPM,BAC --out rote.json` reads the filings and gives ten years, the last 12 months and the peers (US, Korea, Hong Kong and mainland China, including banks, insurers and brokers; for other countries fill in `rote_in.json`; for non-financial companies `figures.py` already gives the same number). Put the file name in `rote` in report.json. The price is measured against tangible book, so earning power uses the same base. **ROTE also drives the label and the industry comparison, and ROE and ROIC are left out of these reports.** Two numbers side by side only confuse. If heavy borrowing is what lifts ROTE, the Safety part (interest cover, debt) shows it. Industry values (`industry.ret`, `ret_mid`) must be ROTE too. Companies valued by reverse DCF keep ROE and ROIC.
- NOPAT (operating profit after tax), ROIC, return on net tangible operating capital: use the same treatment of leases and of operating and non-operating assets. Details in `references/formulas-and-quality.md`.
- **5-year ROIIC** = [latest final annual NOPAT (Y5) − NOPAT five years earlier (Y0)] ÷ [year-end operating invested capital IC(Y5) − IC(Y0)]. It links six reported year-ends. ROIC uses average opening and closing IC.
- If ΔIC ≤ 0 or very small, don't read ROIIC as a return on new investment. If the window is shortened, to 3 years for example, state the period honestly.
- Chart of yearly ROIC and ROE over 10 years with median, 5-year change in ROIC (points) and yearly swings. A past fall in ROIC is neither automatic failure nor certain recovery.
- Give ROIC−WACC only with actual inputs and reasoning for WACC. Don't use the 12% required return as WACC.

### 1-1. Why ROE or ROIC changed: DuPont
- **`python3 scripts/drivers.py US KO --out drivers.json` makes the split** (US, Korea, Hong Kong, mainland China; not for financial companies; add `--book` for companies measured by P/TBV). Put `"drivers":"drivers.json"` in report.json. It appears in the profitability part only if the return moved by 3 points or more and by a tenth of its old value.
- The script finds **where** it changed (margin, capital tied up, plant, acquisitions). Look up **why** in the annual report and online, and write one line. If nothing is found, say "no reason found". Below is the background and what to add.
- **Run only if** ROE or ROIC moved **3 points or more** against three years earlier. Otherwise skip it and keep the report short.
- **ROIC first, then ROE**:
  - ROIC = after-tax operating margin (NOPAT ÷ sales) × capital turnover (sales ÷ average operating invested capital). Invested capital is defined as in 1 and 6-1 (excluding excess cash).
  - ROE = net margin × asset turnover × leverage (average total assets ÷ average equity attributable to owners). Cash-rich Korean companies show distorted low asset turnover, so the ROE split is secondary.
  - Put the gap between ROE and ROIC in a separate line: non-operating effects (interest on excess cash, equity-method results, financial gains) and the effect of debt.
- **Contributions**: use logs, `ln(ROIC_Y3/ROIC_Y0) = ln(margin ratio) + ln(turnover ratio)`, get each share (%) and check the total in Python. ROE works the same way with three pieces.
- **One-off gains and losses** (asset sales, impairments): confirm the reported amounts and show figures with and without them. If not possible, write `one-offs not verified`. No arbitrary adjustments.
- Confirm **why turnover fell** in the filings: receivables and inventory up / new plant ramping up (see falling ROIC below) / goodwill from acquisitions. If goodwill is the cause, also show `turnover excluding goodwill`.
- If ROE **rose only through leverage**, mark it `low-quality improvement`. Separate the effect of equity shrinking through cancelled shares.
- **Output**: one line such as `ROE 15→10%: mainly turnover↓ (inventory, plant) 70%, margin↓ 30%`. Detailed table `year | margin | turnover | leverage | ROE | ROIC` (3 to 10 years).
- Not used for financial companies (section 17).

### 1-1-1. How its acquisitions did (serial acquirers only)
What does the company earn in a year once the money spent on buying companies is counted? This follows Buffett's habit of separating the business's return from the buyer's return.
- **`python3 scripts/acquisition.py US APH --out acq.json`** (KR needs the `DART_KEY` environment variable; HK and CN work too). Don't calculate by hand. It uses `filings.py` from `buy-sell`, so both skills must be installed.
- If it says there is no card, stop there. Financial companies, other countries and companies without large deals get none.
- If there is a card, put `"acq":"acq.json"` in report.json. If the user asked only about acquisitions, send the card alone with `--html acq.html`.
- **Look up the names of the companies it bought** for the years the script lists, in the acquisitions note of the annual report. Put them in `deals.json` and run again with `--deals`. Leave blank what you can't find. Deals paid in shares don't appear in the cash flow statement, so put the full price in `amount`.
- **Written-off goodwill** is added back automatically for the US and Korea. If the script warns that it couldn't be verified, find the yearly impairment in the filings and put it in `impair`, or leave the warning in place.
- **Reading it**: compare the 3-year average return including deal costs with the required return. Don't judge by the gap between the two lines; it also widens when the business improves.
- This is the whole company's record, so a failed deal can hide inside a large business. **The profitability label and the buy lines don't change.**

### 2. 5-year owner earnings waterfall
Each year: `net income attributable to owners + attributable depreciation and amortization + verified net non-cash adjustments − **all cash capex, tangible and intangible** − increase in operating working capital − actual lease principal repaid ± verified cash adjustments`.
Show yearly components, 5-year average, change, and reasons for reinvestment. **Never quietly substitute CFO−capex.** Don't split maintenance and growth capex arbitrarily. No double adjustment for right-of-use depreciation, cash leases or stock compensation. If non-controlling shares can't be verified, write `simplified, items not reflected: ___`.
- Owner earnings per share = attributable owner earnings ÷ weighted average diluted shares of the same year (say so if basic shares are used). 10 years if possible, otherwise the actual 5. Check splits and dilution for consistency.
- **Durability**: change on the year, largest fall from the previous positive peak, years down, years to recover or not recovered, negatives and gaps. With fewer than three comparable consecutive years, don't claim a maximum fall.

### 3. 5-year retained earnings and share count
Retained earnings for a year = `attributable net income − parent's cash dividends on common and preferred shares`. Compare the Y1 to Y5 total with end-Y0 and end-Y5:
- `Net income growth per retained earnings` = (Y5 annual attributable net income − Y0) ÷ total retained Y1 to Y5.
- `Market cap growth per retained earnings` = (actual market cap at end-Y5 − end-Y0) ÷ the same total.
- Issued, treasury and outstanding shares and their changes, conversions, issues, splits, cancellations, dividend periods. **Don't use the change in book retained earnings as a substitute.**

### 4. P/E and the required P/TBV
- Current P/E = actual current market cap ÷ latest public TTM net income attributable to owners. TTM = latest annual + latest year-to-date − same year-to-date a year earlier.
- With zero or negative earnings, P/E lows can't be compared. **No normalized P/E and no arbitrary one-off adjustments.** Forward P/E is secondary, and only with a known source and period.
- **TBV is calculated for every industry**: equity attributable to owners − goodwill and intangibles attributable to them. If the attribution can't be separated, subtract all consolidated intangibles and label it `TBV proxy`.
- If TBV > 0, **current P/TBV + 5-year daily low, median, high and current position based on filings in effect** is required. If 5 years aren't complete, show a partial sample from the first verified trading day and don't call it the complete historical low.
- If TBV ≤ 0, don't read a negative P/TBV as cheap. Write `P/TBV doesn't apply` with the breakdown of TBV and verified yearly trend. P/B is secondary only; **don't replace P/TBV with P/B**.
- For combining data, publication times, prices and shares, same-date rules and sample completeness, `references/historical-bands.md` is required reading.

### 5. Long-term trend of owner earnings yield and P/E
- Owner earnings yield = TTM owner earnings already public that day ÷ actual market cap that day × 100 (%). Call a high yield relatively cheap only while owner earnings stay positive.
- For month-end series, 10 years complete (120/120) first, then 5 years (60/60). Draw horizontal lines for historical low, median and high **only when complete**. With gaps, show observed days as points or a table.
- Check the 12-month trend, changes over 3, 6 and 12 months (points), and contributions from price, owner earnings and dilution. The daily band is a separate series from this monthly rule.
- For 5-year P/E, **prefer the daily series based on filings in effect**. Otherwise use as reference at least 24 verified month-ends, then 8 quarter-ends, then 3 year-ends, stating number, period and per-share or total basis. Don't show percentile codes like `P10/P25/P50` on the first screen.

### 6. Reverse DCF at 10%, 12% and 14%
- Default 12%. This is a **required return on equity** in local currency before taxes and costs. It isn't WACC or a promise of actual returns.
- **C0 = Greenwald owner earnings per share (6-1) by default.** Show C0 from measured owner earnings (section 2, all capex subtracted) in a second column and explain the gap in one line (growth capex, normalization). buy-sell price lines use the same C0. **The model is the same as buy-sell's**: the same speed g for ten years, then gT forever (default 3%, or the user's value). The cost of growth, g ÷ ROIC, is subtracted each year. Also show required growth at gT 0% in one line; for industries with shrinking sales, show the 0% figure first. r > gT.
- Each year C_t = C_(t−1) × (1+g), owners' share = C_t × (1 − g ÷ ROIC). Value after ten years = C10 × (1+gT) × (1 − gT ÷ ROIC) ÷ (r − gT). If ROIC can't be found, don't subtract the cost of growth and write "cost of growth not included".
- **Solve for the 10-year growth the current price requires**, and show conditional prices for growth scenarios in 10/12/14 columns. Without evidence, g = 0, 5, 10, 15% is plain sensitivity, not a forecast.
- If C0 is zero or negative or key components are missing, don't force it. With a simplified C0, label prices `conditional on a simplified value`.
- Check the share of terminal value, dilution, convertibles and share classes, double counting of cash and debt, and that cash flow, shares and currency match. Model and checks are in `references/reverse-dcf.md`. `scripts/reverse_dcf.py` helps calculate; it doesn't collect data.

- **Companies measured by sales** (fewer than 5 profitable years in the last 10, sales growing, the company sets its price): don't use reverse DCF or C0. When profit has only just begun, a small change in C0 moves the price several times over. Use `../buy-sell/scripts/sales_growth.py` to find **how fast sales must grow each year to earn the required return from today's price**. The script also decides which route applies.
  - The inputs are listed at the top of the script. Industry operating margin is Pre-tax Unadjusted Operating Margin in Damodaran's `margin.html`; sales per $1 invested is Sales/Invested Capital (LTM) in `capex.html`. Say that these are US figures. Get the industry name from `scripts/industry.py`.
  - Use a tax rate close to the country's statutory rate (default 25%). Count preferred shares, convertibles and options that can become common stock.
  - The margin in year 10 is an assumption. Always show all three cases. **Draw no buy line** and hand over no `lines.json`. In the report the price part says "no buy line" and shows the three cases as a table.
  - If the result is "None" (no growth rate is enough), report it as it is. Don't change assumptions until an answer appears.

### 6-1. Greenwald owner earnings (default C0, shared definition with buy-sell)
- `Greenwald OE = normal net income + attributable D&A − maintenance capex − lease principal`, per weighted average diluted share. Changes in working capital are left out (this measure assumes zero growth, so no added working capital).
- **Cost of growth**: the buy-sell buy line counts owners' share each year as C_t × (1 − g ÷ ROIC). This ROIC = after-tax operating profit ÷ operating invested capital, 5-year average (loss years dropped; under three years means low confidence). Use ROIC including goodwill and acquired intangibles. That takes out the cost of acquisitions, so don't subtract acquisition spending from C0 separately.
- **Price lines are set here**: calculate the three reference lines (low 10%, 10-year low and record low for P/TBV; record pace, slowing down and inflation only for reverse DCF; the user decides which one to buy at) and the sell lines with `../buy-sell/scripts/price_lines.py`, save them as `lines.json` and hand it over (rules in buy-sell section 4). Reverse DCF uses C0, g (record growth) and ROIC. P/TBV uses the history of TBV per share and dividends and monthly prices. buy-sell only compares these lines with today's price. Money actually left (section 2) is shown as yearly bars and isn't mixed into the buy line.
- **`../buy-sell/scripts/owner_earnings.py` does the calculation (Korea and the US).** Don't rebuild it by hand. Below are the rules the script uses. For a company from another country, follow them yourself. No exceptions for single companies.
- **Two ways of measuring** (decided 31 December 2026): profit earned every year (net margin, growth) uses medians that blend 10 and 5 years and never exceed the 10-year figure. Spending that comes in lumps (capex) and its counterparts (D&A, lease principal) use the whole ten years added up. With under ten years of records, use every year there is and say how many. Under five years means low confidence.
- Normal net income = latest annual (or TTM) sales × usual net margin. Usual net margin = average of the **median** of the company's own 10-year attributable net margins and the median of the last 5 years, never higher than the 10-year figure. Ten years alone would overvalue a company whose margin is fading, and a plain blend would overvalue one that has only done well lately. One-year spikes and losses drop out by themselves, so don't adjust one-off gains or pick years to leave out. Used only in 6-1 (P/E still uses actual TTM). The EPS growth fed into the reverse DCF also uses the median of three years at each end (buy-sell section 4).
- Maintenance capex = ten years of cash capex − growth capex. Growth capex = (5-year average net property ÷ sales) × increase in sales over the ten years (0 if sales fell). Use 0 if it is negative. Don't raise it to D&A. Companies often pay for several years of capex at once, so splitting it by year distorts both the average and the median (for InBody it came out as 0 in six of ten years).
- **D&A, maintenance capex and lease principal = their total ÷ total sales of the same years × latest sales.** The D&A added and the maintenance capex subtracted must cover the same years and be measured the same way. Amortization from acquisitions is already in D&A, so make no separate adjustment.
- **Alert**: if purchases of property, plant and equipment over the last 3 years add up to less than depreciation of property, plant and equipment, say so in one line in the price part and in `warning` on the buy-sell card: "Over the last 3 years it invested less than its equipment wore out. If it is putting off spending, owner earnings may look better than they are." If sales or units sold also fell over those 3 years, add "Sales are falling too." Leave amortization of intangibles and right-of-use assets out of this comparison. The numbers don't change.
- Grade of evidence: components A (filings), estimates of normal income and maintenance capex C/D. If Greenwald OE ≤ 0, reverse DCF "can't be calculated".
- Financial companies don't use 6-1. Their price is judged only by the three P/TBV lines and the growth-adjusted line.

### 7. Latest results and differences
- **Run `python3 scripts/quarter_check.py US KO --out check.json` first** (US, Korea, Hong Kong, mainland China; not for financial companies). It flags a latest quarter whose cost of sales, selling and admin costs, operating margin or non-operating result is far from normal. Put `"check":"check.json"` in report.json.
- **When it flags something, always look for the reason**: first the notes to the quarterly report, then a web search for company + quarter + results + the item. If a company release and an article that strips out one-offs disagree, check both and use the one that matches the filing.
- Enter the reason and who said it with `--why why.json`. If none is found, leave it empty. Never present a guess as the reason.
- If it is a one-off, show last-12-month ROIC without it next to the reported figure. The label and the buy lines don't change.
- No flag doesn't mean nothing is wrong: slow changes over many quarters aren't caught.
Latest single quarter or clearly marked year-to-date: sales, operating profit and attributable net income year on year and quarter on quarter, operating margin and change (points), CFO, CFI, CFF, capex, cash and important assets and debts. The three statements are a **short supporting table after the key summary**.
If operating profit and net income move apart, explain it with **actual amounts** from the notes: financial results, other gains and losses, equity method, tax, non-controlling interests. If they can't be found, don't guess the cause. Never present analysts' forecasts as reported results.

### 8 to 10. Quality of operations, management and minority shareholders
Pick 1 to 3 KPIs that matter and check growth of output, sales or contracts per share, repeat purchases and volumes after price rises, durability of margins over 5 to 10 years, management's economic stake, voting rights, stock compensation, dilution, insider buying and external management fees. Don't recalculate measures already done. See `references/operating-quality.md`.

### Diagnosing a fall in ROIC
Check the gap to the 10-year median, separate falling NOPAT from rising invested capital, and use filings to tell whether it is the cycle, utilization, price or volume, early capex or a plant ramping up, or a structural loss of advantage. Present `high-return growth / possible temporary dip / possible structural decline / withheld` side by side as hypotheses that can overlap. Add what recovery depends on, evidence against, and debt, dilution and liquidity risks. Don't mechanically treat a past peak ROIC as normal.

## Additional analysis
Five years is the minimum window, ten if possible. Don't mix TTM, annual growth and period-end balances. If new products, acquisitions or a change of industry break comparability, split the period. Don't invent market share, maintenance capex or available cash.

### 11. Sales: market growth or gaining share?
- With organic company sales S_t and industry sales M_t in the same currency and classification, share q_t = S_t ÷ M_t. `Relative share growth = (1 + company growth) ÷ (1 + market growth) − 1`, on the same basis only. State how the market is defined (wholesale or retail, domestic or export, price level).
- Split growth into volume, realized price, mix, currency, M&A and discontinued business. `Sales = volume × price` only for uniform products; otherwise split by product and region and check the total.
- If market growth already includes price increases, don't multiply by the company's price effect again (**no double counting**). Adjust currency only between the reporting currency and local sales currency.
- Check whether share gains come from pushing stock to dealers, promotions or M&A. Without data, leave it as `sales +x%, market +y%, mix not verified` and don't settle on a cause.

### 12. Cost ratios and operating leverage
- For 5 to 10 years: cost ratio = COGS ÷ sales, SG&A ÷ sales, R&D ÷ sales (say whether it is inside COGS or SG&A), operating margin. Changes are in points; keep % and points apart.
- `Incremental operating margin = Δ operating profit ÷ Δ sales`. Be careful when the denominator is near zero or sales fell.
- Separate structural from temporary causes of falling cost ratios (unit cost, utilization, price, currency, mix, less promotion, reclassification, capitalized R&D, deferred costs, one-offs). Forecasts beyond the margins of rivals or segments need concrete evidence. Never assume ratios fall forever. Check that costs add up to operating profit and that R&D isn't counted twice.

### 12-1. Productivity and pay per employee
- **`python3 scripts/employees.py US KO --out emp.json` reads and calculates this** (US filings rarely give total pay, so only sales and operating profit per employee; Hong Kong and mainland China read annual reports, which takes a few minutes). Put `"emp":"emp.json"` in report.json. Not used for labels or buy lines. For years it lists as missing, find the number and use `--hand`.
- The script can't verify outsourcing, acquisitions or split-offs; add those from the filings.
- Look **only at the company's own trend**. Don't compare with other companies or industries, where units differ.
- Ten years, or as many as the company has (state the number). Don't shorten it because one source gives only a few years.
- Data: number of employees (permanent + fixed-term), total yearly pay and average pay from the annual report's employee table (A). In Korean filings this table is on a **stand-alone basis**, so use **stand-alone** sales and operating profit too, and don't mix them with consolidated figures. For pure holding companies whose stand-alone results mean little, write `doesn't apply`.
- Yearly measures:
  - Sales per employee = stand-alone sales ÷ average employees (opening and closing; say so if only closing is available)
  - Operating profit per employee = stand-alone operating profit ÷ average employees
  - Average pay per employee = reported value
  - Pay ratio = total yearly pay ÷ stand-alone sales
  - Operating profit per unit of pay = stand-alone operating profit ÷ total yearly pay
- Reading it (not a buy or sell conclusion):
  - Yearly growth of operating profit per employee against pay per employee: one line on whether productivity gains went to shareholders or staff.
  - Did operating profit per employee rise in years when sales rose? Link to operating leverage in 12 as evidence of scale.
- Distortions:
  - Mark years with acquisitions, mergers, split-offs or disposals and look at before and after separately.
  - Show outsourcing and service fees (notes to COGS and SG&A) alongside, to catch cases where outsourcing lowered headcount and lifted the per-person figures. If not possible, write `outsourcing not verified`.
  - Keep the treatment of non-registered executives and severance pay the same every year, and state it.
- Output: table `year | employees | sales per employee | operating profit per employee | pay per employee | pay ratio | operating profit per unit of pay | outsourcing` + one line such as `10-year growth: operating profit per employee 8% a year, pay 4% a year → gains went to shareholders`. Chart: both as an index with the first year = 100.
- Financial companies use net income attributable to owners instead of operating profit.

### 13. Cash generation and excess cash
- **`python3 scripts/runway.py US KO --out runway.json` measures staying power** (US, Korea, Hong Kong, mainland China; not for financial companies): cash on hand − debt due within a year + the cash flow of its worst year in the last ten. Put `"runway":"runway.json"` in report.json and it appears in the safety part. Don't repeat the numbers in text. Labels and buy lines don't change.
- If the script asks you to check "other financial assets" (Korean companies), find how much of it is time deposits in the notes and enter the cash with `--hand`. Leave out loans and security deposits.
- If a company comes up short, look up when its debt falls due and its unused credit lines, and add one line. The script doesn't count credit lines.
- CFO ÷ operating profit, CFO ÷ net income, FCF ÷ operating profit, and 5-year totals of CFO and FCF side by side. If operating profit ≤ 0, not meaningful. `FCF = CFO − total cash capex` is a reference and doesn't replace owner earnings.
- Split the build-up of cash into operations, investing, borrowing, share issues and currency.
- Available cash = cash and equivalents + verified liquid short-term investments − restricted, pledged, regulated or operationally locked amounts. Consider tax and transfer limits on overseas cash.
- Needed cash: estimate from **three assumptions** using 12-month outflow scenarios, debt due in 1 to 2 years, operating losses in a downturn, committed capex, seasonality and minimum working capital. Don't add repayments or capex twice. `Excess cash = available − needed` (negative means a liquidity gap). Don't use formulas that don't fit the industry; for banks and insurers never use `cash − financial debt = excess cash`.
- If owner earnings already include interest on non-operating cash, don't add excess cash on top (or remove the interest and separate it).

### 14. Capital allocation and owner earnings per share five years ahead
- Assess reinvestment (against ROIIC and ROIC), dividends, buybacks (don't count both the lower share count and the cost twice), M&A and cash kept.
- Chain: `sales = market size × share` → `operating profit = sales × (1 − cost ratio − SG&A ratio − other)` → `attributable net income = operating profit × (1 − tax) + after-tax non-operating − non-controlling` → `OE = net income + D&A + verified non-cash − all cash capex − ΔNWC − lease principal ± verified cash items` → `OE per share` (with dilution).
- Don't grow sales while holding capex and working capital fixed. `Growth ≈ reinvestment rate × ROIIC` is an approximation for normal conditions, not a yearly identity.
- Only with evidence, build three scenarios, **cautious / base / optimistic**, year by year for five years with sources and limits for each variable. Without it, use a **sensitivity table**. Calculate and check in Python, and state that it isn't a forecasting engine.
- Columns: `year | sales | market growth / share | cost ratio | SG&A ratio | operating margin | net income | total capex | ΔNWC | OE | OE per share`. Separate growth of total OE from OE per share.

### 15. Cross-check with the market price
Put the growth required by reverse DCF at 10/12/14% (section 6) next to the 5-year path of OE per share (14), and show whether the price asks for growth inside or outside the supported scenarios. State conditions and limits, not a buy or sell conclusion.

### 16. Value trap: three steps
Judge in this order whether business growth turned into shareholder returns and, if not, why. Reuse the results of 1, 2, 3 and 5.
1. **Filter: yearly TSR versus ROE (outcome)**. Over the same period (5 years, 10 if possible) compare yearly total shareholder return (dividends reinvested) with average ROE. The gap ≈ change in P/B. Basis: `TSR ≈ b·ROE + (1−b)·ROE ÷ (P/B)` (constant P/B, b = retention rate). Use it to search, not to decide, since ROE is an accounting average.
2. **Cause: growth in owner earnings per share + 5-year ROIIC**. Did the business really grow, and did retained money earn money?
3. **Catalyst: trend of P/TBV (P/B) + payout to shareholders**. Does the market give credit, and does management return cash?
   - Payout rate = (cash dividends + **net** buybacks) ÷ net income attributable to owners. Net buybacks = purchases − disposals, grants to staff, exchangeable bonds and other reissues. Retention rate = 1 − payout rate.
   - Check whether shares were **cancelled** and whether shares outstanding really fell (table in 3). Count shares held in treasury at half value and mark them.
   - If P/B < 1, note that at the same payout rate cancelled buybacks favor remaining holders more (return on each unit paid out ≈ ROE ÷ P/B).
- **Secondary outcome**: `market cap growth per retained earnings` (3) depends on the start and end price and makes companies that buy back shares look worse, so never judge by it alone.
- **Why P/B fell** (a fall alone isn't proof of a trap): ① the whole market fell (check P/B relative to KOSPI or the industry) ② ROE fell too (normal repricing) ③ a cyclical peak priced in ④ ROE held + cash piling up + low payout + five years or more → **possible trap caused by distrust**. Use only what filings and prices confirm; mark guesses as hypotheses.
- **Reading**: `2 is good + 3 market cap doesn't reflect it` → a possibly good company stuck at a discount (starting or raising payouts is the catalyst) / `2 is poor` → a business problem, may be a trap even at low P/B / `P/B falling while shares are cancelled and OE per share grows` → value per share building up. No buy or sell conclusion.

### 16-1. Why is it cheap? Rough patch or trap (gate before buy-sell)
If the price looks cheap, fill this in before looking at when to buy. **`python3 scripts/allocation.py US KO --out alloc.json` reads net income, dividends, buybacks and market value and does the calculation** (US, Korea, Hong Kong, mainland China, financial companies too). Put `"alloc":"alloc.json"` in report.json and the capital allocation part is filled in. Don't make up numbers by hand.
- If `missing` lists a year, find that number in the filings and enter it with `--hand`. If it can't be found, give no label.
- If `notes` asks you to check dividends, compare with the reported total. When a company hands its shares in another company to shareholders, add that amount to `dividends` with `--hand`.
- For other countries, enter the numbers in `scripts/capital_allocation.py` yourself.
- **Retained earnings (for this gate only)** = Σ (net income − cash dividends − net buybacks). This differs from section 3, which subtracts dividends only. Don't mix them.
- **One-dollar test** = increase in market cap ÷ retained earnings. 1 or more passes.
- **Incremental ROE** = increase in net income ÷ retained earnings. r or more passes. What matters is whether it is **above r**, not whether it fell from the past ROE (with r at 12%, 30% → 15% passes and 7% fails). For cyclical companies or a rough patch, use 3-year averages at both ends and also give the figure before averaging.

| One dollar | Incremental ROE | Reading | Next |
|---|---|---|---|
| pass | pass | healthy, past and present | on to buy-sell |
| fail | pass | the business holds up and only the price is down: **possible rough patch**. Check in filings what caused it and what would end it | on to buy-sell, marking what to check |
| pass | fail | good past record, but new investment earns less. Maturing industry, or poor capital allocation? | on to buy-sell with a warning |
| fail | fail | **possible value trap** | stop. Continue only if the user wants to |
| retained earnings zero, negative or very small | | `can't be judged` | use owner earnings per share, ROIIC and payout from 16 |

These two numbers filter; they prove nothing. Check whether the verdict holds with other start and end years. If it changes, write `verdict unstable`.

### 17. Financial company mode (banks, insurers, brokers, cards, financial holdings)
For financial companies, **swap the measures** as below instead of leaving fields as "not applicable". Capex, working capital and operating invested capital don't fit them.
| Ordinary company | Financial company |
|---|---|
| 2, owner earnings waterfall and per share | **Yearly growth of TBV per share + yearly payouts (dividends + net buybacks)**. Draw TBV per share and total TBV as indexes from the same base year (= 100); the gap shows the effect of buybacks |
| 1, ROIC, ROIIC, NOPAT | **10-year median ROTE (`scripts/rote.py`) + 5-year incremental ROE** = (Y5 net income − Y0) ÷ (Y5 TBV − Y0 TBV). Don't read it if ΔTBV ≤ 0 or very small |
| 6, reverse DCF | **Not used.** Price is judged by the three P/TBV lines (low 10%, 10-year low, record low) and the growth-adjusted line. Prices worked out from the required return are for reverse DCF companies only |
| 3, retained = net income − dividends | **Retained = net income − cash dividends − net buybacks** (in this mode only, to avoid distortion where buybacks dominate). Also show the ordinary definition |
| TBV as is | **Show AOCI and interest-rate valuation effects separately.** Insurers under IFRS 17 swing with rates, so add `TBV excluding AOCI` as a second series |
| (none) | **Soundness**: K-ICS for Korean insurers, CET1/BIS for banks, NCR for Korean brokers. Put the current ratio, the company's own required minimum (buffers included) and recent quarters in `judge.capital`. At 1.1 times the minimum or more it is well capitalized, below that the cushion is thin. Say so if the minimum is about to change. Four or more quarters of decline triggers a warning on whether payouts can last |
| one 5-year band | **Split the band at structural changes** (governance reform, merger, start of a payout policy) with low, median, high and current position for each. Don't use a low from before the change as today's buy line |
- Return on buybacks ≈ ROTE ÷ P/TBV (= 1 ÷ P/E). Use **ROTE averaged over the cycle (10-year median)**. It is the same number as "bought at today's price" in the Price part. If the company publishes its cost of equity, show it too.
- Cancelling shares shrinks equity and lifts ROE mechanically. Say whether a recent jump in ROE is higher profit or a smaller denominator.
- **Three more checks for financial companies** (write `not verified` if the data can't be found):
  1. **Provisions (banks, brokers, card companies)**: has it set aside enough for bad loans? Look at provisions ÷ bad loans and yearly provisions ÷ loans for five years or more, next to profit before provisions. If bad loans grow while coverage falls, warn that ROE may be inflated. If profit rose because old provisions were released, state the amount.
  2. **Float and future profit (insurers)**: for property, casualty and reinsurance, look at the 10-year average combined ratio and the worst year. An average under 100% means it uses other people's money (float) for free. Float = claims to pay and premiums received in advance − premiums receivable and reinsurance recoverable. For insurers under IFRS 17 (Korea included), look at **CSM** (future profit not yet booked): balance, amount added by new contracts, amount lost to cancellations and changed assumptions. Show CSM separately, never add it to TBV per share. Don't compare combined ratios across accounting standards directly.
  3. **Room for payouts** = (capital ratio − required ratio) × risk-weighted assets. For insurers multiply by required capital instead. It is the upper limit of what could go to dividends and buybacks. If the company's own target is higher, also use that. Put `base` (risk-weighted assets), `mcap` (same unit) and `unit` in `judge.capital` and the report writes the amount and its share of market cap. Add `floor_next` if the requirement is about to change. Say that this does not mean all of it will be paid out.
- Judge the cycle separately for banks (by country, and large or small in the US), property and casualty, life, reinsurance and brokers. The rows are in buy-sell's `cycles.md`.
- For financial TBV, subtract **hybrid capital securities (CoCo bonds)** along with goodwill and intangibles, as in buy-sell. Per share = issued − treasury shares.
- The P/TBV band for price lines (low and high) is this skill's daily band based on filing dates, and the buy-sell card reuses it.
- Charts (four by default): ① daily P/TBV band, split by period ② 10-year ROTE + median ③ TBV per share against total TBV, indexed ④ payout bars (+ one line on share count).

### More checks for errors
Same denominator for market and company sales / don't mix NOPAT (ROIC) with OE (FCFE) / don't subtract capex twice / no double counting of excess cash and interest, buybacks and share count, stock compensation and dilution / remove intercompany items when adding segments.

## Writing for a first-time reader
Assume the reader has just started investing and is seeing financial statements for the first time. Do every calculation, but write simply. Don't drop formulas, sources, periods or `not verified`; put formulas under the table or at the end, not in the main text.

**The report has five parts**: profitability → growth → safety → capital allocation → price. "At a glance" at the top collects one line and a verdict for each. Each part goes: one or two sentences with the answer → chart or table → `Details` (folded). `scripts/render_report.py` sets the design, names and verdicts, so never write the HTML by hand. Fill in report.json, run `python3 render_report.py report.json --out report.html`, open the file, check for overlaps and cut-off text, then send it. If pictures can't be shown, write the same five parts as text and tables.
| Part | Must include | Details (folded) |
|---|---|---|
| Profitability | 10-year lines of ROIC and ROE (for P/TBV companies a 10-year line of ROTE only), margins, how much of 100 of net income was actually left, why it rose or fell | cost ratios, per employee, 5-year owner earnings table |
| Growth | EPS bars with owner earnings per share on the same scale below (`pair`), ending with the last twelve months (`ttm`) if a quarterly report is newer, 10- and 5-year growth of sales, operating profit, EPS and owner earnings per share (all measured the same way: 3-year averages at both ends for 10 years, 2-year averages for 5) | latest quarter, market growth and share |
| Safety | interest coverage (operating profit ÷ interest actually paid) and share of borrowed money: worst of the past 10 years, now, and industry (**the script draws the bars from `judge`; don't repeat the same numbers in a table**); loss-year boxes (`loss_years`, `span`); debt ratio, current ratio, losses in 10 years, year net income fell most. Financial companies use capital ratios instead of the first three | how long it lasts if sales stop (13) |
| Capital allocation | one-dollar test and incremental ROE (use only the definition of retained earnings in 16-1). Put the `keep` printed by `capital_allocation.py` into `judge.keep` to draw money kept → market value and profit bars → result, money spent on dividends, buybacks and investment | share count, owners and insider trades |
| Price | buy and sell lines and distance from today, for P/TBV companies what your money earns a year at today's price (ROTE ÷ today's multiple; the script draws it as bars at the top when `rote` is given, plus a table of rivals when `industry.peers` is given. **It never sets the buy line or the label, isn't held against the required return, and is compared only within the same industry**), required growth against the record, trap check (16 and 16-1 merged), 5-year range of P/E and P/TBV (reference only, not in the verdict) | table with other required returns |
- The script decides verdicts from the `judge` numbers. Don't change them by hand. Profitability, growth and safety use two tests: a **fixed line** (required return; 3% inflation; interest coverage in the worst of the past 10 years, with no losses in 10 years) and the **industry** (ROIC, 5-year sales growth, interest coverage and share of borrowed money). Both met is `Good`, one is `Mixed`, neither is `Weak`, and what was met is shown under the verdict. Debt and current ratios differ too much by industry, so only the numbers are shown.
- **Don't copy the recurring charts and tables by hand.** Put `"auto":"oe.json"` in report.json (the file saved by `../buy-sell/scripts/owner_earnings.py`; use `"auto":true` for companies measured by P/TBV). Together with `figures` it fills in the ten-year return line, the margin line, cash left per 100 of profit, the EPS and owner-earnings bars, the 10- and 5-year growth table, the worst year for net profit, and the table for different required returns. Use `blocks` only for the reasons in words and other tables (cost ratios, latest quarter, five-year ranges). Don't repeat the same charts. For financial companies and countries the calculators don't cover, add them yourself as before.
- **Don't make the profitability, growth and safety numbers in `judge` by hand.** Run `python3 scripts/figures.py US KO --peers PEP,KDP --label "2 US beverage companies" --out fig.json` and put `"figures":"fig.json"` in report.json (`--book` for companies measured by P/TBV; US, Korea, Hong Kong, mainland China). Hong Kong and China figures come from a service that copies the filings, so compare with the originals before a big decision. Calculate other countries by the rules below; use section 17 for financial companies.
  - Choose the peers first, in the order given in `references/industries.md`. Don't change them after seeing the result.
  - Find only the numbers listed in `missing` and enter them with `--hand hand.json`. If they can't be found, leave them empty and say so under "not known yet".
- **Profitability is judged over a different period depending on the yardstick.** Companies measured by P/TBV are cyclical and one year is mostly luck, so use the **10-year median ROTE** (`mid` in `rote.json`) and measure rivals over the **same ten years, the same way** (`industry.ret_mid`). The last 12 months appear alongside, and the script adds a warning when they fall below half the usual rate. With under five years of records, use the latest figure. Companies valued by reverse DCF are judged on the **latest figure**, because a fading edge has to show, with the 10-year median for reference. If fiscal years end at different times, line them up with the last 12 months.
- **Safety is compared twice.** ① Its own worst year: excluding now, find the year of the past 10 with the lowest interest coverage (`cover_worst`) and the year with the highest share of borrowed money (`borrow_worst`). Check that coverage was above `cover_floor` even then, and if things are worse now than in that year, report it as a warning. This shows risk that hits the whole industry. ② The same industry: compare today's values with rivals. This shows a company that is risky within its industry. If 10 years aren't available, use what exists and say how many.
- `cover_floor` is **4 for every industry**. If coverage fell below 4 in the worst year, write `caution`. Graham's "poorest year" standard for corporate bonds (before tax, 7 years; *The Intelligent Investor*, chapter 11) was 5 for industrials, 4 for retail and railroads and 3 for utilities; this uses the middle value and extends it to 10 years. Differences between industries are covered by comparison ②.
- **Industry values**: measure 2 or 3 listed companies in the same country, chosen in the order set out in `references/industries.md`, the same way and take the median. With fewer than two, use Damodaran's industry tables (`https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/`: `roc.html` for lease-adjusted after-tax ROIC, `histgr.html` for 5-year sales growth, `dbtfund.html` for Book Debt to Capital and Interest Coverage Ratio; `scripts/industry.py` pulls them all) and say they are US companies. If those don't fit either, leave `industry` empty; the verdict becomes `Pass` or `Below`.
- **Don't list the price lines again as text or a table in the price part.** Every line, price, multiple and distance appears on the single ruler at the bottom. The price part keeps the 10-year range chart and, for reverse DCF, the table by required return.
- The price verdict follows the buy line. Reverse DCF: at or below it `Cheap`, up to 10% above `Near fair`, higher `Expensive`. P/TBV: at or below the 10-year low (for banks, insurers and brokers, also the growth-adjusted buy line) `Cheap`, at or below the low 10% `On the low side`, higher `Expensive`. Put `lines.json` in the `lines` field of report.json and the last section shows the same vertical ruler as the buy/sell card. Which line to act on is the user's decision.
- Include the 5-year outlook (14) only if the user asks.

Within the five parts, answer these questions without tables or abbreviations.
1. How much does it earn in a year on $100 of shareholders' money? Rising or falling?
2. Does the profit remain as actual cash?
3. Is today's price cheap or expensive against the company's own history?
4. How much must it grow to justify the price? How much has it grown so far?
5. If it is cheap, why, and what isn't known yet?
6. **Can it survive a bad year?** If the worst of the last ten years came back, would its cash last, and how much debt is due soon (use needed cash from 13)? Financial companies answer with capital ratios.
7. **Does the strength from the qualitative analysis show in the numbers?** Is the 10-year median ROE or ROIC above r, higher than rivals, and did it fall less in bad years? Answer `Visible / Not visible / Not known yet`. With under five years of records or no rival data, `Not known yet`. Without a qualitative result, write "qualitative analysis not done".

Put the answer to question 7 in the last section, "So how should I look at it?", together with the yardstick.

**Explain jargon like this the first time**, then use plain words where possible.
| Term | Plain words |
|---|---|
| ROE | what $100 of shareholders' money earned in a year |
| ROTE | what $100 of the company's tangible assets, after debts, earned in a year |
| ROIC | what $100 put into the business earned in a year |
| ROIIC, incremental ROE | what newly invested money earned |
| Owner earnings | money left for shareholders after what it takes to keep the business going |
| P/E | how many years of profit you pay |
| TBV, P/TBV | what the company owns minus its debts, and how many times that you pay |
| Reverse DCF | working backwards to how much profit must grow to justify today's price |
| Required return | the yearly return I want |
| Band | the range the price moved in over past years |
| One-dollar test | did each dollar the company kept add more than a dollar of value? |
| Value trap | a stock that looks cheap and stays cheap |
| Cancelling shares | the company buys and removes its own shares, so each remaining share owns more |

**How to write**
- Give every number a meaning. Don't stop at "ROE 18%": "it earned $18 on $100 of shareholders' money. Five years ago it was $12."
- Give one comparison so good and bad are clear: the company's own past, then the required return, then rivals.
- Before each table, say in one sentence what it shows. Use plain column names with the term in brackets.
- Chart titles state the conclusion: "Earning power has fallen for five years".
- Don't use symbols like `N/M`, `Y0`, `gT`, `C0` or `proxy` in reading text. Write "can't be compared" or "2020".

**Before sending**: from "At a glance" alone, could the reader tell a friend whether it earns well and whether it is cheap now? If the user wants an expert version, follow that.

## Order of output
A to J below are a **list of material** to spread over the five parts. A, B, D and costs and employees from H → profitability / B, G and sales from H → growth / cash from H → safety / E and capital allocation from I → capital allocation / C, F and the trap check from I → price / J → "Not known yet". For financial companies, swap the items as in 17 and keep the order (C reverse DCF → the three P/TBV lines and the growth-adjusted line, D owner earnings → TBV per share and payouts, B charts → the four of that mode).
A. Table of key measures (current TBV and P/TBV always).
B. Charts: owner earnings per share and durability, 10-year ROIC and ROE, 5-year ROIIC and ROIC, historical bands with current position and sample range.
C. Growth required by reverse DCF at 10/12/14% + conditional prices.
D. 5-year owner earnings, components and average.
E. 5-year retained earnings and share count + comparison with Y0.
F. Separate bands for P/E and **P/TBV**, or why they don't apply; owner earnings yield; completeness of month-ends versus partial daily samples.
G. Gap between operating profit and net income, latest three statements, business KPIs and management's interests.
H. **Sources of growth and share** (11) → **cost ratios and operating leverage** (12) → **productivity and pay** (12-1) → **cash generation, needed and excess cash** (13).
I. **Capital allocation + five years cautious/base/optimistic or sensitivity** (14) → **plausibility against reverse DCF** (15) → **why is it cheap** (16-1) → **value trap in three steps** (16).
J. Missing data, sources, formulas to reproduce, as-of dates. Don't mix assumptions with reported facts.

## Working with the qualitative skill
If `qualitative-analysis` is available, exchange hypotheses on business structure, competition, durability of growth and value reaching shareholders, and merge them using `references/quant-qual-bridge.md` with **separate responsibilities**. If only one skill is active, don't invent the other's conclusions.
- **Confirming the yardstick**: the one handed over is provisional. If it is `sales`, skip the `Visible` / `Not visible` test and follow "Companies measured by sales" in section 6, after counting the profitable years again from the filings. If question 7 is `Visible`, confirm it. If `Not visible`, treat the company as having no edge and choose again from the qualitative table. If `Not known yet`, calculate both and write `yardstick not settled`. Financial companies stay on P/TBV.
