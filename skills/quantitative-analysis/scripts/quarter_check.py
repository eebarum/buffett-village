#!/usr/bin/env python3
"""이상한 분기 알림: 가장 최근 분기의 원가율·판매관리비율·영업이익률·영업외손익이 평소와 크게 다른지 본다.
  python3 quarter_check.py US KO --out check.json        (KR은 환경변수 DART_KEY, HK·CN도 같다)
  python3 quarter_check.py KR 041830 --out check.json --why why.json
  python3 quarter_check.py --self-test
report.json에 "check":"check.json"을 적으면 알림이 있을 때만 수익성 칸 맨 위에 나온다. 판정과 매수선은 바꾸지 않는다. 금융사는 만들지 않는다.

규칙(회사마다 바꾸지 않는다). 아래가 모두 맞으면 알린다:
  ① 최근 분기 값이 그 앞 12개 분기(8개 이상 있어야 한다)의 가장 낮은 값과 가장 높은 값 밖에 있다
  ② 가운데 값에서 평소 흔들림(중앙값 절대편차 × 1.4826)의 2.5배 넘게 떨어져 있다
  ③ 가운데 값과 매출의 3%p 넘게 차이 난다
  ④ 바로 앞 분기와도 3%p 넘게 차이 난다(서서히 좋아지거나 나빠지는 회사는 이상한 분기가 아니라 추세다)
  ⑤ 1년 전 같은 분기와도 3%p 넘게 차이 난다(해마다 같은 철에 높아지는 회사는 이상한 것이 아니다)
홍콩 회사처럼 반년마다 내면 반년으로 센다(6개 이상). 2.5배와 3%p는 정해 둔 값이다.
영업이익률이 원가율이나 판매관리비율 때문에 튀었으면 원인 쪽만 알린다.
**알림이 뜨면 반드시 이유를 찾는다**: 분기보고서 주석 → 인터넷 검색(회사 이름 + 분기 + 항목) 순서. 찾으면 --why {"cogs":{"ko":"…","en":"…","src":[["이름","주소","날짜"]]}}로 넣어 다시 돌린다. 못 찾으면 보고서에 '이유를 찾지 못함'으로 나온다."""
import argparse, datetime as dt, json, os, pathlib, re, statistics as st, sys

SIB = pathlib.Path(__file__).resolve().parents[2] / "buy-sell" / "scripts"
sys.path.insert(0, str(SIB))
FIN = {"KR": ("64", "65", "66"), "US": ("60", "61", "62", "63")}
US = {"cogs": ("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization"), "sga": ("SellingGeneralAndAdministrativeExpense",)}
NAME = {"cogs": ("원가율", "Cost of sales"), "sga": ("판매·관리비율", "Selling and admin costs"), "om": ("영업이익률", "Operating margin"), "non": ("영업외손익(매출 대비)", "Non-operating result (of sales)")}
day = dt.date.fromisoformat
months = lambda a, b: round((day(b) - day(a)).days / 30.44)


def singles(C, years):
    """연초부터 쌓은 값 {끝날: {항목: 값}}과 사업연도 끝날들 → 기간 하나짜리 [(끝날, 개월, 값들)]"""
    out, ends = [], sorted(C)
    fy = lambda e: next((y for y in years if e <= y), None)
    def start(e):
        y = fy(e)
        if y: p = [z for z in years if z < y]; return p[-1] if p else None
        return years[-1]
    for e in ends:
        s = start(e)
        if s is None or months(s, e) > 12: continue
        p = [z for z in ends if s < z < e]; a = p[-1] if p else s; m = months(a, e)
        out.append((e, m, {k: None if v is None or (p and C[p[-1]].get(k) is None) else v - (C[p[-1]][k] if p else 0) for k, v in C[e].items()}))
    return out


