#!/usr/bin/env python3
"""직원 한 명당 숫자: 사람을 더 뽑지 않고도 클 수 있나. 회사 자신의 10년 흐름만 본다.
  DART_KEY=… python3 employees.py KR 041830 --out emp.json [--hand hand.json]
  python3 employees.py US KO --out emp.json      (HK 0700, CN 000333도 같다. 연차보고서 10여 개를 받으므로 몇 분 걸린다. pdftotext가 있어야 한다)
  python3 employees.py --self-test
report.json에 "emp":"emp.json"을 적으면 수익성 칸의 '자세히'에 붙는다. 한국·미국·홍콩·중국 본토가 된다. **판정과 매수선에는 쓰지 않는다.** 질문을 찾는 숫자다.

읽는 법(회사마다 바꾸지 않는다):
  한국  사업보고서 '직원 등의 현황'(정규직+기간제, 미등기임원 포함 여부는 회사마다 다르다). 이 표는 본사만 세므로 매출·영업이익도 본사만(별도 재무제표) 쓴다
  미국  10-K 글에서 직원 수를 읽는다(전 세계, 연결). 급여 총액은 공시하지 않아 급여 줄이 없다
  중국  연차보고서의 '在职员工的数量合计'(그룹 전체)와 현금흐름표의 직원에게 준 돈. 본토에도 상장한 홍콩 회사도 이 방법
  홍콩  연차보고서 글에서 그룹 직원 수와 총 인건비를 읽는다. 회사마다 문장이 달라 못 읽는 해가 있다
  홍콩·중국의 급여는 보험·복리후생까지 넣은 인건비라 한국 숫자보다 크게 나온다
  한 명당 = 그해 숫자 ÷ 연초·연말 평균 직원 수. 첫해는 연말 직원 수. 한 명당 급여는 공시된 1인 평균 급여(사람 수로 가중 평균)
  금융사는 영업이익 대신 순이익
  빠르기 = 양 끝 세 해의 가운데 값 사이(기록이 6년이 안 되면 첫 해와 끝 해)
외주로 돌리면 직원만 줄어 좋아 보인다. 외주비는 읽지 못하므로 사업보고서 주석의 '비용의 성격별 분류'에서 지급수수료·외주비를 확인한다.
못 읽은 해는 비운다. 공시에서 찾으면 --hand {"2020":{"n":1234,"pay":…},"why":"…"}(pay는 급여 총액, 원)로 넣는다."""
import argparse, datetime as dt, hashlib, html, json, os, pathlib, re, shutil, statistics as st, subprocess, sys, tempfile, urllib.parse
from concurrent.futures import ThreadPoolExecutor

SIB = pathlib.Path(__file__).resolve().parents[2] / "buy-sell" / "scripts"
sys.path.insert(0, str(SIB))
FIN = {"KR": ("64", "65", "66"), "US": ("60", "61", "62", "63"), "HK": (), "CN": ()}


def kr_staff(L, num):
    """직원 표 한 해 → (직원 수, 급여 총액, 1인 평균 급여)"""
    S = [x for x in L if re.search("합계|총계|^계$", re.sub(r"\s", "", (x.get("fo_bbm") or "") + (x.get("sexdstn") or "")))]
    cnt = lambda x: num(x.get("sm")) or (num(x.get("rgllbr_co")) or 0) + (num(x.get("cnttk_co")) or 0)
    B = [x for x in L if x not in S]
    both = [x for x in S if re.fullmatch("남|여", (x.get("sexdstn") or "").strip())]; one = [x for x in S if x not in both]
    U = both or one[-1:] or B  # 남녀 합계 줄이 있으면 그것만, 없으면 모두 합계 한 줄, 그것도 없으면 부문을 더한다
    n = sum(map(cnt, U)); P = U if all(num(x.get("fyer_salary_totamt")) for x in U if cnt(x)) else B
    pay = sum(num(x.get("fyer_salary_totamt")) or 0 for x in P if cnt(x)) if P and all(num(x.get("fyer_salary_totamt")) for x in P if cnt(x)) else None
    av = [(num(x.get("jan_salary_am")), cnt(x)) for x in P if cnt(x)]; avg = sum(a * k for a, k in av) / sum(k for _a, k in av) if av and all(a for a, _k in av) else None
    def won(v, lo, hi):  # 천 원·백만 원으로 적은 표를 원으로. 한 사람 급여로 말이 되는 단위 하나만 받는다
        for k in (1, 1e3, 1e6):
            if v and lo <= v * k <= hi: return k
    if pay and n: k = won(pay / n, 1e7, 8e8); pay = pay * k if k else None
    if avg: k = won(avg, 1e7, 8e8); avg = avg * k if k else None
    return n or None, pay, avg or (pay / n if pay and n else None)


