---
name: village
description: "버핏 빌리지: 주식이나 ETF 이름 하나를 가치투자 순서대로 분석할 때 쓴다. '버핏 빌리지 회사이름', 'buffett village Coca-Cola'처럼 이름만 적어도 실행한다. 회사는 전체·질적·양적·매수매도 중 하나를 고르게 하고, ETF와 리츠는 바로 카드 한 장을 만든다. 우선주·지주사·자산주는 같은 순서로 보되 가격 단계에서 그 종류의 카드를 함께 만든다. 'ETF분석'·'리츠분석'·'우선주분석'·'지주사분석'·'자산주분석'이라고 하면 그 카드만 만든다. Buffett Village: analyze one stock or ETF step by step the value-investing way, in English or Korean."
---
# 버핏 빌리지 — 입구

> **Language**: answer in the user's language. If the request is not in Korean, read `references/language.md` first and use its terms, headings and data sources. 사용자가 쓴 언어로 답한다.

> **결과는 꼭 카드(HTML 파일)로 보여 준다.** 사용자가 "카드로"라고 말하지 않아도 그렇게 한다. 각 스킬의 스크립트로 카드를 만들고, 파일을 열어 확인한 뒤 대화에 보여 준다. 글만 쓰고 끝내지 않는다. 글은 카드 앞뒤에 두세 문장만 붙인다. 코드를 돌리거나 파일을 만들 수 없는 환경이면 먼저 그 사실과 켜는 방법(설정의 "코드 실행 및 파일 만들기")을 한 줄로 알리고, 그다음에 같은 순서로 글과 표로 쓴다.

이 파일은 길잡이다. **아래에서 해당하는 안내문 하나만 읽고 그대로 한다.** 해당하지 않는 안내문은 읽지 않는다(토큰을 아낀다).

| 들어온 것 | 읽을 안내문 | 하는 일 |
|---|---|---|
| **ETF** (이름에 ETF가 있거나, 한국 ETF 코드·미국 ETF 티커. 'ETF분석'이라고 부를 때도) | `references/etf.md` | 묻지 않고 카드 한 장. `python3 cards/etf/scripts/etf.py 이름` |
| **리츠** (이름에 '리츠'가 있는 한국 종목, 미국 리츠 티커. '리츠분석'·'REIT analysis'라고 부를 때도. 미국 티커가 리츠인지 모르면 그냥 돌린다: 아니면 `리츠가 아님`이 나오고 그때 회사 순서로 간다) | `references/reit.md` | 묻지 않고 카드 한 장. `python3 cards/reit/scripts/reit.py 이름` |
| **'우선주분석'·'지주사분석'·'자산주분석'이라고 직접 부를 때** | `references/preferred.md` · `holding.md` · `asset.md` 중 하나 | 묻지 않고 그 카드 한 장. 앞에 "이 카드는 싼지만 봅니다. 좋은 회사인지는 보지 않았습니다"를 한 줄 붙인다 |
| **그 밖의 모든 주식** (일반 회사, 우선주, 지주사, 자산주) | `references/company.md` | 전체·질적·양적·매수매도 중 하나를 고르게 하고 순서대로 |

**우선주·지주사·자산주**는 일반 회사와 순서가 같다. `references/company.md`대로 가되, 가격을 재는 단계에 이르면 `references/kinds.md`를 읽고 그 종류의 카드를 함께 만든다. 질적분석만 고르면 `kinds.md`를 읽지 않는다.
- 우선주: 이름이 '우', '우B', '2우B', '(전환)'으로 끝나거나 코드 끝자리가 0이 아닌 한국 종목
- 지주사: 이름에 '지주'나 '홀딩스'가 있거나, LG·SK·한화·삼성물산·CJ·GS·LS·두산·효성·HD현대·롯데지주·코오롱·한국앤컴퍼니처럼 알려진 지주사
- 자산주: 사용자가 '자산주', '현금 많은 회사', '땅 부자'처럼 가진 자산에 견줘 싼지를 물을 때

전자공시 키(`DART_KEY`)는 사용자에게 받아 실행할 때만 넣고, 파일·답변·저장소 어디에도 적지 않는다.
