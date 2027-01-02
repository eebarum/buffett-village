#!/usr/bin/env python3
"""판정 숫자: 수익성·성장성·안전성 판정에 넣는 숫자를 공시에서 늘 같은 규칙으로 낸다. 경쟁사도 같은 규칙으로 잰다.
  python3 figures.py US APH --out fig.json --peers TEL,GLW --label "미국 커넥터 회사 2곳"
  DART_KEY=… python3 figures.py KR 041830 --out fig.json --peers 145720,228670 [--book]
  python3 figures.py --self-test
report.json에 "figures":"fig.json"을 적으면 render_report.py가 judge를 채운다. 미국(US)·한국(KR)·홍콩(HK)·중국 본토(CN)가 된다. 금융사는 만들지 않는다.
공시를 받는 일은 buy-sell 스킬의 filings.py가, 성장률 재는 일은 owner_earnings.py와 같은 식으로 한다.

규칙(회사마다 바꾸지 않는다):
  ret       장사에 넣은 돈 100원으로 번 돈(ROIC) = 영업이익 × (1 − 세율) ÷ 연초·연말 평균 묶인 돈. 최근 12개월, 못 만들면 지난 사업연도. 세율이 5~35%를 벗어나면 22%
  ret_mid   그 10년 가운데 값(5년 이상일 때)
  rote      순유형자산 100원으로 번 돈. rote.py가 그대로 계산한다. --book이면 업종 값도 이것으로 잰다(P/TBV로 보는 회사)
  eps_g10·eps_g5  주당순이익 성장률. 양 끝 세 해의 가운데 값(매수선에 쓰는 것과 같다). 적자가 끝에 걸리면 null
  rev_g5    매출 5년 성장률. 5년 전 사업연도 → 지난 사업연도
  cover     이자보상배율 = 영업이익 ÷ 실제로 낸 이자. 낸 이자를 안 적는 해는 이자비용. 최근 12개월, 못 만들면 지난 사업연도
  borrow    빌린 돈 비율 = 이자 내는 빚(리스 포함) ÷ (그 빚 + 자본총계). 가장 최근 장부. 자본이 0 이하면 1
  cover_worst·borrow_worst  지금을 뺀 지난 10년 중 가장 나빴던 값과 그 해
  losses    10년 중 순이익이 적자였던 해의 수
  리스 빚을 다른 줄에 섞어 적는 회사는 빌려 쓰는 자산(사용권자산) 금액으로 대신하고 notes에 적는다
  낸 이자가 빚의 0.5%도 안 되는 해는 이자가 덜 적힌 것으로 보고 비운다(리스 이자를 따로 적는 회사가 많다)
  미국 회사가 낸 이자를 더는 안 적으면(애플은 2024년부터) 10-K에 적힌 "앞으로 12개월 안에 낼 채권 이자"를 지금 값에만 쓰고 tell에 밝힌다
  홍콩: 낸 이자(경영·재무활동에 적힌 것을 더함), 없으면 금융비용. 분기에 낸 이자가 없으면 최근 12개월은 금융비용으로 잰다. 유동 '应付票据'는 회사채(비유동 应付票据)가 있는 회사에서만 빚으로 센다
  중국 본토: 현금흐름표에 이자가 따로 없어 손익계산서의 이자비용을 쓴다. 2018년 전에는 이 줄이 없어 비운다
  홍콩·중국 숫자는 동방재부가 공시를 옮긴 자료다. 큰 결정 전에는 원문과 견준다. 위안으로 장부를 쓰는 홍콩 상장사의 성장률에는 환율 변화가 섞인다(매수선과 같은 방식)
  리스 빚은 2019년 전 장부에는 없다. 그 전 해의 빌린 돈 비율은 낮게 보일 수 있다.
  업종 값은 경쟁사들의 가운데 값이다. 두 곳이 안 되면 내지 않는다.
못 읽은 것은 null로 두고 missing에 적는다. 추정하지 않는다. 사람이 공시에서 찾으면 --hand hand.json({"cover":12,"why":"…"})으로 넣는다."""
import argparse, datetime as dt, html, json, os, pathlib, re, statistics as st, sys

SIB = pathlib.Path(__file__).resolve().parents[2] / "buy-sell" / "scripts"
FIN = {"KR": ("64", "65", "66"), "US": ("60", "61", "62", "63"), "HK": (), "CN": ()}
r4 = lambda v: None if v is None else round(v, 4)
day = dt.date.fromisoformat


# ---------- 이자와 빚 ----------
def hand_extra(D):
    """손으로 옮긴 장부(접속이 막혔을 때)에서 이자와 빚."""
    return {r["end"]: dict(int=r["int"], src="hand" if r["int"] else None, debt=r["debt"], lease=0, est=False, eq=None, rou=r["rou"]) for r in D["annual"]}, None


