# 버핏 빌리지 (Buffett Village)

[English](README.md) | **한국어**

종목 하나를 말하면 Claude가 가치투자 순서대로 끝까지 따져 보는 스킬 모음입니다.

많은 사람이 싼 주식을 먼저 찾고 이유를 붙입니다. 버핏 빌리지는 거꾸로 갑니다. 좋은 회사인지 먼저 보고, 싸다면 왜 싼지 묻고, 가격은 그다음에 봅니다.

<table>
<tr><th>질적분석</th><th>양적분석</th><th>매수매도분석</th></tr>
<tr><td valign="top"><a href="examples/quality.png"><img src="examples/quality.top.png" width="260" alt="가상의 해운회사로 만든 질적분석 화면"></a></td><td valign="top"><a href="examples/report.png"><img src="examples/report.top.png" width="260" alt="가상의 해운회사로 만든 양적분석 화면"></a></td><td valign="top"><a href="examples/card.png"><img src="examples/card.top.png" width="260" alt="가상의 해운회사로 만든 매수매도분석 화면"></a></td></tr>
</table>

*가상의 회사, 지어낸 숫자로 만든 예시입니다. 그림을 누르면 전체 화면이 나옵니다.*

## 다섯 가지 질문

| | 질문 | 하는 일 |
|---|---|---|
| 1 | 좋은 회사인가 | 남이 쉽게 못 따라 하는 강점(해자)이 있는지, 경영진의 능력·이해관계·신뢰는 어떤지 봅니다 |
| 2 | 어떤 자로 잴까 | 강점이 있는 회사는 앞으로 벌 돈으로, 강점은 없지만 공장이나 배 같은 재산이 많은 회사는 그 재산과 비교해서 봅니다 |
| 3 | 싼가 | 수익성·성장성·안전성·자본배분·가격 다섯 칸으로 보고, 얼마면 싼지(매수선)를 정합니다 |
| 4 | 왜 싼가 | 잠깐 힘든 회사인지, 정말 망가진 회사인지 가립니다 |
| 5 | 지금인가 | 규칙상 싼 가격까지 왔는지, 업황은 어떤지, 사람들이 겁에 질려 있는지 봅니다 |

강점도 재산도 없거나, 4번에서 망가진 회사로 보이면 거기서 멈춥니다. 투자 용어는 나올 때마다 쉬운 말로 풀어 줍니다.

## 설치

**Claude 웹·데스크톱 앱**

