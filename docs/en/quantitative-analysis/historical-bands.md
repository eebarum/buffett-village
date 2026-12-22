# Daily valuation bands based on filings in effect
## Building the sample
1. For all final reports, latest and past, find the period end and the **actual filing or publication time** separately. Within 5 years (10 if possible), each new filing marks the end of a window.
2. If a report came out after the close, use it from the **next trading day**. If the time of day is unclear, also use the next trading day, to be cautious. A window ends the trading day before the next report becomes usable.
3. The denominator in each window is the final figure already public then: TTM net income attributable to owners for P/E, TTM OE for yield, attributable TBV for P/TBV. What counts is the **publication date**, not the period end.
4. Rebuild market cap for each trading day as actual shares outstanding (issued − treasury) × **unadjusted regular-session close of the same day**, by share class. When adding common and preferred, use each one's close of that day and its exact claim. Split or adjust windows for ADRs, currency, splits, issues, cancellations, conversions and restatements.
5. P/E = market cap that day ÷ TTM attributable net income public then (positive only).
6. OE yield = TTM OE public then ÷ market cap that day × 100. If TTM isn't possible, use the latest **published annual** OE as a separate `annual reference` series. Don't call periods with OE ≤ 0 cheap.
7. P/TBV = market cap that day ÷ attributable TBV public then (positive only). If all consolidated intangibles were subtracted because attribution is unclear, separate it as `TBV proxy`.
8. For each window record low and high with dates, number of days, denominator and source of share count. Show **low, statistical median, high and current value** of the complete daily series as a horizontal band.
9. If only some windows or days were obtained, always attach: **partial sample, full historical low and high not settled**, `windows k/N, days n/target trading days, period, missing data`. If only one day was verified, say it is a single observation.
10. To call it a complete 5 or 10 years, **all actual trading days, filings in effect, corporate actions and share counts** must be verified. Never fill gaps with zero, interpolation or an estimated low.
11. Don't merge intraday reference values with the history of daily closes. Actual price and valuation date must match.
12. Don't confuse completeness of the daily sample with the **separate test for month-end OE yield, 120/120 or 60/60**. If even one month-end is missing, no horizontal lines for all-time high, median and low.
13. If data is short, the first verified month-end, quarter-end or year-end values can serve as a reference distribution for P/E, but don't merge them with series that define price or denominator differently. P/B doesn't replace P/TBV.

## P/TBV always gets its own card
Check current attributable TBV and its formula **in every industry**. If TBV > 0: current P/TBV and the 5-year daily band, with min, median, max, sample and current position even for partial data. If TBV ≤ 0: `doesn't apply`, the calculation from filings and the TBV trend. A negative multiple is never a cheap signal.

## Order of display
Current price, multiple and time → horizontal band of actual daily low, median, high and current → low and high by window → sample coverage and unverified data → sources.
