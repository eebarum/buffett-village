#!/usr/bin/env python3
"""매수·매도 가격선. 자료를 내려받지 않고 계산만 한다.

P/TBV:  price_lines.py ptbv tbv.json monthly.json --price 50000 [--cyclical]
  --cyclical   업황을 타는 회사. 성장률의 시작과 끝을 3년 평균으로 잡아 호황 한 해에 덜 흔들리게 한다.
  tbv.json     [{"fy":2016,"end":"2016-12-31","tbvps":100,"dps":3,"shares":1000}, ...]
               tbvps·dps·shares는 지금 주식 수 기준(액면분할·무상증자 반영). shares는 선택.
               분기 값은 {"end":"2026-09-30","tbvps":120,"dps":4,"quarter":true}처럼 fy 없이 넣는다.
               지난 해들의 같은 분기 값도 넣으면(dps는 그 직전 12개월 배당) 성장률을 최근 12개월 기준으로
               잰다. 지난 해 분기 값은 성장률에만 쓰고 과거 배수에는 쓰지 않는다. 같은 분기 기록이 모자라면 연말 기록으로 재고 notes에 밝힌다.
  monthly.json [["2017-04-30", 120.5], ...]  월말 종가
역DCF: price_lines.py dcf --c0 1000 --growth 0.08 --roic 0.25 --price 20000 --r 0.12
               [--per-high 25 --norm-eps 1100]
꺾임:   price_lines.py turn speed.json [--quarterly]
  speed.json   [["2026-01", 7.1], ...]  제품 가격 등 속도 지표의 상승률(%). 월 지표는 전월 대비, 분기 지표는 전년 같은 분기 대비.
  확정이면 그날 종가를 ptbv에 --turn-price로 넘긴다. 지금 가격이 그 90% 이상인 동안만 매도선이 그 가격으로 내려온다.
"""
import argparse, datetime as dt, json, statistics as st

LAG, LAG_Q = 90, 46  # 결산 뒤 사업보고서·분기보고서가 공개될 때까지로 보는 날 수


def index(points):
    """배당을 다시 넣은 것으로 친 주당 TBV 지수. 최근 해에서 거꾸로 이어지는 구간만 쓴다."""
    ys = sorted(points)
    run = [ys[-1]] if ys else []
    while run and run[0] - 1 in points and points[run[0] - 1][0] > 0 and points[run[0]][0] > 0:
        run.insert(0, run[0] - 1)
    out = {}
    for k, y in enumerate(run):
        out[y] = out[y - 1] * (points[y][0] + points[y][1]) / points[y - 1][0] if k else 1.0
    return out


def growth(ix, y, n, avg):
    """y년까지 n년 성장률. avg=3이면 양 끝을 3년 평균으로 잡는다. 기록이 모자라면 None."""
    a, b = [y - k for k in range(avg)], [y - n - k for k in range(avg)]
    if any(k not in ix for k in a + b):
        return None
    return (sum(ix[k] for k in a) / sum(ix[k] for k in b)) ** (1 / n) - 1


TURN_KEEP = 0.9


def turn(rates, quarterly=False):
    """상승률이 꺾였는지. 주가는 업황보다 먼저 움직이므로 값이 아직 올라도 속도가 줄면 신호로 본다."""
    r = rates if quarterly else [[rates[i][0], sum(x[1] for x in rates[i-2:i+1]) / 3] for i in range(2, len(rates))]
    span = 4 if quarterly else 12
    if len(r) < 3:
        return {"error": "상승률 기록이 모자라 꺾임 판정 불가"}
    state, since = "없음", None
    for i in range(1, len(r)):
        v, drop = r[i][1], r[i][1] < r[i-1][1]
        before = i > 1 and r[i-1][1] < r[i-2][1]
        peak = max(x[1] for x in r[max(0, i - span + 1):i+1])
        if state == "확정":
            if not drop and i > 1 and not before:  # 두 번 연속 줄지 않으면 풀린다
                state, since = "없음", None
        elif drop and (before or (peak > 0 and v < peak * 2 / 3)):
            state, since = "확정", r[i][0]
        else:
            state, since = ("준비", r[i][0]) if drop else ("없음", None)
    return {"state": state, "since": since, "now": r[-1][1], "previous": r[-2][1], "peak": max(x[1] for x in r[-span:])}