WHO = r"(?:employees|people|associates|team ?members|teammates|colleagues|persons|individuals)"


def us_staff(page):
    """10-K 글에서 전체 직원 수. 여러 숫자가 나오면 가장 큰 것(지역·부문 수보다 전체가 크다)."""
    t = re.sub(r"[\s\u200b]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))); got = []
    for m in re.finditer(r"(approximately|about|over|nearly|had|employed|employs?|total of|totaled|were) (?:a total of |approximately |about |over |nearly )?(\d{1,3}(?:,\d{3})+)((?: and \d{1,3}(?:,\d{3})+)?)((?: [\w/\-]+,?){0,9}?) " + WHO + r"\b", t, re.I):
        if not re.search(r"shares|stock|holders|million|billion|square|stores|\$|customers|retire|former|acres", m[4], re.I): got.append(float(m[2].replace(",", "")))
    return max(got, default=None)


# ---------- 홍콩·중국: 연차보고서 PDF ----------
def pdf_text(url, cache):
    f = pathlib.Path(cache) / ("rpt_" + hashlib.md5(url.encode()).hexdigest() + ".txt")
    if f.exists(): return f.read_text("utf8")
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "a.pdf"
        for _i in range(3):
            subprocess.run(["curl", "-sL", "-m", "240", "-A", "Mozilla/5.0", url, "-o", str(p)], capture_output=True)
            if p.exists() and p.read_bytes()[:4] == b"%PDF": break
        else: return ""
        run_ = lambda *o: subprocess.run(["pdftotext", *o, str(p), "-"], capture_output=True).stdout.decode("utf8", "replace")
        t = run_() + "\f@@layout@@\n" + run_("-layout")
    if len(t) > 20000: f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t, "utf8")
    return t


def cn_reports(code, cache):
    """{사업연도: PDF 주소}"""
    import filings as fl
    out = {}
    for p in range(1, 8):
        u = "https://np-anotice-stock.eastmoney.com/api/security/ann?" + urllib.parse.urlencode(dict(sr=-1, page_size=100, page_index=p, ann_type="A", client_source="web", stock_list=code, f_node=1, s_node=1))
        L = (json.loads(fl.get(u, cache)).get("data") or {}).get("list") or []
        for x in L:
            m = re.search(r"(20\d\d)\s*年?年度报告", x["title"])
            if m and not re.search("摘要|英文|半年|取消|说明|审计|意见|公告$|提示|英语", x["title"]):
                y = int(m[1]); fix = bool(re.search("更正|修订|更新", x["title"]))
                if y not in out or fix: out[y] = f"https://pdf.dfcfw.com/pdf/H2_{x['art_code']}_1.pdf"
        if len(L) < 100: break
    return out


def cn_staff(t):
    m = re.search(r"(?:报告期末)?在职员工的?数量合计\s*(?:（人）|\(人\))?\s*([\d,]+)", re.sub(r"\s+", " ", t.split("@@layout@@")[-1]))
    return float(m[1].replace(",", "")) if m and m[1].strip(",") else None


def hk_reports(code, ends, cache):
    import filings as fl
    H = "https://www1.hkexnews.hk"; go = lambda u: fl.get(u, cache, html=True)
    i = next(x["stockId"] for x in json.loads(re.search(r"\((.*)\)", go(f"{H}/search/prefix.do?callback=callback&lang=EN&type=A&name={code}&market=SEHK"), re.S)[1])["stockInfo"] if x["code"] == code)
    j = json.loads(go(f"{H}/search/titleSearchServlet.do?sortDir=0&sortByOptions=DateTime&category=0&market=SEHK&stockId={i}&documentType=-1&fromDate={ends[0][:4]}0101&toDate={dt.date.today():%Y%m%d}&title=&searchType=1&t1code=40000&t2Gcode=-2&t2code=40100&rowRange=100&lang=EN"))
    out = {}
    for x in json.loads(j.get("result") or "null") or []:
        if not x["FILE_LINK"].lower().endswith(".pdf"): continue
        d = dt.datetime.strptime(x["DATE_TIME"][:10], "%d/%m/%Y").date(); e = [z for z in ends if 30 < (d - dt.date.fromisoformat(z)).days < 300]
        if e: out.setdefault(e[-1], H + x["FILE_LINK"])
    return out


NUM = r"(\d{1,3}(?:,\d{3})+|\d{2,3}(?:\.\d+)? thousand|\d{2,3}(?! ?[,.%\d]))"
val = lambda x: float(x.split()[0].replace(",", "")) * (1e3 if "thousand" in x else 1)


