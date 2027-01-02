#!/usr/bin/env python3
"""자본배분 숫자: 남긴 돈을 잘 굴렸나. 순이익·배당·자사주·시가총액을 공시와 시세에서 읽어 capital_allocation.py에 넣는다.
  python3 allocation.py US KO --out alloc.json [--r 0.12] [--hand hand.json]
  DART_KEY=… python3 allocation.py KR 041830 --out alloc.json
  python3 allocation.py --self-test
report.json에 "alloc":"alloc.json"을 적으면 자본배분 칸의 판정과 그림, 번 돈을 쓴 곳 표가 채워진다. US·KR·HK·CN이 된다. 금융사도 된다(설비투자·인수 줄은 뺀다).
buy-sell 스킬의 filings.py와 이 폴더의 acquisition.py를 쓴다. 판정 규칙은 capital_allocation.py 그대로다.

읽는 법(회사마다 바꾸지 않는다):
  기간      지난 사업연도까지 5년(기준 해 포함 여섯 연말)
  배당      미국: 현금흐름표의 보통주 배당. 한국: 사업보고서의 현금배당금총액(그해 이익에서 나간 배당, 모회사 주주 몫만). 홍콩·중국: 그해 배당락된 주당 배당 × 주식 수
  자사주    산 돈 − 판 돈. 미국은 직원이 스톡옵션 등으로 낸 돈을 뺀다. 홍콩은 산 돈만. 중국 본토는 동방재부 자사주 공시 목록에서 끝난 해에 넣는다
  시가총액  연말 종가 × 그때 유통 주식 수(분할을 맞춘 값). 한국은 우선주를 우선주 값으로 따로 더한다
  못 세는 것  가진 회사 지분을 주주에게 나눠 준 것(텐센트가 준 징둥·메이퇀 주식처럼 현금이 아닌 배당). 있었으면 그 금액을 --hand의 dividends에 더한다
  흔들림    기간을 한 해 앞으로 옮기거나(6년 전~작년) 시작만 한 해 앞당겨도 판정이 같은지 본다. 다르면 unstable
못 읽은 해는 비우고 missing에 적는다. 그러면 판정하지 않는다. 공시에서 찾으면 --hand {"2023":{"dividends":…,"net_buyback":…,"mcap":…},"why":"…"}(원·달러 그대로)로 넣는다."""
import argparse, datetime as dt, fractions, json, os, pathlib, re, sys, urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
SIB = HERE.parents[1] / "buy-sell" / "scripts"
sys.path[:0] = [str(HERE), str(SIB)]
import capital_allocation as ca

CUR = {"US": ("억 달러", "billion dollars"), "KR": ("억 원", "billion won"), "HK": ("억 홍콩달러", "billion HK dollars"), "CN": ("억 위안", "billion yuan")}
FIN = {"KR": ("64", "65", "66"), "US": ("60", "61", "62", "63")}


def spins(sp, a, b):
    """a 뒤부터 b까지 회사를 떼어 주주에게 나눠 준 일. 시세 기록에는 1.128배처럼 딱 떨어지지 않는 분할로 적힌다(액면분할·무상증자는 2배, 1.1배, 4/3배처럼 떨어진다)."""
    return [(d, f) for d, f in sp or [] if a < d <= b and 1 < f < 2 and abs(float(fractions.Fraction(f).limit_denominator(20)) - f) > 1e-4]


def closes(sym, cache):
    """달마다 마지막 종가(분할 보정, 배당은 안 뺌). {'2025-12': 값}"""
    import filings_hk as fh
    r = fh.chart(sym, cache); off = r["meta"].get("gmtoffset", 0)
    return {dt.datetime.fromtimestamp(t + off + 43200, dt.timezone.utc).strftime("%Y-%m"): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}


def at(P, end):
    return P.get(end[:7]) if int(end[8:]) > 7 else P.get((dt.date.fromisoformat(end) - dt.timedelta(days=10)).strftime("%Y-%m"))  # 1월 초에 끝나는 해는 앞달


