#!/usr/bin/env python3
"""매수·매도 3단계 신호 (가격선 도달 -> 공포/과열 -> 꺾임).

signals.py daily.json market.json --market vix|index --buy-line 100 [--sell-line 200] [--extra sector.json]
--extra: 같이 볼 업종 지수(은행주면 은행 ETF). 시장이나 업종 가운데 하나만 겁에 질려도 시장 공포로 본다.
두 JSON 모두 [["2026-01-02", 고가, 저가, 종가], ...], 오래된 날부터.
daily는 60거래일 이상 권장, vix는 1년치, index는 200거래일 이상.
"""
import argparse, datetime as dt, json, statistics as st


def analyze(daily, market, kind, buy_line, sell_line=None, extra=None):
    if len(daily) < 23:
        return {"error": "일봉이 23개 미만이라 단계 판정 불가"}
    t = [dt.date.fromisoformat(x[0]) for x in daily]
    h, l, c = ([x[k] for x in daily] for k in (1, 2, 3))
    mt = {x[0]: j for j, x in enumerate(market)}
    ml, mc = [x[2] for x in market], [x[3] for x in market]
    win = lambda s, i, n: s[max(0, i - n + 1):i + 1]
    fear = lambda lo, cl: [(max(win(cl, i, 22)) - lo[i]) / max(win(cl, i, 22)) * 100 for i in range(len(cl))]
    vf = fear(l, c)
    heat = [(h[i] - min(win(c, i, 22))) / min(win(c, i, 22)) * 100 for i in range(len(c))]
    mvf = fear(ml, mc) if kind == "index" else None
    # 기준선 = "20일 평균+2표준편차"와 "50일 최고의 85%" 가운데 낮은 쪽. 켜질 때도 가라앉을 때도 같은 선을 쓴다
    thr = lambda s, i: min(st.mean(win(s, i, 20)) + 2 * st.pstdev(win(s, i, 20)), 0.85 * max(win(s, i, 50)))
    spike = lambda s, i: s[i] >= thr(s, i)
    et = {x[0]: j for j, x in enumerate(extra or [])}
    evf = fear([x[2] for x in extra], [x[3] for x in extra]) if extra else None

    def wr(i):
        hh, ll = max(win(h, i, 14)), min(win(l, i, 14))
        return -100 * (hh - c[i]) / (hh - ll) if hh > ll else -50

    def mkt(i, hot):  # 업종 지수는 공포에만 쓴다
        a, k = base(i, hot), et.get(daily[i][0])
        b = spike(evf, k) if not hot and k is not None and k >= 21 else None
        return a if b is None else b if a is None else a or b

    def base(i, hot):  # 자료가 모자라면 None(확인 불가)
        j = mt.get(daily[i][0])
        if j is None:
            return None
        if kind == "vix":
            w = sorted(win(mc, j, 252))
            if len(w) < 100:
                return None
            return mc[j] <= w[int(.1 * len(w)) - 1] if hot else mc[j] >= w[int(.9 * len(w))]
        if hot:
            return mc[j] >= 1.15 * st.mean(win(mc, j, 200)) if j >= 199 else None
        return spike(mvf, j) if j >= 21 else None

    week = lambda i: t[i].isocalendar()[:2]

    def rule20(i, hot):
        """한 주를 마칠 때 확인한다. 확인된 뒤에는 다음 주에도 그 폭이 이어지는 날까지 켜 둔다."""
        far = lambda k: c[k] >= 1.2 * min(win(c, k, 22)) if hot else c[k] <= .8 * max(win(c, k, 22))
        if not far(i):
            return False
        if week(i + 1) != week(i) if i + 1 < len(t) else t[i].weekday() == 4:
            return True
        before = next((k for k in range(i - 1, -1, -1) if week(k) != week(i)), None)
        return before is not None and far(before)

    def parts(i, hot):
        return {"stock": spike(heat if hot else vf, i), "market": mkt(i, hot), "rule20": rule20(i, hot)}

    def two(i, hot):
        return sum(bool(v) for v in parts(i, hot).values()) >= 2

    i = len(c) - 1
    recent = lambda hot: any(two(k, hot) for k in range(max(21, i - 9), i + 1))
    calm = (vf[i] < vf[i-1] and vf[i] < thr(vf, i)) or (min(wr(k) for k in range(i-5, i)) < -80 and wr(i) > -50) \
        or c[i] > max(c[i-20:i])
    cool = (heat[i] < heat[i-1] and heat[i] < thr(heat, i)) or (max(wr(k) for k in range(i-5, i)) > -20 and wr(i) < -50) \
        or c[i] < min(c[i-20:i])
    b1 = c[i] <= buy_line
    s1 = sell_line is not None and c[i] >= sell_line
    out = {"date": daily[i][0], "close": c[i],
           "buy": {"s1": b1, "s2": two(i, False), "s2_recent": recent(False), "s3": recent(False) and calm,
                   "parts": parts(i, False)},
           "sell": {"s1": s1}, "season": t[i].month in (11, 12, 1, 2, 3, 4),
           "chart": {"dates": [daily[max(0, i - 59)][0], daily[i][0]], "close": c[-60:],
                     "fear": [round(v, 2) for v in vf[-60:]],
                     "line": [round(thr(vf, k), 2) for k in range(max(0, i - 59), i + 1)]}}
    if s1:  # 매도선 아래에서는 과열 신호를 보지 않는다
        out["sell"].update(s2=two(i, True), s2_recent=recent(True), s3=recent(True) and cool, parts=parts(i, True))
    return out


