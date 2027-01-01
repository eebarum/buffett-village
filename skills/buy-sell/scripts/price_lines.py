#!/usr/bin/env python3
"""매수·매도 가격선. 자료를 내려받지 않고 계산만 한다.

P/TBV:  price_lines.py ptbv tbv.json monthly.json --price 50000 [--cyclical] [--financial] [--buyback 48000]
  --cyclical   업황을 타는 회사. 성장률의 시작과 끝을 3년 평균으로 잡아 호황 한 해에 덜 흔들리게 한다.
  tbv.json     [{"fy":2016,"end":"2016-12-31","tbvps":100,"dps":3,"shares":1000}, ...]
               tbvps·dps·shares는 지금 주식 수 기준(액면분할·무상증자 반영). shares는 선택.
               one_off(선택)는 그해 한 번뿐인 주당 이익(세금 환입, 사업 매각익 등, 손실이면 마이너스).
               성장률에서만 빼고 주당 TBV는 그대로 둔다. 분기 줄에는 그 직전 12개월에 든 것을 적는다.
               분기 값은 {"end":"2026-09-30","tbvps":120,"dps":4,"quarter":true}처럼 fy 없이 넣는다.
               old: true인 줄은 그보다 옛날 장부. 역대 최저를 재는 데만 쓴다.
               지난 해들의 같은 분기 값도 넣으면(dps는 그 직전 12개월 배당) 성장률을 최근 12개월 기준으로
               잰다. 지난 해 분기 값은 성장률에만 쓰고 과거 배수에는 쓰지 않는다. 같은 분기 기록이 모자라면 연말 기록으로 재고 notes에 밝힌다.
  monthly.json [["2017-04-30", 120.5], ...]  월말 종가. 있는 만큼 길게 넣는다(1차·2차 선은 최근 10년만, 역대 최저는 전부 쓴다)
  --buyback    회사가 최근에 자기 주식을 산 평균가. 옆에 함께 보여 줄 뿐 다른 선은 바꾸지 않는다.
역DCF: price_lines.py dcf --c0 1000 --growth 0.08 --roic 0.25 --price 20000 --r 0.12
               [--per-high 25 --norm-eps 1100]
  --growth 평소 속도 = 10년·최근 5년 성장률의 평균, 단 10년 성장률까지만
"""
import argparse, datetime as dt, json, statistics as st

LAG, LAG_Q = 90, 46  # 결산 뒤 사업보고서·분기보고서가 공개될 때까지로 보는 날 수
BOOM, BOOM_GAP, SHRINK = 1.5, .05, .01  # 호황: 평소 속도의 1.5배이고 5%p 이상 빠름. 줄어듦: 1년 전보다 1% 넘게
CUT, CUT_SPLIT, CUT_N = 1.5, 1.25, 24  # 합병·분할 앞뒤 배수가 이만큼 다르면 다른 회사로 본다. 정해 둔 값
MIN_ADJ = 60  # 성장 반영선을 쓰려면 성장률과 견준 배수가 있어야 하는 달 수(5년)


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


# P/TBV 세 선의 이름: 최근 10년을 달마다 싼 순서로 세워 10% 자리에 있는 배수 · 최근 10년 최저 · 기록 전체 최저
DCF_ZONES = ("지금까지 속도 가격", "점점 식음 가격", "물가만큼 가격")
LOW_ZONES = ("쌌던 10% 구간", "10년 최저 아래", "역대 최저 아래")


def zone(price, buy, sell, names=None):
    for k in (2, 1, 0):
        if price <= buy[k]:
            return names[k] if names else f"매수 {k+1}차 구간"
    if sell:
        for k in (2, 1, 0):
            if price >= sell[k]:
                return f"매도 {k+1}차 구간"
    return "중간"


