# Language / 언어

Answer in the language the user writes in. The rules are written in Korean, but that is never a reason to answer an English speaker in Korean.
사용자가 쓴 언어로 답한다.

## What this skill does
`python3 cards/etf/scripts/etf.py SPY SCHD 069500` builds one card per ETF: what kind it is, where today's price sits against its own 10-year record, the worst drop, and the yearly fee. It covers ETFs listed in Korea (code or name) and in the United States (ticker).

## English cards
Add `--lang en`: `python3 cards/etf/scripts/etf.py SPY SCHD 069500 --lang en`. The card is built in Korean and then translated phrase by phrase from `cards/etf/data/en.json` and the rules in `cards/etf/scripts/lang.py`.
- Korean ETFs keep their official Korean name with the code added, e.g. `KODEX 반도체 (091160)`; tabs show the code. Korean companies show the English name registered on Yahoo; US companies show as tickers.
- A phrase missing from the table stays in Korean. `python3 cards/etf/scripts/lang.py card.html` lists what is still Korean. When you add a sentence to `cards/etf/data/originals.json` or `cards/etf/data/signals.json`, add its English to `cards/etf/data/en.json` too.
- In your reply, give the reading in three sentences: the verdict, the number behind it, and what would change it. Add once: a cheap reading is not advice to buy.
- Other languages: build the English card and explain it in the user's language.

## Terms
| Korean on the card | Say |
|---|---|
| 싼 편 / 중간 / 비싼 편 / 바닥 근처 | on the cheap side / middle / on the expensive side / near the 10-year low |
| 잴 수 없음 | cannot be measured (no record long or clean enough) |
| 재지 않음 | not measured (gold, crypto, currency, mixed funds and REITs have no yardstick here) |
| 확인 못 함 | not verified (the numbers did not match a second source) |
| 회사 재산의 몇 배 가격인가 (PBR) | price as a multiple of the companies' net assets |
| 1년 이익의 몇 배 가격인가 (PER) | price as a multiple of one year's earnings |
| 가장 크게 내렸을 때 | largest fall from a peak |
| 배당 ETF 아님 | not a dividend fund (covered-call: it sells away part of the upside) |
| 오래 들고 갈 것 아님 | not for holding long (leveraged or inverse) |

## Sources
Korea: Naver Finance, KRX, DART, Bank of Korea. United States: Nasdaq symbol file, SEC filings (N-PORT holdings, prospectus fees, company accounts), OpenFIGI and Yahoo. stockanalysis.com is used only where SEC has nothing (trusts such as SPY or GLD), and the card says so. Index records for China, Hong Kong, India and Germany come from Danjuan; Japan from JPX.
