# Language / 언어

Answer in the language the user writes in. The rules in these skills are written in Korean, but that is never a reason to answer an English speaker in Korean. If the user mixes languages, follow the language of the request itself. If the user names a language, use that one.
사용자가 쓴 언어로 답한다. 규칙이 한국어로 적혀 있어도 영어로 물으면 영어로 답한다.

- Translate everything the user sees: questions, choices, headings, table headers, verdicts, notes from the scripts, the closing disclaimer. Keep formulas, dates, sources and `not verified` marks.
- For the card, set `"lang": "en"` in `card.json` and write `name`, `steps`, `warning`, `growth.label` and `cycle` in English. Write the currency as a symbol (`$`, `₩`, `€`). For languages other than Korean and English, use the English card and explain around it in the user's language.
- Script output (`zone`, `verdict`, `notes`) is in Korean. Translate it with the table below. Never paste it as is into an English answer.
- Write for someone new to investing. Say "it earns $18 a year on every $100 of shareholders' money", not just "ROE 18%". Use $100 where the Korean text says 100원.

## Terms
| 한국어 | English | Plain meaning |
|---|---|---|
| 요구수익률 | required return | the yearly return you want |
| 해자 | moat | an edge rivals can't easily copy |
| 잣대 / 어떤 자로 잴까 | yardstick / Which yardstick? | how to measure this company |
| 회사 재산, TBV | tangible book value | assets minus debts and intangibles |
| P/TBV | price to tangible book | how many times its tangible assets you pay |
| 역DCF | reverse DCF | how fast profit must grow to justify today's price |
| 주주이익 | owner earnings | cash left for owners after keeping the business running |
| 매수선 / 매도선 | buy line / sell line | the price the rules call cheap / expensive |
| 매수 1·2·3차 | Buy 1 · 2 · 3 | three levels, Buy 1 being the actual buy line for reverse DCF |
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
좋은 회사인가 = Is it a good company? · 어떤 자로 잴까 = Which yardstick? · 싼가 = Is it cheap? · 왜 싼가 = Why is it cheap? · 지금인가 = Is now the time?

돈 벌기 쉬운 시장인가 = Is this an easy market to make money in? · 이 업계의 돈은 누구 주머니로 가나 = Who keeps the money in this industry? · 남이 쉽게 못 따라 하는 게 있나 = What can't rivals easily copy? · 이 회사는 지금 몇 살쯤인가 = How old is this business? · 경영진은 내 편인가 = Is management on my side? · 내 생각이 틀렸다면 무엇 때문일까 = If I'm wrong, why?

한눈에 보기 = At a glance · 그림으로 보기 = In charts · 지금 가격이 맞으려면 얼마나 커야 하나 = What growth does today's price need? · 주주 몫으로 남는 돈은 얼마인가 = How much is left for owners? · 남긴 돈을 잘 굴렸나 = Did it use kept profits well? · 과거보다 싼가 = Is it cheaper than its own past? · 최근 실적은 어떤가 = How are recent results? · 무엇 덕분에 컸나 = What drove growth? · 번 돈을 어디에 쓰고, 왜 이 가격인가 = Where does the cash go, and why this price? · 자료와 아직 모르는 것 = Sources and unknowns

## Closing line
"This is the result of checking a company against fixed rules, not investment advice."

## Where to get filings
Use the regulator of the country where the company is listed, whatever language the user speaks.
| Listed in | Source |
|---|---|
| United States | SEC EDGAR 10-K, 10-Q, 8-K, and `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json` (10-digit CIK, a contact in the User-Agent header). Look up the CIK in `https://www.sec.gov/files/company_tickers.json` |
| South Korea | DART business reports (OpenAPI key, free) |
| Elsewhere | the exchange or regulator's filing site and the company's own annual reports |

Common SEC tags: `Revenues` or `RevenueFromContractWithCustomerExcludingAssessedTax`, `NetIncomeLoss`, `OperatingIncomeLoss`, `StockholdersEquity`, `Goodwill`, `IntangibleAssetsNetExcludingGoodwill`, `PropertyPlantAndEquipmentNet`, `NetCashProvidedByUsedInOperatingActivities`, `PaymentsToAcquirePropertyPlantAndEquipment`, `PaymentsForRepurchaseOfCommonStock`, `EarningsPerShareDiluted`. Companies change tags over the years, so check that each series is continuous, and adjust per-share figures for splits.
