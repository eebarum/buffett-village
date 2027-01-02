#!/usr/bin/env python3
"""인수 성적: 회사를 사느라 낸 돈까지 넣으면 1년에 몇 %를 버나. 인수가 많은 회사에만 카드를 만든다.
  python3 acquisition.py US APH --out acq.json [--deals deals.json] [--html acq.html] [--r 0.12]
  DART_KEY=… python3 acquisition.py KR 051900 --out acq.json
  python3 acquisition.py --self-test
나라: US, KR은 자동. HK, CN은 지운 영업권을 확인 못 해 경고가 붙는다. 그 밖의 나라와 금융사는 만들지 않는다.
공시를 받는 일은 buy-sell 스킬의 filings.py가 한다.

두 수익률(세금 뺀 뒤, 연초와 연말 평균으로 나눈다):
  본업 수익률       = 이익 ÷ 장사에 묶인 돈(영업권·무형자산을 뺀 것)
  인수 포함 수익률  = 이익 ÷ (장사에 묶인 돈 + 영업권·무형자산 + 그동안 상각한 돈 + 지운 돈)
  이익 = 영업이익 + 무형자산 상각비 + (영업이익에서 이미 뺀 손상). 한국은 손상을 영업이익 아래에 적으므로 더하지 않는다.
  중국은 투자수익과 이자를 영업이익에 섞어 적으므로 뺀다. 살아 있는 가축도 묶인 돈에 넣는다(한국·홍콩·중국).
  세율 = 세금 ÷ (세전이익 + 손상). 5~35%를 벗어나면 22%.
  묶인 돈이 한 해에 절반 넘게 는 해는 이익이 몇 달 치만 들어와 비운다.
판정은 인수 포함 수익률의 최근 3년 평균으로 한다(r은 요구수익률):
  r+1%p 이상이면 좋음. 단 그 전 평균보다 15% 넘게 낮아졌으면 주의 / r±1%p면 기준에 걸침 / 그 아래면 나쁨
  나쁨의 이유: 본업도 r을 못 넘거나, 예전에는 r을 넘었는데 본업이 15% 넘게 낮아졌으면 본업이 약함. 아니면 비싸게 인수함
  본업 수익률이 150%를 넘거나 묶인 돈이 0 이하인 해가 있으면 본업 선을 그리지 않고 이유도 가르지 않는다.
카드를 만드는 때: 한 해에 영업권(따로 안 적는 회사는 무형자산 전체)이 자본의 5% 넘게 늘었거나 인수에 쓴 현금이 자본의 5%를 넘은 해가 있을 때.
5%, 15%, 150%, ±1%p는 정해 둔 값이다. 매수선은 바꾸지 않는다.

deals.json(공시 주석에서 사람이 찾아 넣는다. 없으면 "이름 미확인"):
  {"deals": {"2021": {"name": "MTS 센서·헤일로 외 5곳", "what": "센서, 광통신 부품", "amount": 22.3, "src": "10-K 2021"}}, "impair": {"2020": 0}}
  amount와 impair는 억 단위(카드의 돈 단위). amount는 주식을 주고 산 몫까지 넣은 총 인수가격일 때만 적는다. impair를 모든 해에 적으면 경고가 사라진다."""
import argparse, datetime as dt, html, json, os, pathlib, re, sys

SIB = pathlib.Path(__file__).resolve().parents[2] / "buy-sell" / "scripts"
CUR = {"US": ("달러", "$"), "KR": ("원", "₩"), "HK": ("홍콩달러", "HK$"), "CN": ("위안", "CN¥")}
mean = lambda v: sum(v) / len(v)


