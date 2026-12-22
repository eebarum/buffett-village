# 버핏 빌리지 (Buffett Village)

종목 하나를 말하면 Claude가 가치투자 순서대로 끝까지 따져 보는 스킬 모음입니다.

많은 사람이 싼 주식을 먼저 찾고 이유를 붙입니다. 버핏 빌리지는 거꾸로 갑니다. 좋은 회사인지 먼저 보고, 싸다면 왜 싼지 묻고, 가격은 그다음에 봅니다.

<img src="examples/card.png" width="380" alt="가상의 해운회사로 만든 매수매도 카드">

*가상의 회사, 지어낸 숫자로 만든 예시입니다.*

## 다섯 가지 질문

| | 질문 | 하는 일 |
|---|---|---|
| 1 | 좋은 회사인가 | 해자, 경쟁, 경영진 점검 9가지 |
| 2 | 어떤 자로 잴까 | 해자가 있으면 역DCF, 해자가 없고 자산이 무거우면 P/TBV(주가 ÷ 순유형자산) |
| 3 | 싼가 | 지금 가격이 회사 기록과 비교해 어디쯤인지 |
| 4 | 왜 싼가 | 1달러 테스트와 증분 ROE로 잠깐 힘든 회사와 망가진 회사를 가름 |
| 5 | 지금인가 | 가격선, 업종 사이클, 시장의 공포와 과열 |

해자도 자산도 없거나, 4번에서 함정 후보로 나오면 거기서 멈춥니다.

시작할 때 **요구수익률**을 직접 정합니다. 말하지 않으면 예시값 12%를 쓰고 그렇다고 알려 줍니다.

## 설치

터미널에 한 줄만 붙여 넣으면 됩니다. [Node.js](https://nodejs.org)가 필요합니다.

```
npx skills add eebarum/buffett-village
```

<details>
<summary>다른 방법으로 설치하기</summary>

**Claude 앱·웹**: 이 저장소를 내려받아 `skills` 안의 폴더 네 개를 각각 zip으로 묶고, 설정의 스킬 메뉴에서 하나씩 올립니다. 네 개가 모두 있어야 순서대로 이어집니다.

**Claude Code 안에서**

```
/plugin marketplace add eebarum/buffett-village
/plugin install buffett-village@buffett-village
```

</details>

## 쓰기

회사 이름만 붙이면 됩니다.

```
buffett village 코카콜라
```

원하는 수익률을 정하고 싶으면 뒤에 적습니다.

```
buffett village 코카콜라 10%
```

한글로 `버핏 빌리지 코카콜라`라고 해도 됩니다. 한 단계만 보고 싶으면 `코카콜라 질적분석`, `코카콜라 양적분석`, `코카콜라 매수매도분석`이라고 하세요.

- Claude Code에서는 요약 카드가 글로 나오고, 위 같은 그림 카드는 브라우저에 따로 열립니다. Claude 앱에서는 대화 안에 보입니다.
- 한국 회사는 [DART OpenAPI](https://opendart.fss.or.kr) 키(무료)가 있으면 더 정확합니다.
- 공시를 많이 읽어서 사용량이 꽤 듭니다. 한 번에 한 종목씩 권합니다.

## 들어 있는 것

| 스킬 | 역할 |
|---|---|
| [`buffett-village`](skills/buffett-village/SKILL.md) | 다섯 질문을 순서대로 진행 |
| [`qualitative-analysis`](skills/qualitative-analysis/SKILL.md) | 질적분석. 5 Forces, 가치사슬, 해자 7가지, 기업 수명주기, 경영진 |
| [`quantitative-analysis`](skills/quantitative-analysis/SKILL.md) | 양적분석. 주주이익, ROE·ROIC, 역사적 밴드, 역DCF, 왜 싼가 |
| [`buy-sell`](skills/buy-sell/SKILL.md) | 매수매도분석. 가격선, 사이클, 3단계 신호, 카드 |

가격선과 신호는 AI가 어림하지 않고 Python 스크립트로 계산합니다. 따로 설치할 라이브러리는 없습니다.

## 한계

- 1달러 테스트와 증분 ROE는 거르는 도구일 뿐, 회사가 회복한다는 증명이 아닙니다.
- 이 규칙대로 샀을 때의 수익률은 검증하지 않았습니다.
- 투자 권유가 아닙니다. [꼭 읽어 주세요](DISCLAIMER.md).

## 만든 사람

이바름. 쓰레드 [@eebarum](https://www.threads.net/@eebarum)

[MIT 라이선스](LICENSE)로 공개합니다. 고칠 점은 Issues에 남겨 주세요.
