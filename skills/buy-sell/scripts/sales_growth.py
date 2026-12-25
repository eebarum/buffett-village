#!/usr/bin/env python3
"""아직 꾸준히 벌지 못하는 회사를 매출로 본다. 자료를 내려받지 않고 계산만 한다. 매수선은 만들지 않는다.

  sales_growth.py sales.json [--r 0.12] [--terminal 0.03] [--tax 0.25] [--out result.json]
  sales_growth.py self-test

묻는 것 하나: 지금 주가가 맞으려면 매출이 10년 동안 해마다 몇 % 커야 하나.
sales.json (돈은 모두 같은 단위, 예: 백만 달러)
{"financial":false, "price_setter":"company",   값을 누가 정하나: company(회사) · market(시장)
 "net_income":[[2016,-50],...],                 연간 지배주주 순이익. 최근 10년, 없으면 있는 만큼
 "revenue":[[2016,35],...],                     연간 매출
 "revenue_ttm":882, "op_income_ttm":-244,       최근 12개월 매출과 영업이익
 "revenue_prev_ttm":555,                        1년 전 같은 때의 12개월 매출
 "price":56.44, "shares":684.4,                 주식 수에는 보통주로 바뀔 우선주·전환사채·옵션까지 넣는다
 "cash":4704, "debt":17,                        현금과 바로 팔 수 있는 채권, 이자 내는 빚(운용리스 제외)
 "debt_due":0,                                  그 빚 가운데 1년 안에 갚아야 하거나 채권자가 갚으라고 할 수 있는 것. 버틸 기간에만 쓴다
                                                전환사채는 빚과 주식 중 한쪽에만 넣는다. 전환가격이 지금 주가보다 높으면 빚
                                                (장부금액 + 딸린 파생부채), 낮으면 주식 수. 옵션도 행사가격이 주가보다 낮은 것만 센다
 "cash_flow_ttm":-326,                          영업현금흐름 − 설비·무형자산 취득 − 리스원금
 "share_counts":[[2022,466],[2025,531]],        기본 가중평균 주식 수(액면분할 보정). 희석 주식 수는 흑자가 되는 해에
                                                갑자기 늘어 보이므로 쓰지 않는다. 참고로만 보여 준다
 "industry":{"name":"우주·방산","name_en":"Aerospace/Defense","margin":0.0865,"sales_to_capital":2.74}}  업종 영업이익률(세금 전), 넣은 돈 1원당 매출

셈: 매출은 10년 동안 같은 속도 g, 그 뒤 영원히 terminal. 이익률은 지금에서 10년째 이익률까지 곧게 바뀐다.
해마다 남는 돈 = 매출 × 이익률 × (1−세율, 적자면 세금 0) − 늘어난 매출 ÷ 넣은 돈 1원당 매출.
시가총액 = 현금 − 빚 + 남는 돈을 r로 깎아 더한 값. 새 주식을 찍어 메울 적자도 여기서 이미 빠진다."""
import argparse, json, sys

G_LO, G_HI, STEPS = -0.30, 1.50, 900
MIN_YEARS = 5


def route(d):
    """어떤 방법으로 볼지. 위에서부터 먼저 걸리는 것을 쓴다."""
    if d.get("financial"):
        return "P/TBV", "금융사는 적자여도 회사 재산으로 본다"
    if d.get("price_setter") not in ("company", "market"):
        raise ValueError("price_setter는 company(회사가 값을 정함) 또는 market(시장이 정함)")
    if d["price_setter"] == "market":
        return "P/TBV", "시장이 값을 정하는 회사는 적자여도 회사 재산으로 본다"
    ni = sorted(d["net_income"])[-10:]
    if not ni:
        raise ValueError("net_income이 비어 있음")
    good = sum(v > 0 for _y, v in ni)
    if good >= MIN_YEARS:
        return "역DCF", f"최근 {len(ni)}년 중 {good}년이 흑자라 지금 방식 그대로 본다"
    if good == len(ni):
        return "역DCF", f"기록이 {len(ni)}년뿐이지만 적자가 없어 지금 방식으로 보고 '기록 짧음'을 적는다"
    if d["revenue_ttm"] <= d["revenue_prev_ttm"]:
        return "잴 수 없음", f"흑자였던 해가 {good}년뿐인데 매출도 줄고 있다"
    return "매출", f"최근 {len(ni)}년 중 흑자가 {good}년뿐이라 매출로 본다"


