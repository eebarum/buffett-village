#!/usr/bin/env python3
"""버티는 힘: 1년 안에 갚을 빚을 지금 가진 현금으로 갚고도, 가장 나빴던 해를 한 번 더 견디나.
  DART_KEY=… python3 runway.py KR 041830 --out runway.json [--hand hand.json]
  python3 runway.py US KO --out runway.json      (HK 0700, CN 000333도 된다. 금융사는 만들지 않는다)
  python3 runway.py --self-test
report.json에 "runway":"runway.json"을 적으면 안전성 칸에 붙는다. **판정과 매수선은 바꾸지 않는다.**

규칙(회사마다 바꾸지 않는다). 모두 가장 최근 장부:
  cash   지금 쓸 수 있는 돈 = 현금 + 1년 안에 현금이 되는 금융상품. 묶인 예금을 따로 적는 회사는 뺀다. 만기가 1년 넘는 채권은 later에 따로 적고 더하지 않는다
  soon   1년 안에 갚을 빚 = 이자 내는 빚(리스 포함) 가운데 유동부채에 든 것. 외상값은 넣지 않는다(장사하면 다시 생긴다). 리스 빚을 따로 안 적는 회사는 지난해 갚은 리스원금만큼 있다고 본다
  bad    나쁜 해의 1년 현금 = 지난 10년 중 (영업현금흐름 − 유지 투자) ÷ 매출이 가장 낮았던 해의 비율 × 최근 12개월 매출. 들어오는 돈이면 그해 실제 금액보다 크게 잡지 않는다(호황 매출에 곱하면 부푼다). 유지 투자 = 설비투자와 상각비 가운데 작은 쪽(나쁜 해에는 키우는 투자를 멈출 수 있다고 본다). 리스료는 soon에 들어 있어 또 빼지 않는다. 상장 첫해처럼 몇 달치뿐인 해는 뺀다
  left   cash − soon + bad. 0 이상이면 혼자 힘으로 버틴다. 0 아래면 그만큼 새로 빌리거나 만기를 늦춰야 한다
  months 매출이 완전히 멈추면 버티는 달 = (cash − soon) ÷ 한 달 비용. 비용 = 최근 12개월 매출 − 원가 − 영업이익(판매비·관리비·연구비). 원가에 든 공장 월급은 빠져 있어 실제로는 더 짧을 수 있다. 원가를 안 적는 회사는 비운다
못 읽은 것은 null로 두고 missing에 적는다. 사람이 공시에서 찾으면 --hand({"cash":1434e8,"soon":11e8,"why":"…"})로 넣는다."""
import argparse, json, os, pathlib, re, sys
import figures as fg

HK_CASH = ("现金及等价物", "短期存款", "短期投资", "交易性金融资产(流动)", "可供出售投资(流动)", "其他金融资产(流动)", "指定以公允价值记账之金融资产(流动)", "持有至到期投资(流动)")
CN_SOON = ("SHORT_LOAN", "SHORT_BOND_PAYABLE", "NONCURRENT_LIAB_1YEAR")
US_LIQ = ("ShortTermInvestments", "MarketableSecuritiesCurrent"); US_AFS = ("AvailableForSaleSecuritiesDebtSecuritiesCurrent", "AvailableForSaleSecuritiesCurrent", "DebtSecuritiesHeldToMaturityAmortizedCostAfterAllowanceForCreditLossCurrent", "HeldToMaturitySecuritiesCurrent")


