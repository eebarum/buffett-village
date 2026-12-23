# Where each number comes from
A second analysis of the same company should give the same numbers. Take them from the places below, in this order, and say so in the report if you used another. When sources disagree, the filing is right.

## 1. Settle which share first
- If the company is listed in more than one country, or has common and preferred shares, **ask the user which one to measure.** If you can't ask, use the common share in its home country and say so. Example: Muyuan Foods trades in both Hong Kong and mainland China, at different prices.
- Use the price, currency and past multiples of that one ticker throughout. Never compare a Hong Kong price with a buy line built from mainland prices.
- For market cap, value each share class at its own price and add them up.

## 2. Source for each number
| Number | US | Korea | Other countries (table in 3) |
|---|---|---|---|
| Ten years of statements | SEC [companyfacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), the 10-K itself for missing years | consolidated statements in DART business reports. [OpenDART](https://opendart.fss.or.kr) starts in 2015; earlier years from the reports | annual reports on the exchange's site |
| Last 12 months | latest 10-Q | latest quarterly or half-year report | latest quarterly or interim report |
| Share count, treasury shares | cover of the 10-Q or 10-K, equity statement | total shares section | monthly share returns, annual report |
| Share price | `fetch_prices.py` in `buy-sell` (Yahoo). Check the latest close with the exchange | same tool, checked with the [Korea Exchange](https://data.krx.co.kr) | same tool, checked with the exchange |
| Dividends, buybacks | cash flow statement | dividends section, cash flow statement | cash flow statement |
| Capital ratios of banks, insurers, brokers | quarterly results and 10-Q | business report, [FISIS](https://fisis.fss.or.kr) | quarterly and annual reports |
| Exchange rates | [FRED](https://fred.stlouisfed.org) | Bank of Korea [ECOS](https://ecos.bok.or.kr) | FRED, the local central bank |
| Industry and peers | `scripts/industry.py` and [industries.md](industries.md) | same | same |
| Industry cycle | "Where to look" in the [cycle table](../buy-sell/cycles.md) | same | same |

- Use data sites that summarize filings only when you can't get the original. Then check sales, net income and equity against the filing for the latest and the oldest year. If you couldn't, write `not checked against the filing`.
- Compare consolidated with consolidated, and the owners' share with the owners' share. If a later report restated a number, use the restated one and say so.
- Adjust per-share numbers for splits and bonus issues before comparing.

## 3. Where to read filings, by country
Use the filings of the country where the share is listed. Read the annual report on the company's own site too.
| Listed in | Filings | Ticker ending |
|---|---|---|
| South Korea | [DART](https://dart.fss.or.kr) | `.KS` KOSPI, `.KQ` KOSDAQ |
| United States | [SEC EDGAR](https://www.sec.gov/edgar/search/). Foreign companies file a 20-F instead of a 10-K | none |
| Japan | annual securities reports on [EDINET](https://disclosure2.edinet-fsa.go.jp/), earnings summaries on [TDnet](https://www.release.tdnet.info/inbs/I_main_00.html) | `.T` |
| Mainland China | [CNINFO](https://www.cninfo.com.cn) | `.SS` Shanghai, `.SZ` Shenzhen |
| Hong Kong | [HKEXnews](https://www.hkexnews.hk) | `.HK` |
| Taiwan | [MOPS](https://mops.twse.com.tw/mops/web/index) | `.TW`, `.TWO` |
| United Kingdom | [FCA document store](https://data.fca.org.uk/) | `.L` |
| Germany | [company register](https://www.unternehmensregister.de/) | `.DE` |
| France | [info-financiere](https://www.info-financiere.gouv.fr/) | `.PA` |
| Canada | [SEDAR+](https://www.sedarplus.ca/) | `.TO` |
| Australia | [ASX](https://www.asx.com.au/markets/trade-our-cash-market/historical-announcements) | `.AX` |
| India | [BSE](https://www.bseindia.com/corporates/ann.html) | `.NS`, `.BO` |
| Singapore | [SGX](https://www.sgx.com/securities/company-announcements) | `.SI` |
| Elsewhere | the exchange or regulator's filing site. If there is none, use only the annual report and say so | |

- Use the English annual report if there is one. If its numbers differ, the original language is right.
- For companies that report only every half year (common in the UK, Hong Kong and Australia), the last 12 months = last full year + this half − the same half a year earlier.
- If the reporting currency differs from the price currency (reports in yuan, trades in Hong Kong dollars), convert the financials first and give the rate and date used.
- For a foreign company's US-listed shares (ADRs), check how many ordinary shares one ADR stands for before comparing per-share numbers.
- Industry values are US numbers, so for other countries use peers from the same country first.

## 4. When a source won't open
If nothing listed above opens, don't fill the gap from somewhere else. Write `No source` in place of the number and say under "Not known yet" what couldn't be obtained. In `sources`, leave "where" empty; the report then shows `No source`. Without financial statements or a share price, don't calculate a buy line; stop there. If the same publisher only moved the page, use the new address.

## 5. What to record in the report
In `report.json`, `sources` takes one line per item: `[what, where, address, date]`. Financial statements, share price and industry comparison are always required. Use the same form in `card.json`.
```
"sources": [["Financial statements", "Coca-Cola 10-Q (SEC)", "https://...", "filed 2026-10-28"],
            ["Share price", "Yahoo", "", "close of 2026-12-21"],
            ["Industry comparison", "10-Ks of PepsiCo, Keurig Dr Pepper, Monster", "", "2025"]]
```
The date is when the document came out or the date the number refers to, not the day of the analysis. If it is empty, the report says `no date`.
