#!/usr/bin/env python3
"""주당 주주이익 역DCF. 자료를 내려받지 않고 계산만 한다.

reverse_dcf.py --c0 1000 --price 20000 --roic 0.25 [--r 0.12] [--terminal 0.03]
모형은 buy-sell의 매수선과 같다: 10년 동안 같은 속도 g, 그 뒤 영원히 terminal(기본 3%).
크려면 돈을 다시 넣어야 하므로 해마다 g/ROIC만큼 뺀다. terminal 0% 결과를 참고로 함께 낸다.
"""
import argparse, json

GROWTH_SCENARIOS = (0, 0.05, 0.10, 0.15)


def pv(c0, r, g, roic, terminal=0.03):
    if c0 <= 0 or roic <= 0 or r <= terminal or g <= -1:
        raise ValueError("C0>0, ROIC>0, r>영구성장률이어야 합니다")
    if max(g, terminal) >= roic:
        raise ValueError("성장률이 ROIC 이상이면 재투자가 이익보다 커서 계산할 수 없음")
    c, explicit = c0, 0.0
    for t in range(1, 11):
        c *= 1 + g
        explicit += c * (1 - max(g, 0) / roic) / (1 + r) ** t
    last = c * (1 + terminal) * (1 - terminal / roic) / (r - terminal) / (1 + r) ** 10
    return {"price": explicit + last, "terminal_share": last / (explicit + last)}


def required_growth(c0, price, r, roic, terminal=0.03):
    """지금 가격이 맞으려면 10년 동안 해마다 커야 하는 속도."""
    lo, hi = -0.3, min(0.6, roic - 1e-4)
    grid = [lo + (hi - lo) * i / 400 for i in range(401)]
    prev = pv(c0, r, lo, roic, terminal)["price"]
    if price < prev:
        return {"status": "범위 아래"}
    for a, b in zip(grid, grid[1:]):
        v = pv(c0, r, b, roic, terminal)["price"]
        if prev <= price <= v:
            for _ in range(60):
                m = (a + b) / 2
                a, b = (m, b) if pv(c0, r, m, roic, terminal)["price"] < price else (a, m)
            return {"status": "ok", "growth_10yr": m}
        prev = v
    return {"status": "범위 위: 이 ROIC로는 설명할 수 없는 가격"}


def analyze(c0, price, roic, r=0.12, terminal=0.03):
    rates = [x for x in (r - 0.02, r, r + 0.02) if x > terminal]
    out = {"C0": c0, "market_price": price, "roic": roic, "terminal_growth": terminal,
           "required_growth": {f"{x:.1%}": required_growth(c0, price, x, roic, terminal) for x in rates},
           "price_scenarios": {}}
    if terminal:
        out["required_growth_if_terminal_0%"] = required_growth(c0, price, r, roic, 0)
    for g in GROWTH_SCENARIOS:
        out["price_scenarios"][f"{g:.0%}"] = {f"{x:.1%}": pv(c0, x, g, roic, terminal) for x in rates} if g < roic else "ROIC보다 빨라 계산 안 함"
    return out


def self_test():
    assert abs(pv(1, .12, 0, 1, 0)["price"] - 1 / .12) < 1e-9
    for r in (.10, .12, .14):
        for g in (0, .08, .15):
            x = required_growth(2, pv(2, r, g, .3)["price"], r, .3)
            assert x["status"] == "ok" and abs(x["growth_10yr"] - g) < 1e-6
    assert analyze(1, 15, .25)["required_growth_if_terminal_0%"]["growth_10yr"] > analyze(1, 15, .25)["required_growth"]["12.0%"]["growth_10yr"]
    return "tests pass"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("c0", "price", "roic"):
        ap.add_argument("--" + k, type=float)
    ap.add_argument("--r", type=float, default=0.12)
    ap.add_argument("--terminal", type=float, default=0.03)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        print(self_test())
    elif None in (a.c0, a.price, a.roic):
        ap.error("--c0, --price, --roic이 필요합니다")
    else:
        try:
            print(json.dumps(analyze(a.c0, a.price, a.roic, a.r, a.terminal), ensure_ascii=False, indent=2))
        except ValueError as e:
            print(json.dumps({"error": str(e)}, ensure_ascii=False))
