#!/usr/bin/env python3
"""Yahoo 비공식 차트 주소에서 주가를 받아 daily/monthly/market.json으로 저장.

python3 fetch_prices.py 069500.KS --market 069500.KS --out data/
"""
import argparse, datetime as dt, json, os, time, urllib.parse, urllib.request


def chart(sym, rng, itv):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval={itv}"
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    q, off = r["indicators"]["quote"][0], r["meta"].get("gmtoffset", 0)
    rows = []
    for t, h, l, c in zip(r["timestamp"], q["high"], q["low"], q["close"]):
        if None not in (h, l, c):
            d = dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()  # 거래소 현지 날짜
            rows.append((d, h, l, c))
    # 장이 아직 안 끝난 오늘 값은 종가가 아니므로 뺀다
    reg = r["meta"].get("currentTradingPeriod", {}).get("regular", {})
    if itv == "1d" and rows and reg and time.time() < reg["end"]:
        today = dt.datetime.fromtimestamp(reg["start"] + off, dt.timezone.utc).date()
        rows = [x for x in rows if x[0] < today]
    return rows


def month_end(d):
    return (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("symbol"); ap.add_argument("--market", required=True); ap.add_argument("--out", default=".")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    day = lambda s: [[str(d), h, l, c] for d, h, l, c in chart(s, "1y", "1d")]
    daily = day(a.symbol)
    last = dt.date.today()
    # 아직 끝나지 않은 이번 달은 뺀다
    monthly = {str(month_end(d)): c for d, _, _, c in chart(a.symbol, "10y", "1mo") if month_end(d) < last}
    for name, v in (("daily", daily), ("monthly", list(monthly.items())), ("market", day(a.market))):
        json.dump(v, open(os.path.join(a.out, name + ".json"), "w"))
        print(name, len(v), "개", v[0][0], "~", v[-1][0])
