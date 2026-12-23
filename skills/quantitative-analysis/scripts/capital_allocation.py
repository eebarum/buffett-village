#!/usr/bin/env python3
"""왜 싼가 관문: 1달러 테스트와 증분 ROE.

입력 JSON (금액 단위는 모두 같게, 오래된 해부터 빠짐없이):
{"mcap_start": 1000, "mcap_end": 1500,
 "years": [{"fy":2020,"net_income":100,"dividends":20,"net_buyback":0}, ...]}
첫 해(Y0)는 기준 해다. 유보이익은 그다음 해부터 더한다.
mcap_start는 Y0 말, mcap_end는 마지막 해 말 시가총액.
사용: python3 capital_allocation.py input.json --r 0.12
"""
import argparse, json, sys


def analyze(d, r=0.12):
    ys = d["years"]
    fy = [y["fy"] for y in ys]
    if len(ys) < 4 or fy != list(range(fy[0], fy[0] + len(fy))):
        raise ValueError("기준 해를 포함해 연속된 4개 연도 이상이 필요합니다.")
    ni = [y["net_income"] for y in ys]
    kept = sum(y["net_income"] - y["dividends"] - y["net_buyback"] for y in ys[1:])
    earned = sum(abs(x) for x in ni[1:])
    out = {"period": f"{fy[0]}-{fy[-1]}", "required_return": r, "retained": kept}
    # 유보이익이 번 돈의 10%도 안 되면 분모가 작아 비율이 튄다
    if kept <= 0 or kept < 0.1 * earned:
        out.update(verdict="해석 불가", reason="유보이익이 0 이하이거나 아주 작음")
        return out
    dollar = (d["mcap_end"] - d["mcap_start"]) / kept
    raw = (ni[-1] - ni[0]) / kept
    out.update(dollar_test=dollar, incremental_roe=raw)
    if len(ys) >= 6:  # 양 끝 3년 평균 (서로 겹치지 않을 때만)
        out["incremental_roe_3y_avg"] = (sum(ni[-3:]) - sum(ni[:3])) / 3 / kept
    n = 3 if len(ys) >= 6 else 1
    out["keep"] = {"from": fy[0], "to": fy[-1], "kept": kept, "mcap": [d["mcap_start"], d["mcap_end"]], "ni": [sum(ni[:n]) / n, sum(ni[-n:]) / n]}  # report.json의 judge.keep에 그대로 넣는다
    use = out.get("incremental_roe_3y_avg", raw)
    a, b = dollar >= 1, use >= r
    out["dollar_pass"], out["roe_pass"] = a, b
    out["verdict"] = {(True, True): "양호", (False, True): "일시적 부침 후보",
                      (True, False): "새 투자 수익 둔화", (False, False): "밸류트랩 후보"}[(a, b)]
    out["unstable"] = (raw >= r) != b  # 3년 평균 전후로 판정이 갈리면 True
    return out


def self_test():
    def mk(ni, m0, m1, div=0):
        return {"mcap_start": m0, "mcap_end": m1, "years": [
            {"fy": 2015 + i, "net_income": x, "dividends": div, "net_buyback": 0} for i, x in enumerate(ni)]}
    up = [100, 100, 100, 200, 200, 200]
    x = analyze(mk(up, 1000, 2000))
    assert x["retained"] == 800 and x["dollar_test"] == 1.25 and x["incremental_roe_3y_avg"] == .125
    assert x["verdict"] == "양호"
    assert analyze(mk(up, 1000, 1100))["verdict"] == "일시적 부침 후보"
    assert analyze(mk([100] * 6, 1000, 1100))["verdict"] == "밸류트랩 후보"
    assert analyze(mk([100] * 6, 1000, 2000))["verdict"] == "새 투자 수익 둔화"
    assert analyze(mk([100] * 6, 1000, 2000, 100))["verdict"] == "해석 불가"
    return "tests pass"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?")
    ap.add_argument("--r", type=float, default=0.12, help="요구수익률")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        print(self_test())
    elif not a.input:
        ap.error("입력 JSON이 필요합니다")
    else:
        print(json.dumps(analyze(json.load(open(a.input, encoding="utf-8")), a.r), ensure_ascii=False, indent=2))
