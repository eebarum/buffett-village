# Language / 언어

Answer in the language the user writes in. 사용자가 쓴 언어로 답한다.

## What this skill does
`DART_KEY=… python3 cards/holding/scripts/hold.py LG --lang en` builds one card for a Korean holding company: how far its market value sits below the value of what it owns (the discount), where that discount sits in its own 10-year record, what it owns, and plain figures for its unlisted subsidiaries.

`DART_KEY` is a free key from opendart.fss.or.kr (Korea's official filing system). Ask the user for it, pass it only as an environment value at run time, and never write it into a file or a reply.

## English cards
`--lang en` translates the finished card from `cards/holding/data/en.json` and the rules in `cards/holding/scripts/lang.py`. Company names stay in Korean with the code added. `python3 cards/holding/scripts/lang.py card.html` lists anything still in Korean.

In your reply, give the reading in three sentences: the verdict, the discount behind it, and what would change it. Add once: a wide discount is not advice to buy; Korean holding companies have traded below what they own for years and nothing guarantees the gap narrows.

## Terms
| Korean | Say |
|---|---|
| 지주사 | holding company |
| 할인율 | discount (1 − market value ÷ value of what it owns) |
| 가진 것 | what it owns: its own equity, with listed subsidiaries at market price in place of book value |
| 장부 값 | book value (the figure in the company's accounts) |
| 비상장 회사 | unlisted company, kept at book value; never estimated |
| 잴 수 없음 | cannot be measured with this ruler |
| 확인 못 함 | could not verify |
| 싼 편 / 중간 / 비싼 편 | cheap side / middle / expensive side (against its own 10 years) |
| 바닥 근처 | near the widest discount of 10 years |

## Sources
Holdings, share counts, dividends and stand-alone accounts from annual reports on DART; prices from Yahoo; market value from Naver.