def hk_staff(t):
    """(올해 직원 수, 지난해 직원 수). 그룹 전체를 말하는 문장만 고른다."""
    t = re.sub(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]+", " ", t.split("@@layout@@")[0]); t = re.sub(r"(?<![\d,])(\d{1,3},\d{3})\d{1,2}(?= (?:\w+ )?(?:employees|staff))", r"\1", re.sub(r"\s+", " ", t)); best = (0, None, None)  # 숫자에 붙은 주석 번호를 뗀다
    for m in re.finditer(NUM + r" ((?:[A-Za-z\-()/,]+ ){0,6}?)(?:employees|staff|people|persons|workforce)\b", t):
        n = val(m[1]); a, z = t[max(0, m.start() - 190):m.start()], t[m.end():m.end() + 130]; a = re.split(r"(?<=[a-z)])\. (?=[A-Z])", a)[-1]
        if re.search(r"option|share|award|HK\$|RMB|million|train|hours|survey|volunt|particip|male|visit|donat|benefit|customers", a[-80:] + m[2], re.I): continue
        if not re.search(r"employ|\bhad\b|\bhas\b|total|headcount|number of|workforce", a[-110:] + m[2], re.I): continue
        sc = 2 * bool(re.search(r"(Group|Company|We|we|TTI)\b", a)) + 3 * bool(re.search(r"(As at|As of|at the end of|as at|as of|on) (\d+ )?\w+", a)) + bool(re.search(r"employ|\bhad\b", a[-60:])) + bool("total" in a[-40:]) - 2 * bool(re.search(r"over|more than|nearly", a[-14:])) + 3 * bool(re.match(r" in total", z)) - 4 * bool(re.search(r"including|of which|in which|with approximately|with about|among|subsidiar|R&D|sales|research", a[-45:] + m[2], re.I))
        y = re.search(r"\((?:as at |at )?(?:31 December |30 June |31 March )?20\d\d:? ?(?:approximately |about )?" + NUM, z)
        if sc >= 3 and sc > best[0] and n >= 50: best = (sc, n, val(y[1]) if y and .4 < val(y[1]) / n < 2.5 else None)
    if best[1]: return best[1:]
    m = re.search(r"(?:staff|workforce|headcount)(?: size)? of (?:around |approximately |about )?" + NUM + r"(?: \((?:\d+ \w+ )?20\d\d: (?:around |approximately |about )?" + NUM + ")?", t)
    if m and val(m[1]) >= 500: return val(m[1]), val(m[2]) if m[2] else None
    m = re.search(r"(?:number of|total) (?:\w+ ){0,4}(?:employees|staff)(?: \w+){0,4} (?:was|were|is|of|stood at|reached|totall?ed) (?:approximately |about )?" + NUM, t, re.I)
    return (val(m[1]), None) if m else (None, None)


MONEY = r"(RMB|US\$|USD|HK\$|HKD|\$) ?([\d,]+(?:\.\d+)?) ?(billion|million|thousand|’000|'000)?"


def hk_pay(t):
    """(통화, 올해 인건비, 지난해 인건비). 총액을 말하는 문장만."""
    t = re.sub(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]+", " ", t.split("@@layout@@")[0]); t = re.sub(r"\s+", " ", t).replace("U.S.$", "US$"); best = (0, None)
    amt = lambda a, b: round(float(a.replace(",", "")) * {"b": 1e9, "m": 1e6, "t": 1e3, "’": 1e3, "'": 1e3}.get((b or " ")[0], 1))
    for m in re.finditer(r"((?:total |aggregate )?(?:remuneration|staff|employees?|personnel|labour)(?:’s|'s)?(?: benefits?)? (?:costs?|expenses?|expenditures?|remuneration)|staff remuneration|remuneration of (?:the )?employees)([^.$]{0,170}?)" + MONEY, t, re.I):
        v = amt(m[4], m[5]); a = t[max(0, m.start() - 90):m.start()] + m[2]
        if v < 1e7 or re.search(r"research|development|R&D|share-based|capitali|not include|increase(d)? (of|by)|decreas\w+ (of|by)|contribution", a, re.I): continue
        sc = 1 + 2 * bool(re.match("total|aggregate", m[1], re.I)) + 2 * bool(re.search(r"amounted to|was|were|approximately|totall?ed", m[2])) + bool(re.search("Group|year", a)) + bool(re.search("includ", m[2]))
        y = re.match(r"[^.]{0,40}?\((?:for the year ended \w+ \w+ )?(?:20\d\d|for \w+)[^)]{0,25}?" + MONEY, t[m.end():m.end() + 120])
        if sc >= 3 and sc > best[0]: best = (sc, (m[3].upper().replace("USD", "US$").replace("HKD", "HK$").replace("$", "HK$").replace("USHK", "US").replace("HKHK", "HK"), v, amt(y[2], y[3]) if y and .3 < amt(y[2], y[3]) / v < 3 else None))
    return best[1] or (None, None, None)