def kr(D, fl, tick, cache):
    key = os.environ["DART_KEY"]; corp = fl.get("https://dart.fss.or.kr/corp/searchExistAll.ax", cache, data=f"textCrpNm={tick}").strip(); C = {}
    def sheet(y, c):
        for fs in ("CFS", "OFS"):
            L = json.loads(fl.get(f"https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json?crtfc_key={key}&corp_code={corp}&bsns_year={y}&reprt_code={c}&fs_div={fs}", cache)).get("list") or []
            if L: return L
        return []
    last = max(a["end"] for a in D["annual"] + D["quarters"]); y1 = int(last[:4])
    for y in range(y1 - 4, y1 + 1):
        for c, e in (("11013", "03-31"), ("11012", "06-30"), ("11014", "09-30"), ("11011", "12-31")):
            if f"{y}-{e}" > last: continue
            L = sheet(y, c)
            if not L: continue
            q = fl.kr_line(L, c != "11011"); q["cogs"] = q["sga"] = None
            for x in L:
                n = re.sub(r"[^가-힣]", "", x["account_nm"]); v = fl.num(x.get("thstrm_add_amount") if c != "11011" and fl.num(x.get("thstrm_add_amount")) is not None else x.get("thstrm_amount"))
                if x["sj_div"] in ("IS", "CIS") and v is not None:
                    if n == "매출원가" and q["cogs"] is None: q["cogs"] = v
                    if re.fullmatch("판매비와(일반)?관리비", n) and q["sga"] is None: q["sga"] = v
            C[f"{y}-{e}"] = {k: q.get(k) for k in ("rev", "cogs", "sga", "op", "pbt")}
    return singles(C, [f"{y}-12-31" for y in range(y1 - 5, y1 + 1) if f"{y}-12-31" <= last or y < y1])