def book_alerts(every, annual, financial):
    """매수선은 '배수 × 주당 TBV'라 장부가 움직이면 선도 움직인다. 선이 믿기 어려워지는 두 때를 알린다. 선은 바꾸지 않는다.
    shrink: 1년 전 같은 때(없으면 연말끼리)보다 주당 TBV가 줄었다. 배당을 많이 줘서 줄어도 선은 같이 내려간다.
    boom: 금융사가 아닌 회사에서 최근 1년 증가 속도(배당 포함, 한 번뿐인 이익 제외)가 평소보다 훨씬 빠르다."""
    out, new = [], every[-1]
    day = lambda x: dt.date.fromisoformat(x["end"])
    was = next((x for x in reversed(every) if abs((day(new) - day(x)).days - 365) <= 10), None)
    if was is None:
        yr = [x for x in every if not x.get("quarter")][-2:]
        was, new = yr if len(yr) == 2 else (None, new)
    if was and was["tbvps"] > 0 and new["tbvps"] / was["tbvps"] - 1 < -SHRINK:
        out.append({"kind": "shrink", "change": new["tbvps"] / was["tbvps"] - 1, "from": was["end"], "to": new["end"]})
    ys = [y for y in sorted(annual) if y - 1 in annual][-10:]
    g = [annual[y] / annual[y - 1] - 1 for y in ys]
    if not financial and len(g) >= 5:
        usual = st.median(g)
        if g[-1] >= BOOM * usual and g[-1] - usual >= BOOM_GAP:
            out.append({"kind": "boom", "year": ys[-1], "now": g[-1], "usual": usual})
    return out


def cut_point(tbv, series, avail):
    """합치거나 쪼갠 뒤로 다른 회사가 됐는지 본다. 둘 다 맞아야 옛 기록을 끊는다: ① 그해에 주식 수나 자본이 크게 바뀌었다(brk)
    ② 그 뒤 배수의 가운데 값이 앞의 1.5배 이상이거나 1.5분의 1 이하다(사업을 떼어 낸 해는 1.25배, 앞뒤 24개월 이상 있을 때만). 가장 최근에 끊긴 곳을 쓴다."""
    late = []
    for x in sorted((x for x in tbv if x.get("brk")), key=lambda x: -x["fy"]):
        d = str(avail(x))[:7]
        a, b = [v for m, v in series if m < f"{x['fy']}-01"], [v for m, v in series if m >= d]
        if len(b) < CUT_N:
            if a: late.append(x)
            continue
        c = CUT_SPLIT if x["brk"] == "분할" else CUT  # 사업을 떼어 내면 시세 기록만 거꾸로 낮춰져 옛 배수가 가짜로 싸 보인다. 그래서 더 쉽게 끊는다
        if len(a) >= CUT_N and not 1 / c < st.median(b) / st.median(a) < c:
            return {"year": x["fy"], "why": x["brk"], "from": min(m for m, _v in series if m >= d), "before": st.median(a), "after": st.median(b), "months": len(b)}, late
    return None, late