def hk_table(t, rev, rev0):
    """주석 표에서 (올해 인건비, 지난해 인건비). 표의 단위는 같은 보고서의 매출 줄(올해·지난해 비율이 맞는 것)로 맞춘다."""
    T = re.sub(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]+", " ", t.split("@@layout@@")[-1]).split("\n")
    def two(x):
        v = [float(a.replace(",", "")) for a in re.findall(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\d,])", x)]
        return v[:2] if len(v) == 2 else None
    U = []
    for x in T:
        if re.match(r"\s*(total )?(revenue|turnover)\b", x, re.I) and (v := two(x)) and abs(v[0] / v[1] / (rev / rev0) - 1) < .1: U.append(rev / v[0])
    if not U: return None, None
    unit = st.mode([round(u, -int(len(str(int(u)))) + 2) if u >= 10 else round(u, 1) for u in U]); k = min(U, key=lambda u: abs(u - unit))
    G = []
    for i, x in enumerate(T):
        if not re.match(r"\s*(total )?(staff costs?|employee benefits? expenses?|employee costs?)\b", x, re.I) or re.search("research|accru|payable|sales|administ", x, re.I): continue
        v = two(x) or next((two(y) for y in T[i + 1:i + 19] if re.fullmatch(r"[\s\d,]+", y) and y.strip() and two(y)), None)
        if v is None: v = next((two(y) for y in T[i + 1:i + 3] if two(y) and re.match(r"\s*(remuneration|emoluments|directors|of directors|\()", y, re.I)), None)
        if v and .5 < v[0] / v[1] < 2 and .002 < v[0] * k / rev < .9: G.append([a * k for a in v])
    return max(G) if G else (None, None)


def east_rows(D, land, cache, fin, notes):
    import filings as fl, filings_hk as fh
    if not shutil.which("pdftotext"): raise SystemExit("pdftotext가 없어 보고서를 읽지 못한다(poppler를 설치한다)")
    A = [z for z in D["annual"] if z["fy"] >= D["annual"][-1]["fy"] - 10]; sym = D["twin"] or D["sym"]; row = lambda a, n, p: dict(fy=a["fy"], n=n, pay=p, avg=None, rev=a["rev"], op=a["ni" if fin else "op"])
    if not sym.endswith(".HK"):
        U = cn_reports(sym[:6], cache); by = {}
        for k in "GBIS":
            L = fh.rows(f"RPT_F10_FINANCE_{k}CASHFLOW", sym.replace(".SS", ".SH"), cache)
            if L: break
        for r in L: by[r["REPORT_DATE"][:10]] = r.get("PAY_STAFF_CASH")
        with ThreadPoolExecutor(4) as e: T = list(e.map(lambda a: cn_staff(pdf_text(U[a["fy"]], cache)) if a["fy"] in U else None, A))
        FX = fh.rates(cache) if land == "HK" else None
        return [row(a, n, by[a["end"]] * (fh.near(FX, a["end"][:7]) if FX else 1) if by.get(a["end"]) else None) for a, n in zip(A, T)]
    U = hk_reports(sym.split(".")[0].zfill(5), [a["end"] for a in A], cache); FX = fh.rates(cache)
    with ThreadPoolExecutor(4) as e: T = list(e.map(lambda a: pdf_text(U[a["end"]], cache) if a["end"] in U else "", A))
    N, P, tab = {}, {}, []; k = lambda c, e: {"RMB": fh.near(FX, e[:7]), "US$": 7.8, "HK$": 1.0}[c]
    for i, (a, t) in enumerate(zip(A, T)):
        if not t: continue
        n, n0 = hk_staff(t); c, p, p0 = hk_pay(t)
        if n: N[a["fy"]] = n
        if p: P[a["fy"]] = p * k(c, a["end"])
        if a["fy"] not in P and i and a["rev"] and A[i - 1]["rev"]:
            q, q0 = hk_table(t, a["rev"], A[i - 1]["rev"])
            if q: P[a["fy"]] = q; P.setdefault(A[i - 1]["fy"], q0 * fh.near(FX, A[i - 1]["end"][:7]) / fh.near(FX, a["end"][:7])); tab.append(a["fy"])
        if i:  # 보고서가 지난해 숫자도 적었으면 못 읽은 지난해만 채운다
            b = A[i - 1]
            if n0: N.setdefault(b["fy"], n0)
            if p0: P.setdefault(b["fy"], p0 * k(c, b["end"]))
    for a in A:  # 말이 안 되는 값은 버린다
        r = P.get(a["fy"])
        if r and a["rev"] and not .002 < r / a["rev"] < .9: P.pop(a["fy"])
    for X in (N, P):  # 앞뒤 해는 비슷한데 한 해만 2배 넘게 튀면 잘못 읽은 것이다
        for y in list(X):
            z = [X[q] for q in (y - 1, y + 1) if X.get(q)]
            if len(z) == 2 and X[y] and max(z) / min(z) < 1.6 and not .5 < X[y] / (sum(z) / 2) < 2: X[y] = None
    return [row(a, N.get(a["fy"]), P.get(a["fy"])) for a in A]


