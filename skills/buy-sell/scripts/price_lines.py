#!/usr/bin/env python3
"""매수·매도 가격선. 자료를 내려받지 않고 계산만 한다.

P/TBV:  price_lines.py ptbv tbv.json monthly.json --price 50000
  tbv.json     [{"fy":2016,"end":"2016-12-31","tbvps":100,"dps":3,"shares":1000}, ...]
               tbvps·dps·shares는 지금 주식 수 기준(액면분할·무상증자 반영). shares는 선택.
               최근 분기는 {"end":"2026-09-30","tbvps":120,"quarter":true}처럼 fy 없이 넣는다.
               분기 값은 배수와 가격에만 쓰고 연간 성장률에는 쓰지 않는다.
  monthly.json [["2017-04-30", 120.5], ...]  월말 종가
역DCF: price_lines.py dcf --c0 1000 --growth 0.08 --roic 0.25 --price 20000 --r 0.12
               [--per-high 25 --norm-eps 1100]
"""
import argparse, datetime as dt, json, statistics as st

LAG, LAG_Q = 90, 46  # 결산 뒤 사업보고서·분기보고서가 공개될 때까지로 보는 날 수


def gmean(xs):
    p = 1.0
    for x in xs:
        p *= 1 + x
    return p ** (1 / len(xs)) - 1 if p > 0 else None


def zone(price, buy, sell):
    for k in (2, 1, 0):
        if price <= buy[k]:
            return f"매수 {k+1}차 구간"
    if sell:
        for k in (2, 1, 0):
            if price >= sell[k]:
                return f"매도 {k+1}차 구간"
    return "중간"


def ptbv(tbv, monthly, price):
    every = [x for x in tbv if x.get("tbvps") is not None]
    tbv = sorted((x for x in every if not x.get("quarter")), key=lambda x: x["fy"])
    avail = lambda x: dt.date.fromisoformat(x["end"]) + dt.timedelta(days=LAG_Q if x.get("quarter") else LAG)
    every.sort(key=lambda x: x["end"])
    if not tbv or every[-1]["tbvps"] <= 0:
        return {"error": "최근 주당 TBV가 0 이하라 P/TBV를 쓸 수 없음"}
    # 배당 포함 성장률: 자사주는 주당 TBV에 이미 들어 있으므로 더하지 않는다
    g = {}
    for a, b in zip(tbv, tbv[1:]):
        if b["fy"] == a["fy"] + 1 and a["tbvps"] > 0 and b["tbvps"] > 0:
            g[b["fy"]] = (b["tbvps"] + (b.get("dps") or 0)) / a["tbvps"] - 1

    def grow(fy, n, need):
        xs = []
        while fy in g and len(xs) < n:
            xs.append(g[fy]); fy -= 1
        return (gmean(xs), len(xs)) if len(xs) >= need else (None, len(xs))

    last = tbv[-1]
    ratios, adj = [], []
    for d, c in monthly[-120:]:
        d = dt.date.fromisoformat(d)
        cur = [x for x in every if avail(x) <= d]
        known = [x for x in tbv if avail(x) <= d]
        if not known or cur[-1]["tbvps"] <= 0:
            continue
        ratio = c / cur[-1]["tbvps"]
        ratios.append(ratio)
        g5, _ = grow(known[-1]["fy"], 5, 5)
        if g5 is not None and g5 > 0.02:
            adj.append(ratio / (g5 * 100))
    if len(ratios) < 12:
        return {"error": "월별 자료가 12개월 미만이라 밴드 계산 불가"}
    lo, hi, med = min(ratios), max(ratios), st.median(ratios)
    t = every[-1]["tbvps"]
    buy = [lo * k * t for k in (1.1, 1.0, 0.9)]
    sell = [hi * k * t for k in (0.9, 1.0, 1.1)]
    g10, n10 = grow(last["fy"], 10, 5)
    g5, _ = grow(last["fy"], 5, 5)
    now_g = min((g10 + g5) / 2, g10) if g10 is not None and g5 is not None else None
    out = {"mode": "P/TBV", "tbvps": t, "tbvps_asof": every[-1]["end"], "now_x": price / t, "band_x": {"min": lo, "median": med, "max": hi},
           "months": len(ratios), "cheaper_months": sum(x < price / t for x in ratios) / len(ratios),
           "growth": {"long": g10, "long_years": n10, "5y": g5, "used": now_g},
           "buy": buy, "sell": sell, "buy_line": buy[0], "sell_line": sell[0], "adjusted": False, "notes": []}
    if now_g is not None and now_g > 0.02 and len(adj) >= 12:
        G = now_g * 100
        out["buy_line"] = min(max(min(adj) * G, lo * 0.9), med) * t      # 아래는 3차, 위는 중앙값에서 멈춤
        out["sell_line"] = max(hi * 0.9, min(max(adj) * G, hi * 1.1)) * t  # 매도선은 올리기만
        out["adjusted"] = True
    else:
        out["notes"].append("성장 반영 안 함(기록 부족 또는 성장률 2% 이하): 1차 선 사용")
    s0 = next((x.get("shares") for x in tbv if x["fy"] == last["fy"] - 5), None)
    if s0 and last.get("shares"):
        sc = (last["shares"] / s0) ** 0.2 - 1
        out["share_cagr_5y"] = sc
        if sc < -0.03 and out["buy_line"] < buy[0]:
            out["buy_line"] = buy[0]
            out["notes"].append("자사주 보정: 매수선을 1차로 유지")
    return finish(out, price)