def extra(D, fl, land, tick, cache):
    return hand_extra(D) if D.get("hand") else us_extra(D, fl, tick, cache) if land == "US" else kr_extra(D, fl, tick, cache) if land == "KR" else east_extra(D, land, cache)


US_INT = ("InterestPaidNet", "InterestPaid", "InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt", "InterestIncomeExpenseNonoperatingNet", "InterestIncomeExpenseNet")


def us_extra(D, fl, tick, cache):
    ua = os.environ.get("SEC_UA", "buffett-village research contact@example.com")
    m = json.loads(fl.get("https://www.sec.gov/files/company_tickers.json", cache, ua))
    cik = next(v["cik_str"] for v in m.values() if v["ticker"] == tick.upper().replace(".", "-"))
    X, t = us_lines(D, json.loads(fl.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", cache, ua))["facts"].get("us-gaap") or {})
    A = D["annual"]; z = X[A[-1]["end"]]
    if t is None and z["debt"] and not z["int"] and not X[A[-2]["end"]]["int"] and any(X[r["end"]]["int"] for r in A):  # 낸 이자를 적다가 그만둔 회사
        f = json.loads(fl.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", cache, ua))["filings"]["recent"]
        u = next((f"https://www.sec.gov/Archives/edgar/data/{cik}/{n.replace('-', '')}/{d}" for k, n, d, e in zip(f["form"], f["accessionNumber"], f["primaryDocument"], f["reportDate"]) if k == "10-K" and e == A[-1]["end"]), None)
        v = next12(fl.get(u, cache, ua)) if u else None
        if v: z.update(int=v, src="next12")
    return X, t


def next12(page):
    """10-K 글에서 '앞으로 12개월 안에 낼 채권 이자'를 찾는다. 달러, 없으면 None."""
    x = re.search(r"interest payments associated with[^.]{0,80}total(?:ed|s)? \$[\d.,]+ (?:b|m)illion, with \$([\d.,]+) (b|m)illion payable within 12 months", re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))))
    return float(x[1].replace(",", "")) * (1e9 if x[2] == "b" else 1e6) if x else None


