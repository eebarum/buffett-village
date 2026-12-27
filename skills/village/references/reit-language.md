# Language / 언어

Answer in the language the user writes in. 사용자가 쓴 언어로 답한다.

## What this skill does
`DART_KEY=… python3 cards/reit/scripts/reit.py 293940 --lang en` builds one card for a Korean listed REIT: how far the share price sits below net assets at appraised building value, where that discount sits in the REIT's own record, when its debt falls due, the rent already promised by contract, its dividend yield and the rate cycle.

`DART_KEY` is a free key from opendart.fss.or.kr. Ask the user for it, pass it only as an environment value at run time, and never write it into a file or a reply.

## US REITs
`python3 cards/reit/scripts/reit.py O --lang en` needs no key. US REITs do not disclose appraised values, so the card measures the dividend yield against the REIT's own 10-year record instead, with one line on how much of operating cash the dividend takes, debt as a share of assets at book value, the debt and lease ladders where the filing has them, and the rate cycle on the 10-year US Treasury. A dividend cut within two years, dividends above operating cash, or going-concern wording in the latest 10-K gives a warning and no verdict. Say once what the card cannot see: price against building value, occupancy and tenants, FFO. REITs listed elsewhere (Japan, Singapore) are not covered yet.

## What it owns
For both countries, run `reit.py NAME --snips`, read the excerpts, and copy only what they state into `facts.json` under `hold` (property types and regions with their shares, building count, the basis of the shares), then pass `--facts`. Write the labels in the user's language. Never guess a share.

## English cards
`--lang en` translates the finished card from `cards/reit/data/en.json` and the rules in `cards/reit/scripts/lang.py`. REIT, building and tenant names stay in Korean. `python3 cards/reit/scripts/lang.py card.html` lists anything still in Korean.

In your reply give three sentences: the discount and where it sits in the record; any warning in the report and when debt falls due; what the card cannot tell (whether lenders will roll the debt, whether the appraisals hold). Say once that cheap is not advice to buy, and never say a REIT is safe or that its dividend will continue.

## Terms
| Korean | Say |
|---|---|
| 리츠 | REIT |
| 건물 값 | building value (appraised value disclosed in the notes) |
| 한 주의 순자산 | net assets per share at appraised building value |
| 바닥 근처 | near the widest discount on record (a statement about price only) |
| 경고 있음 | warning in the report (no cheap/expensive verdict is given) |
| 잴 수 없음 | cannot measure |
| 확인 못 함 | not verified |
| 국고채 10년 | 10-year Korea Treasury |

## REITs that hold buildings through funds

When the balance sheet has no investment property, fund stakes carried at fair value plus cash make up 70% or more of assets, and the notes say those stakes are valued at net asset value, book equity is used as net asset value. The box is titled "How far below the funds' own value". The card says the value comes from the funds, can lag building prices, and that debt inside the funds is not shown. Stakes carried at cost or by the equity method are not measured.

## What the US card checks by itself

- Dividend frequency comes from the last three gaps between payments, so a switch from quarterly to monthly is followed. A REIT that pays once a year is measured too. No dividend in the past year means `cannot measure`.
- A "substantial doubt" hit is read again in the annual report. Only the company's own statement removes the verdict; a tenant's is shown as a note; boilerplate such as "no conditions raised substantial doubt" is ignored.
- If an 8-K item 2.01 (completed acquisition) was filed after the last annual report, the market cap is dropped and the card says the debt and rent boxes predate it. The verdict stays.