def worth(d, g, margin, r, gT, tax):
    """매출이 g로 크고 10년째 영업이익률이 margin일 때의 시가총액."""
    s, m0, sc = d["revenue_ttm"], d["op_income_ttm"] / d["revenue_ttm"], d["industry"]["sales_to_capital"]
    after = lambda x: x * (1 - tax) if x > 0 else x
    tot = d["cash"] - d["debt"]
    for t in range(1, 11):
        new = s * (1 + g)
        tot += (new * after(m0 + (margin - m0) * t / 10) - max(new - s, 0) / sc) / (1 + r) ** t
        s = new
    last = s * (1 + gT) * after(margin) - s * gT / sc
    return tot + last / (r - gT) / (1 + r) ** 10


def need(d, cap, margin, r, gT, tax):
    """시가총액 cap이 맞으려면 필요한 매출 성장률. (성장률, 까닭)을 돌려준다."""
    f = lambda g: worth(d, g, margin, r, gT, tax)
    xs = [G_LO + (G_HI - G_LO) * i / STEPS for i in range(STEPS + 1)]
    vs = [f(x) for x in xs]
    # 매출이 클수록 값이 커지는 구간에서만 답을 찾는다. 답이 둘이면 낮은 성장률은 '작아져야 이득'인 가짜 답이다
    low = min(range(len(vs)), key=vs.__getitem__)
    if cap <= vs[low]:
        return None, "below"
    for k in range(low, STEPS):
        if vs[k] <= cap <= vs[k + 1]:
            a, b = xs[k], xs[k + 1]
            for _ in range(60):
                m = (a + b) / 2
                a, b = (m, b) if f(m) < cap else (a, m)
            return m, "ok"
    return None, "above"


def margins(d):
    """10년째 영업이익률 세 가지. 하나로 단정하지 않는다."""
    ind, now = d["industry"]["margin"], d["op_income_ttm"] / d["revenue_ttm"]
    if ind <= 0:
        raise ValueError("업종 영업이익률이 0 이하라 쓸 수 없음. 전체 시장 값이나 비교 회사 값을 쓰고 밝힌다")
    if now > ind:
        return [("업종 평균으로 내려감", ind), ("그 중간", (ind + now) / 2), ("지금 이익률 그대로", now)]
    return [("업종 평균의 절반", ind / 2), ("업종 평균", ind), ("업종 평균의 1.5배", ind * 1.5)]


def cagr(rows, n):
    p = dict((int(y), v) for y, v in rows)
    y = max(p)
    a = p.get(y - n)
    return (p[y] / a) ** (1 / n) - 1 if a and a > 0 and p[y] > 0 else None


def analyze(d, r=0.12, gT=0.03, tax=0.25):
    if r <= gT:
        raise ValueError("r은 영구성장률보다 커야 함")
    if d["revenue_ttm"] <= 0:
        return {"route": "잴 수 없음", "why": "매출이 아직 없다"}
    way, why = route(d)
    out = {"route": way, "why": why}
    if way != "매출":
        return out
    cap = d["price"] * d["shares"]
    out.update(mode="매출", required_return=r, terminal=gT, tax=tax, price=d["price"], mcap=cap, buy_line=None, sell_line=None,
               margin_now=d["op_income_ttm"] / d["revenue_ttm"], rows=[])
    for name, m in margins(d):
        g, st = need(d, cap, m, r, gT, tax)
        out["rows"].append({"name": name, "margin": m, "growth": g, "status": st,
                            "times": (1 + g) ** 10 if g is not None else None, "sales10": d["revenue_ttm"] * (1 + g) ** 10 if g is not None else None})
    ys = sorted(int(y) for y, _v in d["revenue"])
    out["record"] = {"1y": d["revenue_ttm"] / d["revenue_prev_ttm"] - 1, "3y": cagr(d["revenue"], 3), "5y": cagr(d["revenue"], 5), "last_year": ys[-1]}
    cf = d.get("cash_flow_ttm")
    due = d.get("debt_due") or 0
    if due > d["debt"]:
        raise ValueError("debt_due가 debt보다 크다")
    out["runway"] = None if cf is None else {"burn": -cf if cf < 0 else 0, "years": d["cash"] / -cf if cf < 0 else None, "debt_due": due,
                                             "years_after_debt": max(0, d["cash"] - due) / -cf if cf < 0 and due else None}
    sh = sorted(d.get("share_counts") or [])
    if len(sh) > 1:
        n = sh[-1][0] - sh[0][0]
        out["share_growth"] = {"from": sh[0][0], "to": sh[-1][0], "yearly": (sh[-1][1] / sh[0][1]) ** (1 / n) - 1}
    return out


