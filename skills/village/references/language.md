# Language / 언어

Answer in the language the user writes in. The rules in these skills are written in Korean, but that is never a reason to answer an English speaker in Korean. If the user mixes languages, follow the language of the request itself. If the user names a language, use that one.
사용자가 쓴 언어로 답한다. 규칙이 한국어로 적혀 있어도 영어로 물으면 영어로 답한다.

- Translate everything the user sees: questions, choices, headings, table headers, verdicts, notes from the scripts, the closing disclaimer. Keep formulas, dates, sources and `not verified` marks.
- For the card, set `"lang": "en"` in `card.json` and write `name`, `steps`, `warning`, `growth.label` and `cycle` in English. Write the currency as a symbol (`$`, `₩`, `€`). For languages other than Korean and English, use the English card and explain around it in the user's language.
- Script output (`zone`, `verdict`, `notes`) is in Korean. Translate it with the table below. Never paste it as is into an English answer.
- Write for someone new to investing. Say "it earns $18 a year on every $100 of shareholders' money", not just "ROE 18%". Use $100 where the Korean text says 100원.

> **Always deliver the result as a card (an HTML file)**, even when the user does not ask for one. Build it with each skill's script, open it to check, and show it in the conversation. Do not stop at prose; add only two or three sentences around the card. If code cannot run or files cannot be made here, say so first in one line (and that the "code execution and file creation" setting turns it on), then give the same content as text and tables.

> **Kinds.** An ETF gets one card and no questions (`references/etf.md`). A Korean preferred share, holding company or asset-rich stock follows the same order as any company (the four choices below), and its own card (`references/preferred.md`, `holding.md`, `asset.md`) is added at the price step: after the quantitative report in a full or quantitative run, after the buy-sell card in a buy-sell run, not at all in a qualitative-only run. That card is one more ruler for "is it cheap", not a verdict on the business. If the user asks for 'ETF analysis', 'preferred analysis', 'holding analysis' or 'asset analysis' by name, build that card alone and say in one line that it only measures cheapness.

## Terms
| 한국어 | English | Plain meaning |
|---|---|---|
| 요구수익률 | required return | the yearly return you want |
| 해자 | moat | an edge rivals can't easily copy |
| 잣대 / 어떤 자로 잴까 | yardstick / Which yardstick? | how to measure this company |
| 회사 재산, TBV | tangible book value | assets minus debts and intangibles |
| P/TBV | price to tangible book | how many times its tangible assets you pay |
| 역DCF | reverse DCF | how fast profit must grow to justify today's price |
| 매출로 보는 회사 / 매수선 없음 / 잴 수 없음 | measured by sales / No buy line / Can't be measured | too few profitable years, so ask how fast sales must grow to earn the required return |
| 주주이익 | owner earnings | cash left for owners after keeping the business running |
| 매수선 / 매도선 | buy line / sell line | the price the rules call cheap / expensive |
| 지금까지 속도 · 점점 식음 · 물가만큼 (역DCF) | Record pace · Slowing down · Inflation only (reverse DCF) | three buy lines; the user decides which one to buy at |
| 쌌던 10% / 10년 최저 / 역대 최저 (P/TBV만) | Low 10% / 10-yr low / Record low (P/TBV only) | the multiple at the cheapest-10% mark of the last 10 years / the lowest month of those 10 years / the lowest month on record, back to 2008–09 where filings allow |
| 지금이 역대 최저 (지금 위치) | At an all-time low | today's multiple is the lowest on record |
| 성장 반영 매수선 | growth-adjusted buy line | the actual buy line for banks, insurers and brokers only |
| 매수 N차 구간 / 매도 N차 구간 / 중간 | Buy zone N / Sell zone N / In between | |
| 골짜기 근처 / 오르막 / 정상 근처 / 내리막 | Near the bottom / Rising / Near the top / Falling | industry cycle |
| 1달러 테스트 | one-dollar test | did each dollar kept create more than a dollar of value? |
| 증분 ROE | return on new money (incremental ROE) | what newly kept profit earns |
| 확인됨 / 일부만 확인 / 아직 모름 / 반대 증거 있음 | Confirmed / Partly confirmed / Not known yet / Evidence against | |
| 보임 / 안 보임 | Visible / Not visible | does the edge show up in the numbers? |
| 확인 불가 | not verified | |

## Verdicts from the "Why is it cheap?" check
| 한국어 | English |
|---|---|
| 양호 | Healthy |
| 일시적 부침 후보 | Possible rough patch |
| 새 투자 수익 둔화 | Weakening returns on new money |
| 밸류트랩 후보 | Possible value trap |
| 해석 불가 | Can't be judged |

## Headings
좋은 회사인가 = Is it a good company? · 어떤 자로 잴까 = Which yardstick? · 싼가 = Is it cheap? · 왜 싼가 = Why is it cheap? · 함정은 아닌가 = Is it a trap? · 지금인가 = Is now the time?

돈 벌기 쉬운 시장인가 = Is this an easy market to make money in? · 손님이 낸 100원, 누가 나눠 갖나 = Who shares the customer's $100? · 손님이 못 떠나나, 남이 못 따라 하나 = Are customers unable to leave? Are rivals unable to copy it? · 이 회사는 지금 몇 살쯤인가 = How old is this business? · 경영진의 능력, 이해관계, 신뢰는 어떤가 = How are management's ability, interests and integrity? · 그래서 어떻게 볼까 = So how should I look at it?

한눈에 보기 = At a glance · 수익성 = Profitability · 성장성 = Growth · 안전성 = Safety · 자본배분 = Capital allocation · 가격 = Price · 아직 모르는 것 = Not known yet. For the report, set `"lang": "en"` in `report.json`; the headings and labels then come out in English.

## Closing line
"This is the result of checking a company against fixed rules, not investment advice."

## Where to get filings
`references/sources.md` in the `quantitative-analysis` and `qualitative-analysis` skills says where each number and each answer comes from. It is in Korean; follow the same places when writing in English.
Use the regulator of the country where the company is listed, whatever language the user speaks.
| Listed in | Source |
|---|---|
| United States | SEC EDGAR 10-K, 10-Q, 8-K, and `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json` (10-digit CIK, a contact in the User-Agent header). Look up the CIK in `https://www.sec.gov/files/company_tickers.json` |
| South Korea | DART business reports (OpenAPI key, free) |
| Elsewhere | the exchange or regulator's filing site and the company's own annual reports |

Common SEC tags: `Revenues` or `RevenueFromContractWithCustomerExcludingAssessedTax`, `NetIncomeLoss`, `OperatingIncomeLoss`, `StockholdersEquity`, `Goodwill`, `IntangibleAssetsNetExcludingGoodwill`, `PropertyPlantAndEquipmentNet`, `NetCashProvidedByUsedInOperatingActivities`, `PaymentsToAcquirePropertyPlantAndEquipment`, `PaymentsForRepurchaseOfCommonStock`, `EarningsPerShareDiluted`. Companies change tags over the years, so check that each series is continuous, and adjust per-share figures for splits.