def kr_lines(L, num):
    """장부를 위에서 아래로 읽으며 유동자산·유동부채 칸에 든 줄만 본다."""
    where, cash, soon, seen, any_soon, etc, ls = None, 0.0, 0.0, False, False, 0.0, False
    for x in L:
        if x["sj_div"] != "BS": continue
        n = re.sub(r"[^가-힣]", "", x["account_nm"]); v = num(x.get("thstrm_amount")) or 0.0
        if re.fullmatch("유동자산(합계|총계)?|비유동자산(합계|총계)?|유동부채(합계|총계)?|비유동부채(합계|총계)?|부채총계|자본총계|자산총계|부채|자본", n): where = re.sub("합계|총계", "", n); any_soon |= where == "유동부채"; continue
        if re.match("현금및?현금성자산|현금및?현금등가물|현금및?예치금", n) and not seen: cash += v; seen = True
        elif (where == "유동자산" and re.search("금융상품|금융자산|단기투자|유가증권|단기예금", n) or re.match("단기금융(상품|자산)|기타유동금융자산|유동(당기|상각|기타포괄|공정)", n)) and "비유동" not in n and not re.search("대여|파생|미수|채권|계약|금융업|사용제한|리스|보증금", n):
            cash += v
            if "기타" in n and "포괄" not in n: etc += v  # 회사마다 정기예금도, 보증금이나 받을 돈도 들어 있다
        elif re.search(fg.KR_DEBT, n) and not re.search("할인|발행차금|채권|자산|대여|미지급|파생|예수|비유동성부분", n) and (where == "유동부채" or where not in ("비유동부채",) and re.match("단기|유동", n)): soon += v; ls |= "리스" in n and v > 0
    return dict(cash=cash if seen else None, soon=soon if any_soon or soon else None, later=None, etc=etc or None, lease=ls)


def kr(D, fl, tick, cache, end):
    key = os.environ["DART_KEY"]; corp = fl.get("https://dart.fss.or.kr/corp/searchExistAll.ax", cache, data=f"textCrpNm={tick}").strip()
    c = {"03": "11013", "06": "11012", "09": "11014", "12": "11011"}[end[5:7]]
    for fs in ("CFS", "OFS"):
        L = json.loads(fl.get(f"https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json?crtfc_key={key}&corp_code={corp}&bsns_year={end[:4]}&reprt_code={c}&fs_div={fs}", cache)).get("list") or []
        if L: return kr_lines(L, fl.num)
    return dict(cash=None, soon=None, later=None)


