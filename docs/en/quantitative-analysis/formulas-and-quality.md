# Formulas, periods and accounting checks
## 1. Financial measures
- ROE = annual net income attributable to owners ÷ average of opening and closing equity attributable to owners × 100.
- OWC = trade receivables + inventory + other net operating current assets − trade payables − other interest-free operating current liabilities.
- IC = operating property + right-of-use assets (where included) + OWC + goodwill + operating intangibles + other net non-current operating assets. Remove non-operating cash and investments. Don't subtract interest-bearing debt as if it were interest-free operating debt.
- NTOC = IC − goodwill − operating intangibles.
- NOPAT = verified normal operating profit × (1 − verified operating tax rate). "Normal" doesn't allow arbitrary changes to net income or a normalized P/E.
- ROIC = NOPAT ÷ average IC × 100. Return on NTOC = NOPAT ÷ average NTOC × 100.
- If right-of-use assets are in IC, NOPAT must include leases too. To exclude leases, adjust both numerator and denominator, never one alone.
- ROIC−WACC only with a justified WACC for the same period and currency. Don't use a personal required return.
- 5-year ROIIC = (NOPAT_Y5 − NOPAT_Y0) ÷ (IC_Y5 − IC_Y0) × 100. Y0 and Y5 are exactly five years apart, using annual flows and year-end capital. If ΔIC ≤ 0, don't read it as a return on added capital. One window doesn't prove a trend.
- ROTE (default for companies measured by P/TBV, on request for reverse DCF companies): net income attributable to owners ÷ average (equity attributable to owners − attributable goodwill − attributable intangibles). For financials also subtract hybrid capital securities. Not the same as return on NTOC. `scripts/rote.py` gives the 10-year median and the last 12 months. Buybacks and spin-offs shrink tangible book and lift it mechanically, so check whether profit really grew.
- What your money earns at today's price = ROTE ÷ today's P/TBV. Show the 10-year median and the last 12 months side by side. A wide gap means the figure assumes a recovery. Reference only: it never sets the buy line or the label.

## 2. Owner earnings
Net income attributable to owners + attributable D&A (including right-of-use depreciation, once) + verified net non-cash adjustments − **all cash capex**, tangible and intangible − increase in operating working capital − actual lease principal repaid ± verified cash adjustments.
- CFO − capex is a different definition and must not stand in for owner earnings.
- Separate M&A, translation and non-cash changes in working capital from actual cash outflow.
- Check for double counting of cash and non-cash items, non-controlling interests, leases and interest.
- Stock compensation is already in net income; don't subtract it twice. Don't guess a split of maintenance and growth capex.
- The 5-year table shows each component and what is missing. Average only over truly comparable years.

## 3. Retained earnings
- Retained in a year = net income attributable to owners − the parent's cash dividends for that fiscal year.
- For Y1 to Y5, get end-Y0 earnings and market cap.
- Incremental net income ÷ retained = (NI_Y5 − NI_Y0) ÷ Σ Retained_Y1..Y5.
- Incremental market cap ÷ retained = (MC_Y5 − MC_Y0) ÷ the same Σ.
- 3-year averages at start and end can be added but don't replace the single reported years.
- Check share issues, splits, cancellations, treasury shares, claims of other share classes and the market cap basis separately.

## 4. Yields and TTM
TTM attributable NI = latest annual NI + latest year-to-date NI − year-to-date NI of the same period a year earlier.
TTM P/E = current market cap ÷ TTM attributable NI (when positive).
Owner earnings yield = final TTM OE public at the time ÷ market cap × 100 (check that a positive value is meaningful).
TBV = equity attributable to owners − attributable goodwill − other attributable intangibles.
P/TBV = market cap of the same share class ÷ TBV (bands only for positive TBV).

## 5. Comparing results, and missing data
- Year on year and quarter on quarter compare single quarters with the same definition. Don't compare cumulative CFO with a single quarter.
- Margin changes in points, growth in %. With a zero or negative base, show the amount or "back to profit" instead of a forced growth rate.
- Separate price date, financial period and publication date. Check restatements, splits, M&A and changes in lease accounting.
- Explain gaps between net income and operating profit with items from the notes, and separate estimates from reported values.