def cagr(a, b, n): return (b / a) ** (1 / n) - 1 if a and b and a > 0 and b > 0 and n > 0 else None


def speed(R, k):
    Y = [(r["fy"], r[k]) for r in R if r.get(k) is not None]
    if len(Y) >= 6: return cagr(st.median(v for _y, v in Y[:3]), st.median(v for _y, v in Y[-3:]), Y[-2][0] - Y[1][0])
    return cagr(Y[0][1], Y[-1][1], Y[-1][0] - Y[0][0]) if len(Y) >= 3 else None


def analyze(rows, hand=None):
    """rows: [{fy, n, pay, avg, rev, op}] 오래된 해부터"""
    H, R, p = hand or {}, [], None
    for x in rows:
        h = H.get(str(x["fy"])) or {}; x = {**x, **h}
        if h.get("pay") and "avg" not in h: x["avg"] = h["pay"] / x["n"] if x["n"] else None
        m = None if not x["n"] else (x["n"] + p["n"]) / 2 if p and p["n"] and p["fy"] == x["fy"] - 1 else x["n"]
        d = lambda v: None if v is None or not m else v / m
        if x["avg"] is None and x["pay"] and m: x["avg"] = x["pay"] / m
        R.append(dict(x, rev1=d(x["rev"]), op1=d(x["op"]), share=x["pay"] / x["rev"] if x["pay"] and x["rev"] else None, jump=bool(p and p["n"] and x["n"] and not .75 < x["n"] / p["n"] < 1.33))); p = x
    R = R[-10:] if len(R) > 10 else R
    ok = [r for r in R if r["rev1"] is not None]
    if len(ok) < 3: return dict(error="직원 수를 3년 이상 읽지 못함")
    g = {k: speed(R, k) for k in ("rev", "n", "rev1", "op1", "avg")}; z = ok[-1]; o = next((r for r in ok if r["fy"] == z["fy"] - 3), None)
    drop = o and o["op1"] and z["op1"] is not None and o["op1"] > 0 and z["rev"] > o["rev"] and z["op1"] / o["op1"] - 1
    return dict(rows=R, speed={k: None if v is None else round(v, 4) for k, v in g.items()}, drop=round(drop, 4) if drop and drop < -.1 else None, hit=round(.1 * z["pay"] / z["op"], 4) if z["pay"] and z["op"] and z["op"] > 0 else None,
                jumps=[r["fy"] for r in R if r["jump"]], missing=[f"{r['fy']} 직원 수" for r in R if not r["n"]] + [f"{r['fy']} 급여" for r in R if r["n"] and any(x["pay"] for x in R) and not r["pay"]])


