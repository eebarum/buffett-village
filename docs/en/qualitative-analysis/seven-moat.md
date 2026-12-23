# The custom 7 moats (fixed definitions)
1. **Technology**: does an edge in independent benchmarks, performance or difficulty of development and testing last for years? Against: rival technology or substitutes catch up at the same price.
2. **Network effect**: do **existing participants gain** when new ones join? Matching, liquidity, retention in multi-sided markets. Not the same as collecting data or growing.
3. **Lock-in**: cost of changing, re-certification, downtime and switching time, renewal rates. Look for re-tendering at new product cycles and customer resistance.
4. **Cost advantage**: **lower total cost than rivals** at equal quality. Check scale, process automation, purchasing power, the cost curve. Saving customers money doesn't necessarily mean the company's own cost is lower.
5. **Brand**: asked for by name, a price premium at equal quality, repeat purchases after repeated price rises. Separate being well known from real pricing power.
6. **Exclusive resources**: scarce assets, exclusive rights, patents and IP, licenses, data, locations, natural resources. Against: expiry, substitutes or workarounds, a rising price for the resource.
7. **Process power**: defect rates, service quality, production speed, culture and operating systems built over years and hard to copy. Not the same as one leader's talent or best practice everyone copies.

**Groups for display**: customers unable to leave = 2, 3, 5 / rivals unable to copy = 1, 4, 6, 7. Only the order changes, not the definitions or the test.

**For every item**:
`evidence (filings, comparison with rivals) | benefit (actual gain in price, cost, profit or productivity) | barrier (why rivals struggle to copy it) | duration, erosion, evidence against | level of proof`.
Levels of proof: `confirmed / partly confirmed / not known yet / evidence against`.
A strong moat hypothesis needs both a benefit and a barrier. Technology, patent counts, orders, overseas expansion and customer growth are only **candidates**. Group overlapping causes by cause and effect and don't count them as separate moats.
This list differs from Hamilton Helmer's original 7 Powers. **Don't add counter-positioning as an eighth moat or a replacement.**

## Evidence set in advance for each moat
What counts as `confirmed` is fixed beforehand, so the answer doesn't rest on impressions. The numbers were chosen for this skill and aren't laws. They are **on trial**, not yet checked against many companies, so say so when a result falls close to a line. Choose peers in the order in [industries.md](../quantitative-analysis/industries.md).

| Moat | Benefit: does it show in money? | Barrier: why can't rivals copy it? | Evidence against |
|---|---|---|---|
| Technology | gross margin at least 5 points above the peer median in 4 of the last 5 years | key patents or certifications run 5 more years, or rivals took over 3 years to match the performance | a rival sells the same performance at the same price |
| Network | over the last 3 years of user growth, use or spending per user rose too | at least twice the users of the runner-up, and the gap hasn't narrowed in 3 years | users spread across several services and share has fallen 3 years in a row |
| Lock-in | renewal rate of 90% or more 3 years in a row, or no loss of customers in years when prices rose | switching costs a year of fees or more, takes over 6 months, or needs new certification | the price is cut at every re-tender, or over 10% of customers leave in a year |
| Cost | unit cost at least 10% below the peer median. Without cost data, the highest operating margin among peers in the industry's worst year | the gap comes from scale, location or process and has lasted over 5 years | the gap came from subsidies, exchange rates or briefly cheap inputs, or has shrunk by more than half in 3 years |
| Brand | prices raised in more than 3 of the last 5 years with no fall in volume over the 5 years together | sells at a higher price than peers without losing share over 10 years | volume fell 2 years in a row after a price rise, or cheaper products took share |
| Exclusive resource | the resource brings a third or more of profit, or that business earns a margin 5 points above peers | the legal or contractual right runs over 5 more years and nothing can replace it | it expires within 3 years, or a workaround is already on sale |
| Way of working | inventory turns, defect rate or sales per employee at least 20% better than the peer median in 8 of the last 10 years | it survived a change of leadership, and rivals that tried to copy it haven't closed the gap | the gap has narrowed for 3 years running |

| Verdict | Condition |
|---|---|
| `confirmed` | benefit **and** barrier both clear the line, both from filings or original statistics |
| `partly confirmed` | there is evidence for both, but one falls short, covers too few years, or rests only on company claims or press |
| `not known yet` | no data could be found to judge the benefit or the barrier |
| `evidence against` | the last column applies. This comes first even when the benefit clears the line. **It also applies when the data was checked and the benefit or barrier falls short, or when the product can't have this edge at all** (shown as `None`). Example: a handbag doesn't get better as more people own it, so network is None |

- Give **the number, the period and the document** in the reason. If a row is `confirmed` without a single number, the script refuses to build the report.
- **Don't mix up `None` and `Unknown`.** Checked and not there is `None`; no data to judge is `Unknown`. If more than three rows are `Unknown`, look for more data.
- **Filings rarely give product prices.** For a brand's price, the company's own price list, or a table of retail prices recorded every year by an auction house, counts as an original source. If volume isn't disclosed, estimate it as sales growth at constant exchange rates minus the price increase, and label it an estimate.
- Never count one cause twice. If low cost comes from the way of working, enter it in one row only.
- The moat is `Yes` only with at least one `confirmed` or `partly confirmed`. If it is only `partly confirmed`, the conclusion is "a thin moat", and the script writes it that way. No company needs all seven: one `confirmed` row is a moat.
