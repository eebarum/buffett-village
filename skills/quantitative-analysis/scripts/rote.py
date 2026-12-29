#!/usr/bin/env python3
"""순유형자산 수익률(ROTE). P/TBV로 보는 회사에만 쓴다. 자료를 내려받지 않고 계산만 한다.
  python3 rote.py rote_in.json --out rote.json
  python3 rote.py --self-test

rote_in.json: 오래된 해부터 [{"fy":2015,"ni":383,"equity":1239,"intangibles":41}, ...]
  ni 지배주주 순이익, equity 연말 지배주주 자본, intangibles 영업권+무형자산(은행은 신종자본증권도 더한다). 단위는 모두 같게.
  첫 해는 다음 해의 평균을 내는 데만 쓴다. 10년을 재려면 11개 연말이 필요하다.
  최근 12개월은 끝에 {"ttm":true,"end":"2026-09-30","ni":1047,"equity":3435,"intangibles":41,"equity0":3967,"intangibles0":41}.
  equity0, intangibles0은 1년 전 같은 분기 말 값이다. 사업보고서가 가장 최신이면 이 줄을 뺀다.
ROTE = 순이익 ÷ (연초와 연말 순유형자산의 평균). 순유형자산 = 자본 − 영업권 − 무형자산.
mid는 최근 10년의 가운데 값이다. 5년이 안 되면 null. 지금 가격에 사면 몇 %인지는 카드와 보고서가 lines.json의 지금 배수로 나눠 보여 준다.
이 숫자로 매수선을 긋거나 싸다·비싸다를 판정하지 않는다."""
import argparse, json, statistics as st


def analyze(rows):
    tb = lambda x, k="": x["equity" + k] - (x.get("intangibles" + k) or 0)
    yr = {x["fy"]: x for x in rows if not x.get("ttm")}
    out, notes = [], []
    for y in sorted(yr):
        if y - 1 not in yr or yr[y].get("ni") is None:
            continue
        a, b = tb(yr[y - 1]), tb(yr[y])
        if a <= 0 or b <= 0:
            notes.append(f"{y}년은 순유형자산이 0 이하라 뺌")
            continue
        out.append([y, yr[y]["ni"] / ((a + b) / 2)])
    out = out[-10:]
    last, asof = (out[-1][1], str(out[-1][0])) if out else (None, None)
    for x in rows:
        if x.get("ttm"):
            a, b = tb(x, "0"), tb(x)
            if a > 0 and b > 0:
                last, asof = x["ni"] / ((a + b) / 2), x["end"]
            else:
                last = asof = None
                notes.append("최근 순유형자산이 0 이하라 최근 1년 값을 낼 수 없음")
    if last is None:
        return {"error": "순유형자산 수익률을 계산할 자료가 모자람", "notes": notes}
    if len(out) < 5:
        notes.append("기록이 5년 미만이라 가운데 값을 내지 않음")
    return {"rows": out, "years": len(out), "mid": st.median(v for _y, v in out) if len(out) >= 5 else None, "last": last, "asof": asof, "notes": notes}


def self_test():
    r = [{"fy": 2014 + i, "ni": n, "equity": 110, "intangibles": 10} for i, n in enumerate((9, 10, 10, 10, 10, 10, 20, 30, 40, 12, 14, 16))]
    x = analyze(r)
    assert x["years"] == 10 and abs(x["mid"] - .13) < 1e-9 and abs(x["last"] - .16) < 1e-9 and x["asof"] == "2025"
    y = analyze(r + [{"ttm": True, "end": "2026-09-30", "ni": 5, "equity": 60, "intangibles": 10, "equity0": 160, "intangibles0": 10}])
    assert abs(y["last"] - .05) < 1e-9 and y["asof"] == "2026-09-30" and y["mid"] == x["mid"]
    assert analyze(r[:4])["mid"] is None and analyze(r[:1]).get("error")
    assert analyze([{**q, "intangibles": 200} if q["fy"] == 2020 else q for q in r])["years"] == 9
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("json", nargs="?"); p.add_argument("--out"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        self_test()
    elif not a.json:
        p.error("rote_in.json이 필요하다")
    else:
        o = analyze(json.load(open(a.json, encoding="utf-8")))
        s = json.dumps(o, ensure_ascii=False, indent=1)
        if a.out:
            open(a.out, "w", encoding="utf-8").write(s)
        print(s)
