#!/usr/bin/env python3
"""매수·매도 가격선. 자료를 내려받지 않고 계산만 한다.

P/TBV:  price_lines.py ptbv tbv.json monthly.json --price 50000 [--cyclical] [--financial --r 0.12]
  --cyclical   업황을 타는 회사. 성장률의 시작과 끝을 3년 평균으로 잡아 호황 한 해에 덜 흔들리게 한다.
  tbv.json     [{"fy":2016,"end":"2016-12-31","tbvps":100,"dps":3,"shares":1000}, ...]
               tbvps·dps·shares는 지금 주식 수 기준(액면분할·무상증자 반영). shares는 선택.
               금융사는 해마다 "rote":0.14(보통주 순이익 ÷ 평균 유형자본)도 넣는다. 제값 P/TBV를 계산한다.
               분기 값은 {"end":"2026-09-30","tbvps":120,"dps":4,"quarter":true}처럼 fy 없이 넣는다.
               지난 해들의 같은 분기 값도 넣으면(dps는 그 직전 12개월 배당) 성장률을 최근 12개월 기준으로
               잰다. 지난 해 분기 값은 성장률에만 쓰고 과거 배수에는 쓰지 않는다. 같은 분기 기록이 모자라면 연말 기록으로 재고 notes에 밝힌다.
  monthly.json [["2017-04-30", 120.5], ...]  월말 종가
역DCF: price_lines.py dcf --c0 1000 --growth 0.08 --roic 0.25 --price 20000 --r 0.12
               [--per-high 25 --norm-eps 1100]
  --growth 평소 속도 = 10년·최근 5년 성장률의 평균, 단 10년 성장률까지만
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


ABOVE_FAIR = "성장 반영 매수선이 제값보다 높음: 그 사이 가격에 사면 바라는 수익률보다 적게 벌 수 있음"
# P/TBV 세 선의 이름: 최저 배수의 1.1배 · 1.0배 · 0.9배
LOW_ZONES = ("바닥 근처", "역대 최저 아래", "바닥 밑")


def zone(price, buy, sell, names=None):
    for k in (2, 1, 0):
        if price <= buy[k]:
            return names[k] if names else f"매수 {k+1}차 구간"
    if sell:
        for k in (2, 1, 0):
            if price >= sell[k]:
                return f"매도 {k+1}차 구간"
    return "중간"


def fair(tbv, r=0.12, gT=0.03):
    """금융사의 제값 P/TBV = (유형자본 수익률 10년 가운데 값 − 먼 미래 성장률) ÷ (요구수익률 − 먼 미래 성장률).
    P/TBV와 짝을 맞추려고 영업권까지 든 ROE가 아니라 유형자본 수익률(rote)을 쓴다. 못 구하면 (None, 이유)."""
    v = [x["rote"] for x in tbv[-10:] if x.get("rote") is not None]
    if len(v) < 5:
        return None, "제값 계산 안 함: 유형자본 수익률 기록이 5년 미만"
    m = st.median(v)
    if m <= gT or r <= gT:
        return None, "제값 계산 안 함: 유형자본 수익률이 먼 미래 성장률 이하"
    return {"x": (m - gT) / (r - gT), "rote": m, "years": len(v), "r": r, "terminal": gT}, None


def ptbv(tbv, monthly, price, cyclical=False, financial=False, r=0.12):
    """financial: 은행·보험·증권. 이때만 성장 반영선을 쓴다. 공장·농장·배로 버는 회사는 불황에 성장이 가장 느려 보여
    살 때 선이 내려가고 호황에 올라가므로, 세 선(바닥 근처·역대 최저·바닥 밑)만 쓰고 매수선은 '바닥 근처'로 둔다."""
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
    now, now_y, same_q = annual, tbv[-1]["fy"], None
    if newest.get("quarter"):
        same = index({int(x["end"][:4]): pt(x) for x in every if x["end"][5:7] == newest["end"][5:7]})
        if len(same) >= 5 + avg:
            now, now_y, same_q = same, int(newest["end"][:4]), newest["end"][5:7]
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
    # 배당을 뺀 성장률(카드에 나눠 보여 주려는 값, 가격선에는 쓰지 않음)
    bare = index({int(x["end"][:4]) if same_q else x["fy"]: (x["tbvps"], 0) for x in (every if same_q else tbv) if not same_q or x["end"][5:7] == same_q})
    g10x = growth(bare, now_y, n10, avg) if g10 is not None else None
    now_g = min((g10 + g5) / 2, g10) if g10 is not None and g5 is not None else None
    out = {"mode": "P/TBV", "tbvps": t, "tbvps_asof": every[-1]["end"], "now_x": price / t, "band_x": {"min": lo, "median": med, "max": hi},
           "months": len(ratios), "cheaper_months": sum(x < price / t for x in ratios) / len(ratios),
           "growth": {"basis": f"{now_y}년 {newest['end'][5:7] if now is not annual else tbv[-1]['end'][5:7]}월", "ends_avg_years": avg, "long": g10, "long_years": n10, "5y": g5, "used": now_g, "long_ex_div": g10x},
           "buy": buy, "sell": sell, "buy_line": buy[0], "sell_line": sell[0], "adjusted": False, "financial": financial, "notes": notes, "series": series}
    if not financial:
        return finish(out, price)
    out["fair"], why = fair(tbv, r)
    if why:
        notes.append(why)
    else:
        F = out["fair"]
        F["price"] = F["x"] * t
        F["return_now"] = F["terminal"] + (F["rote"] - F["terminal"]) / (price / t)  # 같은 식을 거꾸로: 지금 값에 사면 한 해 수익률
    if now_g is not None and now_g > 0.02 and len(adj) >= 12:
        G = now_g * 100
        out["buy_line"] = min(max(min(adj) * G, lo * 0.9), med) * t      # 아래는 '바닥 밑', 위는 중앙값에서 멈춤
        out["sell_line"] = max(hi * 0.9, min(max(adj) * G, hi * 1.1)) * t  # 매도선은 올리기만
        out["adjusted"] = True
    else:
        out["notes"].append("성장 반영 안 함(기록 부족 또는 성장률 2% 이하): '바닥 근처' 선 사용")
    s0 = next((x.get("shares") for x in tbv if x["fy"] == last["fy"] - 5), None)
    if s0 and last.get("shares"):
        sc = (last["shares"] / s0) ** 0.2 - 1
        out["share_cagr_5y"] = sc
        if sc < -0.03 and out["buy_line"] < buy[0]:
            out["buy_line"] = buy[0]
            out["notes"].append("자사주 보정: 매수선을 '바닥 근처' 선으로 유지")
    if out["fair"] and out["buy_line"] > out["fair"]["price"]:
        out["notes"].append(ABOVE_FAIR)
    return finish(out, price)


def value(c0, g, roic, r=0.12, gT=0.03, fade=None):
    """10년 동안 속도 g, 이후 영구 gT. 성장에 드는 재투자(g/ROIC)를 뺀다.
    fade를 주면 속도가 g에서 시작해 해마다 똑같이 줄어 10년째 fade가 된다(풀러·시아 1984 H모델의 생각)."""
    if c0 <= 0 or roic <= 0 or r <= gT:
        raise ValueError("C0>0, ROIC>0, r>영구성장률이어야 합니다")
    if max(g, gT) >= roic:
        raise ValueError("성장률이 ROIC 이상이면 재투자가 이익보다 커서 계산할 수 없음")
    c, tot = c0, 0.0
    for t in range(1, 11):
        gt = g + (fade - g) * (t - 1) / 9 if fade is not None and g > fade else g
        c *= 1 + gt
        tot += c * (1 - max(gt, 0) / roic) / (1 + r) ** t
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
        base = value(c0, max(growth, 0), roic, r, gT)
        slow = min(base, value(c0, max(growth, 0), roic, r, gT, fade=0.03))
        floor = min(slow, value(c0, min(max(growth, 0), 0.03), roic, r, gT))
    except ValueError as e:
        return {"error": str(e)}
    notes = []
    if roic <= r:
        notes.append("ROIC가 요구수익률 이하: 성장할수록 가치가 줄어드는 회사라 역DCF가 맞는지 다시 확인")
    sell = [per_high * norm_eps * k for k in (0.9, 1.0, 1.1)] if per_high and norm_eps else None
    if sell and sell[0] <= base:
        notes.append("매도 1차가 매수 1차보다 낮음: 입력값과 잣대를 다시 확인")
    ig = implied_growth(c0, price, roic, r, gT)
    if ig is None:
        notes.append("지금 가격을 설명하는 성장률을 계산 범위 안에서 찾지 못함")
    return finish({"mode": "역DCF", "required_return": r, "terminal": gT, "buy": [base, slow, floor], "sell": sell, "buy_line": base,
                   "sell_line": sell[0] if sell else None, "implied_growth": ig,
                   "record_growth": growth, "notes": notes}, price)


def finish(o, price):
    o["price"] = price
    o["zone"] = zone(price, o["buy"], o["sell"], LOW_ZONES if o["mode"] == "P/TBV" else None)
    o["buy_ok"] = price <= o["buy_line"]
    o["sell_ok"] = bool(o["sell_line"]) and price >= o["sell_line"]
    o["gap_buy"] = o["buy_line"] / price - 1
    o["gap_sell"] = o["sell_line"] / price - 1 if o["sell_line"] else None
    return o


def self_test():
    F = lambda *a: ptbv(*a, financial=True)
    # 성장 0이면 C0/r 꼴이 되는지 (gT=0)
    assert abs(value(1, 0, 1, .12, 0) - 1 / .12) < 1e-9
    for g in (0, .05, .12):
        assert abs(implied_growth(10, value(10, g, .3), .3) - g) < 1e-6
    assert "error" in dcf(10, .3, .2, 100) and "error" in dcf(-1, .1, .2, 100)
    d = dcf(10, .1, .3, 50, per_high=30, norm_eps=11)
    assert d["buy_line"] == d["buy"][0] > d["buy"][1] > d["buy"][2] and d["buy_ok"] and d["zone"] == "매수 3차 구간"
    assert abs(value(100, .03, .2, fade=.03) - value(100, .03, .2)) < 1e-9
    e = dcf(10, .02, .3, 150)
    assert e["buy"][0] == e["buy"][1] == e["buy"][2]  # 3%보다 느린 회사는 세 선이 같다
    # 해마다 10% 크고 배수가 1~2배를 오가는 회사: 성장 반영선이 '바닥 밑'과 중앙값 사이에 있어야 한다
    tb = [{"fy": 2005 + i, "end": f"{2005+i}-12-31", "tbvps": 100 * 1.1 ** i, "dps": 0, "shares": 100} for i in range(20)]
    mo = []
    for k in range(120):
        y, m = 2015 + (k + 3) // 12, (k + 3) % 12 + 1
        fy = y - 1 if m >= 4 else y - 2
        mo.append([f"{y}-{m:02d}-28", 100 * 1.1 ** (fy - 2005) * (1 + (k % 11) / 10)])
    p = F(tb, mo, 1000)
    assert abs(p["growth"]["used"] - .1) < 1e-9 and p["adjusted"]
    assert p["buy"][2] - 1e-6 <= p["buy_line"] <= p["band_x"]["median"] * p["tbvps"] + 1e-6
    assert p["sell"][0] - 1e-6 <= p["sell_line"] <= p["sell"][2] + 1e-6
    assert [F(tb, mo, p["buy"][k] * .99)["zone"] for k in range(3)] == list(LOW_ZONES)
    q = F(tb + [{"end": "2025-03-31", "tbvps": tb[-1]["tbvps"] * 2, "quarter": True}], mo, 1000)
    assert q["tbvps"] == 2 * p["tbvps"] and q["growth"] == p["growth"] and q["notes"]
    # 꾸준히 크는 회사는 3년 평균을 써도 성장률이 같고, 마지막 해만 뛴 회사는 덜 올라간다
    assert abs(F(tb, mo, 1000, True)["growth"]["used"] - .1) < 1e-9
    boom = tb[:-1] + [dict(tb[-1], tbvps=tb[-1]["tbvps"] * 1.5)]
    assert F(boom, mo, 1000, True)["growth"]["used"] < F(boom, mo, 1000)["growth"]["used"]
    qs = [{"end": f"{2006+i}-09-30", "tbvps": 108 * 1.1 ** i, "quarter": True} for i in range(20)]
    assert F(tb + qs, mo, 1000, True)["growth"]["basis"] == "2025년 09월"
    tb2 = [dict(x, shares=100 * .95 ** i) for i, x in enumerate(tb)]
    assert F(tb2, mo, 1000)["buy_line"] >= p["buy"][0] - 1e-6
    assert p["fair"] is None and any("제값" in x for x in p["notes"])
    fr = F([dict(x, rote=.09) for x in tb], mo, 1000)
    assert abs(fr["fair"]["x"] - .06 / .09) < 1e-9 and abs(fr["fair"]["price"] - fr["fair"]["x"] * fr["tbvps"]) < 1e-9 and fr["buy_line"] == p["buy_line"]
    assert abs(F([dict(x, rote=.09) for x in tb], mo, fr["fair"]["price"])["fair"]["return_now"] - .12) < 1e-9 and (ABOVE_FAIR in fr["notes"]) == (fr["buy_line"] > fr["fair"]["price"])
    assert fair([{"rote": .02}] * 10)[0] is None and "fair" not in ptbv([dict(x, rote=.09) for x in tb], mo, 1000)
    n = ptbv(tb, mo, 1000)  # 금융사가 아니면 성장 반영 없이 세 선만
    assert not n["adjusted"] and n["buy_line"] == n["buy"][0] and n["sell_line"] == n["sell"][0] and n["buy"] == p["buy"] and n["growth"] == p["growth"]
    return "tests pass"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("ptbv"); a.add_argument("tbv"); a.add_argument("monthly"); a.add_argument("--price", type=float, required=True); a.add_argument("--cyclical", action="store_true"); a.add_argument("--financial", action="store_true", help="은행·보험·증권만"); a.add_argument("--r", type=float, default=0.12, help="제값에 쓰는 요구수익률")
    b = sp.add_parser("dcf")
    for k in ("c0", "growth", "roic", "price"):
        b.add_argument("--" + k, type=float, required=True)
    b.add_argument("--r", type=float, default=0.12); b.add_argument("--terminal", type=float, default=0.03)
    b.add_argument("--per-high", type=float); b.add_argument("--norm-eps", type=float)
    for q in (a, b):
        q.add_argument("--out", help="그래프 자료까지 담은 결과를 저장할 파일")
    sp.add_parser("self-test")
    x = ap.parse_args()
    if x.cmd == "self-test":
        print(self_test())
    else:
        o = ptbv(json.load(open(x.tbv)), json.load(open(x.monthly)), x.price, x.cyclical, x.financial, x.r) if x.cmd == "ptbv" else \
            dcf(x.c0, x.growth, x.roic, x.price, x.r, x.terminal, x.per_high, x.norm_eps)
        if x.out:
            json.dump(o, open(x.out, "w", encoding="utf-8"), ensure_ascii=False)
        print(json.dumps({k: v for k, v in o.items() if k != "series"}, ensure_ascii=False, indent=2))