def run(land, tick, cache, hand=None):
    land = land.upper()
    if land not in FIN: return dict(error="한국(KR)·미국(US)·홍콩(HK)·중국 본토(CN)만 된다")
    if not SIB.exists(): raise SystemExit("buy-sell 스킬이 같은 폴더에 있어야 한다")
    import filings as fl
    D = fl.load(land, tick, cache)
    for z in D["annual"]:  # 2월 첫 주에 끝나는 해는 앞해다(홈디포·로우스·타겟). 그대로 두면 같은 해가 두 번 나온다
        if z["end"][5:7] == "02" and int(z["end"][8:]) < 8: z["fy"] = int(z["end"][:4]) - 1
    A, notes = [z for z in D["annual"] if z["fy"] >= D["annual"][-1]["fy"] - 10], []
    if D.get("light"): return dict(error="순유형자산만 받는 회사라 잴 수 없음")
    fin = str((D.get("ind") or {}).get("code") or "")[:2] in FIN[land] or land in ("HK", "CN") and bool(re.search("银行|保险|证券|金融|信托", str((D.get("ind") or {}).get("industry") or ""))); rows = []
    if land in ("HK", "CN"): rows = east_rows(D, land, cache, fin, notes)
    elif land == "KR":
        key = os.environ["DART_KEY"]; corp = fl.get("https://dart.fss.or.kr/corp/searchExistAll.ax", cache, data=f"textCrpNm={tick}").strip()
        api = lambda p, q: json.loads(fl.get(f"https://opendart.fss.or.kr/api/{p}.json?crtfc_key={key}&corp_code={corp}&{q}&reprt_code=11011", cache)).get("list") or []
        for a in A:
            n, pay, avg = kr_staff(api("empSttus", f"bsns_year={a['fy']}"), fl.num); L = api("fnlttSinglAcntAll", f"bsns_year={a['fy']}&fs_div=OFS"); q = fl.kr_line(L, False) if L else {}
            rows.append(dict(fy=a["fy"], n=n, pay=pay, avg=avg, rev=q.get("rev"), op=q.get("ni" if fin else "op")))
        r, a = rows[-1], A[-1]
        if r["rev"] and a["rev"] and r["rev"] < .8 * a["rev"]: notes.append(["part", round(r["rev"] / a["rev"], 2)])
    else:
        ua = os.environ.get("SEC_UA", "buffett-village research contact@example.com")
        cik = next(v["cik_str"] for v in json.loads(fl.get("https://www.sec.gov/files/company_tickers.json", cache, ua)).values() if v["ticker"] == tick.upper().replace(".", "-"))
        S = json.loads(fl.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", cache, ua))["filings"]
        F = [S["recent"]] + [json.loads(fl.get("https://data.sec.gov/submissions/" + x["name"], cache, ua)) for x in S.get("files", []) if x["filingTo"] >= A[0]["end"]]
        U = {e: f"https://www.sec.gov/Archives/edgar/data/{cik}/{n.replace('-', '')}/{d}" for f in F for k, n, d, e in zip(f["form"], f["accessionNumber"], f["primaryDocument"], f["reportDate"]) if k == "10-K"}
        for a in A:
            try: n = us_staff(fl.get(U[a["end"]], cache, ua, html=True)) if a["end"] in U else None
            except OSError: n = None
            rows.append(dict(fy=a["fy"], n=n, pay=None, avg=None, rev=a["rev"], op=a["ni" if fin else "op"]))
    f = analyze(rows, hand)
    return f if f.get("error") else dict(f, name=D.get("name") or tick, land=land, tick=tick, financial=fin, notes=notes)


def say(q, en=False):
    """숫자가 말해 주는 것. 사실과 확인할 질문만 쓴다."""
    _ = lambda k, e: e if en else k; g, R, out = q["speed"], q["rows"], []; pc = lambda v: "0%" if abs(v) < .0005 else f"{v * 100:+.1f}%".replace("-", "−"); earn = _("순이익" if q["financial"] else "영업이익", "net profit" if q["financial"] else "operating profit")
    if None not in (g["rev"], g["n"], g["rev1"]):
        w = _("**사람을 늘린 것보다 더 컸어요.**", "**It grew faster than its headcount.**") if g["rev1"] > .03 else _("**물가를 빼면, 사람을 늘린 만큼만 컸어요.**", "**After inflation, it only grew as fast as its headcount.**") if g["rev1"] >= 0 else _("**한 명당 매출이 줄었어요.**", "**Sales per employee fell.**")
        out.append(w + _(f" 1년에 매출 {pc(g['rev'])}, 직원 {pc(g['n'])}, 한 명당 매출 {pc(g['rev1'])}예요.", f" Per year: sales {pc(g['rev'])}, headcount {pc(g['n'])}, sales per employee {pc(g['rev1'])}."))
    if g["op1"] is not None and g["avg"] is not None:
        d = g["op1"] - g["avg"]; w = _("**한 명이 버는 돈이 급여보다 빨리 늘었어요.**", "**Profit per employee grew faster than pay.**") if d > .01 else _("**급여가 한 명이 버는 돈보다 빨리 늘었어요.**", "**Pay grew faster than profit per employee.**") if d < -.01 else _("**한 명이 버는 돈과 급여가 비슷하게 늘었어요.**", "**Profit per employee and pay grew at about the same pace.**")
        out.append(w + _(f" 1년에 한 명당 {earn} {pc(g['op1'])}, 급여 {pc(g['avg'])}예요.", f" Per year: {earn} per employee {pc(g['op1'])}, pay {pc(g['avg'])}."))
    if q["drop"]: out.append(_(f"**최근 3년은 매출이 늘었는데 한 명당 {earn}은 {abs(q['drop']) * 100:.0f}% 줄었어요.** 사람을 미리 뽑았는지, 경쟁이 심해졌는지 공시에서 확인할 일이에요.", f"**Over the last three years sales rose but {earn} per employee fell {abs(q['drop']) * 100:.0f}%.** Check the filings: hiring ahead of growth, or tougher competition?"))
    if q["hit"]: out.append(_(f"급여가 10% 오르고 다른 것이 그대로면 {earn}이 약 {q['hit'] * 100:.0f}% 줄어요.", f"If pay rose 10% and nothing else changed, {earn} would fall about {q['hit'] * 100:.0f}%."))
    return out


def blocks(q, en=False):
    _ = lambda k, e: e if en else k; R = [r for r in q["rows"] if r["rev1"] is not None]; kr = q["land"] == "KR"; B = 1e6 if en and kr else 1e3 if en or q["land"] == "US" else 1e4
    n = lambda v: "-" if v is None else f"{v / B:,.0f}" if abs(v / B) >= 10 else f"{v / B:,.1f}"; out = [dict(t="text", s=s) for s in say(q, en)]
    pay = any(r["avg"] for r in R); G = R[next((i for i, r in enumerate(R) if r["op1"] is not None and (r["avg"] or not pay)), 0):]  # 선은 모두 읽힌 첫 해부터
    ix = lambda k: [None if r[k] is None else r[k] / G[0][k] * 100 for r in G] if len(G) > 2 and G[0][k] and G[0][k] > 0 and all(r[k] is None or abs(r[k] / G[0][k]) < 10 for r in G) else None
    S = [(lab, ix(k), c) for lab, k, c in ((_("번 돈", "Profit"), "op1", "b"), (_("급여", "Pay"), "avg", "g") if pay else (_("매출", "Sales"), "rev1", "g")) if ix(k)]
    if S: out.append(dict(t="lines", title=_(f"직원 한 명당 ({G[0]['fy']}년 = 100)", f"Per employee ({G[0]['fy']} = 100)"), years=[r["fy"] for r in G], series=[list(x) for x in S]))
    H = [_("연도", "Year"), _("직원 수", "Staff"), _("매출", "Sales"), _("번 돈", "Profit")] + [_("급여", "Pay"), _("급여÷매출", "Pay/sales")] * pay
    out.append(dict(t="table", head=H, rows=[[str(r["fy"]), f"{r['n']:,.0f}", n(r["rev1"]), n(r["op1"])] + [n(r["avg"]), "-" if r["share"] is None else f"{r['share'] * 100:.1f}%"] * pay for r in R], num=True))
    unit = dict(KR=("만 원", "million won"), US=("천 달러", "thousand dollars"), HK=("만 홍콩달러", "thousand HK dollars"), CN=("만 위안", "thousand yuan"))[q["land"]][en]; us = q["land"] == "US"
    t = _(f"매출·번 돈·급여는 직원 한 명당, 단위 {unit}." if pay else f"매출·번 돈은 직원 한 명당, 단위 {unit}." + (" 미국 회사는 대부분 급여 총액을 공시하지 않아요." if us else " 급여 총액은 보고서에서 못 읽었어요."), f"Per employee, in {unit}." + ("" if pay else " Most US companies do not report total pay." if us else " Total pay could not be read from the reports."))
    if pay and q["land"] in ("HK", "CN"): t += _(" 급여는 보험·복리후생까지 넣은 인건비예요.", " Pay includes insurance and benefits.")
    if kr: t += _(" 자회사를 뺀 본사만의 숫자예요.", " Parent company only, without subsidiaries.")
    for k, v in q["notes"]:
        if k == "part": t += _(f" **본사 매출은 그룹 전체의 {v * 100:.0f}%예요.** 해외 법인 같은 자회사가 번 돈은 빠져 있어 회사 전체 모습과 다를 수 있어요.", f" **The parent is {v * 100:.0f}% of group sales.** What subsidiaries earn is left out, so this may not reflect the whole group.")
    if q["jumps"]: y = ", ".join(map(str, q["jumps"])); t += _(f" {y}년은 직원 수가 크게 바뀌었어요. 인수·분할이나 세는 법이 바뀐 것일 수 있어요.", f" Headcount changed sharply in {y}: possibly a deal, a split or a new way of counting.")
    t += _(" 일을 외주로 돌리면 직원만 줄어 좋아 보일 수 있어요(외주비는 미확인).", " Outsourcing cuts headcount and can flatter these figures (outsourcing cost not checked).")
    return [dict(t="more", title=_("직원 한 명당", "Per employee"), blocks=out + [dict(t="note", s=t)])]


def self_test():
    num = lambda x: float(str(x).replace(",", "")) if re.match(r"^-?[\d,.]+$", str(x)) else None; r = lambda b, s, n, p, a: dict(fo_bbm=b, sexdstn=s, sm=n, fyer_salary_totamt=p, jan_salary_am=a)
    assert kr_staff([r("전사", "남", "10", "500,000,000", "50,000,000"), r("전사", "여", "10", "400,000,000", "40,000,000")], num) == (20, 9e8, 4.5e7)
    assert kr_staff([r("A", "남", "10", "-", "-"), r("B", "남", "5", "-", "-"), r("성별합계", "남", "15", "900", "60")], num) == (15, 9e8, 6e7)
    assert kr_staff([r("A", "남", "10", "-", "-")], num) == (10, None, None) and kr_staff([], num)[0] is None
    assert us_staff("we had approximately 61,800 and 100,300 employees, respectively. approximately 2,900 employees in Korea. 14,016 Stock issued to employees related") == 61800
    assert us_staff("employed approximately 440,000 full-time, part-time, and seasonal team members") == 440000 and us_staff("had 5,000,000 shares held by employees") is None
    X = [dict(fy=2016 + i, n=100 + 2 * i, pay=(100 + 2 * i) * 50 * 1.03 ** i, avg=50 * 1.03 ** i, rev=1e4 * 1.1 ** i, op=1e3 * 1.1 ** i) for i in range(10)]
    q = analyze(X); assert q["speed"]["rev1"] > .07 and q["speed"]["op1"] > q["speed"]["avg"] and q["drop"] is None and not q["jumps"] and not q["missing"]
    X[-1].update(op=900, n=300); z = analyze(X); assert z["drop"] < -.1 and z["jumps"] == [2025]
    for land in ("KR", "US"):
        for en in (False, True): b = blocks(dict(q, land=land, financial=False, notes=[["part", .3]]), en); assert b[0]["blocks"][-1]["t"] == "note" and len(say(dict(z, financial=True), en)) >= 3
    assert hk_staff("As at 31 December 2025, the Group had 115,849 employees (2024: 110,558). The Group trained over 300,000 staff.") == (115849, 110558)
    assert hk_staff("As at 31 December 2024, the Group employed approximately 101 thousand employees in total. Options granted to 900,000 employees")[0] == 101000 and hk_staff("trained 21,000 staff members") == (None, None)
    assert hk_staff("the Group had a staff size of around 27,000 (31 December 2022: around 24,000), amongst which") == (27000, 24000) and hk_staff("As at 31 December 2020, the Group employed approximately 18,50024 employees in Hong Kong")[0] == 18500
    assert hk_pay("Total employee costs amounted to $8,100 million.")[0] == "HK$"
    assert hk_pay("The total remuneration cost incurred by the Group for the year ended 31 December 2025 was RMB130.7 billion (2024: RMB112.8 billion).") == ("RMB", 130.7e9, 112.8e9)
    assert hk_pay("Total staff cost for the year under review amounted to US$1,062 million (2017: US$963 million).") == ("US$", 1062e6, 963e6) and hk_pay("research and development staff costs of RMB63,620 million")[0] is None
    assert hk_staff("the Group had approximately 101 thousand employees in total, in which approximately 46 thousand employees were with our China operation")[0] == 101000
    assert hk_table("@@layout@@\n  Revenue   7   2,000,000   1,000,000\n Staff costs including benefits  (Note)   300,000   200,000\n", 2e9, 1e9) == [3e8, 2e8]
    assert hk_table("@@layout@@\n  Revenue   7   2,000,000   1,000,000\n Staff costs (including directors):\n  Wages   250,000  150,000\n Pension   50,000   50,000\n       300,000   200,000\n", 2e9, 1e9) == [3e8, 2e8]
    assert cn_staff("x\f@@layout@@ 报告期末在职员工的数量合计（人）   198,570 当期") == 198570
    assert blocks(dict(q, land="HK", financial=False, notes=[]))[0]["t"] == "more"
    assert "error" in analyze([dict(fy=2020, n=None, pay=None, avg=None, rev=1, op=1)])
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("land", nargs="?"); p.add_argument("tick", nargs="?"); p.add_argument("--out", default="emp.json"); p.add_argument("--hand"); p.add_argument("--cache", default="filings_cache"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test: self_test(); raise SystemExit
    if not a.tick: p.error("나라와 종목코드가 필요하다")
    q = run(a.land, a.tick, a.cache, json.load(open(a.hand, encoding="utf-8")) if a.hand else None)
    if q.get("error"): print("숫자 없음:", q["error"]); raise SystemExit(1)
    json.dump(q, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(q["name"]); print("\n".join("- " + s.replace("**", "") for s in say(q)))
    for k, v in q["notes"]: print(f"- 주의: 본사 매출은 그룹 전체의 {v * 100:.0f}%다. 자회사가 번 돈은 빠져 있다")
    for r in q["rows"]: print(r["fy"], *[f"{k}={'-' if r[k] is None else format(r[k], ',.3g' if k == 'share' else ',.0f')}" for k in ("n", "rev1", "op1", "avg", "share")])
    if q["missing"]: print("찾을 것: " + ", ".join(q["missing"]) + " (공시에서 확인해 --hand로 넣거나 비워 둔다)")
