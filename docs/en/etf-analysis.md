# ETF analysis

> **Language**: answer in the user's language. If the request is not in Korean, read `references/language.md` first.

**Frontmatter description**: Used to show one ETF on one card. Give the code or name of a Korea-listed ETF or the ticker of a US-listed ETF; it picks the kind by itself and shows whether the price is cheap or expensive against its own record, the risk and the cost. An ETF that cannot be measured is reported as such.

Shows one ETF on one card. **Cheap does not mean buy.** It only shows where the price sits under the rules; the decision is the user's.

## Run
```
python3 skills/village/cards/etf/scripts/etf.py 069500 "TIGER 미국S&P500"      # several at once become tabs → etf_work/card.html
python3 skills/village/cards/etf/scripts/etf.py 229200 --out card.html --work workdir
python3 skills/village/cards/etf/scripts/etf.py SPY SCHD TLT --lang en          # US tickers; English card
```
- Korean codes and US tickers can be mixed.
- `--lang en` translates the finished card phrase by phrase from `skills/village/cards/etf/data/en.json`. A phrase missing from the table stays in Korean (`python3 skills/village/cards/etf/scripts/lang.py card.html` lists them). When a sentence is added to the cycle data, add its English to `skills/village/cards/etf/data/en.json` too.
- Fetched data is kept in the work folder and reused. A Korean basket seen for the first time takes 4–7 minutes, a large US basket 4–5 minutes, the rest under a minute.
- Set `SEC_CONTACT` (a contact string) when reading SEC filings. `ECOS_KEY` (Bank of Korea) is optional.
- Open the card and check for overlap or cut-off text before showing it.

## A different yardstick for each kind
| Kind | Measured by | Data |
|---|---|---|
| US index (S&P 500, Nasdaq-100) | 10-year P/E + reverse DCF | Danjuan, Yahoo |
| Korean index or sector (KOSPI 200, KOSDAQ 150, KRX sectors) | 10-year P/B published by the exchange | skills/village/cards/etf/data/krx_pbr.json |
| Korean basket (no official record) | P/B from adding up each holding (estimate) | DART, Naver |
| US basket | P/B from adding up each holding (estimate) | SEC |
| China, Hong Kong, India index | 10-year index P/B | Danjuan |
| Japan (Nikkei 225, TOPIX) | P/B of the Tokyo Prime market | Japan Exchange |
| Dividend | Cash actually paid ÷ price (higher = cheaper) | Yahoo, Naver |
| Bond | Not measured. Move per 1%p change in rates | Bank of Korea, FRED |
| Covered call, leveraged, inverse | Not measured. Compared with the index ETF or the stock | Yahoo |
| REIT, gold and commodities, currency, mixed | Not measured. Price and risk only | Yahoo |

Verdict: the share of months in the last 10 years that were cheaper than now. Under 33% is the cheap side, over 67% the expensive side. "Near the low" is the 10-year low × 1.1.

## Rules it keeps
1. **A blank is better than a wrong number.** More than 2% off a second source → `not verified`. Under 5 years of record, or more than half the weight loss-making → `cannot measure`.
2. **Stale numbers are not shown.** Index figures are refreshed daily, cycles every three days. Past the limit without a refresh, the card turns to `not verified`.
3. An active ETF never borrows its benchmark's record. The holdings differ.
4. No cheap-or-expensive verdict for bonds, gold, covered-call or leveraged funds.
5. Under 5 billion won in assets, a warning goes at the top.
6. The card never says "time to buy" or "time to sell". Warnings (⚠) are never folded away.
7. **Official sources first.** Where none exists, a public source is used and named on the card.

## Numbers Claude reads and fills in
Numbers that cannot be fetched automatically go into `skills/village/cards/etf/data/originals.json` and `skills/village/cards/etf/data/signals.json` **with a date and a source**. Past their date they drop off the card by themselves.
- DRAM contract price, lithium carbonate price, S&P 500 earnings growth: updated from each monthly or quarterly release. When stale, a similar Bank of Korea or FRED series sets the stage and the card says a substitute was used.
- Shipbuilding (Clarksons newbuilding index) and defense (order backlog): hand-written cycles. They disappear after 100 days.
- Signals judged from news (`signals.json`): disappear after 45 days.
- Exchange index P/B (`skills/village/cards/etf/data/krx_pbr.json`): append new months from the KOSIS table of Korea Exchange index P/E and P/B. More than 5 months stale → `not verified`.
Never guess a number. If it cannot be found, leave it.

## Total cost
For Korea-listed ETFs the card shows **total cost per year** = fee + other costs + trading costs, from the Korea Financial Investment Association's fund fee comparison (`scripts/kofia.py`, fetched monthly). That table has no listing codes, so funds are matched by name and used only on a single exact match (about 87%). Otherwise the headline fee is shown and the card says so.

## US-listed ETFs
Any ETF on the Nasdaq symbol file (about 5,900) gets a card. Kinds and card layout are the same; prices are in dollars.
| What | From |
|---|---|
| List | Nasdaq `nasdaqtraded.txt` |
| Fee | The prospectus filed with the SEC (485BPOS, 497). If not found, stockanalysis.com, and the card says so |
| Name, size, kind, top holdings | SEC holdings report (N-PORT). Only trusts with no such report (SPY, GLD, IBIT) use stockanalysis.com |
| All holdings | N-PORT, filed quarterly; up to two or three months old |
| Holding → ticker | OpenFIGI, by ISIN. Never guessed from the name |
| Prices, dividends | Yahoo |
- Plain S&P 500 and Nasdaq-100 trackers get the index card.
- US baskets add up the largest 320 holdings from SEC company accounts. If those are under 85%, up to 520 are added (equal-weight funds). Beyond that, or with over 20% non-US companies → `cannot measure`.
- Funds following a Japan, India, China or Korea index use that index's record. When the index is not the same one, the card says it is an estimate. Other foreign baskets → `cannot measure`.
- Berkshire Hathaway reports share counts by class only, so its count is interpolated between the 2015 figure and today's.

## After a change
`python3 skills/village/cards/etf/scripts/test.py` rebuilds the ETFs in `skills/village/cards/etf/tests/list.txt` and compares kind, verdict and headline number with `skills/village/cards/etf/tests/golden.json`. Use `--save` only when a difference is a correct change.

## Not yet possible
ETFs listed outside Korea and the US, baskets of more than 520 companies (whole small-cap indexes), world, developed-market and Vietnam indexes, Korea-listed active funds with more than 70 companies, and trading costs of US-listed funds.