# ---------- 나라마다 더 필요한 숫자 ----------
def extra_us(D, fl, tick, cache):
    ua = os.environ.get("SEC_UA", "buffett-village research contact@example.com")
    m = json.loads(fl.get("https://www.sec.gov/files/company_tickers.json", cache, ua))
    cik = next(v["cik_str"] for v in m.values() if v["ticker"] == tick.upper().replace(".", "-"))
    G = json.loads(fl.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", cache, ua))["facts"].get("us-gaap") or {}

    def one(tags, flow=True):
        for t in tags:
            b = {}
            for x in (G.get(t) or {}).get("units", {}).get("USD", []):
                if not x.get("form", "").startswith("10-K"): continue
                if flow and ("start" not in x or not 350 <= (dt.date.fromisoformat(x["end"]) - dt.date.fromisoformat(x["start"])).days <= 380): continue
                if x["end"] not in b or x["filed"] >= b[x["end"]][1]: b[x["end"]] = (x["val"], x["filed"])
            if b: yield {k: v[0] for k, v in b.items()}
    def first(tags, flow=True):  # 해마다 앞 이름부터 찾는다
        out = {}
        for b in one(tags, flow):
            for k, v in b.items(): out.setdefault(k, v)
        return out
    am, acc = first(("AmortizationOfIntangibleAssets",)), first(("FiniteLivedIntangibleAssetsAccumulatedAmortization",), False)
    sp = first(("PaymentsToAcquireBusinessesNetOfCashAcquired", "PaymentsToAcquireBusinessesNetOfCashAcquiredAndPurchasesOfIntangibleAndOtherAssets", "PaymentsToAcquireBusinessesAndInterestInAffiliates", "PaymentsToAcquireBusinessesGross"))
    both, g = first(("GoodwillAndIntangibleAssetImpairment",)), first(("GoodwillImpairmentLoss", "GoodwillImpairmentLossNetOfTax"))
    ix = first(("ImpairmentOfIntangibleAssetsExcludingGoodwill", "ImpairmentOfIntangibleAssetsIndefinitelivedExcludingGoodwill", "ImpairmentOfIntangibleAssetsFinitelived"))
    return {r["end"]: dict(am=am.get(r["end"], 0) or 0, acc=acc.get(r["end"]), sp=abs(sp.get(r["end"], 0) or 0), im=max(both.get(r["end"], 0) or 0, (g.get(r["end"], 0) or 0) + (ix.get(r["end"], 0) or 0)),
                           inop=True, bio=0, adj=0, known=True) for r in D["annual"]}


SPENT, SUBS = r"사업결합|사업의?양수(?!도)|영업의?양수(?!도)|지배력획득", r"종속기업.*취득"


def extra_kr(D, fl, tick, cache):
    key = os.environ["DART_KEY"]; corp = fl.get("https://dart.fss.or.kr/corp/searchExistAll.ax", cache, data=f"textCrpNm={tick}").strip(); mem = {}
    def sheet(y):
        if y not in mem:
            mem[y] = []
            for fs in ("CFS", "OFS"):
                L = json.loads(fl.get(f"https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json?crtfc_key={key}&corp_code={corp}&bsns_year={y}&reprt_code=11011&fs_div={fs}", cache)).get("list") or []
                if L: mem[y] = L; break
        return mem[y]
    out = {}
    for r in D["annual"]:
        y, L, col = r["fy"], sheet(r["fy"]), "thstrm_amount"
        if not L: L, col = sheet(y + 1), "frmtrm_amount"
        out[r["end"]] = kr_lines(L, col, fl.num)
    seen = any([x["line"] for x in out.values()])  # 현금흐름표에 손상 줄을 한 번도 안 적는 회사는 지운 돈을 모르는 것이다
    for x in out.values(): x["known"] = seen; x.pop("line", None)
    return out


def kr_lines(L, col, num):
    f = [(re.sub(r"[^가-힣A-Za-z]", "", x["account_nm"]), num(x.get(col)) or 0, x["sj_div"]) for x in L]
    cf = {n: v for n, v, s in f if s == "CF"}
    tot = lambda want, no: sum(abs(v) for n, v in cf.items() if re.search(want, n) and not re.search(no, n))
    sp = tot(SPENT, "유입|처분|상실|비용|이익|손실|부채|선급") or tot(SUBS, "유입|처분|추가|비지배|관계|공동|이익|손실")
    return dict(am=tot(r"무형자산상각비?$", "유형|감가|환입"), acc=None, sp=sp, im=max(0, tot(r"(무형자산|영업권).*손상", "환입|유형|대손") - tot(r"(무형자산|영업권).*손상.*환입", "$^")), inop=False,
                bio=sum(v for n, v, s in f if s == "BS" and re.search("생물자산$", n)), adj=0, known=True, line=any(re.search(r"(무형자산|영업권).*손상", n) for n in cf))


def extra_hk(D, fl, tick, cache, land):
    import filings_hk as fh
    t = tick.split(".")[0]; raw, cn = {}, land == "CN"
    code = t.zfill(5) + ".HK" if land == "HK" else None
    dual = next((re.search(r"본토\(([\d.A-Z]+)\)", n)[1] for n in D["notes"] if "본토(" in n), None)
    if dual: code, cn = dual, True
    elif cn: t = t.zfill(6); code = t + (".SH" if t[0] in "659" else ".BJ" if t[0] in "48" else ".SZ")
    if cn:
        for x in ("BALANCE", "INCOME", "CASHFLOW"):
            for r in fh.rows(f"RPT_F10_FINANCE_G{x}", code, cache): raw.setdefault(r["REPORT_DATE"][:10], {}).update({k: v for k, v in r.items() if isinstance(v, (int, float))})
    else:
        for x in ("BALANCE", "INCOME", "CASHFLOW"):
            for r in fh.rows(f"RPT_HKF10_FN_{x}_PC", code, cache):
                if r["AMOUNT"] is not None: raw.setdefault(r["REPORT_DATE"][:10], {})[r["STD_ITEM_NAME"]] = r["AMOUNT"]
    out = {}
    for r in D["annual"]:
        d = raw.get(r["end"], {}); g = lambda *n: sum(d.get(x) or 0 for x in n); e0 = g("TOTAL_PARENT_EQUITY") if cn else (d.get("股东权益") or d.get("归属于母公司股东权益") or 0)
        k = r["eq"] / e0 if e0 else 1  # 옮긴 자료의 위안을 카드의 돈으로
        if cn:
            loss = abs(g("ASSET_IMPAIRMENT_INCOME")) or abs(g("ASSET_IMPAIRMENT_LOSS"))  # 재고 손상까지 뭉친 값이라 지운 돈으로는 쓰지 않고 이익에만 되돌린다
            q = dict(sp=abs(g("OBTAIN_SUBSIDIARY_OTHER")), bio=g("PRODUCTIVE_BIOLOGY_ASSET", "CONSUMPTIVE_BIOLOGICAL_ASSET"), adj=g("FINANCE_EXPENSE") - g("INVEST_INCOME", "FAIRVALUE_CHANGE_INCOME") + loss)
        else: q = dict(sp=abs(g("收购附属公司")), bio=g("生产性生物资产", "生物资产"), adj=0)
        out[r["end"]] = dict({a: b * k for a, b in q.items()}, am=0, acc=None, im=0, inop=False, known=False)
    return out


# ---------- 계산 ----------
def analyze(A, X, r=.12, deals=None, unit=1e8):
    """A: filings.py의 연간 기록, X: 그해 추가 숫자. 나온 것은 그대로 card()가 그린다."""
    U = deals or {}; say, imp = U.get("deals") or {}, U.get("impair") or {}
    A = [a for a in A if a.get("ic") is not None and a.get("op") is not None and a.get("eq")]
    if len(A) < 4: return dict(show=False, why="기록이 4년이 안 되거나 금융사라 잴 수 없음")
    gw = X[A[0]["end"]]["inop"] or sum(a.get("gw") is not None for a in A) * 2 > len(A)  # 미국과 영업권을 따로 적는 회사는 영업권으로, 아니면 무형자산 전체로 본다
    R, cs, ca, g0 = [], 0.0, 0.0, None
    for a in A:
        x = dict(X[a["end"]]); y = a["fy"]
        if str(y) in imp: x.update(im=imp[str(y)] * unit, known=True)
        cs += x["im"]; ca += x["am"]; z = R[-1] if R else None
        grow = a["ia"] - z["ia"] + x["im"] + x["am"] if z else 0
        T = a["ic"] - a["ia"] + x["bio"]; g1 = a.get("gw") or 0
        up = grow if not gw or g0 is None else g1 - g0 + min(x["im"], max(0, g0 - g1)); g0 = g1
        R.append(dict(fy=y, up=up if z else 0, ia=a["ia"], eq=abs(a["eq"]), T=T, G=T + a["ia"] + cs + (x["acc"] if x["acc"] is not None else ca), grow=grow, sp=x["sp"], im=x["im"], known=x["known"], amt=(say.get(str(y)) or {}).get("amount"),
                      n=a["op"] + x["am"] + x["adj"] + (x["im"] if x["inop"] else 0), rev=a.get("rev"), pbt=(a["pbt"] or 0) + x["im"], tax=a["tax"] or 0))
    for z, q in zip([None] + R, R):
        q["big"] = bool(z) and q["up"] > .05 * z["eq"] and (q["sp"] > 0 or q["up"] > .1 * z["eq"]) or q["sp"] > .05 * q["eq"] or bool(q["amt"])
        q["inc"] = q["core"] = None; q["gap"] = bool(z) and q["G"] > 1.5 * z["G"] and q["up"] > .2 * z["G"]
        if z and not q["gap"] and z["G"] + q["G"] > 0:
            t = q["tax"] / q["pbt"] if q["pbt"] > 0 else 0; n = q["n"] * (1 - (t if .05 <= t <= .35 else .22))
            q["inc"], q["core"] = n / mean([z["G"], q["G"]]), n / mean([z["T"], q["T"]]) if z["T"] + q["T"] > 0 else None
    i0 = max(1, len(R) - 10)  # 보통 10년. 그 전에 회사를 바꿀 만한 인수가 있었으면 그 두 해 전부터
    huge = [i for i, q in enumerate(R) if 0 < i < i0 and q["gap"]]
    if huge: i0 = max(1, huge[-1] - 2)
    elif R[i0 - 1]["big"]: i0 -= 1  # 바로 앞해의 인수도 보이게 한다(값은 비어 있을 수 있다)
    V = R[i0:]
    if not any(q["big"] for q in V): return dict(show=False, why="큰 인수가 없음")
    ok = [q for q in V if q["inc"] is not None]
    if len(ok) < 4: return dict(show=False, why="수익률을 잴 수 있는 해가 4년이 안 됨")
    hide = any(q["core"] is None or q["core"] > 1.5 for q in ok)
    last = max([i for i, q in enumerate(V) if q["gap"]], default=-1); aft = [q for q in V[last + 1:] if q["inc"] is not None]
    m3 = mean([q["inc"] for q in ok[-3:]]); old = (aft[:-3] if len(aft) >= 5 else ok[:-3])[-7:]; prev = mean([q["inc"] for q in old]) if old else None
    c3 = None if hide else mean([q["core"] for q in ok[-3:]]); cold = None if hide or not old else mean([q["core"] for q in old])
    down = None if cold is None else c3 < .85 * cold
    code = "bad" if m3 < r - .01 else "edge" if m3 < r + .01 else "watch" if prev is not None and m3 < .85 * prev else "good"
    why = None
    if code == "bad" and c3 is not None: why = "core" if c3 < r or (down and prev is not None and prev >= r) else "price"
    pick = sorted((q for q in V if q["amt"] or q["sp"] > .02 * q["eq"] or q["big"]), key=lambda q: -max((q["amt"] or 0) * unit, q["sp"]))[:5]
    W = []
    if any(q["ia"] > .02 * q["eq"] for q in V) and not all(q["known"] for q in V): W.append("impair")
    if hide: W.append("core")
    st = [q["fy"] for q in pick if not q["amt"] and q["sp"] and q["grow"] > max(2 * q["sp"], .1 * q["eq"])]
    if st: W.append(["stock", st])
    fall = [q["fy"] for z, q in zip(R, R[1:]) if q in V and q["grow"] < -.05 * z["eq"]]
    if fall: W.append(["fall", fall])
    f = lambda v: None if v is None else round(v * 100, 1)
    D = [dict(fy=q["fy"], amount=round(q["amt"] if q["amt"] else q["sp"] / unit, 1), cash=not q["amt"], **{k: (say.get(str(q["fy"])) or {}).get(k) or "" for k in ("name", "what", "src")}) for q in sorted(pick, key=lambda q: q["fy"])]
    return dict(show=True, r=r, years=[q["fy"] for q in V], inc=[f(q["inc"]) for q in V], core=None if hide else [f(q["core"]) for q in V], deals=D, impaired=round(sum(q["im"] for q in V) / unit, 1),
                verdict=code, reason=why, m3=f(m3), prev=f(prev), core3=f(c3), core_prev=f(cold), core_down=down, warn=W)


# ---------- 카드 ----------
VER = {"good": ("좋음", "Good", "g"), "watch": ("주의", "Watch", "o"), "edge": ("기준에 걸침", "Borderline", "o"), "bad": ("나쁨", "Bad", "r")}


def words(q, en):
    """(제목, 인수값 줄, 본업 줄)"""
    _ = lambda a, b: b if en else a
    now, r = f"{q['m3']:.0f}%", f"{q['r'] * 100:g}%"
    head = {"good": _(f"인수값을 치르고도 {now} 번다", f"Earns {now} even after paying for its deals"), "watch": _(f"인수값을 치르고 {now} 벌지만 내려가는 중", f"Earns {now} after its deals, but falling"),
            "edge": _(f"인수값까지 넣으면 {now}, 기준 {r} 언저리다", f"Earns {now} after its deals, right around {r}"),
            "bad": {"price": _(f"비싸게 인수해서 {now}밖에 못 번다", f"It overpaid: only {now} after its deals"), "core": _(f"본업이 약해져서 {now}밖에 못 번다", f"The business itself is weak: only {now} after its deals"), None: _(f"인수값까지 넣으면 {now}밖에 못 번다", f"Only {now} after its deals")}[q["reason"]]}[q["verdict"]]
    a = _(f"최근 3년 평균 {q['m3']:.1f}%", f"Last 3 years: {q['m3']:.1f}%") + ("" if q["prev"] is None else _(f", 그 전에는 {q['prev']:.1f}%", f", before that {q['prev']:.1f}%"))
    b = "" if q["core3"] is None else _(f"본업만 보면 {q['core3']:.0f}%", f"Without the deal costs: {q['core3']:.0f}%") + ("" if q["core_prev"] is None else _(f", 그 전에는 {q['core_prev']:.0f}%", f", before that {q['core_prev']:.0f}%") + (_(". 내려가는 중", ". Falling") if q["core_down"] else ""))
    return head, a, b


def chart(q, en):
    _ = lambda a, b: b if en else a
    ys, n, r = q["years"], len(q["years"]), q["r"] * 100
    al = [v for v in q["inc"] + (q["core"] or []) if v is not None] + [r]
    top, low = max(al) * 1.08, min(0, min(al)); R, T, H = 44, 34, 190
    X = lambda i: 14 + (400 - R - 22) * i / max(1, n - 1); Y = lambda v: T + (top - v) * (H - T) / (top - low)
    at = {d["fy"]: k for k, d in enumerate(q["deals"], 1)}; s = ""
    for i, y in enumerate(ys):
        if y in at: s += f'<rect x="{X(i) - 8:.1f}" y="{T}" width="16" height="{H - T}" fill="var(--o)" opacity=".22"/><circle cx="{X(i):.1f}" cy="16" r="11" fill="var(--o)"/><text x="{X(i):.1f}" y="20.5" style="text-anchor:middle;fill:var(--card);font-weight:700;font-size:13px">{at[y]}</text>'
    s += f'<line x1="0" x2="{400 - R}" y1="{Y(r):.1f}" y2="{Y(r):.1f}" stroke="var(--r)" stroke-width="1.5" stroke-dasharray="6 4"/>'
    def path(v, css):
        p = [(X(i), Y(x)) for i, x in enumerate(v) if x is not None]
        return f'<polyline fill="none" stroke-linejoin="round" stroke-linecap="round" {css} points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in p)}"/>', p[-1]
    ends = []
    if q["core"]:
        t, e = path(q["core"], 'stroke="var(--m)" stroke-width="2" stroke-dasharray="1 5"'); s += t; ends.append([e[1], [x for x in q["core"] if x is not None][-1], "var(--m)"])
    t, e = path(q["inc"], 'stroke="var(--b)" stroke-width="4"'); s += t; ends.append([e[1], [x for x in q["inc"] if x is not None][-1], "var(--t)"])
    if len(ends) == 2 and abs(ends[0][0] - ends[1][0]) < 14:
        k = sorted(ends); mid = (k[0][0] + k[1][0]) / 2; k[0][0], k[1][0] = mid - 7, mid + 7
    s += "".join(f'<text x="{400 - R + 2}" y="{y + 4:.1f}" style="fill:{c};font-weight:700;font-size:13px">{v:.0f}%</text>' for y, v, c in ends)
    every = 1 if n <= 13 else 2
    s += "".join(f'<text class="a" x="{X(i):.1f}" y="{H + 18}"{" style=font-weight:700;fill:var(--t)" if y in at else ""}>{y % 100:02d}</text>' for i, y in enumerate(ys) if i % every == 0 or y in at)
    key = lambda c, t: f'<span><i style="display:inline-block;width:16px;{c};vertical-align:middle;margin-right:5px"></i>{t}</span>'
    leg = key("border-top:4px solid var(--b)", _("인수 포함 수익률", "Return incl. deal costs")) + (key("border-top:2px dotted var(--m)", _("본업 수익률(참고)", "Business only (for reference)")) if q["core"] else "") + key("border-top:2px dashed var(--r)", _(f"기준 {r:g}%", f"Your {r:g}%"))
    say = "; ".join(f"{y} {v}%" for y, v in zip(ys, q["inc"]) if v is not None)
    return f'<div class="s ln" style="margin:10px 0 6px">{leg}</div><svg viewBox="0 0 400 {H + 24}" role="img" aria-label="{_("인수 포함 수익률", "Return incl. deal costs")} {say}">{s}</svg>'


def card(q, en=False):
    """수익성 칸 안에 들어가는 그림과 글. 색과 글꼴은 render_report.py의 것을 쓴다."""
    _ = lambda a, b: b if en else a
    e = lambda t: html.escape(str(t)); name, _e, tone = VER[q["verdict"]]; head, a, b = words(q, en); cur = q["cur"][1 if en else 0]
    money = lambda v: f"{cur}{v / 10:,.2f}bn" if en and q["cur"][1] != "₩" else f"{cur}{v:,.0f} x 100m" if en else (f"{v:,.0f}억" if v >= 100 else f"{v:,.1f}억")
    row = lambda no, n, s, v, c="var(--o)": f'<div style="display:flex;align-items:center;gap:10px;padding:9px 0;border-top:1px solid var(--l)"><span style="flex:none;width:23px;height:23px;border-radius:50%;background:{c};color:var(--card);font-size:13px;font-weight:700;text-align:center;line-height:23px">{no}</span><span style="flex:1"><b style="display:block;font-size:14px">{n}</b><span class="s">{s}</span></span><b style="white-space:nowrap">{v}</b></div>'
    li = ""
    for k, d in enumerate(q["deals"], 1):
        li += row(k, e(d["name"]) if d["name"] else _("이름 미확인", "Name not checked"), str(d["fy"]) + _("년", "") + (" · " + e(d["what"]) if d["what"] else "") + ("" if d["cash"] else _(" · 총 인수가격", " · total price")), money(d["amount"]) if d["amount"] else _("금액 미확인", "amount not checked"))
    if q["impaired"] > 0: li += row("×", _("장부에서 지운 돈", "Written off since"), f"{q['years'][0]}~{q['years'][-1]}" + _("년 영업권·무형자산 손상", ", goodwill and intangibles"), money(q["impaired"]), "var(--r)")
    W = []
    for w in q["warn"]:
        k, y = (w, None) if isinstance(w, str) else w; yy = ", ".join(map(str, y or []))
        W.append({"impair": _("지운 영업권을 확인하지 못했어요. 실제보다 좋아 보일 수 있어요.", "Write-offs could not be checked, so this may look better than it is."),
                  "core": _("장사에 묶인 돈이 너무 적어 본업 수익률은 뺐어요.", "Too little money is tied up in the business, so the business-only line is left out."),
                  "stock": _(f"{yy}년은 현금보다 훨씬 큰 인수예요. 주식으로 치렀을 수 있으니 총 인수가격을 확인하세요.", f"{yy}: the deal was far larger than the cash paid. It may have been paid in shares; check the total price."),
                  "fall": _(f"{yy}년에 영업권이 크게 줄었는데 이유를 확인하지 못했어요. 팔았거나 지웠을 수 있어요.", f"{yy}: goodwill fell sharply for a reason not checked. It may have been sold or written off.")}[k])
    return (f'<div style="border-top:1px solid var(--l);margin-top:18px;padding-top:14px"><div class="hd"><h3 style="margin:0">{_("인수 성적", "How its acquisitions did")}</h3><em class="ch {tone}">{_(name, _e)}</em></div>'
            f'<p class="ans" style="margin-top:8px">{head}</p><p class="s" style="margin:4px 0 0">{a}{"<br>" + b if b else ""}</p>{chart(q, en)}{li}'
            + "".join(f'<p class="s" style="margin:8px 0 0">⚠ {x}</p>' for x in W)
            + f'<p class="s">{_("금액은 그해 인수에 쓴 현금이에요(" + cur + "). " if any(d["cash"] for d in q["deals"]) else "금액 단위는 " + cur + "이에요. ", "Amounts are cash paid for deals that year unless marked. ")}{_("회사 전체의 성적이에요. 인수 하나하나가 성공했는지는 따로 봐야 해요. 좋음은 잘 번다는 뜻이지 주가가 싸다는 뜻이 아니에요.", "This grades the whole company, not each deal. Good means it earns well, not that the stock is cheap.")}</p></div>')


def page(q, en=False):
    import render_report as rr
    t = html.escape(q["name"])
    return f'<!DOCTYPE html><html lang="{"en" if en else "ko"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{t}</title><style>{rr.CSS}</style></head><body><main><section class="c"><h1>{t}</h1>{card(q, en)}</section></main></body></html>'


def run(land, tick, cache, r=.12, deals=None):
    land = land.upper()
    if land not in CUR: return dict(show=False, why=f"{land}: 이익과 영업권 기록을 자동으로 못 받는 나라. 공시를 직접 읽어야 한다")
    if not SIB.exists(): raise SystemExit("buy-sell 스킬이 같은 폴더에 있어야 한다")
    sys.path.insert(0, str(SIB)); import filings as fl
    D = fl.load(land, tick, cache)
    for z in D["annual"]:  # 2월 첫 주에 끝나는 해는 앞해다(홈디포·로우스·타겟)
        if z["end"][5:7] == "02" and int(z["end"][8:]) < 8: z["fy"] = int(z["end"][:4]) - 1
    if D.get("light"): return dict(show=False, why="순유형자산만 받는 회사라 잴 수 없음")
    X = extra_us(D, fl, tick, cache) if land == "US" else extra_kr(D, fl, tick, cache) if land == "KR" else extra_hk(D, fl, tick, cache, land)
    return dict(analyze(D["annual"], X, r, deals), name=D.get("name") or tick, land=land, tick=tick, cur=CUR[land], asof=D["annual"][-1]["end"])


def self_test():
    def make(ops, ia, T=50, sp=None, im=None, known=True, inop=True, acc=None):
        A = [dict(fy=2010 + i, end=f"{2010 + i}-12-31", ic=T + g, ia=g, gw=g, eq=100, op=o, pbt=o, tax=o * .25, rev=100) for i, (o, g) in enumerate(zip(ops, ia))]
        return A, {a["end"]: dict(am=0, acc=acc, sp=(sp or {}).get(a["fy"], 0), im=(im or {}).get(a["fy"], 0), inop=inop, bio=0, adj=0, known=known) for a in A}
    g = lambda *a, r=.12, d=None, **k: analyze(*make(*a, **k), r, d, 1)
    n = 11
    assert not g([10] * n, [0] * n)["show"]
    a, x = make([20] * n, [10] * 8 + [40] * 3, sp={2014: 1})
    for y in a: y["gw"] = 10
    assert not analyze(a, x, .12, None, 1)["show"]   # 영업권은 그대로이고 사용권 같은 무형자산만 는 회사
    q = g([20] * n, [10] * 5 + [30] * 6, sp={2015: 20}); assert q["verdict"] in ("good", "watch") and q["deals"][0]["fy"] == 2015 and q["deals"][0]["name"] == "" and len(q["inc"]) == 10
    p = g([12] * n, [0] * 3 + [200] * 8, sp={2013: 200}); assert p["verdict"] == "bad" and p["reason"] == "price" and p["inc"][2] is None and p["core3"] == 18.0   # 본업 18%, 인수 포함 3.6%
    c = g([20, 20, 20, 20, 20, 20, 20, 10, 4, 3, 2], [10] * 2 + [30] * 9, sp={2012: 20}); assert c["verdict"] == "bad" and c["reason"] == "core" and c["core_down"]
    half = g([20, 20, 20, 20, 20, 20, 20, 13, 11, 10, 10], [10] * 2 + [30] * 9, sp={2012: 20}); assert half["verdict"] == "bad" and half["reason"] == "core" and half["core3"] > 12   # 본업이 기준은 넘어도 무너져서 떨어진 경우
    assert g([12.8] * n, [10] * 2 + [30] * 9, sp={2012: 20})["verdict"] == "edge"
    w0 = g([8] * n, [60] * 2 + [90] * 4 + [40] * 5, sp={2012: 30}, im={2016: 50}); w1 = g([8] * n, [60] * 2 + [90] * 4 + [40] * 5, sp={2012: 30}); assert w0["inc"][-1] < w1["inc"][-1] and w0["impaired"] == 50   # 지운 돈을 되살리면 낮아진다
    assert any(x[0] == "fall" for x in w1["warn"]) and not any(x[0] == "fall" for x in w0["warn"])
    k0 = g([8] * n, [10] * 5 + [30] * 6, sp={2015: 20}, im={2018: 4}, inop=False); k1 = g([8] * n, [10] * 5 + [30] * 6, sp={2015: 20}, im={2018: 4}); assert k0["inc"][7] < k1["inc"][7]   # 한국은 이익에 되돌리지 않는다
    h = g([20] * n, [10] * 5 + [30] * 6, T=5, sp={2015: 20}, known=False); assert h["core"] is None and h["reason"] is None and "core" in h["warn"] and "impair" in h["warn"]
    assert "impair" not in g([20] * n, [10] * 5 + [30] * 6, sp={2015: 20}, known=False, d={"impair": {str(y): 0 for y in range(2010, 2021)}})["warn"]
    s = g([20] * n, [10] * 5 + [60] * 6, sp={2015: 5}); assert ["stock", [2015]] in s["warn"] and not any(x[0] == "stock" for x in g([20] * n, [10] * 5 + [60] * 6, sp={2015: 5}, d={"deals": {"2015": {"name": "A<b>", "amount": 50}}})["warn"])
    L = [dict(sj_div="CF", account_nm=a, thstrm_amount=b) for a, b in (("사업결합으로？인한？현금유출", 7), ("사업결합으로 인한 현금유입", 2), ("무형자산손상차손", 3), ("유형자산손상차손", 9), ("무형자산상각비", 4), ("종속기업투자의 취득", 5), ("감가상각비및무형자산상각비", 50))] + [dict(sj_div="BS", account_nm="생물자산", thstrm_amount=6)]
    z = kr_lines(L, "thstrm_amount", lambda v: v); assert (z["sp"], z["im"], z["am"], z["bio"]) == (7, 3, 4, 6)
    for x in (q, p, c, h, s, w0, k0):
        x.update(cur=CUR["US"], name="T"); a, b = card(x), card(x, True)
        assert not re.search("[가-힣]", b), "영어판에 한글"
        assert "인수 성적" in a and "nan" not in a
    q["deals"][0]["name"] = "A<b>"; assert "A&lt;b&gt;" in card(q)
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("land", nargs="?"); p.add_argument("tick", nargs="?"); p.add_argument("--out", default="acq.json"); p.add_argument("--html"); p.add_argument("--deals"); p.add_argument("--r", type=float, default=.12); p.add_argument("--cache", default="filings"); p.add_argument("--lang", default="ko"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test: self_test(); raise SystemExit
    if not a.tick: p.error("나라와 종목코드가 필요하다")
    q = run(a.land, a.tick, a.cache, a.r, json.load(open(a.deals, encoding="utf-8")) if a.deals else None)
    json.dump(q, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not q["show"]: print("카드 없음:", q["why"]); raise SystemExit
    if a.html: open(a.html, "w", encoding="utf-8").write(page(q, a.lang == "en"))
    print(json.dumps({k: q[k] for k in ("name", "verdict", "reason", "m3", "prev", "core3", "core_prev", "warn", "years", "inc", "core", "deals", "impaired")}, ensure_ascii=False))
    miss = [str(d["fy"]) for d in q["deals"] if not d["name"]]
    if miss: print("찾을 것: " + ", ".join(miss) + "년에 산 회사 이름과 하는 일(사업보고서 주석 '사업결합', 10-K 주석 Acquisitions). deals.json에 넣고 다시 돌린다")