1. 왼쪽 메뉴에서 **Plugins**([claude.ai/plugins](https://claude.ai/plugins))를 엽니다.
2. **Add → Add marketplace**를 누르고 아래 주소를 붙여 넣습니다.
3. 목록에 나온 `buffett`를 추가합니다. 스킬 네 개가 한꺼번에 들어옵니다.

```
https://github.com/eebarum/buffett-village
```

**Claude Code**: 터미널에 한 줄만 붙여 넣습니다. [Node.js](https://nodejs.org)가 필요합니다.

```
npx skills add eebarum/buffett-village
```

<details>
<summary>다른 방법으로 설치하기</summary>

**Claude Code 안에서**

```
/plugin marketplace add eebarum/buffett-village
/plugin install buffett@buffett-village
```

새 버전 받기: `/plugin marketplace update buffett-village` 다음에 `/reload-plugins`

0.2.x를 쓰던 분은 이름이 바뀌어 한 번 다시 설치해야 합니다: `/plugin uninstall buffett-village@buffett-village` → `/plugin marketplace update buffett-village` → `/plugin install buffett@buffett-village` → `/reload-plugins`

**앱에 Add marketplace가 없을 때**: 이 저장소를 내려받아 `skills` 안의 폴더 네 개를 각각 zip으로 묶고, **Add → Upload plugin**으로 하나씩 올립니다. 네 개가 모두 있어야 합니다. 회사 계정은 관리자가 막아 두었을 수 있습니다.

</details>

## 쓰기

회사 이름만 붙이면 됩니다.

```
buffett village 코카콜라
```

그러면 하나씩 묻습니다.

1. **무엇을 볼까요?** 전체분석 · 질적분석 · 양적분석 · 매수매도분석 중 하나를 고릅니다.
2. **1년에 몇 % 수익을 바라나요?** 높게 잡을수록 더 싼 가격을 기다리게 됩니다. 질적분석에는 필요 없어서 묻지 않습니다.

질문 없이 바로 시작하려면 뒤에 함께 적습니다.

```
buffett village 코카콜라 10% 전체분석
```

10년 뒤부터 회사가 영원히 크는 속도는 3%로 봅니다. 바꾸려면 뒤에 `영구성장 2%`처럼 적으세요(0~4%).

한글로 `버핏 빌리지 코카콜라`라고 해도 됩니다. Claude Code에서 `/`로 부를 때는 `/buffett:village 코카콜라`라고 치세요.

- Claude Code에서는 요약 카드가 글로 나오고, 위 같은 그림 카드는 브라우저에 따로 열립니다. Claude 앱에서는 대화 안에 보입니다.
- 한국 회사는 [DART OpenAPI](https://opendart.fss.or.kr) 키(무료)가 있으면 더 정확합니다.
- 공시를 많이 읽어서 사용량이 꽤 듭니다. 한 번에 한 종목씩 권합니다.

### ETF

```
ETF분석 069500 SPY SCHD
```

한국 ETF는 코드나 이름, 미국 ETF는 티커를 적습니다. 지수는 PER, 회사 묶음은 담은 회사를 하나씩 더한 PBR, 배당 ETF는 배당률, 채권은 금리에 움직이는 폭으로 잽니다. 금·코인·통화·레버리지·커버드콜은 싼지 말하지 않습니다. 숫자가 다른 자료와 안 맞으면 "확인 못 함", 기록이 짧으면 "잴 수 없음"이라고 씁니다. 공식 자료(전자공시, 한국거래소, 금융투자협회, 미국 SEC)를 먼저 쓰고, 없을 때만 어디서 가져왔는지 카드에 적고 공개 자료를 씁니다. 싸다고 사라는 뜻이 아닙니다.

### 우선주

```
우선주분석 삼성전자우
```

우선주가 보통주보다 몇 % 싼지(괴리율)를 10년 기록에 견주고, 사업보고서의 배당 차이와 위험(거래가 너무 적거나, 주식 수가 적어 상장폐지될 수 있는 종목)을 보여 줍니다. 보통주 자체가 싼지는 매수매도분석으로 따로 봅니다. 괴리율이 넓다고 사라는 뜻이 아닙니다.

### 지주사

```
지주사분석 LG
```

회사가 가진 지분의 값(상장 자회사는 오늘 주가로)보다 시가총액이 몇 % 싼지(할인율)를 10년 기록에 견줍니다. 비상장 회사는 장부 값 그대로 두고 값을 추정하지 않습니다. 대신 지분율, 장부 값, 총자산, 한 해 순이익을 보여 주니 스스로 판단할 수 있습니다. 비상장이 절반을 넘거나 장부에 작게 적힌 사업이 큰 회사처럼 이 자가 맞지 않으면 "잴 수 없음"이라고 말하고, 잴 수 있는 부분만 보여 줍니다. 전자공시 키(무료)를 `DART_KEY`에 넣어야 빠릅니다. 할인율이 넓다고 사라는 뜻이 아닙니다.

### 자산주

```
자산주분석 경방
```

팔 수 있는 자산(순현금 + 상장 주식 오늘 주가 + 투자부동산 장부 값)이 시가총액의 몇 %인지를 10년 기록에 견줍니다. 공장·땅·본사 건물은 넣지 않고 장부 값만 따로 보여 주며, 땅값을 다시 계산하지 않습니다. 본업이 돈을 버는지, 주주에게 돌아오는지도 함께 보여 줍니다. 가진 자산보다 싸게 10년 넘게 남은 회사가 많기 때문입니다. 전자공시 키(무료)를 `DART_KEY`에 넣어야 합니다. 비율이 높다고 사라는 뜻이 아닙니다.

`버핏 빌리지` 뒤에 이름만 적어도 됩니다. ETF는 바로 카드 한 장이 나옵니다. 우선주·지주사·자산주는 다른 회사와 같은 순서(좋은 회사인가 → 싼가 → 지금인가)로 보고, 가격을 재는 단계에서 그 종류의 카드가 함께 나옵니다. `지주사분석 LG`처럼 부르면 카드만 나옵니다.

## 들어 있는 것

| 스킬 | 역할 |
|---|---|
| [`village`](skills/village/SKILL.md) | 입구 하나. 회사는 다섯 질문을 순서대로, ETF·우선주·지주사·자산주는 카드 한 장으로 ([ETF](skills/village/references/etf.md) · [우선주](skills/village/references/preferred.md) · [지주사](skills/village/references/holding.md) · [자산주](skills/village/references/asset.md)) |
| [`qualitative-analysis`](skills/qualitative-analysis/SKILL.md) | 질적분석. 어떤 회사이고, 강점이 오래 갈지, 경영진은 믿을 만한지 |
| [`quantitative-analysis`](skills/quantitative-analysis/SKILL.md) | 양적분석. 수익성·성장성·안전성·자본배분·가격 다섯 칸. 매수선을 정합니다 |
| [`buy-sell`](skills/buy-sell/SKILL.md) | 매수매도분석. 규칙상 싼 가격과 비싼 가격, 업황, 시장 분위기를 카드 한 장으로 |

업종 사이클은 정해 둔 표로 봅니다: [산업 28개, 산업마다 대표 숫자 하나와 볼 곳](skills/buy-sell/references/cycles.md). 찾는 산업이 없으면 한 줄 더해서 보내 주세요(Pull Request).

누가 분석해도 같은 자료에서 시작하도록 볼 곳도 정해 두었습니다: [질문마다 먼저 볼 곳](skills/qualitative-analysis/references/sources.md) · [숫자마다 받는 곳](skills/quantitative-analysis/references/sources.md) · [업종 94개와 비교할 회사 고르는 순서](skills/quantitative-analysis/references/industries.md).

가격선과 신호는 AI가 어림하지 않고 Python 스크립트로 계산합니다. 따로 설치할 라이브러리는 없습니다. 업종을 자동으로 찾는 기능만 `xlrd`를 쓰고, 없으면 표에서 고릅니다.

## 바탕이 된 이론

규칙은 다른 사람들의 연구를 모아 만들었습니다. 기준 숫자와 엮는 방법은 제가 정했습니다.

| 생각 | 누구 것 | 어디에 쓰나 |
|---|---|---|
| 주주이익, 1달러 테스트 | 워런 버핏, 버크셔 해서웨이 주주서한 | 주주에게 실제로 남는 돈, 남긴 돈이 가치를 키웠는지 |
| 주가에 담긴 성장률 거꾸로 읽기 | 앨프리드 래퍼포트·마이클 모부신, 『Expectations Investing』 | 역DCF. 지금 가격이 맞으려면 이익이 얼마나 커야 하나 |
| 회사 단계마다 다른 잣대 | 브라이언 페롤디, Valuation by Stage | 아직 꾸준히 벌지 못하는 회사는 매수선 없이 매출로 본다 |
| 평소 버는 이익과 유지에 드는 돈 | 브루스 그린월드, 『Value Investing』 | 역DCF의 출발점이 되는 이익 |
| H모델 | 풀러·시아, 1984년 | 빠른 성장이 해마다 식는다고 본 '점점 식음' 매수선 |
| 5 Forces | 마이클 포터 | 돈 벌기 쉬운 시장인가 |
| 오래가는 강점의 종류 | 해밀턴 헬머, 『7 Powers』 (여기 목록은 원래 것과 다릅니다) | 해자 7가지 |
| 기업 생애주기, 업종 평균 | 애스워스 다모다란 | 회사가 몇 살쯤인가, 업종보다 나은가 |
| 수익성·안정성·성장성·재무 상태로 회사를 재는 법 | 벤저민 그레이엄, 『현명한 투자자』 | 양적분석 다섯 칸의 바탕 |
| 수익성·성장성·안전성으로 보는 좋은 회사 | 애스니스·프라치니·페데르센, 『Quality Minus Junk』 | 양적분석의 앞 세 칸 |
| 공포와 꺾임 신호 | 래리 윌리엄스 | 카드의 3단계 |

이분들이 이 저장소를 검토하거나 추천한 것은 아닙니다.

## 한계

- 매출로 보는 회사의 숫자는 나중 이익률을 얼마로 보느냐(미국 업종 평균)에 크게 기댑니다. 하나의 답이 아니라 범위로 보세요.
- '왜 싼가'에서 쓰는 두 가지 시험(1달러 테스트, 증분 ROE)은 거르는 도구일 뿐, 회사가 회복한다는 증명이 아닙니다.
- 이 규칙대로 샀을 때의 수익률은 검증하지 않았습니다.
- 투자 권유가 아닙니다. [꼭 읽어 주세요](DISCLAIMER.md).

## 만든 사람

이바름. 영어로 물으면 영어로 답합니다. 워런 버핏이나 버크셔 해서웨이와는 관계가 없습니다.

쓰레드 [@eebarum](https://www.threads.net/@eebarum)

[MIT 라이선스](LICENSE)로 공개합니다. 고칠 점은 Issues에 남겨 주세요.
