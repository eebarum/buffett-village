# Where to look first, question by question
Anyone who analyzes the same company should start from the same documents. **Questions of fact are answered from the documents below. Questions of judgment start there and then widen.** If the first place has no answer, look elsewhere and say where you looked. If nothing turns up, write `Not known yet`.

Order of trust: legally required filings → company presentations → government and trade statistics → competitors' filings → press. When two disagree, use the earlier one in this list. **Press alone never makes a moat or a force `Confirmed`.** Find the filing or statistic behind a number seen in the news and cite that instead; if you can't, go no higher than `Partly confirmed`. Only major events that can surface before filings, such as investigations and accidents, may rest on press.

## 1. Questions with a fixed answer (facts)
| Question | US company | Korean company |
|---|---|---|
| What does it sell? | 10-K Item 1 | business report, "II. Business" |
| Which business earns the money? | 10-K segment note | "operating segments" note |
| Does it rely on a few big customers? | 10-K note on customers above 10% of sales, Item 1 | note on customers above 10% of sales, sales and orders section |
| How have input and selling prices moved? | price and volume discussion in 10-K Item 7 | raw materials section and product price table |
| Competitors the company names | 10-K Item 1, Competition | competition paragraphs in the business section |
| Buybacks: bought and cancelled? | 10-K Item 5, cash flow statement, equity statement | treasury share table, buyback and cancellation filings |
| How did acquisitions turn out? | 10-K notes on acquisitions and goodwill | notes on business combinations and goodwill impairment |
| Shares held by the CEO and officers | ownership table in the proxy statement (DEF 14A) | officers section, insider ownership reports |
| CEO pay and what it depends on | pay table and pay discussion in DEF 14A | officers' pay section |
| Did officers trade with their own money? | Form 4 | insider ownership reports |
| Deals with family or related companies | related person transactions in DEF 14A | transactions with major shareholders, related party note |
| Lawsuits, penalties, fraud | 10-K Item 3, 8-K | sanctions section, contingent liabilities note, material event reports |

- US: [SEC EDGAR](https://www.sec.gov/edgar/search/). Korea: [DART](https://dart.fss.or.kr), plus [KIND](https://kind.krx.co.kr) for exchange filings and value-up plans.
- Hong Kong: annual reports on [HKEXnews](https://www.hkexnews.hk) and [disclosure of interests](https://di.hkex.com.hk). Mainland China: annual reports on [CNINFO](https://www.cninfo.com.cn). Japan, Taiwan, Europe, India and others: find the filing site in table 3 of [the quantitative sources](../quantitative-analysis/sources.md), then read the business, segment, governance and pay, and related party sections of the annual report.
- If nothing listed opens, don't fill the gap from somewhere else. Write `No source`; the verdict for that row is `Not known yet`.
- A 10-K often leaves out the CEO's shares and pay. **Open the DEF 14A before writing that they are unknown.**
- Market share and "number one" claims in filings are the company's own. Without a source for the statistic, label them `company claim`.

## 2. Questions of judgment (where to start)
The documents don't settle these. Start in the same place and write down what the judgment rests on.
| Question | Look first at |
|---|---|
| Is this an easy market? (five forces) | ten years of margins for the company and 2 to 4 peers, competition and risk sections on both sides, government or trade data on market size |
| Who shares the customer's $100? | gross and operating margin of one leading company at each step. For US food, USDA's [Food Dollar](https://www.ers.usda.gov/data-products/food-dollar-series) |
| Brand | sales volume in years when prices rose, price gap to rivals, advertising as a share of sales |
| Lock-in | renewal and churn rates, contract length, cost of switching |
| Network | did use or spending per user rise as users were added? |
| Cost | cost per unit against rivals, margin in the worst year of the industry |
| Technology, exclusive resources | patent expiry dates, the license or mining right itself, R&D spending, rival products that caught up |
| Way of working | inventory turns, defect rate and sales per employee against rivals over ten years |
| Company age | ten years of sales growth, investment and payouts in the cash flow statement |
| Did it keep its word? | shareholder letters, plans and earnings calls from 3 to 5 years ago, against actual numbers |

Choose peers in the order set out in [industries.md](../quantitative-analysis/industries.md), so that the qualitative and quantitative reports use the same companies.

## 3. What to record in the report
In `quality.json`, give each document in `sources` as `[name, address, date of the document]`. The date is **when the document came out**, not the day of the analysis. Example: `["Coca-Cola 10-K for 2025", "https://...", "filed 2026-02-20"]`.