def value(c0, g, roic, r=0.12, gT=0.03):
    """10년 동안 같은 속도 g, 이후 영구 gT. 성장에 드는 재투자(g/ROIC)를 뺀다."""
    if c0 <= 0 or roic <= 0 or r <= gT:
        raise ValueError("C0>0, ROIC>0, r>영구성장률이어야 합니다")
    if max(g, gT) >= roic:
        raise ValueError("성장률이 ROIC 이상이면 재투자가 이익보다 커서 계산할 수 없음")
    c, tot = c0, 0.0
    for t in range(1, 11):
        c *= 1 + g
        tot += c * (1 - max(g, 0) / roic) / (1 + r) ** t
    return tot + c * (1 + gT) * (1 - gT / roic) / (r - gT) / (1 + r) ** 10


def implied_growth(c0, price, roic, r=0.12, gT=0.03):
    """지금 가격이 요구하는 성장률. ROIC가 낮으면 성장이 가치를 늘리지 못해 답이 없을 수 있다."""
    lo, hi = -0.3, min(0.6, roic - 1e-4)
    grid = [lo + (hi - lo) * i / 400 for i in range(401)]
    prev = value(c0, grid[0], roic, r, gT)
    if price < prev:
        return None
    for a, b in zip(grid, grid[1:]):
        v = value(c0, b, roic, r, gT)
        if prev <= price <= v:
            for _ in range(60):
                m = (a + b) / 2
                a, b = (m, b) if value(c0, m, roic, r, gT) < price else (a, m)
            return m
        prev = v
    return None


def dcf(c0, growth, roic, price, r=0.12, gT=0.03, per_high=None, norm_eps=None):
    if c0 <= 0:
        return {"error": "주주이익이 0 이하라 계산 불가"}
    try:
        buy = [value(c0, max(growth - d, 0), roic, r, gT) for d in (0, 0.05, 0.10)]
    except ValueError as e:
        return {"error": str(e)}
    notes = []
    if roic <= r:
        notes.append("ROIC가 요구수익률 이하: 성장할수록 가치가 줄어드는 회사라 역DCF가 맞는지 다시 확인")
        buy = sorted(buy, reverse=True)
    sell = [per_high * norm_eps * k for k in (0.9, 1.0, 1.1)] if per_high and norm_eps else None
    if sell and sell[0] <= buy[0]:
        notes.append("매도 1차가 매수 1차보다 낮음: 입력값과 잣대를 다시 확인")
    ig = implied_growth(c0, price, roic, r, gT)
    if ig is None:
        notes.append("지금 가격을 설명하는 성장률을 계산 범위 안에서 찾지 못함")
    return finish({"mode": "역DCF", "required_return": r, "buy": buy, "sell": sell, "buy_line": buy[0],
                   "sell_line": sell[0] if sell else None, "implied_growth": ig,
                   "record_growth": growth, "notes": notes}, price)