def us(D, fl, tick, cache):
    ua = os.environ.get("SEC_UA", "buffett-village research contact@example.com")
    cik = next(v["cik_str"] for v in json.loads(fl.get("https://www.sec.gov/files/company_tickers.json", cache, ua)).values() if v["ticker"] == tick.upper().replace(".", "-"))
    G = json.loads(fl.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", cache, ua))["facts"].get("us-gaap") or {}; T = {**{k: fl.TAG[k] for k in ("rev", "op", "pbt")}, **US}
    Y = [a["end"] for a in D["annual"]]; out = {}
    for k, tags in T.items():
        for t in tags:
            V = {}
            for x in (G.get(t) or {}).get("units", {}).get("USD", []):
                if x.get("form", "")[:4] in ("10-K", "10-Q") and "start" in x and ((x["start"], x["end"]) not in V or x["filed"] >= V[x["start"], x["end"]][1]): V[x["start"], x["end"]] = (x["val"], x["filed"])
            for (a, b), (v, _f) in V.items():
                if 2 <= months(a, b) <= 4 and (day(b) - day(a)).days > 75: out.setdefault(b, {}).setdefault(k, v)
            for y in Y:  # 넷째 분기 = 한 해 − 아홉 달
                f = next(((a, v[0]) for (a, b), v in V.items() if b == y and months(a, b) in (12, 13)), None); n = f and next((v[0] for (a, b), v in V.items() if a == f[0] and months(a, b) == 9), None)
                if n is not None: out.setdefault(y, {}).setdefault(k, f[1] - n)
    return [(e, 3, {k: out[e].get(k) for k in T}) for e in sorted(out)]


def east(D, land, fl, cache):
    import filings_hk as fh
    sym = D["twin"] or D["sym"]; cn = not sym.endswith(".HK"); by, C = {}, {}
    if cn:
        for r in fh.rows("RPT_F10_FINANCE_GINCOME", sym.replace(".SS", ".SH"), cache):
            g = lambda *n: sum(r.get(x) or 0 for x in n); C[r["REPORT_DATE"][:10]] = dict(rev=r.get("OPERATE_INCOME"), cogs=r.get("OPERATE_COST"), sga=g("SALE_EXPENSE", "MANAGE_EXPENSE") or None, op=r.get("OPERATE_PROFIT"), pbt=r.get("TOTAL_PROFIT"))
    else:
        for r in fh.rows("RPT_HKF10_FN_INCOME_PC", sym.split(".")[0].zfill(5) + ".HK", cache):
            if r["AMOUNT"] is not None: by.setdefault(r["REPORT_DATE"][:10], {})[r["STD_ITEM_NAME"]] = r["AMOUNT"]
        for e, d in by.items():
            s = [abs(d[x]) for x in ("销售及分销费用", "行政开支") if d.get(x)]; c = fh.get(d, ("营运支出", "销售成本")); rev = fh.get(d, fh.HK["rev"]); m = d.get("毛利")
            C[e] = dict(rev=rev, cogs=rev - m if None not in (rev, m) else abs(c) if c else None, sga=sum(s) or None, op=fh.get(d, fh.HK["op"]), pbt=fh.get(d, fh.HK["pbt"]))
    Y = [a["end"] for a in D["annual"]]; return singles({e: v for e, v in C.items() if e > Y[max(0, len(Y) - 7)]}, Y[max(0, len(Y) - 7):])


def ratios(S):
    """가장 최근 기간과 길이가 같은 것만 남겨 매출 대비 비율로 바꾼다."""
    S = [s for s in S if s[2].get("rev") and s[2]["rev"] > 0]
    if not S: return []
    m = S[-1][1]; d = lambda a, b: None if a is None else a / b; out = []
    for e, k, v in S:
        if abs(k - m) <= 1: out.append(dict(end=e, months=k, rev=v["rev"], cogs=d(v.get("cogs"), v["rev"]), sga=d(v.get("sga"), v["rev"]), om=d(v.get("op") if v.get("op") is not None else v.get("pbt"), v["rev"]), non=None if None in (v.get("op"), v.get("pbt")) else (v["pbt"] - v["op"]) / v["rev"]))
    return out


def odd(H, x, need=8, year=4):
    """H 앞 기간 값들, x 이번 값. 튀었으면 (가운데 값, 낮은 값, 높은 값)."""
    ago = H[-year] if len(H) >= year else None; H = [h for h in H if h is not None]
    if x is None or len(H) < need: return None
    c = st.median(H); s = 1.4826 * st.median(abs(h - c) for h in H)
    return (c, min(H), max(H)) if not min(H) <= x <= max(H) and abs(x - c) > 2.5 * s and abs(x - c) > .03 and abs(x - H[-1]) > .03 and (ago is None or abs(x - ago) > .03) else None


def analyze(R, why=None):
    if not R: return dict(error="분기 기록이 없음")
    z = R[-1]; n, need = (12, 8) if z["months"] <= 4 else (8, 6); P = R[-1 - n:-1]; A = []
    if max(sum(p[k] is not None for p in P) for k in ("cogs", "sga", "om")) < need: return dict(error=f"비교할 지난 기간이 {need}개가 안 됨")
    for k in ("cogs", "sga", "om", "non"):
        o = odd([p[k] for p in P], z[k], need, 4 if z["months"] <= 4 else 2)
        if o: A.append(dict(key=k, now=round(z[k], 4), usual=round(o[0], 4), low=round(o[1], 4), high=round(o[2], 4), money=(z[k] - o[0]) * z["rev"], why=(why or {}).get(k)))
    if any(a["key"] in ("cogs", "sga") for a in A): A = [a for a in A if a["key"] != "om"]
    return dict(end=z["end"], months=z["months"], rev=z["rev"], alerts=A, rows=[{k: None if r[k] is None else r[k] if k in ("end", "rev") else round(r[k], 4) for k in ("end", "rev", "cogs", "sga", "om", "non")} for r in P + [z]])


def run(land, tick, cache, why=None):
    import filings as fl
    land = land.upper()
    if land not in ("KR", "US", "HK", "CN"): return dict(error="한국·미국·홍콩·중국 본토만 된다")
    D = fl.load(land, tick, cache); i = D.get("ind") or {}
    if D.get("hand"): return dict(error="손으로 옮긴 연간 장부만 있어 분기를 보지 못한다")
    if str(i.get("code") or "")[:2] in FIN.get(land, ()) or land in ("HK", "CN") and re.search("银行|保险|证券|金融|信托", str(i.get("industry") or "")): return dict(error="금융사는 원가와 영업이익의 뜻이 달라 보지 않는다")
    f = analyze(ratios(us(D, fl, tick, cache) if land == "US" else kr(D, fl, tick, cache) if land == "KR" else east(D, land, fl, cache)), why)
    return f if f.get("error") else dict(f, name=D.get("name") or tick, land=land, tick=tick)


CUR = {"US": ("억 달러", "billion dollars"), "KR": ("억 원", "billion won"), "HK": ("억 위안", "billion yuan"), "CN": ("억 위안", "billion yuan")}


def when(q, en):
    y, m = q["end"][:4], int(q["end"][5:7]); return f"the {q['months']} months to {q['end'][:7]}" if en else f"{y}년 {m}월까지 {q['months']}개월"


def blocks(q, en=False):
    """보고서 수익성 칸 맨 위. 알림이 없으면 빈 목록."""
    _ = lambda k, e: e if en else k; out = []; p = lambda v: f"{v * 100:.1f}%".replace("-", "−")
    for a in q["alerts"]:
        nm = NAME[a["key"]][en]; up = a["now"] > a["usual"]; good = up == (a["key"] in ("om", "non")); m = abs(a["money"]) / (1e9 if en else 1e8); u = CUR[q["land"]][en]; m = f"{m:,.0f}" if m >= 10 else f"{m:,.1f}"
        s = _(f"{when(q, 0)}의 {nm}이 {p(a['now'])}예요. 평소({p(a['low'])}~{p(a['high'])}, 가운데 {p(a['usual'])})와 크게 달라요. 평소와 같았다면 이익이 약 {m}{u} {'적었을' if good else '많았을'} 거예요.",
              f"{nm} was {p(a['now'])} in {when(q, 1)}, far outside its usual {p(a['low'])} to {p(a['high'])} (median {p(a['usual'])}). At the usual level, profit would have been about {m} {u} {'lower' if good else 'higher'}.")
        w = a.get("why"); s += _(" **이유:** ", " **Why:** ") + (w.get("en" if en else "ko") or w.get("ko") or "") if w else _(" **이유를 찾지 못했어요.** 다음 분기에 되돌아오는지 확인하세요.", " **No reason found.** Check whether it reverses next quarter.")
        out.append(dict(t="box", title=_("⚠ 평소와 다른 분기예요", "⚠ An unusual quarter"), s=s))
    return out


def self_test():
    H = [dict(end=f"q{i}", months=3, rev=100.0, cogs=.22 + .02 * (i % 3 - 1), sga=.6 + .01 * (i % 2), om=.18, non=.0) for i in range(12)]; z = dict(end="2026-09-30", months=3, rev=100.0, cogs=.13, sga=.6, om=.27, non=-.2)
    q = analyze(H + [z]); assert [a["key"] for a in q["alerts"]] == ["cogs", "non"] and abs(q["alerts"][0]["money"] + 9) < 1e-6
    assert not analyze(H + [dict(z, cogs=.215, om=.185, non=.0)])["alerts"] and not analyze(H + [dict(z, cogs=.195, om=.19, non=.01)])["alerts"] and [a["key"] for a in analyze(H + [dict(z, cogs=.22, non=0)])["alerts"]] == ["om"]
    assert "error" in analyze(H[:5] + [z]) and analyze([dict(h, months=6) for h in H[:7]] + [dict(z, months=6)])["alerts"]
    assert odd([.49, .44, .45, .45] * 3, .50) is None and odd([.44, .45, .45, .45] * 3, .50)
    C = {"2025-03-31": dict(rev=10), "2025-06-30": dict(rev=30), "2025-12-31": dict(rev=100), "2026-03-31": dict(rev=12)}; assert [(e, m, v["rev"]) for e, m, v in singles(C, ["2024-12-31", "2025-12-31"])] == [("2025-03-31", 3, 10), ("2025-06-30", 3, 20), ("2025-12-31", 6, 70), ("2026-03-31", 3, 12)]
    for en in (False, True):
        b = blocks(dict(analyze(H + [z], dict(cogs=dict(ko="환율", en="currency"))), land="KR"), en); assert len(b) == 2 and ("currency" if en else "환율") in b[0]["s"] and ("No reason" if en else "찾지 못") in b[1]["s"]
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("land", nargs="?"); p.add_argument("tick", nargs="?"); p.add_argument("--out", default="check.json"); p.add_argument("--why"); p.add_argument("--cache", default="filings_cache"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test: self_test(); raise SystemExit
    if not a.tick: p.error("나라와 종목코드가 필요하다")
    q = run(a.land, a.tick, a.cache, json.load(open(a.why, encoding="utf-8")) if a.why else None)
    if q.get("error"): print("확인 안 함:", q["error"]); raise SystemExit(1)
    json.dump(q, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(q["name"], when(q, 0), "· 알림 없음" if not q["alerts"] else "")
    for b, x in zip(blocks(q), q["alerts"]):
        print("⚠", b["s"].replace("**", ""))
        if not x["why"]: print(f"  → 이유 찾기: 분기보고서 주석을 보고, 인터넷에서 \"{q['name']} {q['end'][:7]} 실적 {NAME[x['key']][0]}\"를 검색한다. 찾으면 --why로 넣는다({x['key']})")