def us_lines(D, G):
    def tag(t, flow):
        b = {}
        for x in (G.get(t) or {}).get("units", {}).get("USD", []):
            if x.get("form", "")[:4] not in ("10-K", "10-Q"): continue
            if flow:
                if "start" not in x: continue
                k = (x["end"], round((day(x["end"]) - day(x["start"])).days / 91.3))
            else: k = x["end"]
            if k not in b or x["filed"] >= b[k][1]: b[k] = (x["val"], x["filed"])
        return {k: v[0] for k, v in b.items()}
    ints, out = [tag(t, True) for t in US_INT], {}
    S = {t: tag(t, False) for t in ("LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities", "DebtCurrent", "LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent",
         "ShortTermBorrowings", "CommercialPaper", "OtherShortTermBorrowings", "NotesPayableCurrent", "OperatingLeaseLiability", "OperatingLeaseLiabilityNoncurrent", "OperatingLeaseLiabilityCurrent", "FinanceLeaseLiability", "FinanceLeaseLiabilityNoncurrent", "FinanceLeaseLiabilityCurrent",
         "OperatingLeaseRightOfUseAsset", "ConvertibleNotesPayableNoncurrent", "SeniorNotes", "NotesPayable", "DebtLongtermAndShorttermCombinedAmount", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest")}
    A, Q = D["annual"], D["quarters"]; ends = [a["end"] for a in A]
    def debt(e):
        g = lambda *n: next((S[t][e] for t in n if S[t].get(e) is not None), None)
        short = g("ShortTermBorrowings") if g("ShortTermBorrowings") is not None else (g("CommercialPaper") or 0) + (g("OtherShortTermBorrowings") or 0) or g("NotesPayableCurrent")
        cur = max(g("DebtCurrent") or 0, (g("LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent") or 0) + (short or 0))
        long_ = g("LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "ConvertibleNotesPayableNoncurrent")
        whole = g("DebtLongtermAndShorttermCombinedAmount", "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities", "LongTermDebt", "SeniorNotes", "NotesPayable")
        got = [x for x in (None if long_ is None else long_ + cur, None if whole is None else whole + (short or 0)) if x is not None]
        op = g("OperatingLeaseLiability"); op = op if op is not None else (g("OperatingLeaseLiabilityNoncurrent") or 0) + (g("OperatingLeaseLiabilityCurrent") or 0)
        est = not op and bool(g("OperatingLeaseRightOfUseAsset")); op = g("OperatingLeaseRightOfUseAsset") if est else op
        fi = g("FinanceLeaseLiability"); fi = fi if fi is not None else (g("FinanceLeaseLiabilityNoncurrent") or 0) + (g("FinanceLeaseLiabilityCurrent") or 0)
        if g("LongTermDebtAndCapitalLeaseObligations", "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities") is not None and g("LongTermDebtNoncurrent") is None: fi = 0  # 이미 들어 있다
        return max(got) + op + fi if got else cur + op + fi if cur else None, op + fi, est
    for r in A + Q:
        e, n = r["end"], 4 if not r["quarter"] else None
        v = None; src = None
        if n:
            for i, b in enumerate(ints):
                if b.get((e, 4)): v, src = abs(b[(e, 4)]), i; break
        d, ls, est = debt(e); tot = S["StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"].get(e)
        out[e] = dict(int=v, src=src, debt=d, lease=ls, est=est, eq=tot, rou=S["OperatingLeaseRightOfUseAsset"].get(e))
    # 최근 12개월 이자: 지난 한 해와 같은 줄로만 만든다
    a, q = A[-1]["end"], Q[-1]["end"] if Q and Q[-1]["end"] > A[-1]["end"] else None
    i = out[a]["src"]; t = None
    if q and i is not None:
        b = ints[i]; n = round((day(q) - day(a)).days / 91.3); p = next((k for k in b if k[1] == n and 355 <= (day(q) - day(k[0])).days <= 375), None)
        if b.get((q, n)) is not None and p and 1 <= n <= 3: t = abs(b[(a, 4)]) + abs(b[(q, n)]) - abs(b[p])
    return out, t


KR_DEBT = r"차입금|사채|리스부채|유동성장기부채|차입부채|기업어음|금융리스"


def kr_extra(D, fl, tick, cache):
    key = os.environ["DART_KEY"]; corp = fl.get("https://dart.fss.or.kr/corp/searchExistAll.ax", cache, data=f"textCrpNm={tick}").strip(); mem = {}
    def sheet(y, c):
        if (y, c) not in mem:
            mem[y, c] = []
            for fs in ("CFS", "OFS"):
                L = json.loads(fl.get(f"https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json?crtfc_key={key}&corp_code={corp}&bsns_year={y}&reprt_code={c}&fs_div={fs}", cache)).get("list") or []
                if L: mem[y, c] = L; break
        return mem[y, c]
    out = {}
    for r in D["annual"]:
        L, col = sheet(r["fy"], "11011"), "thstrm_amount"
        if not L: L, col = sheet(r["fy"] + 1, "11011"), "frmtrm_amount"
        out[r["end"]] = kr_lines(L, col, fl.num)
    Q, t = D["quarters"], None
    for r in Q: out[r["end"]] = kr_lines(sheet(r["fy"], r.get("code") or {"03": "11013", "06": "11012", "09": "11014"}[r["end"][5:7]]), "thstrm_amount", fl.num)
    a = D["annual"][-1]["end"]
    if Q and Q[-1]["end"] > a:
        p = next((x["end"] for x in Q[:-1] if 355 <= (day(Q[-1]["end"]) - day(x["end"])).days <= 375), None)
        v = [out[k] for k in (a, Q[-1]["end"], p)] if p else []
        if len(v) == 3 and all(x["int"] is not None and x["src"] == "CF" for x in v): t = v[0]["int"] + v[1]["int"] - v[2]["int"]
    return out, t


def kr_lines(L, col, num):
    f = [(re.sub(r"[^가-힣]", "", x["account_nm"]), num(x.get(col)), x["sj_div"]) for x in L]
    pay = {v for n, v, s in f if s == "CF" and v and re.search(r"이자(비용)?의?(지급|납부)|^이자지급|이자비용지급", n) and not re.search("수취|수익|배당", n)}
    exp = [v for n, v, s in f if s in ("IS", "CIS") and v and re.search(r"^이자비용$|금융비용이자|^이자비용유효이자율", n)]
    debt = [v for n, v, s in f if s == "BS" and v and re.search(KR_DEBT, n) and not re.search("할인|발행차금|채권|자산|대여|미지급|파생|예수", n)]
    ls = sum(v for n, v, s in f if s == "BS" and v and "리스부채" in n); rou = sum(v for n, v, s in f if s == "BS" and v and re.search("^사용권자산", n)); eq = next((v for n, v, s in f if s == "BS" and v and n == "자본총계"), None)
    nci = next((v for n, v, s in f if s == "BS" and v and re.search("^비지배(주주)?지분", n)), None); est = not ls and rou > 0
    return dict(int=sum(map(abs, pay)) if pay else abs(exp[0]) if exp else None, src="CF" if pay else "IS" if exp else None, debt=sum(debt) + (rou if est else 0) if f else None, lease=rou if est else ls, est=est, eq=eq, nci=nci, rou=None)


# 홍콩(HK)·중국 본토(CN): filings_hk.py가 받은 동방재부 장부에서 읽는다
HK_DEBT = ("短期贷款", "长期贷款", "应付票据(非流动)", "应付债券", "可转换票据及债券", "借入资本", "融资租赁负债(流动)", "融资租赁负债(非流动)", "可转换可赎回优先股")
CN_DEBT = ("SHORT_LOAN", "SHORT_BOND_PAYABLE", "NONCURRENT_LIAB_1YEAR", "LONG_LOAN", "BOND_PAYABLE", "LEASE_LIAB")


def east_extra(D, land, cache):
    import filings_hk as fh
    sym = D["twin"] or D["sym"]; cn = not sym.endswith(".HK"); by = {}
    if cn:
        for x in ("BALANCE", "INCOME", "CASHFLOW"):
            for r in fh.rows(f"RPT_F10_FINANCE_G{x}", sym.replace(".SS", ".SH"), cache): by.setdefault(r["REPORT_DATE"][:10], {}).update({c: v for c, v in r.items() if isinstance(v, (int, float))})
    else:
        for x in ("BALANCE", "INCOME", "CASHFLOW"):
            for r in fh.rows(f"RPT_HKF10_FN_{x}_PC", sym.split(".")[0].zfill(5) + ".HK", cache):
                if r["AMOUNT"] is not None: by.setdefault(r["REPORT_DATE"][:10], {})[r["STD_ITEM_NAME"]] = r["AMOUNT"]
    return east_lines(D, by, cn, (fh.CN if cn else fh.HK)["rev"], fh.get)


def east_lines(D, by, cn, rev, get):
    A, Q, out, alt = D["annual"], D["quarters"], {}, {}
    bond = not cn and any(d.get("应付票据(非流动)") for d in by.values())
    for r in A + Q:
        d = by.get(r["end"]) or {}; base = get(d, rev); k = r["rev"] / base if base and r["rev"] else None  # 장부를 옮길 때 쓴 환율을 그대로 쓴다
        if k is None: out[r["end"]] = dict(int=None, src=None, debt=None, lease=0, est=False, eq=None, rou=None); alt[r["end"]] = None; continue
        if cn:
            i, src = d.get("FE_INTEREST_EXPENSE"), "IS"; c = i; L = CN_DEBT; eq = d.get("TOTAL_EQUITY"); ls = d.get("LEASE_LIAB") or 0
        else:
            pay = [abs(d[n]) for n in ("已付利息(经营)", "已付利息(融资)") if d.get(n)]; c = d.get("融资成本"); i, src = (sum(pay), "CF") if pay else (c, "IS")
            L = HK_DEBT + (("应付票据",) if bond else ()); eq = next((d[n] for n in ("总权益", "净资产") if d.get(n) is not None), None); ls = sum(d.get(n) or 0 for n in HK_DEBT if "租赁" in n)
        out[r["end"]] = dict(int=abs(i) * k if i else None, src=src if i else None, debt=sum(d.get(n) or 0 for n in L) * k, lease=ls * k, est=False, eq=None if eq is None else eq * k, rou=None); alt[r["end"]] = abs(c) * k if c else None
    a, t = A[-1]["end"], None
    if Q and Q[-1]["end"] > a:
        p = next((x["end"] for x in Q[:-1] if 355 <= (day(Q[-1]["end"]) - day(x["end"])).days <= 375), None); e = [a, Q[-1]["end"], p]
        if p:
            same = len({out[x]["src"] for x in e}) == 1 and out[a]["src"]
            v = [out[x]["int"] if same else alt[x] for x in e]
            if None not in v: t = v[0] + v[1] - v[2]
    return out, t if t and t > 0 else None


# ---------- 계산 ----------
def analyze(D, X, t_int, fl, rote=None):
    A = [r for r in D["annual"] if r["rev"] and r["ni"] is not None]
    A = [r for k, r in enumerate(A) if not (k == 0 and len(A) > 1 and r["rev"] < .5 * A[1]["rev"])]  # 상장 첫해처럼 몇 달치뿐인 해
    if len(A) < 3: return dict(error="연간 기록이 3년이 안 됨")
    W, miss, notes, by = [r for r in A if r["fy"] > A[-1]["fy"] - 10], [], [], {r["fy"]: r for r in A}  # 중간이 빠진 회사가 옛날 해까지 끌어오지 않게
    Q = [q for q in D["quarters"] if q["end"] > A[-1]["end"]]; q = Q[-1] if Q else None
    p = next((x for x in D["quarters"] if q and 355 <= (day(q["end"]) - day(x["end"])).days <= 375), None)
    t = {k: fl.ttm(D, k) for k in ("op", "tax", "pbt")} if q else {}
    keep = lambda op, tx, pb: op * (1 - (lambda x: x if .05 <= x <= .35 else .22)((tx or 0) / pb if pb else .22))
    # 수익률
    roic = {}
    for r in W:
        z = by.get(r["fy"] - 1)
        if z and r["op"] is not None and r["ic"] and z["ic"] and r["ic"] + z["ic"] > 0: roic[r["fy"]] = keep(r["op"], r["tax"], r["pbt"]) / ((r["ic"] + z["ic"]) / 2)
    def ic(x):  # 분기 장부에 리스로 빌린 자산을 안 적는 회사는 지난 연말 값을 더한다
        a = next((X[r["end"]].get("rou") for r in reversed(A) if r["end"] <= x["end"]), None)
        return None if x["ic"] is None else x["ic"] + (a or 0 if X[x["end"]].get("rou") is None and a else 0)
    ret = asof = None
    if q and p and t.get("op") is not None and q["ic"] and p["ic"]: ret, asof = keep(t["op"], t["tax"], t["pbt"]) / ((ic(q) + ic(p)) / 2), q["end"]
    elif roic: ret, asof = roic[max(roic)], by[max(roic)]["end"]
    if ret is None: miss.append("ret")
    mid = st.median(roic.values()) if len(roic) >= 5 else None
    # 성장률
    e = {r["fy"]: (r["eps"] if r.get("eps") and r["ni"] and r.get("sh") and .5 < r["eps"] * r["sh"] / r["ni"] < 2 else r["ni"] / r["sh"] if r.get("sh") else None) for r in W}
    ys = sorted(y for y in e if e[y] is not None); md = lambda k: st.median(e[y] for y in k)
    cg = lambda a, b, n: (b / a) ** (1 / n) - 1 if a > 0 and b > 0 and n > 0 else None
    g10 = cg(md(ys[:3]), md(ys[-3:]), ys[-2] - ys[1]) if len(ys) >= 6 else None
    g5 = cg(md(ys[-8:-5]), md(ys[-3:]), ys[-2] - ys[-7]) if len(ys) >= 8 else None
    rv = cg(by[A[-1]["fy"] - 5]["rev"], A[-1]["rev"], 5) if A[-1]["fy"] - 5 in by else None
    miss += [k for k, v in (("eps_g10", g10), ("eps_g5", g5), ("rev_g5", rv)) if v is None]
    # 안전성
    cov, bor, thin = {}, {}, []
    full = lambda r: X[r["end"]].get("eq") if X[r["end"]].get("eq") is not None else (r["eq"] or 0) + (X[r["end"]].get("nci") or 0)
    def short(v, a, b):  # 낸 이자가 빚에 견줘 너무 적다
        d = [X[z["end"]]["debt"] for z in (a, b) if z and X.get(z["end"]) and X[z["end"]]["debt"] is not None]
        return bool(v and d and min(d) > 0 and v < .005 * min(d))
    for r in W:
        x = X[r["end"]]
        if short(x["int"], r, by.get(r["fy"] - 1)): thin.append(r["fy"])
        elif x["int"] and r["op"] is not None: cov[r["fy"]] = r["op"] / x["int"]
        if x["debt"] is not None and r["eq"] is not None: bor[r["fy"]] = 1.0 if full(r) <= 0 else x["debt"] / (x["debt"] + full(r))  if x["debt"] else 0.0
    z = q or A[-1]; x = X[z["end"]]
    if x["debt"] is None and q: z, x = A[-1], X[A[-1]["end"]]
    borrow = None if x["debt"] is None else 1.0 if full(z) <= 0 else x["debt"] / (x["debt"] + full(z))
    if full(z) <= 0: notes.append("자본이 0 이하라 빌린 돈 비율을 1로 둠")
    bn = z["end"]; now_y = A[-1]["fy"]
    if t_int and short(t_int, q, p): thin.append("최근 12개월"); t_int = None
    if t_int and t.get("op") is not None: cover, cn, cpast = t["op"] / t_int, q["end"], cov
    else: cover, cn, cpast = cov.get(now_y), A[-1]["end"], {y: v for y, v in cov.items() if y != now_y}
    bpast = bor if bn != A[-1]["end"] else {y: v for y, v in bor.items() if y != now_y}
    last2 = [X[r["end"]] for r in A[-2:]]
    free = cover is None and all(not v["int"] for v in last2) and not (x["debt"] or 0) - (x["lease"] or 0) > 0 and x["debt"] is not None
    if x["debt"] is None and all(not X[r["end"]]["int"] and not X[r["end"]]["debt"] for r in W): free, borrow, bor = True, 0.0, {}
    if cover is None and not free: miss.append("cover")
    if borrow is None: miss.append("borrow")
    if len(cpast) < 5 and not free: miss.append("cover_worst")
    wc, wb = min(cpast, key=cpast.get) if cpast else None, max(bpast, key=bpast.get) if bpast else None
    if len(W) < 10: notes.append(f"기록이 {len(W)}년뿐이라 10년 값은 있는 해로만 쟀다")
    if thin: notes.append(f"낸 이자가 빚의 0.5%도 안 돼 비운 때: {', '.join(map(str, thin))}. 리스 이자가 다른 줄에 있는지 주석에서 확인")
    if X[bn].get("est"): notes.append("리스 빚을 따로 안 적어 빌려 쓰는 자산(사용권자산) 금액으로 대신함")
    srcs = {X[r["end"]]["src"] for r in W if X[r["end"]]["int"]}
    tell = []
    if "next12" in srcs:
        srcs.discard("next12"); tell.append(["이자보상배수의 지금 값: 회사가 낸 이자를 더는 공시하지 않아, 앞으로 12개월 안에 낼 채권 이자로 쟀어요(기업어음 이자는 빠져 있어요)", "Interest cover today: the company no longer reports interest paid, so this uses the bond interest due in the next 12 months (commercial paper not included)"])
        notes.append(tell[0][0])
    if len(srcs) > 1: notes.append("해마다 이자 줄이 달라 낸 이자와 이자비용이 섞여 있음")
    gap = [str(r["fy"]) for r in W if r["fy"] not in cov and r["fy"] not in thin]
    if 2 <= len(cov) and gap and not free: notes.append(f"이자를 못 읽은 해: {', '.join(gap)}")
    bad = [r["fy"] for r in W if r["ni"] < 0]
    out = dict(ret=r4(ret), ret_mid=r4(mid), ret_years=len(roic), eps_g10=r4(g10), eps_g5=r4(g5), rev_g5=r4(rv), cover=None if cover is None else round(cover, 1), no_interest=bool(free), losses=len(bad), borrow=r4(borrow),
               cover_worst=round(cpast[wc], 1) if wc and (len(cpast) >= 5 or free) else None, borrow_worst=r4(bpast[wb]) if wb else None, loss_years=bad, span=[W[0]["fy"], W[-1]["fy"]])
    return dict(judge=out, rote=rote, ttm=dict(rev=fl.ttm(D, "rev"), op=t.get("op"), end=q["end"]) if q else None, asof=dict(ret=asof, cover=cn, borrow=bn, cover_worst=wc, borrow_worst=wb), missing=miss, notes=notes, tell=tell,
                years=[dict(fy=r["fy"], roic=r4(roic.get(r["fy"])), margin=r4(r["op"] / r["rev"]) if r["op"] is not None else None, rev=r["rev"], op=r["op"], ni=r["ni"], interest=X[r["end"]]["int"], debt=X[r["end"]]["debt"], equity=full(r), cover=None if r["fy"] not in cov else round(cov[r["fy"]], 1), borrow=r4(bor.get(r["fy"]))) for r in W])


def rote_rows(D, q, p):
    k = lambda r, s="": {"equity" + s: r["eq"] - r["hyb"], "intangibles" + s: r["ia"]}
    R = [dict(fy=r["fy"], ni=r["ni"], **k(r)) for r in D["annual"][-11:] if r["eq"] is not None]
    import filings as fl
    n = fl.ttm(D, "ni") if q and p else None
    return R + ([dict(ttm=True, end=q["end"], ni=n, **k(q), **k(p, "0"))] if n is not None else [])


def one(land, tick, cache):
    land = land.upper()
    if land not in FIN: return dict(error=f"{land}: 미국(US)·한국(KR)·홍콩(HK)·중국 본토(CN)만 된다")
    if not SIB.exists(): raise SystemExit("buy-sell 스킬이 같은 폴더에 있어야 한다")
    sys.path.insert(0, str(SIB)); import filings as fl, rote as rt
    D = fl.load(land, tick, cache)
    for z in D["annual"]:  # 2월 첫 주에 끝나는 해는 앞해다(홈디포·로우스·타겟). 그대로 두면 같은 해가 두 번 나온다
        if z["end"][5:7] == "02" and int(z["end"][8:]) < 8: z["fy"] = int(z["end"][:4]) - 1
    if D.get("light"): return dict(error="순유형자산만 받는 회사라 잴 수 없음")
    if str((D.get("ind") or {}).get("code") or "")[:2] in FIN[land] or land in ("HK", "CN") and re.search("银行|保险|证券|金融|信托", str((D.get("ind") or {}).get("industry") or "")): return dict(error="금융사(지주사 포함)는 이 숫자로 판정하지 않는다: 17번 금융사 모드를 쓴다", name=D.get("name"))
    X, t = extra(D, fl, land, tick, cache)
    q = D["quarters"][-1] if D["quarters"] and D["quarters"][-1]["end"] > D["annual"][-1]["end"] else None
    p = next((x for x in D["quarters"] if q and 355 <= (day(q["end"]) - day(x["end"])).days <= 375), None)
    ro = rt.analyze(rote_rows(D, q, p))
    f = analyze(D, X, t, fl, None if ro.get("error") else ro)
    return dict(f, name=D.get("name") or tick, land=land, tick=tick)


def industry(P, label, book):
    """경쟁사들의 가운데 값. 두 곳이 안 되는 숫자는 null."""
    ok = [p for p in P if not p.get("error")]
    md = lambda f: (lambda v: round(st.median(v), 4) if len(v) >= 2 else None)([x for x in (f(p) for p in ok) if x is not None])
    j = lambda k: md(lambda p: p["judge"].get(k)); ro = lambda k: md(lambda p: (p.get("rote") or {}).get(k))
    return dict(name=(f"{label} 중 {len(ok)}곳" if label and len(ok) < len(P) else label) or ", ".join(p["name"] for p in ok), ret=ro("last") if book else j("ret"), ret_mid=ro("mid") if book else j("ret_mid"), rev_g5=j("rev_g5"), borrow=j("borrow"), cover=j("cover"))


def self_test():
    sys.path.insert(0, str(SIB)); import filings as fl
    def mk(n=11, op=100, ni=75, eq=500, rev=lambda i: 1000 * 1.1 ** i, q=True, **k):
        g = lambda v, i: v(i) if callable(v) else v
        R = lambda y, e, qq, f=1: dict(fy=y, end=e, quarter=qq, rev=g(rev, y - 2015) * f, op=g(op, y - 2015) * f, pbt=100 * f, tax=25 * f, ni=g(ni, y - 2015) * f, eps=None, sh=10, eq=g(eq, y - 2015), ia=50, hyb=0, ic=500)
        A = [R(2015 + i, f"{2015 + i}-12-31", False) for i in range(n)]
        D = dict(annual=A, quarters=[R(2024 + i, f"{2024 + i}-09-30", True, .75) for i in (1, 2)] if q else [], name="T")
        X = {r["end"]: dict(int=k.get("int", 10), src="CF", debt=g(k.get("debt", 100), r["fy"] - 2015), lease=0, rou=None) for r in D["annual"] + D["quarters"]}
        return D, X
    D, X = mk(ni=lambda i: 75 * 1.1 ** i); a = analyze(D, X, 10, fl); j = a["judge"]
    assert abs(j["ret"] - .15) < 1e-9 and j["ret_mid"] == .15 and j["ret_years"] == 10 and abs(j["eps_g10"] - .1) < 1e-3 and abs(j["eps_g5"] - .1) < 1e-3 and abs(j["rev_g5"] - .1) < 1e-4, j
    assert j["cover"] == 10.0 and j["cover_worst"] == 10.0 and j["borrow"] == round(1 / 6, 4) and j["losses"] == 0 and not a["missing"] and a["asof"]["cover"] == "2026-09-30" and j["span"] == [2016, 2025]
    D, X = mk(op=lambda i: 20 if i == 4 else 100, ni=lambda i: -5 if i == 4 else 75, debt=lambda i: 400 if i == 7 else 100, q=False); a = analyze(D, X, None, fl); j = a["judge"]
    assert j["cover_worst"] == 2.0 and a["asof"]["cover_worst"] == 2019 and a["asof"]["borrow_worst"] == 2022 and j["loss_years"] == [2019] and j["cover"] == 10.0
    D, X = mk(debt=0, int=None); j = analyze(D, X, None, fl); assert j["judge"]["no_interest"] and j["judge"]["borrow"] == 0 and "cover" not in j["missing"]
    D, X = mk(debt=100, int=None); j = analyze(D, X, None, fl); assert not j["judge"]["no_interest"] and "cover" in j["missing"] and j["judge"]["cover"] is None   # 빚이 있는데 이자를 못 읽으면 비운다
    D, X = mk(eq=-10); assert analyze(D, X, 10, fl)["judge"]["borrow"] == 1.0
    D, X = mk(ni=lambda i: -5 if i > 7 else 75); j = analyze(D, X, 10, fl); assert j["judge"]["eps_g10"] is None and "eps_g10" in j["missing"]
    L = [dict(sj_div=s, account_nm=n, a=v) for s, n, v in (("CF", "이자의 지급", -7), ("CF", "이자의 수취", 3), ("IS", "이자비용", 9), ("BS", "단기차입금", 10), ("BS", "유동성장기부채", 5), ("BS", "비유동 리스부채", 2), ("BS", "사채할인발행차금", 1), ("BS", "장기대여금", 8))]
    k = kr_lines([dict(sj_div="BS", account_nm="사용권자산", a=50), dict(sj_div="BS", account_nm="단기차입금", a=3), dict(sj_div="BS", account_nm="자본총계", a=90)], "a", lambda v: v); assert k["debt"] == 53 and k["est"] and k["eq"] == 90
    assert next12("<p>Future interest payments associated with the Notes total $37.0&#160;billion, with $2.6 billion payable within 12 months.</p>") == 2.6e9 and next12("none") is None
    g = lambda d, n: next((d[x] for x in n if d.get(x) is not None), None); hk = {"营业额": 50, "短期贷款": 10, "应付票据": 4, "总权益": 60, "已付利息(经营)": -1, "已付利息(融资)": -2, "融资成本": 5}
    E = dict(annual=[dict(end="2025-12-31", rev=100)], quarters=[dict(end="2025-06-30", rev=100), dict(end="2026-06-30", rev=100)])
    o, t = east_lines(E, {"2025-12-31": hk, "2025-06-30": hk, "2026-06-30": hk}, False, ("营业额",), g); assert o["2025-12-31"]["int"] == 6 and o["2025-12-31"]["debt"] == 20 and o["2025-12-31"]["eq"] == 120 and t == 6
    o, t = east_lines(E, {"2025-12-31": {**hk, "应付票据(非流动)": 6}, "2025-06-30": hk, "2026-06-30": {k: v for k, v in hk.items() if "已付" not in k}}, False, ("营业额",), g); assert o["2025-12-31"]["debt"] == 40 and t == 10
    D, X = mk(debt=5000, int=10); j = analyze(D, X, 10, fl); assert j["judge"]["cover"] is None and "cover" in j["missing"] and any("0.5%" in n for n in j["notes"])
    k = kr_lines(L, "a", lambda v: v); assert (k["int"], k["src"], k["debt"], k["lease"]) == (7, "CF", 17, 2)
    f = lambda e, v, s=None: dict(form="10-K", filed="2026-02-01", end=e, val=v, **({"start": s} if s else {}))
    u = lambda *x: {"units": {"USD": list(x)}}; D, _ = mk(q=False); e = "2025-12-31"
    G = {"LongTermDebtNoncurrent": u(f(e, 100)), "LongTermDebtCurrent": u(f(e, 10)), "CommercialPaper": u(f(e, 5)), "LongTermDebt": u(f(e, 110)), "OperatingLeaseLiabilityNoncurrent": u(f(e, 7)), "OperatingLeaseLiabilityCurrent": u(f(e, 3)), "InterestPaidNet": u(f(e, 6, "2025-01-01")), "InterestExpense": u(f(e, 8, "2025-01-01"))}
    o, _ = us_lines(D, G); assert o[e]["debt"] == 125 and o[e]["int"] == 6 and o["2024-12-31"]["debt"] is None
    P = [dict(judge=dict(ret=v, ret_mid=None, rev_g5=v, borrow=v, cover=v), rote=dict(last=v, mid=v), name="A") for v in (.1, .3)]
    assert industry(P, None, False)["ret"] == .2 and industry(P[:1], None, False)["ret"] is None and industry(P, "x", True)["ret_mid"] == .2
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("land", nargs="?"); p.add_argument("tick", nargs="?"); p.add_argument("--out", default="fig.json"); p.add_argument("--peers", default=""); p.add_argument("--label"); p.add_argument("--book", action="store_true"); p.add_argument("--hand"); p.add_argument("--cache", default="filings"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test: self_test(); raise SystemExit
    if not a.tick: p.error("나라와 종목코드가 필요하다")
    f = one(a.land, a.tick, a.cache)
    if f.get("error"): print("숫자 없음:", f["error"]); raise SystemExit(1)
    if a.hand:
        h = json.load(open(a.hand, encoding="utf-8")); why = h.pop("why", "") or "이유 안 적음"
        f["judge"].update(h); f["missing"] = [m for m in f["missing"] if m not in h]; f["notes"].append(f"공시에서 직접 찾아 넣음({', '.join(h)}): {why}")
    if a.peers:
        P = []
        for t in filter(None, a.peers.split(",")):
            try: x = one(a.land, t.strip(), a.cache)
            except (SystemExit, OSError) as e: x = dict(error=str(e))
            if x.get("error"): f["notes"].append(f"경쟁사 {t}는 뺌: {x['error']}")
            P.append(x)
        f["industry"] = industry(P, a.label, a.book); f["peers"] = [dict(name=x["name"], rote=x["rote"] and {k: r4(x["rote"][k]) for k in ("mid", "last")}, **x["judge"]) for x in P if not x.get("error")]
    json.dump(f, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: f.get(k) for k in ("name", "judge", "asof", "missing", "notes", "industry")}, ensure_ascii=False))
    if f["missing"]: print("찾을 것: " + ", ".join(f["missing"]) + " (공시에서 확인해 --hand로 넣거나 비워 둔다)")
