#!/usr/bin/env python3
"""Yahoo 비공식 차트 주소에서 주가를 받아 daily/monthly/market.json으로 저장.

python3 fetch_prices.py 069500.KS --market 069500.KS --out data/
"""
import argparse, datetime as dt, json, os, time, urllib.parse, urllib.request


ALT = {"000300.SS": "510300.SS"}  # CSI300 지수 → CSI300 ETF


def chart(sym, rng, itv):
    span = f"period1={int(time.time()) - rng * 31557600}&period2={int(time.time())}" if isinstance(rng, int) else f"range={rng}"  # 숫자면 몇 년
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?{span}&interval={itv}"
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    q, off = r["indicators"]["quote"][0], r["meta"].get("gmtoffset", 0)
    rows = []
    m = r["meta"]
    local = lambda t: dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()
    for t, h, l, c in zip(r["timestamp"], q["high"], q["low"], q["close"]):
        # 장이 끝나고 몇 시간 동안 Yahoo는 그날 종가를 비워 두고 meta에만 적는다. 날짜가 같을 때만 그 값을 쓴다
        if c is None and itv == "1d" and m.get("regularMarketPrice") and local(m.get("regularMarketTime", 0)) == local(t):
            c = m["regularMarketPrice"]
            h, l = max(h or c, c), min(l or c, c)
        if None not in (h, l, c):
            # 거래소 현지 날짜. 월봉 시각은 그 달 1일 0시라, 서머타임이 끼면 지난달로 밀리므로 반나절을 더한다
            d = dt.datetime.fromtimestamp(t + off + (43200 if itv == "1mo" else 0), dt.timezone.utc).date()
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
    ap.add_argument("symbol"); ap.add_argument("--market", required=True); ap.add_argument("--out", default="."); ap.add_argument("--twin", help="홍콩에 늦게 상장한 회사의 본토 심볼(예: 002714.SZ). 홍콩 상장 전 월말 값을 본토 주가 × 위안 환율로 채운다")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    day = lambda s: [[str(d), h, l, c] for d, h, l, c in chart(s, "1y", "1d")]
    daily = day(a.symbol)
    last = dt.date.today()
    # 아직 끝나지 않은 이번 달은 뺀다
    monthly = {str(month_end(d)): c for d, _, _, c in chart(a.symbol, 21, "1mo") if month_end(d) < last}
    if a.twin:
        first = min(monthly); fx = [{str(month_end(d)): c for d, _, _, c in chart(s, 21, "1mo")} for s in ("HKD=X", "CNY=X")]
        more = {k: c * fx[0][k] / fx[1][k] for d, _, _, c in chart(a.twin, 21, "1mo") if (k := str(month_end(d))) < first and k in fx[0] and k in fx[1]}
        monthly = {**more, **monthly}; print(f"홍콩 상장 전 {len(more)}개월은 {a.twin} 주가로 채움. 홍콩 주식은 본토보다 싸게 거래될 때가 많아 옛 배수가 높게 잡힌다")
    market = day(a.market)
    if len(market) < 100 and a.market in ALT:  # Yahoo가 지난 값을 주지 않는 지수는 그 지수를 따라가는 ETF로 대신한다
        print(a.market, "지난 값이 없어", ALT[a.market], "로 대신함")
        market = day(ALT[a.market])
    if not daily or not monthly or not market:
        raise SystemExit("주가를 받지 못함: 심볼을 확인하거나 잠시 뒤 다시 시도")
    for name, v in (("daily", daily), ("monthly", list(monthly.items())), ("market", market)):
        json.dump(v, open(os.path.join(a.out, name + ".json"), "w"))
        print(name, len(v), "개", v[0][0], "~", v[-1][0])
