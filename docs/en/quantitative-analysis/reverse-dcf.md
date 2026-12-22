# Reverse DCF
The user sets the required return r. 10%, 12% and 14% below are the example for r = 12% (r−2 points, r, r+2 points).
Model: discounting **owner earnings per share (C0)**. This isn't company FCFF with WACC; the return on equity r is 10%, 12% or 14% (default 12%). Taxes, fees and currency changes aren't forecast.
- C0 is **final OE divided by shares outstanding at the current price**, starting from net income, with depreciation and non-cash adjustments, after all capex, working capital and lease principal. Latest TTM first; otherwise the latest final year, marked as such. If the part belonging to minorities is unclear, use a simplified value only.
- If C0 ≤ 0 or key components are missing, the model doesn't apply, or only simple sensitivity is shown. Growth of sales or EPS isn't the same as growth of owner earnings.
- For t = 1..10, C_t = C_(t−1) × (1+g), owners' share = C_t × (1 − max(g,0) ÷ ROIC). TV10 = C10 × (1+gT) × (1 − gT ÷ ROIC) ÷ (r − gT). P0 = Σ (owners' share ÷ (1+r)^t) + TV10 ÷ (1+r)^10. Same formula as the buy-sell buy line.
- Terminal growth gT = 3% by default, 0% for reference (not a forecast for the company). The user can set it. r > gT. Terminal cash flow is at the end of year 10, and the first payment comes after one year.
- With g = gT = 0, P = C0 ÷ r. Solve numerically for 10-year g between −30% and +60% (below ROIC), then put it back into P0 to check the error. If there is no solution in range, say it lies outside and don't substitute a number.
- Without business evidence, growth scenarios g = 0, 5, 10, 15% are **plain sensitivity**. Calculate conditional prices, growth rates and the share of terminal value for each r. Check that a higher r lowers the price of the same cash flows and raises the growth required by the same price.
- Don't add net cash if interest on it is already in C0. No double counting of interest and maturities, preferred or convertible claims, or cash spent on buybacks and changes in share count or stock compensation. Don't exaggerate g without subtracting future reinvestment.
- The price is **the boundary at which the required return is met under these conditions**, not a definite fair value, target, promise of return or instruction to buy or sell.
- Calculator: `scripts/reverse_dcf.py` (doesn't fetch SEC or DART data).