def self_test():
    B = dict(financial=False, price_setter="company", net_income=[[2021, -5], [2022, -4], [2023, -3], [2024, -2], [2025, 1]],
             revenue=[[2020, 30], [2022, 50], [2025, 100]], revenue_ttm=100, revenue_prev_ttm=80, op_income_ttm=-10, price=10, shares=100, cash=50, debt=10,
             cash_flow_ttm=-20, share_counts=[[2020, 80], [2025, 100]], industry=dict(name="x", margin=.2, sales_to_capital=2))
    # 1. 답을 다시 넣으면 원래 시가총액이 나온다
    n = 0
    for r in (.10, .12, .14):
        for m in (.05, .1, .2, .3):
            for cap in (300, 1000, 5000, 50000):
                g, st = need(B, cap, m, r, .03, .25)
                if st == "ok":
                    n += 1
                    assert abs(worth(B, g, m, r, .03, .25) / cap - 1) < 1e-6
    assert n > 30
    # 2. 손으로 풀리는 경우: 성장 0, 이익률이 그대로, 세금 0이면 이익 ÷ r
    Z = {**B, "op_income_ttm": 20, "cash": 0, "debt": 0}
    assert abs(worth(Z, 0, .2, .1, 0, 0) - 200) < 1e-9
    # 3. 방향: 주가가 비쌀수록, 바라는 수익률이 높을수록, 이익률이 낮을수록 더 커야 한다. 현금이 많으면 덜 커도 된다
    q = lambda cap=2000, m=.2, r=.12, **k: need({**B, **k}, cap, m, r, .03, .25)[0]
    assert q(3000) > q(2000) and q(r=.14) > q(r=.12) and q(m=.1) > q(m=.2) and q(cash=500) < q()
    # 4. 갈림길
    R = lambda **k: route({**B, **k})[0]
    many = [[2015 + k, 1 if k < 8 else -9] for k in range(10)]
    assert R() == "매출" and R(financial=True) == "P/TBV" and R(price_setter="market") == "P/TBV" and R(net_income=many) == "역DCF"
    assert R(revenue_prev_ttm=120) == "잴 수 없음" and R(net_income=[[2024, 1], [2025, 2]]) == "역DCF"
    assert R(net_income=[[2010 + k, 5] for k in range(6)] + [[2016 + k, -1] for k in range(10)]) == "매출"   # 10년보다 옛날 흑자는 세지 않는다
    try:
        R(price_setter=None); raise SystemExit("price_setter 없이 넘어감")
    except ValueError:
        pass
    # 5. 매수선은 절대 나오지 않는다. 설명할 수 없는 가격은 숫자를 지어내지 않는다
    o = analyze(B)
    assert o["buy_line"] is None and "buy" not in o and [x["margin"] for x in o["rows"]] == [.1, .2, .2 * 1.5]
    assert abs(o["runway"]["years"] - 2.5) < 1e-9 and abs(o["record"]["1y"] - .25) < 1e-9
    assert o["runway"]["years_after_debt"] is None and abs(analyze({**B, "debt_due": 10})["runway"]["years_after_debt"] - 2) < 1e-9
    assert analyze({**B, "debt": 90, "debt_due": 90})["runway"]["years_after_debt"] == 0
    assert need(B, 1e12, .2, .12, .03, .25) == (None, "above") and need({**B, "cash": 1e6}, 10, .2, .12, .03, .25)[1] == "below"
    hi = analyze({**B, "op_income_ttm": 40})["rows"]
    assert [round(x["margin"], 3) for x in hi] == [.2, .3, .4] and hi[0]["growth"] > hi[2]["growth"]
    return "tests pass"


if __name__ == "__main__":
    if sys.argv[1:2] == ["self-test"]:
        print(self_test()); raise SystemExit
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json"); ap.add_argument("--out")
    for k, v in (("r", .12), ("terminal", .03), ("tax", .25)):
        ap.add_argument("--" + k, type=float, default=v)
    a = ap.parse_args()
    try:
        o = analyze(json.load(open(a.json, encoding="utf-8")), a.r, a.terminal, a.tax)
    except ValueError as e:
        raise SystemExit("계산하지 않음: " + str(e))
    if a.out:
        json.dump(o, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
    print(json.dumps(o, ensure_ascii=False, indent=1))