def ptbv(tbv, monthly, price, cyclical=False, financial=False, buyback=None, since=None, first=0):
    """financial: 은행·보험·증권. 이때만 성장 반영선을 쓴다. 공장·농장·배로 버는 회사는 불황에 성장이 가장 느려 보여
    살 때 선이 내려가고 호황에 올라가므로, 세 선(쌌던 10%·10년 최저·역대 최저)만 쓰고 매수선은 맨 먼저 닿는 '쌌던 10%'로 둔다."""
    old = sorted((x for x in tbv if x.get("old") and (x.get("tbvps") or 0) > 0), key=lambda x: x["end"])
    every = [x for x in tbv if x.get("tbvps") is not None and not x.get("old")]
    tbv = sorted((x for x in every if not x.get("quarter")), key=lambda x: x["fy"])
    avail = lambda x: dt.date.fromisoformat(x["end"]) + dt.timedelta(days=LAG_Q if x.get("quarter") else LAG)
    every.sort(key=lambda x: x["end"])
    if not tbv or every[-1]["tbvps"] <= 0:
        return {"error": "최근 주당 TBV가 0 이하라 P/TBV를 쓸 수 없음"}
    # 배당 포함 성장률: 자사주는 주당 TBV에 이미 들어 있으므로 더하지 않는다
    # 한 번뿐인 이익은 그해 늘어난 몫에서만 뺀다
    pt = lambda x: (x["tbvps"], (x.get("dps") or 0) - (x.get("one_off") or 0))
    notes, avg = [], 3 if cyclical else 1
    annual = index({x["fy"]: pt(x) for x in tbv if x["fy"] >= first})  # 합치면서 주당 재산이 뛰거나 준 것은 성장이 아니므로 끊긴 해부터 잰다
    if cyclical and len(annual) < 8:
        avg = 1
        notes.append("기록이 8년 미만이라 3년 평균을 쓰지 못함")
    newest = every[-1]
    now, now_y, same_q = annual, tbv[-1]["fy"], None
    if newest.get("quarter"):
        same = index({int(x["end"][:4]): pt(x) for x in every if x["end"][5:7] == newest["end"][5:7] and int(x["end"][:4]) > first})
        if any(x.get("one_off") for x in tbv) and not any(x.get("one_off") for x in every if x.get("quarter")):
            notes.append("한 번뿐인 이익이 연말 줄에만 있어 성장률은 연말 기록으로 잼")
        elif len(same) >= 5 + avg:
            now, now_y, same_q = same, int(newest["end"][:4]), newest["end"][5:7]
        else:
            notes.append("같은 분기의 지난 기록이 모자라 성장률은 연말 기록으로 잼")

    short = len(annual) - avg < 5  # 성장률을 잴 수 있는 해가 5년이 안 됨
    last = tbv[-1]
    # 지난 해의 분기 값은 성장률에만 쓴다. 과거 배수는 연말 기준, 마지막 사업보고서 뒤로만 분기 값을 쓴다
    basis = [x for x in every if not x.get("quarter") or x["end"] > last["end"]]
    far = sorted(old + basis, key=lambda x: x["end"])
    raw, whole = [], None
    for d, c in monthly:
        e = dt.date.fromisoformat(d); k = [x for x in far if avail(x) <= e]
        if k and k[-1]["tbvps"] > 0 and (e - avail(k[-1])).days <= 375: raw.append((d[:7], c / k[-1]["tbvps"]))
    cut, late = cut_point(tbv, raw, avail)
    if cut and not since:  # 끊긴 뒤 기록만으로 다시 재고, 끊지 않은 값은 견줘 보라고 남긴다
        o = ptbv(old + every, monthly, price, cyclical, financial, buyback, since=cut["from"], first=cut["year"]); w = ptbv(old + every, monthly, price, cyclical, financial, buyback, since="0000")
        if "error" in o: return w
        o["cut"] = {**cut, "full_buy": w["buy"], "full_line": w["buy_line"]}
        o["notes"].insert(0, f"{cut['year']}년 {cut['why']} 뒤로 배수가 {cut['before']:.2f}배에서 {cut['after']:.2f}배로 달라져 그 뒤 {o['months']}개월만 씀" + ("(기록 짧음)" if o["months"] < MIN_ADJ else ""))
        return o
    if since: monthly = [x for x in monthly if x[0][:7] >= since]
    ratios, adj, series, amon = [], [], [], []
    for d, c in monthly[-120:]:
        d = dt.date.fromisoformat(d)
        cur = [x for x in far if avail(x) <= d]
        known = [x for x in tbv if avail(x) <= d]
        if not cur or cur[-1]["tbvps"] <= 0 or (d - avail(cur[-1])).days > 375:  # 장부가 1년 넘게 비어 있으면 뺀다
            continue
        ratio = c / cur[-1]["tbvps"]
        ratios.append(ratio)
        series.append([str(d)[:7], round(ratio, 3)])
        g5 = growth(annual, known[-1]["fy"], 5, avg) if known else None
        if g5 is None and short and known:  # 기록이 5년이 안 되는 회사는 그때까지 있는 기간(2년 이상)으로 잰다
            n = known[-1]["fy"] - min(annual) - (avg - 1)
            g5 = growth(annual, known[-1]["fy"], n, avg) if n >= 2 else None
        if g5 is not None and g5 > 0.02:
            adj.append(ratio / (g5 * 100)); amon.append(str(d)[:7])
    if len(ratios) < 12:
        return {"error": "월별 자료가 12개월 미만이라 밴드 계산 불가"}
    lo, hi, med = min(ratios), max(ratios), st.median(ratios)
    p10 = sorted(ratios)[max(0, -(-len(ratios) // 10) - 1)]  # 싼 순서로 10% 자리(120달이면 12번째)
    past = []
    for d, c in monthly[:-120]:  # 10년보다 옛날. 장부가 1년 넘게 비어 있던 때는 뺀다
        e = dt.date.fromisoformat(d)
        k = [x for x in far if avail(x) <= e and x["tbvps"] > 0]
        if k and (e - avail(k[-1])).days <= 375:
            past.append((c / k[-1]["tbvps"], d[:7]))
    low_all, low_at = min(past + [(v, m) for v, m in zip(ratios, (x[0] for x in series))])
    t = every[-1]["tbvps"]
    buy = [p10 * t, lo * t, low_all * t]
    sell = [hi * k * t for k in (0.9, 1.0, 1.1)]
    n10 = min(10, len(now) - avg)  # 10년이 안 되면 있는 만큼(5년 이상)
    g10 = growth(now, now_y, n10, avg) if n10 >= 5 else None
    g5 = growth(now, now_y, 5, avg)
    if g10 is None and g5 is None and 2 <= len(now) - avg < 5:
        n10 = len(now) - avg
        g10 = g5 = growth(now, now_y, n10, avg)
        notes.append(f"기록이 5년 미만이라 있는 {n10}년으로 성장률을 잼")
    # 배당을 뺀 성장률(카드에 나눠 보여 주려는 값, 가격선에는 쓰지 않음)
    bare = index({y: (x["tbvps"], -(x.get("one_off") or 0)) for x in (every if same_q else tbv) if (y := int(x["end"][:4]) if same_q else x["fy"]) >= first and (not same_q or x["end"][5:7] == same_q)})
    g10x = growth(bare, now_y, n10, avg) if g10 is not None else None
    now_g = min((g10 + g5) / 2, g10) if g10 is not None and g5 is not None else None
    out = {"mode": "P/TBV", "tbvps": t, "tbvps_asof": every[-1]["end"], "now_x": price / t, "band_x": {"min": lo, "median": med, "max": hi, "p10": p10, "min_all": low_all},
           "low_all": {"month": low_at, "from": past[0][1] if past else series[0][0], "same": low_all == lo, "years": min(10, round(len(ratios) / 12))},
           "months": len(ratios), "cheaper_months": sum(x < price / t for x in ratios) / len(ratios),
           "growth": {"basis": f"{now_y}년 {newest['end'][5:7] if now is not annual else tbv[-1]['end'][5:7]}월", "ends_avg_years": avg, "long": g10, "long_years": n10, "5y": g5, "used": now_g, "long_ex_div": g10x},
           "buy": buy, "sell": sell, "buy_line": buy[0], "sell_line": sell[0], "adjusted": False, "financial": financial, "notes": notes, "series": series}
    for x in late:
        notes.append(f"{x['fy']}년 {x['brk']}: 그 뒤 기록이 2년이 안 돼 옛 기록과 이어서 잼")
    if any(x.get("one_off") for x in every):
        notes.append("한 번뿐인 이익은 성장률에서 뺌")
    out["alerts"] = book_alerts(every, annual, financial)
    if buyback:
        out["buyback_line"], out["gap_buyback"] = buyback, buyback / price - 1
    if not financial:
        return finish(out, price)
    if now_g is not None and now_g > 0.02 and len(adj) >= 12:
        G = now_g * 100
        b_line = min(max(min(adj) * G, lo * 0.9), med) * t      # 아래는 10년 최저의 0.9배, 위는 중앙값에서 멈춤
        s_line = max(hi * 0.9, min(max(adj) * G, hi * 1.1)) * t  # 매도선은 올리기만
        early = next(m for m, v in series if v == min(v for _m, v in series)) < amon[0]  # 가장 쌌던 달이 성장률과 견줄 수 있는 때보다 앞이면, 진짜 바닥을 못 본 선이다
        if len(adj) >= MIN_ADJ and not early:
            out.update(buy_line=b_line, sell_line=s_line, adjusted=True)
        else:  # 최근 몇 해만 견주면 그동안의 주가를 따라가는 선이 된다
            out["growth_ref"] = {"buy": b_line, "sell": s_line, "months": len(adj)}
            out["notes"].append("성장 반영선은 참고만: 가장 쌌던 달이 성장률을 잴 수 있는 때보다 앞, '쌌던 10%' 선 사용" if early and len(adj) >= MIN_ADJ else f"성장 반영선은 참고만: 견줄 기록이 {len(adj)}개월뿐(5년 미만), '쌌던 10%' 선 사용")
    else:
        out["notes"].append("성장 반영 안 함(기록 부족 또는 성장률 2% 이하): '쌌던 10%' 선 사용")
    s0 = next((x.get("shares") for x in tbv if x["fy"] == last["fy"] - 5), None)
    if s0 and last.get("shares"):
        sc = (last["shares"] / s0) ** 0.2 - 1
        out["share_cagr_5y"] = sc
        if sc < -0.03 and out["buy_line"] < buy[0]:
            out["buy_line"] = buy[0]
            out["notes"].append("자사주 보정: 매수선을 '쌌던 10%' 선으로 유지")
    return finish(out, price)


HOLD = 5  # 첫 매수선: 이 햇수만큼은 회사 기록 속도, 그 뒤 10년째까지 식는다. 정해 둔 값


def value(c0, g, roic, r=0.12, gT=0.03, fade=None, hold=0):
    """10년 동안 속도 g, 이후 영구 gT. 성장에 드는 재투자(g/ROIC)를 뺀다.
    fade를 주면 속도가 g에서 시작해 해마다 똑같이 줄어 10년째 fade가 된다(풀러·시아 1984 H모델의 생각).
    hold를 함께 주면 hold년까지는 g 그대로 가고 그 뒤 해마다 똑같이 줄어 10년째 fade가 된다."""
    if c0 <= 0 or roic <= 0 or r <= gT:
        raise ValueError("C0>0, ROIC>0, r>영구성장률이어야 합니다")
    if max(g, gT) >= roic:
        raise ValueError("성장률이 ROIC 이상이면 재투자가 이익보다 커서 계산할 수 없음")
    c, tot = c0, 0.0
    for t in range(1, 11):
        gt = g
        if fade is not None and g > fade: gt = g + (fade - g) * (max(t - hold, 0) / (10 - hold) if hold else (t - 1) / 9)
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
        base = value(c0, max(growth, 0), roic, r, gT, fade=0.03, hold=HOLD)
        slow = min(base, value(c0, max(growth, 0), roic, r, gT, fade=0.03))
        floor = min(slow, value(c0, min(max(growth, 0), 0.03), roic, r, gT))
    except ValueError as e:
        return {"error": str(e)}
    notes = []
    if roic <= r:
        notes.append("ROIC가 요구수익률 이하: 성장할수록 가치가 줄어드는 회사라 역DCF가 맞는지 다시 확인")
    sell = [per_high * norm_eps * k for k in (0.9, 1.0, 1.1)] if per_high and norm_eps else None
    if sell and sell[0] <= base:
        notes.append("매도 1차가 '지금까지 속도' 매수선보다 낮음: 입력값과 잣대를 다시 확인")
    ig = implied_growth(c0, price, roic, r, gT)
    if ig is None:
        notes.append("지금 가격을 설명하는 성장률을 계산 범위 안에서 찾지 못함")
    return finish({"mode": "역DCF", "required_return": r, "terminal": gT, "buy": [base, slow, floor], "sell": sell, "buy_line": base,
                   "sell_line": sell[0] if sell else None, "implied_growth": ig,
                   "record_growth": growth, "notes": notes}, price)


def finish(o, price):
    o["price"] = price
    o["zone"] = zone(price, o["buy"], o["sell"], LOW_ZONES if o["mode"] == "P/TBV" else DCF_ZONES)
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
    assert d["buy_line"] == d["buy"][0] > d["buy"][1] > d["buy"][2] and d["buy_ok"] and d["zone"] == "물가만큼 가격"
    assert abs(value(100, .03, .2, fade=.03) - value(100, .03, .2)) < 1e-9
    # 첫 선: 5년은 그대로, 그 뒤 10년째 3%까지 식음. 10년 내내 크는 값과 처음부터 식는 값 사이
    assert value(10, .1, .3, fade=.03) < value(10, .1, .3, fade=.03, hold=5) == d["buy"][0] < value(10, .1, .3)
    c, tot = 10, 0
    for t, gt in enumerate([.1] * 5 + [.086, .072, .058, .044, .03], 1):
        c *= 1 + gt; tot += c * (1 - gt / .3) / 1.12 ** t
    assert abs(tot + c * 1.03 * .9 / .09 / 1.12 ** 10 - d["buy"][0]) < 1e-9
    e = dcf(10, .02, .3, 150)
    assert e["buy"][0] == e["buy"][1] == e["buy"][2]  # 3%보다 느린 회사는 세 선이 같다
    # 해마다 10% 크고 배수가 1~2배를 오가는 회사: 성장 반영선이 10년 최저의 0.9배와 중앙값 사이에 있어야 한다
    tb = [{"fy": 2005 + i, "end": f"{2005+i}-12-31", "tbvps": 100 * 1.1 ** i, "dps": 0, "shares": 100} for i in range(20)]
    mo = []
    for k in range(120):
        y, m = 2015 + (k + 3) // 12, (k + 3) % 12 + 1
        fy = y - 1 if m >= 4 else y - 2
        mo.append([f"{y}-{m:02d}-28", 100 * 1.1 ** (fy - 2005) * (1 + (k % 11) / 10)])
    p = F(tb, mo, 1000)
    assert abs(p["growth"]["used"] - .1) < 1e-9 and p["adjusted"]
    assert p["buy"][1] * .9 - 1e-6 <= p["buy_line"] <= p["band_x"]["median"] * p["tbvps"] + 1e-6
    assert p["sell"][0] - 1e-6 <= p["sell_line"] <= p["sell"][2] + 1e-6
    # 견줄 기록이 5년 미만이면 성장 반영선은 참고로만 남는다
    r = F(tb[-9:], mo, 1000)
    assert not r["adjusted"] and r["buy_line"] == r["buy"][0] and r["sell_line"] == r["sell"][0] and r["growth_ref"]["months"] < MIN_ADJ
    # 한 번뿐인 이익을 적으면 그 이익이 없던 회사와 성장률이 같다
    one = [dict(x, tbvps=x["tbvps"] * (1.2 if i >= 17 else 1), one_off=tb[17]["tbvps"] * .2 if i == 17 else 0) for i, x in enumerate(tb)]
    assert abs(F(one, mo, 1000)["growth"]["used"] - .1) < 1e-9 < F([dict(x, one_off=0) for x in one], mo, 1000)["growth"]["used"] - .1
    # 분기 비교를 쓸 수 있어도 한 번뿐인 이익이 연말 줄에만 있으면 연말끼리 비교해 꼭 빠지게 한다
    qs = one + [{"end": f"{x['fy'] + 1}-09-30", "tbvps": x["tbvps"] * 1.1 ** .75, "quarter": True} for x in one]
    assert abs(F(qs, mo, 1000)["growth"]["used"] - .1) < 1e-9
    # 장부 경고: 꾸준히 크면 없고, 장부가 줄거나 한 해에 크게 늘면 켜지며 선은 그대로다
    kinds = lambda o: [x["kind"] for x in o["alerts"]]
    last = lambda k: tb[:-1] + [dict(tb[-1], tbvps=tb[-2]["tbvps"] * k)]
    assert kinds(p) == [] and kinds(F(last(.9), mo, 1000)) == ["shrink"] and kinds(F(last(.995), mo, 1000)) == []
    assert kinds(ptbv(last(1.4), mo, 1000)) == ["boom"] and kinds(F(last(1.4), mo, 1000)) == []
    assert kinds(ptbv([dict(x, one_off=tb[-2]["tbvps"] * .3) if x["fy"] == tb[-1]["fy"] else x for x in last(1.4)], mo, 1000)) == []
    # 회사가 산 평균가는 다른 선을 바꾸지 않는다
    bb = ptbv(tb, mo, 1000, False, True, 900)
    assert bb["buyback_line"] == 900 and abs(bb["gap_buyback"] + .1) < 1e-9 and bb["buy_line"] == p["buy_line"]
    # 세 선: 쌌던 10% ≥ 10년 최저 ≥ 역대 최저. 10년보다 옛날에 더 쌌던 달이 있으면 셋째 선만 내려간다
    base = [["2008-11-30", 30.0]] + mo; ob = [{"fy": 2007, "end": "2007-12-31", "tbvps": 100, "old": True}]
    w = ptbv(ob + tb[3:], base, 1000); v = ptbv(tb[3:], base, 1000)
    assert abs(w["band_x"]["min_all"] - .3) < 1e-9 and w["low_all"]["month"] == "2008-11" and w["buy"][:2] == v["buy"][:2] and w["growth"] == v["growth"] and v["low_all"]["same"]
    assert w["buy"][0] >= w["buy"][1] > w["buy"][2] and [ptbv(ob + tb[3:], base, w["buy"][k] * .999)["zone"] for k in (1, 2)] == list(LOW_ZONES[1:])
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
    # 합병한 해가 있어도 배수가 그대로면 끊지 않고, 배수가 달라졌으면 그 뒤만 쓴다
    J = [dict(x, brk="합병이나 큰 증자") if x["fy"] == 2019 else x for x in tb]; up = [[d, c * (3 if d >= "2020-01" else 1)] for d, c in mo]
    j = ptbv(J, up, 3000); assert "cut" not in ptbv(J, mo, 1000) and "cut" not in ptbv(tb, up, 3000) and ptbv(J, mo, 1000)["buy"] == p["buy"]
    assert j["cut"]["year"] == 2019 and j["series"][0][0] >= "2020-03" and j["buy"][1] > 2.9 * j["cut"]["full_buy"][1] and j["months"] == len(j["series"]) and j["notes"][0].startswith("2019년")
    n = ptbv(tb, mo, 1000)  # 금융사가 아니면 성장 반영 없이 세 선만
    assert not n["adjusted"] and n["buy_line"] == n["buy"][0] and n["sell_line"] == n["sell"][0] and n["buy"] == p["buy"] and n["growth"] == p["growth"]
    return "tests pass"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("ptbv"); a.add_argument("tbv"); a.add_argument("monthly"); a.add_argument("--price", type=float, required=True); a.add_argument("--cyclical", action="store_true"); a.add_argument("--financial", action="store_true", help="은행·보험·증권만"); a.add_argument("--buyback", type=float, help="회사가 최근 자기 주식을 산 평균가")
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
        o = ptbv(json.load(open(x.tbv)), json.load(open(x.monthly)), x.price, x.cyclical, x.financial, x.buyback) if x.cmd == "ptbv" else \
            dcf(x.c0, x.growth, x.roic, x.price, x.r, x.terminal, x.per_high, x.norm_eps)
        if x.out:
            json.dump(o, open(x.out, "w", encoding="utf-8"), ensure_ascii=False)
        print(json.dumps({k: v for k, v in o.items() if k != "series"}, ensure_ascii=False, indent=2))