def us(D, fl, tick, cache):
    ua = os.environ.get("SEC_UA", "buffett-village research contact@example.com")
    cik = next(v["cik_str"] for v in json.loads(fl.get("https://www.sec.gov/files/company_tickers.json", cache, ua)).values() if v["ticker"] == tick.upper().replace(".", "-"))
    return us_lines(D, json.loads(fl.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", cache, ua))["facts"].get("us-gaap") or {})


def us_lines(D, G):
    def tag(t):
        b = {}
        for x in (G.get(t) or {}).get("units", {}).get("USD", []):
            if x.get("form", "").startswith("10-K") and "start" in x and 350 <= (dt.date.fromisoformat(x["end"]) - dt.date.fromisoformat(x["start"])).days <= 380 and (x["end"] not in b or x["filed"] >= b[x["end"]][1]): b[x["end"]] = (x["val"], x["filed"])
        return {k: abs(v[0]) for k, v in b.items()}
    dv = [tag(t) for t in ("PaymentsOfDividendsCommonStock", "PaymentsOfOrdinaryDividends", "PaymentsOfDividends")]
    bb = [tag(t) for t in ("PaymentsForRepurchaseOfCommonStock", "PaymentsForRepurchaseOfEquity")]
    op = [tag(t) for t in ("ProceedsFromStockOptionsExercised", "ProceedsFromIssuanceOfSharesUnderIncentiveAndShareBasedCompensationPlansIncludingStockOptions", "ProceedsFromIssuanceOfSharesUnderIncentiveAndShareBasedCompensationPlans", "ProceedsFromIssuanceOfCommonStock")]
    f = lambda L, e: next((b[e] for b in L if e in b), None); out = {}
    for r in D["annual"]:
        e = r["end"]; d, b = f(dv, e), f(bb, e); i = max([x[e] for x in op if e in x and (x is not op[3] or x[e] <= (b or 0))], default=0)  # 큰돈을 모은 신주 발행은 자사주를 판 것이 아니다
        out[e] = dict(div=d if d is not None else r["dps"] * r["sh"] if r.get("dps") and r["sh"] else 0.0, bb=(b or 0.0) - i)
    return out, []


def kr(D, fl, tick, cache):
    key = os.environ["DART_KEY"]; corp = fl.get("https://dart.fss.or.kr/corp/searchExistAll.ax", cache, data=f"textCrpNm={tick}").strip()
    api = lambda p, q: json.loads(fl.get(f"https://opendart.fss.or.kr/api/{p}.json?crtfc_key={key}&corp_code={corp}&{q}", cache)).get("list") or []
    A, tot, out, notes = D["annual"], {}, {}, []
    for y in range(A[-1]["fy"], A[0]["fy"] - 1, -3):
        for x in api("alotMatter", f"bsns_year={y}&reprt_code=11011"):
            if "현금배당금총액" in re.sub(r"\s", "", x["se"]):
                for f, b in (("thstrm", 0), ("frmtrm", 1), ("lwfr", 2)): tot.setdefault(y - b, (fl.num(x.get(f)) or 0) * 1e6)
    for r in A:
        L, col = [], "thstrm_amount"
        for y, c in ((r["fy"], "thstrm_amount"), (r["fy"] + 1, "frmtrm_amount")):
            for fs in ("CFS", "OFS"):
                L = L or api("fnlttSinglAcntAll", f"bsns_year={y}&reprt_code=11011&fs_div={fs}")
            if L: col = c; break
        buy, sell, paid = kr_lines(L, col, fl.num); out[r["end"]] = dict(div=tot.get(r["fy"]), bb=buy - sell if L else None, paid=paid)
        if out[r["end"]]["div"] == 0 and r.get("dps"): out[r["end"]]["div"] = r["dps"] * r["sh"] if r["sh"] else None
    # 우선주: 주식 수는 보고서 표, 값은 우선주 시세
    pf = {}
    for r in A:
        v = sum((fl.num(x.get("istc_totqy")) or 0) - (fl.num(x.get("tesstk_co")) or 0) for x in api("stockTotqySttus", f"bsns_year={r['fy']}&reprt_code=11011") if "우선" in x["se"])
        if v > 0: pf[r["end"]] = v
    if pf:
        sym = D["sym"]; sp = fl.splits(sym, cache)
        try: P = closes(sym[:5] + "5" + sym[6:], cache)
        except (OSError, ValueError, TypeError, KeyError, IndexError): P = {}
        if not P: notes.append("우선주 시세를 못 받아 우선주도 보통주 값으로 셈")
        for e, v in pf.items():
            p = at(P, e)
            if p: out[e]["pref"] = (v * fl.factor(sp, e), p)
    return out, notes


def kr_lines(L, col, num):
    f = {(re.sub(r"[^가-힣]", "", x["account_nm"]), num(x.get(col))) for x in L if x["sj_div"] == "CF"}
    s = lambda want, no="$^": sum(abs(v) for n, v in f if v and re.search(want, n) and not re.search(no, n))
    return s(r"(자기주식|자사주).*(취득|매입)", "처분|매각|이익|손실|수수료"), s(r"(자기주식|자사주).*(처분|매각)", "이익|손실|취득"), s(r"배당금?의?(지급|지불)|^현금배당", "수취|수익|미지급|비지배|수입")


def east(D, land, cache, fl):
    import filings_hk as fh
    sym = D["twin"] or D["sym"]; cn = not sym.endswith(".HK"); notes, by = [], {}
    div = lambda r: (r.get("dps") or 0) * r["sh"] if r["sh"] else None
    if cn:
        u = "https://datacenter-web.eastmoney.com/api/data/v1/get?" + urllib.parse.urlencode(dict(reportName="RPTA_WEB_GETHGLIST_NEW", columns="ALL", filter=f'(DIM_SCODE="{sym[:6]}")', pageNumber=1, pageSize=200, source="WEB", client="WEB"))
        j = json.loads(fl.get(u, cache)); L = (j.get("result") or {}).get("data") or []
        if not j.get("success") and "空" not in str(j.get("message")): return {r["end"]: dict(div=div(r), bb=None) for r in D["annual"]}, ["자사주 공시 목록을 못 받음"]
        for x in L:
            w = x.get("FINISHDATE") or x.get("NOTICEDATE") or x.get("UPDATEDATE")
            if w and x.get("REPURAMOUNT"): by[int(w[:4])] = by.get(int(w[:4]), 0) + x["REPURAMOUNT"]
        if land == "HK":
            FX = fh.rates(cache); by = {y: v * fh.near(FX, f"{y}-12") for y, v in by.items()}
        if by: notes.append("자사주는 회사가 공시한 산 금액이고, 직원에게 넘기며 받은 돈은 빼지 못함")
        return {r["end"]: dict(div=div(r), bb=by.get(r["fy"], 0.0)) for r in D["annual"]}, notes
    raw = {}
    for x in ("INCOME", "CASHFLOW"):
        for r in fh.rows(f"RPT_HKF10_FN_{x}_PC", sym.split(".")[0].zfill(5) + ".HK", cache):
            if r["AMOUNT"] is not None: raw.setdefault(r["REPORT_DATE"][:10], {})[r["STD_ITEM_NAME"]] = r["AMOUNT"]
    out = {}
    for r in D["annual"]:
        d = raw.get(r["end"]) or {}; b = fh.get(d, fh.HK["rev"]); k = r["rev"] / b if b and r["rev"] else None
        out[r["end"]] = dict(div=div(r), bb=None if k is None else abs(d.get("回购股份") or 0) * k, paid=None if k is None else abs(d.get("已付股息(融资)") or d.get("已付股息(经营)") or 0) * k)
    return out, notes


def analyze(A, X, r=.12, spent=None, hand=None, spin=None):
    """A 연간 기록, X {결산일: div, bb, mcap}, spent {결산일: 인수에 쓴 돈}. 금액은 그 나라 돈 그대로."""
    H, R, notes = hand or {}, [], []
    for a in A[-7:]:
        x, h = X[a["end"]], H.get(str(a["fy"])) or {}
        R.append(dict(fy=a["fy"], ni=a["ni"], div=h.get("dividends", x["div"]), bb=h.get("net_buyback", x["bb"]), mcap=h.get("mcap", x.get("mcap")), sh=a["sh"], cfo=a.get("cfo"), capex=a.get("capex"), deal=None if spent is None else spent.get(a["end"], 0)))
    W = R[-6:]
    miss = [f"{q['fy']} {n}" for i, q in enumerate(W) for n in ("ni", "div", "bb", "mcap") if q[n] is None and not (i == 0 and n in ("div", "bb")) and not (0 < i < len(W) - 1 and n == "mcap")]
    if len(W) < 4: return dict(error="연간 기록이 4년이 안 됨")
    def go(S):
        if any(q["ni"] is None for q in S) or any(q["div"] is None or q["bb"] is None for q in S[1:]) or not S[0]["mcap"] or not S[-1]["mcap"]: return None
        try: return ca.analyze(dict(mcap_start=S[0]["mcap"], mcap_end=S[-1]["mcap"], years=[dict(fy=q["fy"], net_income=q["ni"], dividends=q["div"] or 0, net_buyback=q["bb"] or 0) for q in S]), r)
        except ValueError: return None
    m = go(W); judge = dict(dollar=None, inc=None, keep=None); alt = []
    if m is None and not miss: miss.append("연속된 해")
    if m and "dollar_test" in m:
        judge = dict(dollar=round(m["dollar_test"], 4), inc=round(m.get("incremental_roe_3y_avg", m["incremental_roe"]), 4), keep=m["keep"])
        alt = [dict(period=z["period"], verdict=z["verdict"], dollar=z.get("dollar_pass"), roe=z.get("roe_pass")) for z in (go(S) for S in ([R[:-1], R] if len(R) == 7 else [])) if z]
    un = bool(m and "dollar_test" in m and (m["unstable"] or any(z["verdict"] != m["verdict"] for z in alt)))
    s0, s1 = W[0]["sh"], W[-1]["sh"]; sp = [x for x in spin or [] if A[-len(W)]["end"] < x[0] <= A[-1]["end"]]
    for _d, k in sp: s0 = s0 / k if s0 else s0  # 시세를 맞추려고 옛 주식 수에 곱해 둔 것을 되돌린다
    sh = s1 / s0 - 1 if s0 and s1 else None; bb = sum(q["bb"] or 0 for q in W[1:])
    flag = "raised" if sh is not None and sh > .05 else "nodrop" if sh is not None and sh > -.005 and W[0]["mcap"] and bb > .02 * W[0]["mcap"] else None
    return dict(judge=judge, verdict=m["verdict"] if m else None, retained=m["retained"] if m else None, unstable=un, alt=alt, tries=None if not alt else dict(n=1 + len(alt), dollar=sum(bool(z["dollar"]) for z in alt) + m["dollar_pass"], roe=sum(bool(z["roe"]) for z in alt) + m["roe_pass"]), shares=None if sh is None else round(sh, 4), flag=flag, spin=[d for d, _k in sp], rows=W, missing=miss, notes=notes)


def run(land, tick, cache, r=.12, hand=None):
    land = land.upper()
    if land not in CUR: return dict(error="미국(US)·한국(KR)·홍콩(HK)·중국 본토(CN)만 된다")
    if not SIB.exists(): raise SystemExit("buy-sell 스킬이 같은 폴더에 있어야 한다")
    import filings as fl, acquisition as aq
    D = fl.load(land, tick, cache)
    for z in D["annual"]:  # 2월 첫 주에 끝나는 해는 앞해다(홈디포·로우스·타겟). 그대로 두면 같은 해가 두 번 나온다
        if z["end"][5:7] == "02" and int(z["end"][8:]) < 8: z["fy"] = int(z["end"][:4]) - 1
    if D.get("light"): return dict(error="순유형자산만 받는 회사라 잴 수 없음")
    i = D.get("ind") or {}; fin = str(i.get("code") or "")[:2] in FIN.get(land, ()) or land in ("HK", "CN") and bool(re.search("银行|保险|证券|金融|信托", str(i.get("industry") or "")))
    X, notes = us(D, fl, tick, cache) if land == "US" else kr(D, fl, tick, cache) if land == "KR" else east(D, land, cache, fl)
    P = closes(D["sym"] if land != "US" else tick.upper().replace(".", "-"), cache)
    for a in D["annual"]:
        p, x = at(P, a["end"]), X[a["end"]]; n, pp = x.get("pref") or (0, 0)
        x["mcap"] = None if p is None or not a["sh"] else (a["sh"] - n) * p + n * pp
    spent = None
    if not fin:
        try: spent = {k: v["sp"] for k, v in (aq.extra_us(D, fl, tick, cache) if land == "US" else aq.extra_kr(D, fl, tick, cache) if land == "KR" else aq.extra_hk(D, fl, tick, cache, land)).items()}
        except (OSError, KeyError, ValueError): notes.append("인수에 쓴 돈을 못 읽음")
    sym = D["sym"] if land != "US" else tick.upper().replace(".", "-")
    f = analyze(D["annual"], X, r, spent, hand, spins(fl.splits(sym, cache), D["annual"][0]["end"], D["annual"][-1]["end"]))
    if f.get("error"): return f
    W = [a["end"] for a in D["annual"][-5:]]; V = [a["end"] for a in D["annual"][-6:-1]] if land == "KR" else W  # 한국은 그해 배당을 이듬해에 준다
    pay, div = sum(X[e].get("paid") or 0 for e in W), sum(X[e]["div"] or 0 for e in V)
    if pay and (div > pay * 1.25 or div < pay * .6): notes.append(f"배당 확인 필요: 주당 배당으로 센 5년 합은 {div / 1e8:,.0f}억, 현금흐름표에 적힌 준 배당은 {pay / 1e8:,.0f}억(자회사가 다른 주주에게 준 배당, 지급 시기 차이일 수 있음)")
    if land == "HK": notes.append("가진 회사 지분을 주주에게 나눠 준 적이 있는지 확인(텐센트의 징둥·메이퇀처럼 현금이 아닌 배당은 자료에 없음)")
    if D.get("twin"): notes.append("본토와 홍콩에 함께 상장한 회사라 시가총액은 모든 주식을 물어본 쪽 주가로 셈")
    return dict(f, name=D.get("name") or tick, land=land, tick=tick, financial=fin, notes=notes + f["notes"])


def blocks(q, en=False):
    """보고서 자본배분 칸에 붙는 줄들."""
    _ = lambda k, e: e if en else k; W = q["rows"][1:]; u, B = CUR[q["land"]][en], 1e9 if en else 1e8
    n = lambda v: "-" if v is None else f"{v / B:,.0f}" if abs(v / B) >= 100 or v == 0 else f"{v / B:,.1f}"
    s = lambda k: None if any(x[k] is None for x in W) else sum(x[k] for x in W)
    cash, out = s("cfo"), []; fin = q.get("financial")
    t = q.get("tries")
    if q["unstable"]: out.append(dict(t="note", s=_("**판정이 흔들려요.** ", "**This label is not steady.** ") + ("" if not t else _(f"기간을 한 해씩 바꿔 {t['n']}번 재면 1달러 테스트는 {t['dollar']}번, 유보이익 수익률은 {t['roe']}번 통과해요. ", f"Measured over {t['n']} slightly different periods, it passes the one-dollar test {t['dollar']} time(s) and the return on kept profit {t['roe']} time(s). ")) + _("시작하고 끝난 해의 주가와 이익에 따라 달라지니 참고로만 보세요.", "The result depends on prices and profits in the first and last year, so treat it as a rough guide.")))
    if q.get("spin"): w = q["spin"][0][:4]; out.append(dict(t="note", s=_(f"**{w}년에 사업 일부를 떼어 주주에게 나눠 줬어요.** 나눠 준 몫이 남긴 돈에서 안 빠져 있어서, 두 시험 모두 실제보다 나쁘게 나와요.", f"**In {w} it spun off part of the business to shareholders.** That value is not taken out of the money kept, so both tests look worse than they are.")))
    if q["flag"] == "raised": out.append(dict(t="note", s=_(f"**주식 수가 {q['shares'] * 100:.0f}% 늘었어요.** 새 주식을 주고 받은 돈이나 회사도 시가총액을 키우니, 1달러 테스트가 실제보다 좋아 보일 수 있어요.", f"**The share count rose {q['shares'] * 100:.0f}%.** Money or companies received for new shares also lift market value, so the one-dollar test may look better than it is.")))
    if q["flag"] == "nodrop": out.append(dict(t="note", s=_("**자사주를 샀는데 주식 수가 안 줄었어요.** 직원에게 준 주식을 메우는 데 쓰였거나, 아직 없애지 않았을 수 있어요.", "**It bought back shares, but the count did not fall.** The purchases may have offset shares given to employees, or the shares may not be cancelled yet.")))
    L = [("설비투자", "Capital spending", "capex"), ("회사 인수", "Acquisitions", "deal")] * (not fin) + [("배당", "Dividends", "div"), ("자사주 (산 돈 − 판 돈)", "Buybacks, net", "bb")]
    pc = lambda v: "-" if v is None or not cash or cash <= 0 else f"{v / cash * 100:.0f}%"
    y = f"{W[0]['fy']}~{W[-1]['fy']}"
    T = [] if fin else [[_("장사로 번 현금", "Cash from the business"), n(cash), "100%" if cash and cash > 0 else "-"]]
    T += [[_(a, b), n(s(k))] + ([] if fin else [pc(s(k))]) for a, b, k in L]
    out.append(dict(t="table", head=[_(f"{y}년에 쓴 곳", f"Where it went, {y}"), _("금액 합", "Total")] + ([] if fin else [_("번 현금 대비", "Of cash earned")]), rows=T, num=True))
    out.append(dict(t="note", s=_(f"단위 {u}." + ("" if q["shares"] is None else f" 주식 수는 {abs(q['shares']) * 100:.1f}% {'늘었어요' if q['shares'] > 0 else '줄었어요'}."), f"In {u}." + ("" if q["shares"] is None else f" Share count {'up' if q['shares'] > 0 else 'down'} {abs(q['shares']) * 100:.1f}%."))))
    K = [("순이익", "Profit", "ni"), ("배당", "Dividends", "div"), ("자사주", "Buybacks", "bb")] + ([] if fin else [("설비", "Capex", "capex"), ("인수", "Deals", "deal")])
    out.append(dict(t="more", title=_("해마다 쓴 돈", "Year by year"), blocks=[dict(t="table", head=[_("연도", "Year")] + [_(a, b) for a, b, _k in K], rows=[[str(x["fy"])] + [n(x[k]) for *_n, k in K] for x in W], num=True)]))
    return out


def for_report(q, en=False):
    """judge에 넣을 숫자와 블록. 금액을 읽기 쉬운 단위로 바꾼다."""
    J = dict(q["judge"]); B = 1e9 if en else 1e8
    if J.get("keep"): k = J["keep"]; J["keep"] = dict(k, kept=k["kept"] / B, mcap=[v / B for v in k["mcap"]], ni=[v / B for v in k["ni"]], unit=CUR[q["land"]][en])
    return J, blocks(q, en)


def self_test():
    A = [dict(fy=y, end=f"{y}-12-31", ni=100 + 20 * (y - 2019), sh=100 - (y - 2019), cfo=150, capex=50, dps=0, rev=1000) for y in range(2019, 2026)]
    X = {a["end"]: dict(div=20, bb=10, mcap=1000 + 200 * (a["fy"] - 2019)) for a in A}
    q = analyze(A, X); k = q["judge"]; kept = sum(a["ni"] for a in A[2:]) - 150; assert q["retained"] == kept and abs(k["dollar"] - 1000 / kept) < 1e-3 and k["keep"]["from"] == 2020 and q["flag"] is None and len(q["alt"]) == 2 and not q["missing"]
    X2 = {e: dict(x) for e, x in X.items()}; X2["2023-12-31"]["bb"] = None; z = analyze(A, X2); assert z["judge"]["dollar"] is None and z["missing"] == ["2023 bb"]
    assert analyze(A, X2, hand={"2023": dict(net_buyback=10)})["judge"]["dollar"] == k["dollar"]
    assert analyze([dict(a, sh=100 * 1.03 ** (a["fy"] - 2019)) for a in A], X)["flag"] == "raised" and analyze([dict(a, sh=100) for a in A], X)["flag"] == "nodrop"
    X3 = {e: dict(x, div=200) for e, x in X.items()}; z = analyze(A, X3); assert z["verdict"] == "해석 불가" and z["judge"]["dollar"] is None
    G = lambda v: {"units": {"USD": [dict(form="10-K", start="2025-01-01", end="2025-12-31", val=v, filed="2026-02-01")]}}; E = dict(annual=[A[-1]])
    assert us_lines(E, {"PaymentsOfDividends": G(30), "PaymentsForRepurchaseOfCommonStock": G(50), "ProceedsFromStockOptionsExercised": G(8), "ProceedsFromIssuanceOfCommonStock": G(900)})[0]["2025-12-31"] == dict(div=30, bb=42.0)
    L = [dict(sj_div="CF", account_nm=n, a=v) for n, v in (("자기주식의 취득", -50), ("자기주식의 처분", 20), ("배당금의 지급", -30), ("배당금의 수취", 5), ("비지배지분에 대한 배당금의 지급", -7))]; assert kr_lines(L, "a", lambda v: v) == (50, 20, 30)
    assert [d for d, _f in spins([("2023-10-02", 1.128), ("2022-01-01", 1.1), ("2022-02-01", 4 / 3), ("2022-03-01", 1.45), ("2021-01-01", 2.0), ("2019-01-01", 1.319)], "2020-12-31", "2025-12-31")] == ["2023-10-02"]
    assert abs(analyze(A, X, spin=[("2023-10-02", 1.1)])["shares"] - (94 / (99 / 1.1) - 1)) < 1e-4
    assert at({"2025-12": 7}, "2026-01-03") == 7
    for fin in (0, 1):
        for en in (False, True): J, b = for_report(dict(analyze(A, X, spent={}), land="US", financial=fin), en); assert J["keep"]["unit"] == CUR["US"][en] and b[-1]["t"] == "more"
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("land", nargs="?"); p.add_argument("tick", nargs="?"); p.add_argument("--out", default="alloc.json"); p.add_argument("--r", type=float, default=.12); p.add_argument("--hand"); p.add_argument("--cache", default="filings_cache"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test: self_test(); raise SystemExit
    if not a.tick: p.error("나라와 종목코드가 필요하다")
    h = json.load(open(a.hand, encoding="utf-8")) if a.hand else None; q = run(a.land, a.tick, a.cache, a.r, h)
    if q.get("error"): print("숫자 없음:", q["error"]); raise SystemExit(1)
    if h: q["notes"].append("공시에서 직접 찾아 넣음: " + (h.get("why") or "이유 안 적음"))
    json.dump(q, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: q[k] for k in ("name", "verdict", "unstable", "shares", "flag", "spin", "missing", "notes")} | {k: q["judge"][k] for k in ("dollar", "inc")}, ensure_ascii=False))
    if q["missing"]: print("찾을 것: " + ", ".join(q["missing"]) + " (공시에서 확인해 --hand로 넣는다)")