def self_test():
    d0 = dt.date(2025, 1, 1)
    days = [d0 + dt.timedelta(k) for k in range(500)]
    days = [str(d) for d in days if d.weekday() < 5][:300]
    flat = [[d, 101, 99, 100] for d in days]
    vix = [[d, 15, 15, 15 + (k % 7) * .1] for k, d in enumerate(days)]
    crash = [r[:] for r in flat]
    for n, k in enumerate(range(295, 300)):
        p = 95 - n * 5; crash[k] = [days[k], p + 1, p - 1, p]; vix[k] = [days[k], 40, 40, 40 + n]
    x = analyze(crash, vix, "vix", 80, 200)
    assert x["buy"]["s1"] and x["buy"]["s2"] and "s2" not in x["sell"]
    y = analyze(crash, vix, "vix", 50)
    assert not y["buy"]["s1"]
    assert analyze(flat[:10], vix, "vix", 50).get("error")
    up = [r[:] for r in flat]
    for n, k in enumerate(range(295, 300)):
        p = 105 + n * 5; up[k] = [days[k], p + 1, p - 1, p]
    z = analyze(up, flat, "index", 50, 120)
    assert z["sell"]["s1"] and z["sell"]["parts"]["stock"]
    calm_vix = [[d, 15, 15, 15 + (k % 7) * .1] for k, d in enumerate(days)]
    assert analyze(crash, calm_vix, "vix", 80, extra=crash)["buy"]["parts"]["market"]      # 업종 지수만 겁에 질려도 켜진다
    low = [r[:] for r in flat[:293]] + [[days[k], 71, 69, 70] for k in range(293, 300)]
    ks = [k for k in range(294, 300) if dt.date.fromisoformat(days[k]).weekday() < 4 and dt.date.fromisoformat(days[k - 1]).weekday() == 4]
    assert all(analyze(low[:k + 1], calm_vix, "vix", 80)["buy"]["parts"]["rule20"] for k in ks) and ks  # 금요일에 확인되면 월요일에도 이어진다
    return "tests pass"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("daily", nargs="?"); ap.add_argument("market", nargs="?")
    ap.add_argument("--market", dest="kind", choices=("vix", "index"), default="vix")
    ap.add_argument("--extra", help="업종 지수 daily.json (예: 은행 ETF)")
    ap.add_argument("--buy-line", type=float); ap.add_argument("--sell-line", type=float)
    ap.add_argument("--out", help="그래프 자료까지 담은 결과를 저장할 파일")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        print(self_test())
    elif not (a.daily and a.market and a.buy_line):
        ap.error("daily.json, market.json, --buy-line이 필요합니다")
    else:
        o = analyze(json.load(open(a.daily)), json.load(open(a.market)), a.kind, a.buy_line, a.sell_line, json.load(open(a.extra)) if a.extra else None)
        if a.out:
            json.dump(o, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
        print(json.dumps({k: v for k, v in o.items() if k != "chart"}, ensure_ascii=False, indent=2))
