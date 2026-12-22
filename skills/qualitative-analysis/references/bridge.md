# 정성→정량 연동 형식 rc-analysis-bridge/v1
다른 스킬이 함께 활성화되어 정량이 검증될 때만 아래 가설을 검증. 연결/사업부·기간·법인·회계정의를 맞추고, 강점 하나에 맞는 핵심 지표 1~3개 우선.
가설 검증표: `가설 ID | 정성 증거 | 반증 | 정량 지표/기간/산식 | 실제 값 | 부합/불일치/불충분 | 누락`.
정량 자료가 없이 인과관계·재투자 수익률을 창작하지 않는다. 공유한 수치는 정량 스킬 정의에 종속. 특히 기존 ROE/ROIC/ROIIC/OE/P/TBV/역DCF 산식을 정성 논리에 맞춰 수정하지 않는다.
```yaml
schema: rc-analysis-bridge/v1
company: ""
ticker: ""
as_of: ""
scope: "consolidated or segment"
hypotheses:
  - id: "H1"
    claim: ""
    support:
      - source: ""
        published: ""
        observation_period: ""
    counterevidence: []
    quantitative_checks:
      - metric: ""
        desired_period: ""
        calculation: ""
    missing_data: []
```
