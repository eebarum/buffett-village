# Language / 언어

Answer in the language the user writes in. 사용자가 쓴 언어로 답한다.

## What this skill does
`python3 cards/preferred/scripts/pref.py 005935 --lang en` builds one card for a Korean preferred share: how much cheaper it is than the common share (the discount), where that discount sits in its own 10-year record, the dividend gap, and the risks of a small issue.

## English cards
`--lang en` translates the finished card from `cards/preferred/data/en.json` and the rules in `cards/preferred/scripts/lang.py`. Company names stay in Korean with the code added, e.g. `삼성전자우 (005935)`. `python3 cards/preferred/scripts/lang.py card.html` lists anything still in Korean.

In your reply, give the reading in three sentences: the verdict, the discount behind it, and what would change it. Add once: a wide discount is not advice to buy, and nothing guarantees it narrows.

## Terms
| Korean | Say |
|---|---|
| 괴리율 | discount to the common share (1 − preferred price ÷ common price) |
| 싼 편 / 중간 / 비싼 편 | cheap side / middle / expensive side (against its own 10 years) |
| 바닥 근처 | near the widest discount of 10 years |
| 신형 우선주 (이름 끝 B) | new-type preferred, with terms such as a minimum dividend |
| 관리종목 | issue under exchange watch |
| 단일가 매매 | single-price auction (here: once every 30 minutes) |

## Sources
Prices and volume from Yahoo; dividends and share counts from annual reports on DART (Korea's official filing system); market value from Naver.
