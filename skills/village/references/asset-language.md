# Language / 언어

Answer in the language the user writes in. 사용자가 쓴 언어로 답한다.

## What this skill does
`DART_KEY=… python3 cards/asset/scripts/asset.py 000050 --lang en` builds one card for a Korean listed company: sellable assets (net cash + listed shares at market price + investment property at book value) as a percentage of market value, where that sits in its own 10-year record, what was left out, whether the business makes money and whether value comes back to shareholders.

`DART_KEY` is a free key from opendart.fss.or.kr and is required. Ask the user for it, pass it only as an environment value at run time, and never write it into a file or a reply.

## English cards
`--lang en` translates the finished card from `cards/asset/data/en.json` and the rules in `cards/asset/scripts/lang.py`. Company names stay in Korean with the code added. `python3 cards/asset/scripts/lang.py card.html` lists anything still in Korean.

In your reply, give the reading in three sentences: the verdict, the ratio behind it, and what would change it. Add once: a high ratio is not advice to buy; many Korean companies have stayed below their asset value for over a decade.

## Terms
| Korean | Say |
|---|---|
| 자산주 | asset-rich stock |
| 팔 수 있는 자산 | sellable assets (net cash + listed shares + investment property) |
| 순현금 | net cash (cash + current financial assets − borrowings) |
| 투자부동산 | investment property, at book value |
| 장부 값 | book value |
| 자산주 아님 | not an asset play |
| 잴 수 없음 | cannot be measured with this ruler |
| 싼 편 / 중간 / 비싼 편 | cheap side / middle / expensive side (against its own 10 years) |

## Sources
Balance sheets, holdings, share counts and dividends from annual reports via OpenDART; prices from Yahoo.