def finish(o, price):
    o["price"] = price
    o["zone"] = zone(price, o["buy"], o["sell"])
    o["buy_ok"] = price <= o["buy_line"]
    o["sell_ok"] = bool(o["sell_line"]) and price >= o["sell_line"]
    o["gap_buy"] = o["buy_line"] / price - 1
    o["gap_sell"] = o["sell_line"] / price - 1 if o["sell_line"] else None
    return o


def self_test():
    # 성장 0이면 C0/r 꼴이 되는지 (gT=0)
    assert abs(value(1, 0, 1, .12, 0) - 1 / .12) < 1e-9
    for g in (0, .05, .12):
        assert abs(implied_growth(10, value(10, g, .3), .3) - g) < 1e-6
    assert "error" in dcf(10, .3, .2, 100) and "error" in dcf(-1, .1, .2, 100)
    d = dcf(10, .1, .3, 50, per_high=30, norm_eps=11)
    assert d["buy"][0] > d["buy"][1] > d["buy"][2] and d["buy_ok"] and d["zone"] == "매수 3차 구간"
    # 해마다 10% 크고 배수가 1~2배를 오가는 회사: 성장 반영선이 기존 1차 안쪽에 있어야 한다
    tb = [{"fy": 2005 + i, "end": f"{2005+i}-12-31", "tbvps": 100 * 1.1 ** i, "dps": 0, "shares": 100} for i in range(20)]
    mo = []
    for k in range(120):
        y, m = 2015 + (k + 3) // 12, (k + 3) % 12 + 1
        fy = y - 1 if m >= 4 else y - 2
        mo.append([f"{y}-{m:02d}-28", 100 * 1.1 ** (fy - 2005) * (1 + (k % 11) / 10)])
    p = ptbv(tb, mo, 1000)
    assert abs(p["growth"]["used"] - .1) < 1e-9 and p["adjusted"]
    assert p["buy"][2] - 1e-6 <= p["buy_line"] <= p["band_x"]["median"] * p["tbvps"] + 1e-6
    assert p["sell"][0] - 1e-6 <= p["sell_line"] <= p["sell"][2] + 1e-6
    q = ptbv(tb + [{"end": "2025-03-31", "tbvps": tb[-1]["tbvps"] * 2, "quarter": True}], mo, 1000)
    assert q["tbvps"] == 2 * p["tbvps"] and q["growth"] == p["growth"]
    tb2 = [dict(x, shares=100 * .95 ** i) for i, x in enumerate(tb)]
    assert ptbv(tb2, mo, 1000)["buy_line"] >= p["buy"][0] - 1e-6
    return "tests pass"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("ptbv"); a.add_argument("tbv"); a.add_argument("monthly"); a.add_argument("--price", type=float, required=True)
    b = sp.add_parser("dcf")
    for k in ("c0", "growth", "roic", "price"):
        b.add_argument("--" + k, type=float, required=True)
    b.add_argument("--r", type=float, default=0.12); b.add_argument("--terminal", type=float, default=0.03)
    b.add_argument("--per-high", type=float); b.add_argument("--norm-eps", type=float)
    sp.add_parser("self-test")
    x = ap.parse_args()
    if x.cmd == "self-test":
        print(self_test())
    else:
        o = ptbv(json.load(open(x.tbv)), json.load(open(x.monthly)), x.price) if x.cmd == "ptbv" else \
            dcf(x.c0, x.growth, x.roic, x.price, x.r, x.terminal, x.per_high, x.norm_eps)
        print(json.dumps(o, ensure_ascii=False, indent=2))
