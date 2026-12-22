#!/usr/bin/env python3
"""매수·매도 3단계 신호 (가격선 도달 -> 공포/과열 -> 꺾임).

signals.py daily.json market.json --market vix|index --buy-line 100 [--sell-line 200]
두 JSON 모두 [["2026-01-02", 고가, 저가, 종가], ...], 오래된 날부터.
daily는 60거래일 이상 권장, vix는 1년치, index는 200거래일 이상.
"""
import argparse, datetime as dt, json, statistics as st


def analyze(daily, market, kind, buy_line, sell_line=None):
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
    thr = lambda s, i: st.mean(win(s, i, 20)) + 2 * st.pstdev(win(s, i, 20))
    spike = lambda s, i: s[i] >= thr(s, i) or s[i] >= 0.85 * max(win(s, i, 50))

    def wr(i):
        hh, ll = max(win(h, i, 14)), min(win(l, i, 14))
        return -100 * (hh - c[i]) / (hh - ll) if hh > ll else -50

    def mkt(i, hot):  # 자료가 모자라면 None(확인 불가)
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

    def rule20(i, hot):  # 그 주 마지막 거래일에만 확인
        wd = t[i].weekday()
        end = t[i + 1].isocalendar()[:2] != t[i].isocalendar()[:2] if i + 1 < len(t) else wd == 4
        return end and (c[i] >= 1.2 * min(win(c, i, 22)) if hot else c[i] <= .8 * max(win(c, i, 22)))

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
    return "tests pass"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("daily", nargs="?"); ap.add_argument("market", nargs="?")
    ap.add_argument("--market", dest="kind", choices=("vix", "index"), default="vix")
    ap.add_argument("--buy-line", type=float); ap.add_argument("--sell-line", type=float)
    ap.add_argument("--out", help="그래프 자료까지 담은 결과를 저장할 파일")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        print(self_test())
    elif not (a.daily and a.market and a.buy_line):
        ap.error("daily.json, market.json, --buy-line이 필요합니다")
    else:
        o = analyze(json.load(open(a.daily)), json.load(open(a.market)), a.kind, a.buy_line, a.sell_line)
        if a.out:
            json.dump(o, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
        print(json.dumps({k: v for k, v in o.items() if k != "chart"}, ensure_ascii=False, indent=2))