def us_lines(G, end):
    def g(*names):
        for t in names:
            v = [x for x in (G.get(t) or {}).get("units", {}).get("USD", []) if x["end"] == end and x.get("form", "")[:4] in ("10-K", "10-Q")]
            if v: return max(v, key=lambda x: x["filed"])["val"]
    c = g("CashAndCashEquivalentsAtCarryingValue", "Cash", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"); liq = {g(t) for t in US_LIQ} - {None, 0} or {g(*US_AFS)} - {None}
    whole = g("CashCashEquivalentsAndShortTermInvestments")
    cash = None if c is None and whole is None else max((c or 0) + sum(liq), whole or 0)
    short = g("ShortTermBorrowings"); short = short if short is not None else (g("CommercialPaper") or 0) + (g("OtherShortTermBorrowings") or 0) or g("NotesPayableCurrent")
    cur = [g("DebtCurrent"), g("LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent"), short]; ls = (g("OperatingLeaseLiabilityCurrent") or 0) + (g("FinanceLeaseLiabilityCurrent") or 0)
    none = all(x is None for x in cur) and g("LongTermDebtNoncurrent", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligations") is not None  # 긴 빚은 있는데 1년 안에 갚을 몫을 못 읽음
    return dict(cash=cash, soon=max(cur[0] or 0, (cur[1] or 0) + (short or 0)) + ls, lease=ls > 0, later=g("MarketableSecuritiesNoncurrent", "AvailableForSaleSecuritiesDebtSecuritiesNoncurrent", "LongTermInvestments"), none=none)


def us(D, fl, tick, cache, end):
    ua = os.environ.get("SEC_UA", "buffett-village research contact@example.com")
    cik = next(v["cik_str"] for v in json.loads(fl.get("https://www.sec.gov/files/company_tickers.json", cache, ua)).values() if v["ticker"] == tick.upper().replace(".", "-"))
    return us_lines(json.loads(fl.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", cache, ua))["facts"].get("us-gaap") or {}, end)


def east_lines(d, cn, k, bond):
    g = lambda *n: sum(d.get(x) or 0 for x in n)
    if cn: return dict(cash=None if d.get("MONETARYFUNDS") is None else (g("MONETARYFUNDS", "LEND_FUND") + max(g("TRADE_FINASSET"), g("TRADE_FINASSET_NOTFVTPL"))) * k, soon=g(*CN_SOON) * k, later=None)
    return dict(cash=None if d.get("现金及等价物") is None else g(*HK_CASH) * k, soon=g("短期贷款", "融资租赁负债(流动)", *(("应付票据",) if bond else ())) * k, later=(g("中长期存款") or 0) * k or None, locked=g("受限制存款及现金") * k or None)


def east(D, fl, cache, z):
    import filings_hk as fh
    sym = D["twin"] or D["sym"]; cn = not sym.endswith(".HK"); d, bond = {}, False
    if cn:
        for x in ("BALANCE", "INCOME"):
            for r in fh.rows(f"RPT_F10_FINANCE_G{x}", sym.replace(".SS", ".SH"), cache):
                if r["REPORT_DATE"][:10] == z["end"]: d.update({a: b for a, b in r.items() if isinstance(b, (int, float))})
    else:
        for x in ("BALANCE", "INCOME"):
            for r in fh.rows(f"RPT_HKF10_FN_{x}_PC", sym.split(".")[0].zfill(5) + ".HK", cache):
                bond |= r["STD_ITEM_NAME"] == "应付票据(非流动)" and bool(r["AMOUNT"])
                if r["REPORT_DATE"][:10] == z["end"] and r["AMOUNT"] is not None: d[r["STD_ITEM_NAME"]] = r["AMOUNT"]
    base = fh.get(d, (fh.CN if cn else fh.HK)["rev"]); return east_lines(d, cn, z["rev"] / base if base and z["rev"] else 1.0, bond)


def year_cost(S):
    """quarter_check가 나눈 기간들 [(끝날, 개월, 값)]에서 최근 12개월의 (원가, 비용 = 매출 − 원가 − 영업이익). 못 만들면 None."""
    return window(S, None)


def window(S, end):
    S = [s for s in S if end is None or s[0] <= end]
    if not S or end and S[-1][0] != end: return None
    n, t = 0, dict(rev=0.0, cogs=0.0, op=0.0)
    for e, m, v in reversed(S):
        if any(v.get(k) is None for k in t): return None
        n += m; t = {k: t[k] + v[k] for k in t}
        if n >= 11: break
    return dict(t, cost=t["rev"] - t["cogs"] - t["op"]) if 11 <= n <= 13 else None


def analyze(D, m, rev, cost, end, hand=None):
    miss, h = [], hand or {}
    c, s = (h.get(k, m.get(k)) for k in ("cash", "soon"))
    if m.get("none") and "soon" not in h: s = None
    A = D["annual"]; stub = A[0]["fy"] if len(A) > 1 and A[0]["rev"] and A[1]["rev"] and A[0]["rev"] < .5 * A[1]["rev"] else None
    pay = A[-1]["lease"] if m.get("lease") is False and s is not None and "soon" not in h else None
    if pay: s += pay
    flow = {r["fy"]: (r["cfo"] - min(r["capex"], r["da"] if r["da"] is not None else r["capex"])) / r["rev"] for r in D["annual"] if r["fy"] > D["annual"][-1]["fy"] - 10 and r["rev"] and None not in (r["cfo"], r["capex"]) and r["fy"] != stub}
    w = min(flow, key=flow.get) if len(flow) >= 5 and rev else None; bad = None if w is None else min(flow[w] * rev, flow[w] * next(r["rev"] for r in A if r["fy"] == w)) if flow[w] > 0 else flow[w] * rev
    for k, v in (("cash", c), ("soon", s), ("bad", bad), ("cost", cost)):
        if v is None: miss.append(k)
    ok = None not in (c, s); left = c - s + bad if ok and bad is not None else None
    return dict(end=end, cash=c, soon=s, later=m.get("later"), locked=m.get("locked"), etc=None if "cash" in h else m.get("etc"), lease_guess=pay or None, bad=bad, bad_year=w, years=len(flow), left=left, cost=cost, months=round((c - s) / cost * 12, 1) if ok and cost and cost > 0 else None, missing=miss, hand=h.get("why"))


def run(land, tick, cache, hand=None):
    land = land.upper()
    if land not in fg.FIN: return dict(error="한국·미국·홍콩·중국 본토만 된다")
    D, fl = load(land, tick, cache)
    if fin(D, land): return dict(error="금융사는 현금에 고객 돈이 섞여 이 방법으로 재지 않는다: 17번의 자본비율을 본다")
    import quarter_check as qc
    z = D["quarters"][-1] if D["quarters"] and D["quarters"][-1]["end"] > D["annual"][-1]["end"] else D["annual"][-1]
    m = dict(cash=z["cash"], soon=z["soon"]) if D.get("hand") else us(D, fl, tick, cache, z["end"]) if land == "US" else kr(D, fl, tick, cache, z["end"]) if land == "KR" else east(D, fl, cache, z)
    rev = fl.ttm(D, "rev") if z["quarter"] else z["rev"]
    try: y = year_cost(periods(qc, D, fl, land, tick, cache))
    except (OSError, ValueError, KeyError, StopIteration): y = None
    return dict(analyze(D, m, rev or D["annual"][-1]["rev"], y and y["cost"], z["end"], hand), name=D.get("name") or tick, land=land, tick=tick)


def load(land, tick, cache, **k):
    if not fg.SIB.exists(): raise SystemExit("buy-sell 스킬이 같은 폴더에 있어야 한다")
    sys.path.insert(0, str(fg.SIB)); import filings as fl
    D = fl.load(land, tick, cache, **k)
    for z in D["annual"]:
        if z["end"][5:7] == "02" and int(z["end"][8:]) < 8: z["fy"] = int(z["end"][:4]) - 1
    return D, fl


def fin(D, land):
    i = D.get("ind") or {}
    return str(i.get("code") or "")[:2] in fg.FIN[land] or land in ("HK", "CN") and bool(re.search("银行|保险|证券|金融|信托", str(i.get("industry") or "")))


def periods(qc, D, fl, land, tick, cache):
    if D.get("hand"): return [(r["end"], 12, r) for r in D["annual"]]
    return qc.us(D, fl, tick, cache) if land == "US" else qc.kr(D, fl, tick, cache) if land == "KR" else qc.east(D, land, fl, cache)


long = lambda m: ("5년 넘게", "more than five years") if m > 60 else (f"약 {m:.0f}달", f"about {m:.0f} months")


def blocks(q, en=False):
    import quarter_check as qc
    _ = lambda k, e: e if en else k; u = qc.CUR[q["land"]][en]; J = ("가", "는") if u.endswith("달러") else ("이", "은")
    def w(v):
        x = abs(v) / (1e9 if en else 1e8)
        if x < .05: return _("없음", "none")
        if not en and x >= 1e4: return f"{x / 1e4:,.1f}{u.replace('억', '조')}"
        return f"{x:,.0f}{'' if not en else ' '}{u}" if x >= 10 else f"{x:,.1f}{'' if not en else ' '}{u}"
    if q["cash"] is None or q["soon"] is None: return [dict(t="note", s=_("버티는 힘: 현금이나 1년 안에 갚을 빚을 공시에서 읽지 못했어요.", "Staying power: cash or debt due within a year could not be read from the filings."))]
    c, s, b, l = q["cash"], q["soon"], q["bad"], q["left"]; y = q["bad_year"]
    R = [[_("지금 쓸 수 있는 돈", "Cash on hand"), w(c)], [_("1년 안에 갚을 빚", "Debt due within a year"), ("−" if s >= 5e6 else "") + w(s)]]
    if b is not None: R += [[_(f"나쁜 해가 오면 들어오거나 나갈 돈({y}년처럼)", f"A bad year (like {y}) {'brings in' if b >= 0 else 'burns'}"), ("+" if b >= 0 else "−") + w(b)], [_("그러고도 남는 돈", "Left after that"), ("−" if l < 0 else "") + w(l)]]
    if l is None: t = _("가진 돈으로 1년 안에 갚을 빚을 " + ("모두 갚을 수 있어요." if c >= s else "다 갚지 못해요."), "Cash on hand " + ("covers" if c >= s else "does not cover") + " the debt due within a year.")
    elif l >= 0: t = _(f"1년 안에 갚을 빚을 다 갚고, {y}년 같은 나쁜 해를 한 번 더 겪어도 {w(l)}{J[0]} 남아요.", f"After repaying the debt due within a year and living through another year like {y}, {w(l)} would be left.")
    else: t = _(f"{y}년 같은 나쁜 해가 오면 {w(l)}{J[0]} 모자라요. 그만큼 새로 빌리거나 갚을 날을 늦춰야 해요.", f"In another year like {y}, it would be {w(l)} short. It would have to borrow that much or push back repayments.")
    n = []
    if q["months"] is not None and q["months"] > 0: n.append(_(f"매출이 완전히 멈춰도 판매비와 관리비를 {long(q["months"])[0]} 낼 수 있어요. 공장 월급처럼 원가에 든 비용은 빠져 있어요.", f"If sales stopped completely, it could pay its selling, admin and research costs for {long(q["months"])[1]}. Costs inside cost of sales, such as factory wages, are not counted."))
    if q.get("later"): n.append(_(f"만기가 1년 넘게 남은 채권과 투자 {w(q['later'])}{J[1]} 더하지 않았어요.", f"Another {w(q['later'])} in longer-term securities and investments is not counted."))
    if q.get("locked"): n.append(_(f"마음대로 못 쓰는 예금 {w(q['locked'])}{J[1]} 뺐어요.", f"Restricted deposits of {w(q['locked'])} are left out."))
    if b is not None and q["years"] < 10: n.append(_(f"나쁜 해는 {q['years']}년 기록에서 골랐어요.", f"The bad year was picked from {q['years']} years of records."))
    if q.get("etc") and q["etc"] > .2 * c: n.append(_(f"쓸 수 있는 돈 가운데 {w(q['etc'])}{J[1]} 장부에 '기타 금융자산'으로만 적혀 있어요. 보증금이나 받을 돈이 섞였을 수 있어요.", f"{w(q['etc'])} of the cash is booked only as 'other financial assets' and may include deposits or receivables."))
    if q.get("lease_guess"): n.append(_("1년 안에 낼 리스료는 지난해 낸 만큼으로 어림했어요.", "Lease payments due within a year are estimated from last year's payments."))
    if q.get("hand"): n.append(q["hand"])
    return [dict(t="text", s=_("**버티는 힘:** ", "**Staying power:** ") + t), dict(t="table", head=["", ""], rows=R, num=True)] + ([dict(t="note", s=" ".join(n))] if n else [])


def self_test():
    num = lambda v: v; r = lambda n, v=0, s="BS": dict(sj_div=s, account_nm=n, thstrm_amount=v)
    k = kr_lines([r("유동 자산", 99), r("현금및현금성자산", 30), r("당기손익-공정가치 측정 금융자산", 10), r("파생상품금융자산", 5), r("비유동 자산", 99), r("기타포괄손익-공정가치 측정 금융자산", 7), r("유동 부채", 9), r("단기차입금", 4), r("유동성장기부채", 3), r("유동 리스부채", 1), r("매입채무", 50), r("비유동 부채"), r("사채", 20), r("비유동 리스부채", 2)], num)
    assert (k["cash"], k["soon"]) == (40, 8), k
    assert kr_lines([r("자산총계"), r("현금및현금성자산", 5), r("단기금융상품", 2), r("단기차입금", 3), r("장기차입금", 9)], num) == dict(cash=7, soon=3, later=None, etc=None, lease=False)
    f = lambda v: dict(units=dict(USD=[dict(end="e", form="10-K", filed="1", val=v)])); G = dict(CashAndCashEquivalentsAtCarryingValue=f(10), ShortTermInvestments=f(4), MarketableSecuritiesCurrent=f(2), CommercialPaper=f(3), LongTermDebtCurrent=f(5), OperatingLeaseLiabilityCurrent=f(1), MarketableSecuritiesNoncurrent=f(50))
    u = us_lines(G, "e"); assert (u["cash"], u["soon"], u["later"], u["none"]) == (16, 9, 50, False) and us_lines(dict(LongTermDebtNoncurrent=f(9)), "e")["none"]
    assert east_lines({"现金及等价物": 10, "受限制存款及现金": 3, "短期贷款": 4, "应付票据": 2}, False, 2, True) == dict(cash=20, soon=12, later=None, locked=6) and east_lines(dict(MONETARYFUNDS=5, TRADE_FINASSET=2, TRADE_FINASSET_NOTFVTPL=2, SHORT_LOAN=1), True, 1, False)["cash"] == 7
    A = [dict(fy=2016 + i, rev=100.0, cfo=-20.0 if i == 3 else 20.0, capex=30.0 if i == 5 else 5.0, da=5.0, lease=1.0) for i in range(10)]
    q = analyze(dict(annual=A), dict(cash=100, soon=30), 200.0, 60.0, "2026-09-30"); assert q["bad_year"] == 2019 and abs(q["bad"] + 50) < 1e-9 and abs(q["left"] - 20) < 1e-9 and q["months"] == 14 and not q["missing"]
    assert analyze(dict(annual=A[:3]), dict(cash=1, soon=2, none=True), 1, None, "e")["missing"] == ["soon", "bad", "cost"]
    G = [dict(r, cfo=20.0) for r in A]; x = analyze(dict(annual=[dict(A[0], rev=10.0, cfo=-90.0)] + G[1:]), dict(cash=100, soon=30, lease=False), 900.0, 60.0, "e"); assert x["bad"] == 15 and x["bad_year"] != 2016 and x["soon"] == 31 and x["lease_guess"] == 1
    P = lambda e, m, c=6: (e, m, dict(rev=10.0, cogs=c, op=1.0)); assert year_cost([P("a", 3)] * 5)["cost"] == 12 and year_cost([P("a", 3)] * 3) is None and year_cost([P("a", 3, None)] * 4) is None and year_cost([P("a", 6)] * 2)["cost"] == 6
    for en in (False, True):
        for x in (q, dict(q, left=-5e9, bad=-9e9), dict(q, left=None, bad=None), dict(q, cash=None)): assert blocks(dict(q, **x, land="KR"), en)
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("land", nargs="?"); p.add_argument("tick", nargs="?"); p.add_argument("--out", default="runway.json"); p.add_argument("--hand"); p.add_argument("--cache", default="filings_cache"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test: self_test(); raise SystemExit
    if not a.tick: p.error("나라와 종목코드가 필요하다")
    q = run(a.land, a.tick, a.cache, json.load(open(a.hand, encoding="utf-8")) if a.hand else None)
    if q.get("error"): print("만들지 않음:", q["error"]); raise SystemExit(1)
    json.dump(q, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(q["name"], q["end"])
    for b in blocks(q): print(*(" | ".join(r) for r in b["rows"]), sep="\n") if b["t"] == "table" else print(b["s"].replace("**", ""))
    if q["missing"]: print("못 읽은 것:", ", ".join(q["missing"]), "→ 공시에서 찾아 --hand로 넣는다")
    if (q.get("etc") or 0) > .2 * (q["cash"] or 1): print("확인: 분기보고서 주석에서 '기타 금융자산'에 정기예금이 얼마인지 보고, 아니면 빼서 --hand로 넣는다")