def zone(price, buy, sell):
    for k in (2, 1, 0):
        if price <= buy[k]:
            return f"매수 {k+1}차 구간"
    if sell:
        for k in (2, 1, 0):
            if price >= sell[k]:
                return f"매도 {k+1}차 구간"
    return "중간"


def ptbv(tbv, monthly, price, cyclical=False, turn_price=None):
    every = [x for x in tbv if x.get("tbvps") is not None]
    tbv = sorted((x for x in every if not x.get("quarter")), key=lambda x: x["fy"])
    avail = lambda x: dt.date.fromisoformat(x["end"]) + dt.timedelta(days=LAG_Q if x.get("quarter") else LAG)
    every.sort(key=lambda x: x["end"])
    if not tbv or every[-1]["tbvps"] <= 0:
        return {"error": "최근 주당 TBV가 0 이하라 P/TBV를 쓸 수 없음"}
    # 배당 포함 성장률: 자사주는 주당 TBV에 이미 들어 있으므로 더하지 않는다
    pt = lambda x: (x["tbvps"], x.get("dps") or 0)
    notes, avg = [], 3 if cyclical else 1
    annual = index({x["fy"]: pt(x) for x in tbv})
    if cyclical and len(annual) < 8:
        avg = 1
        notes.append("기록이 8년 미만이라 3년 평균을 쓰지 못함")
    newest = every[-1]
    now, now_y = annual, tbv[-1]["fy"]
    if newest.get("quarter"):
        same = index({int(x["end"][:4]): pt(x) for x in every if x["end"][5:7] == newest["end"][5:7]})
        if len(same) >= 5 + avg:
            now, now_y = same, int(newest["end"][:4])
        else:
            notes.append("같은 분기의 지난 기록이 모자라 성장률은 연말 기록으로 잼")

    last = tbv[-1]
    # 지난 해의 분기 값은 성장률에만 쓴다. 과거 배수는 연말 기준, 마지막 사업보고서 뒤로만 분기 값을 쓴다
    basis = [x for x in every if not x.get("quarter") or x["end"] > last["end"]]
    ratios, adj, series = [], [], []
    for d, c in monthly[-120:]:
        d = dt.date.fromisoformat(d)
        cur = [x for x in basis if avail(x) <= d]
        known = [x for x in tbv if avail(x) <= d]
        if not known or cur[-1]["tbvps"] <= 0:
            continue
        ratio = c / cur[-1]["tbvps"]
        ratios.append(ratio)
        series.append([str(d)[:7], round(ratio, 3)])
        g5 = growth(annual, known[-1]["fy"], 5, avg)
        if g5 is not None and g5 > 0.02:
            adj.append(ratio / (g5 * 100))
    if len(ratios) < 12:
        return {"error": "월별 자료가 12개월 미만이라 밴드 계산 불가"}
    lo, hi, med = min(ratios), max(ratios), st.median(ratios)
    t = every[-1]["tbvps"]
    buy = [lo * k * t for k in (1.1, 1.0, 0.9)]
    sell = [hi * k * t for k in (0.9, 1.0, 1.1)]
    n10 = min(10, len(now) - avg)  # 10년이 안 되면 있는 만큼(5년 이상)
    g10 = growth(now, now_y, n10, avg) if n10 >= 5 else None
    g5 = growth(now, now_y, 5, avg)
    now_g = min((g10 + g5) / 2, g10) if g10 is not None and g5 is not None else None
    out = {"mode": "P/TBV", "tbvps": t, "tbvps_asof": every[-1]["end"], "now_x": price / t, "band_x": {"min": lo, "median": med, "max": hi},
           "months": len(ratios), "cheaper_months": sum(x < price / t for x in ratios) / len(ratios),
           "growth": {"basis": f"{now_y}년 {newest['end'][5:7] if now is not annual else tbv[-1]['end'][5:7]}월", "ends_avg_years": avg, "long": g10, "long_years": n10, "5y": g5, "used": now_g},
           "buy": buy, "sell": sell, "buy_line": buy[0], "sell_line": sell[0], "adjusted": False, "notes": notes, "series": series}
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
    if turn_price:
        if price < turn_price * TURN_KEEP:  # 신호가 온 가격에서 멀어지면 끈다
            out["turn_off"] = True
        elif turn_price > med * t:
            if turn_price < out["sell_line"]:
                out["sell_line_before_turn"], out["sell_line"], out["turn_sell"] = out["sell_line"], turn_price, True
        else:  # 싼 구간에서 잘못 켜진 신호로 팔지 않게
            out["notes"].append("업황이 꺾였지만 그날 가격이 10년 중간값보다 싸서 매도선은 바꾸지 않음")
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
    mid = p["band_x"]["median"] * p["tbvps"]
    assert ptbv(tb, mo, mid, turn_price=mid * 1.1)["sell_line"] == mid * 1.1
    far = ptbv(tb, mo, mid * .95, turn_price=mid * 1.1)
    assert far["turn_off"] and far["sell_line"] == p["sell_line"] and "turn_sell" not in far
    assert ptbv(tb, mo, mid, turn_price=mid * .9)["sell_line"] == p["sell_line"]
    q = lambda *v: turn([[str(i), x] for i, x in enumerate(v)], True)["state"]
    assert [q(1, 2, 3), q(1, 3, 2.5), q(1, 3, 2.5, 2.2), q(1, 9, 5), q(1, 3, 2.5, 2.7), q(1, 3, 2, 1, 2, 3)] == ["없음", "준비", "확정", "확정", "없음", "없음"]
    assert turn([[str(i), x] for i, x in enumerate((9, 9, 9, 6, 3, 1))])["state"] == "확정"
    assert abs(p["growth"]["used"] - .1) < 1e-9 and p["adjusted"]
    assert p["buy"][2] - 1e-6 <= p["buy_line"] <= p["band_x"]["median"] * p["tbvps"] + 1e-6
    assert p["sell"][0] - 1e-6 <= p["sell_line"] <= p["sell"][2] + 1e-6
    q = ptbv(tb + [{"end": "2025-03-31", "tbvps": tb[-1]["tbvps"] * 2, "quarter": True}], mo, 1000)
    assert q["tbvps"] == 2 * p["tbvps"] and q["growth"] == p["growth"] and q["notes"]
    # 꾸준히 크는 회사는 3년 평균을 써도 성장률이 같고, 마지막 해만 뛴 회사는 덜 올라간다
    assert abs(ptbv(tb, mo, 1000, True)["growth"]["used"] - .1) < 1e-9
    boom = tb[:-1] + [dict(tb[-1], tbvps=tb[-1]["tbvps"] * 1.5)]
    assert ptbv(boom, mo, 1000, True)["growth"]["used"] < ptbv(boom, mo, 1000)["growth"]["used"]
    qs = [{"end": f"{2006+i}-09-30", "tbvps": 108 * 1.1 ** i, "quarter": True} for i in range(20)]
    assert ptbv(tb + qs, mo, 1000, True)["growth"]["basis"] == "2025년 09월"
    tb2 = [dict(x, shares=100 * .95 ** i) for i, x in enumerate(tb)]
    assert ptbv(tb2, mo, 1000)["buy_line"] >= p["buy"][0] - 1e-6
    return "tests pass"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("ptbv"); a.add_argument("tbv"); a.add_argument("monthly"); a.add_argument("--price", type=float, required=True); a.add_argument("--cyclical", action="store_true"); a.add_argument("--turn-price", type=float)
    b = sp.add_parser("dcf")
    for k in ("c0", "growth", "roic", "price"):
        b.add_argument("--" + k, type=float, required=True)
    b.add_argument("--r", type=float, default=0.12); b.add_argument("--terminal", type=float, default=0.03)
    b.add_argument("--per-high", type=float); b.add_argument("--norm-eps", type=float)
    c = sp.add_parser("turn"); c.add_argument("speed"); c.add_argument("--quarterly", action="store_true")
    for q in (a, b, c):
        q.add_argument("--out", help="그래프 자료까지 담은 결과를 저장할 파일")
    sp.add_parser("self-test")
    x = ap.parse_args()
    if x.cmd == "self-test":
        print(self_test())
    else:
        o = ptbv(json.load(open(x.tbv)), json.load(open(x.monthly)), x.price, x.cyclical, x.turn_price) if x.cmd == "ptbv" else \
            turn(json.load(open(x.speed)), x.quarterly) if x.cmd == "turn" else \
            dcf(x.c0, x.growth, x.roic, x.price, x.r, x.terminal, x.per_high, x.norm_eps)
        if x.out:
            json.dump(o, open(x.out, "w", encoding="utf-8"), ensure_ascii=False)
        print(json.dumps({k: v for k, v in o.items() if k != "series"}, ensure_ascii=False, indent=2))
