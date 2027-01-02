#!/usr/bin/env python3
"""공시 숫자 받기. 한국은 DART, 미국은 SEC. tbv.py와 owner_earnings.py가 같이 쓴다. 판단은 하지 않고 정해 둔 줄만 읽는다.
한국은 환경변수 DART_KEY(opendart.fss.or.kr, 무료)가 있어야 한다. 열쇠는 파일이나 화면에 남기지 않는다. 미국은 SEC_UA에 이름과 연락처.
받은 자료는 --cache 폴더에 두고 다시 쓴다. 새 보고서가 나왔으면 새 폴더를 쓴다.
기록 한 줄: {"end":"2025-12-31","fy":2025,"quarter":false, eq 지배주주 자본, ia 영업권+무형자산, hyb 신종자본증권(미국은 우선주), reval 그해 재평가로 는 자본(지배주주), deal 그해 사업·지분을 팔거나 바꿔 생긴 이익(세금 뺀 어림), gw 영업권, bargain 싸게 인수해 생긴 이익,
 rev ni op pbt tax eps, da 감가상각비 전부, dep 유형자산 감가상각비, capex 유형+무형 취득, capex_p 유형 취득, lease 리스원금, cfo, sbc 주식보상, ppe, ic 장사에 묶인 돈, sh 유통 주식 수, dps}
주식 수·주당 숫자는 액면분할과 무상증자를 지금 기준으로 맞춘다(Yahoo 분할 기록). 못 구한 값은 None이다. 지어내지 않는다."""
import datetime as dt, hashlib, io, json, os, pathlib, re, subprocess, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor

Q = {"11013": "03-31", "11012": "06-30", "11014": "09-30", "11011": "12-31"}
FLOW = ("rev", "ni", "op", "pbt", "tax", "da", "dep", "capex", "capex_p", "lease", "cfo", "sbc", "reval", "deal", "bargain")


def get(url, cache, ua="Mozilla/5.0", tries=4, data=None, html=False):
    f = pathlib.Path(cache) / (hashlib.md5(re.sub(r"crtfc_key=\w+", "", url + str(data)).encode()).hexdigest() + ".txt")
    if f.exists(): return f.read_text("utf8")
    for i in range(tries):
        p = subprocess.run(["curl", "-sL", "-m", "45", "-w", "\n%{http_code}", "-A", ua, *(["-d", data] if data else []), url], capture_output=True)
        s, _n, code = p.stdout.decode("utf8", "replace").rpartition("\n")
        ok = code not in ("000", "429") and not code.startswith("5")  # 사이트가 고장 난 날의 오류 글을 저장하면 다 나은 뒤에도 못 읽는다
        if p.returncode == 0 and ok and s and (html or not s.lstrip().startswith("<!DOCTYPE")) and '"status":"020"' not in s:
            f.parent.mkdir(parents=True, exist_ok=True); f.write_text(s, "utf8"); return s
        if i < tries - 1: time.sleep(1 + 2 * i)
    raise OSError("출처 없음: " + re.sub(r"crtfc_key=\w+", "crtfc_key=…", url)[:120])


def num(x):
    try: return float(str(x).replace(",", ""))
    except ValueError: return None


def splits(sym, cache):
    """[(날짜, 몇 배)]"""
    try: j = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=20y&interval=1mo&events=split", cache))
    except (OSError, ValueError): return None
    e = ((j.get("chart", {}).get("result") or [{}])[0].get("events") or {}).get("splits") or {}
    return sorted((dt.date.fromtimestamp(int(v["date"])).isoformat(), v["numerator"] / v["denominator"]) for v in e.values())


def factor(sp, day):
    k = 1.0
    for d, r in sp or []:
        if d > day: k *= r
    return k


# ---------- 한국 ----------
def norm(a): return re.sub(r"^(ifrs(-full)?|dart)_", "", a or "")


def pick(L, sj, ids=(), names=(), cum=False, no="$^"):
    """계정 코드로 먼저 찾고, 없으면 이름으로 찾는다."""
    val = lambda r: num(r.get("thstrm_add_amount")) if cum and num(r.get("thstrm_add_amount")) is not None else num(r.get("thstrm_amount"))
    for i in ids:
        for r in L:
            if r["sj_div"] in sj and norm(r["account_id"]) == i and val(r) is not None: return val(r)
    for r in L:
        n = re.sub(r"\s", "", r["account_nm"])
        if r["sj_div"] in sj and any(re.search(p, n) for p in names) and not re.search(no, n) and val(r) is not None: return val(r)
    return None


def kr_line(L, cum):
    IS, BS, CF = ("IS", "CIS"), ("BS",), ("CF",)
    ab = lambda v: None if v is None else abs(v)
    d = {"eq": pick(L, BS, ("EquityAttributableToOwnersOfParent",), (r"지배기업.*(소유주|주주)?.*(지분|귀속|자본)",), no="비지배")}
    if d["eq"] is None: d["eq"] = pick(L, BS, ("Equity",), (r"^자본총계$",))  # 자회사가 없는 회사
    ia = pick(L, BS, ("IntangibleAssetsAndGoodwill",))
    if not ia: ia = pick(L, BS, (), (r"^(무형자산(과|및|,)?영업권|영업권(과|및|,)?무형자산)$",))
    if not ia: ia = (pick(L, BS, ("IntangibleAssetsOtherThanGoodwill",), (r"무형자산$", r"^영업권및?.*무형자산"), no="영업권$") or 0) + (pick(L, BS, ("Goodwill",), (r"^영업권$",)) or 0)
    d["ia"] = ia
    d["gw"] = pick(L, BS, ("Goodwill",), (r"^영업권$",))
    d["hyb"] = pick(L, BS, ("HybridBonds",), (r"신종자본증권", r"조건부자본증권"), no="부채|차입") or 0.0
    d["pref"] = 0.0
    rv = [r for r in L if r["sj_div"] == "SCE" and re.search("재평가", r["account_nm"]) and not re.search("급여|확정|보험수리|금융", r["account_nm"]) and re.search(r"지배기업의 소유주에게 귀속되는 (지분|자본) \[[^\]]+\]$", r.get("account_detail") or "")]
    rv = [v for v in (num(r["thstrm_amount"]) for r in rv) if v]
    d["reval"] = rv[0] if rv else pick(L, IS, ("OtherComprehensiveIncomeNetOfTaxGainsLossesOnRevaluationOfPropertyPlantAndEquipment", "OtherComprehensiveIncomeNetOfTaxGainsLossesOnRevaluation"), (r"(유형자산|토지|자산)재평가",), cum, "급여|확정") or 0.0
    # 사업이나 지분을 판 이익: 중단영업이익(세금 뺀 값)과 자회사·관계사 지분 처분이익(세금 22%를 어림해 뺌) 가운데 큰 쪽. 겹칠 수 있어 더하지 않는다
    stop = pick(L, IS, ("ProfitLossFromDiscontinuedOperations",), (r"중단영업.*(이익|손익)",), cum, "주당|귀속") or 0.0
    sold = {re.sub(r"\s", "", r["account_nm"]): ab(num(r.get("thstrm_amount"))) or 0.0 for r in L if r["sj_div"] == "CF" and re.search(r"(종속|관계|공동)기업.*처분이익|지분법.*처분이익", re.sub(r"\s", "", r["account_nm"]))}
    d["deal"] = max(stop, .78 * sum(sold.values()), 0.0)
    d["bargain"] = max([ab(num(r.get("thstrm_amount"))) or 0.0 for r in L if r["sj_div"] in ("IS", "CIS", "CF") and "염가매수" in r["account_nm"]], default=0.0)
    d["rev"] = pick(L, IS, ("Revenue",), (r"^매출액?$", r"^영업수익$", r"^수익\(매출액\)$", r"^[ⅠI]\.?매출액?$", r"^[ⅠI]\.?영업수익$"), cum)
    d["ni"] = pick(L, IS, ("ProfitLossAttributableToOwnersOfParent",), (r"지배기업.*(소유주|주주|귀속)",), cum, "비지배|포괄")
    if d["ni"] is None: d["ni"] = pick(L, IS, ("ProfitLoss",), (r"^(당기|분기|반기)순이익",), cum)
    d["op"] = pick(L, IS, ("OperatingIncomeLoss", "ProfitLossFromOperatingActivities"), (r"영업이익",), cum, "외|중단")
    d["pbt"] = pick(L, IS, ("ProfitLossBeforeTax",), (r"법인세비용차감전",), cum)
    d["tax"] = pick(L, IS, ("IncomeTaxExpenseContinuingOperations",), (r"법인세비용",), cum, "차감전")
    d["eps"] = pick(L, IS, ("BasicEarningsLossPerShare", "DilutedEarningsLossPerShare", "BasicEarningsLossPerShareFromContinuingOperations"), (r"기본주당", r"주당(순)?이익"), cum)
    da, seen = {}, set()
    for r in L:  # 현금흐름표의 상각비 줄을 모은다. 같은 금액이 두 번 적힌 줄은 한 번만
        n, v = re.sub(r"\s", "", r["account_nm"]), ab(num(r.get("thstrm_amount")))
        if r["sj_div"] == "CF" and v and re.search(r"상각비?$|상각비\(|상각비와|감가상각", n) and not re.search("대손|손상|할인|사채|이자|환입|채권|금융|발행|차금|선급|계약|수익|기타의", n) and v not in seen:
            seen.add(v); da[n] = v
    whole = [v for n, v in da.items() if re.search("감가상각비?(및|와|,)?(무형자산)?상각비?", n) and re.search("무형|및|와", n)]
    d["da"] = (max(whole) if whole and max(whole) >= sum(da.values()) / 2 else sum(da.values())) if da else None
    p = [v for n, v in da.items() if "감가상각" in n and not re.search("사용권|투자부동산|무형|리스", n)]
    d["dep"] = max(p) if p and any("사용권" in n or "리스" in n for n in da) else None  # 사용권 상각비가 따로 안 나오면 섞였을 수 있어 비운다
    cp = [ab(pick(L, CF, i, n, no="처분|감소|정부|관련")) for i, n in ((("PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",), (r"유형자산.*(취득|증가)",)), (("PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities",), (r"무형자산.*(취득|증가)",)))]
    d["capex_p"], d["capex"] = cp[0], None if cp[0] is None else cp[0] + (cp[1] or 0)
    d["lease"] = ab(pick(L, CF, ("PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities", "PaymentsOfFinanceLeaseLiabilitiesClassifiedAsFinancingActivities"), (r"리스(부채|료).*(상환|지급|감소)",), no="이자")) or 0.0
    d["cfo"] = pick(L, CF, ("CashFlowsFromUsedInOperatingActivities",), (r"영업활동.*현금흐름",), no="창출")
    d["sbc"] = 0.0  # 한국은 주식보상을 빼지 않는다(대개 작고 공시 줄이 제각각이다)
    b = lambda i, n, no="$^": pick(L, BS, i, n, no=no) or 0.0
    lend = [num(r.get("thstrm_amount")) or 0.0 for r in L if r["sj_div"] == "BS" and re.search(r"금융업채권|할부금융|대출채권|카드(대출)?채권", re.sub(r"\s", "", r["account_nm"])) and "부채" not in r["account_nm"]]
    les = sum(num(r.get("thstrm_amount")) or 0.0 for r in L if r["sj_div"] == "BS" and re.search(r"리스채권", re.sub(r"\s", "", r["account_nm"])) and not re.search("부채|금융업", r["account_nm"]))
    d["lease_recv"] = les / (pick(L, BS, ("Assets",), (r"^자산총계$",)) or float("inf"))  # 자기 제품을 렌탈로 팔고 나눠 받을 돈
    own = [num(r.get("thstrm_amount")) or 0.0 for r in L if r["sj_div"] == "BS" and re.search(r"(운용리스|렌탈|렌트|대여)자산", re.sub(r"\s", "", r["account_nm"])) and "사용권" not in r["account_nm"]]
    d["rent"] = sum(own) / (pick(L, BS, ("PropertyPlantAndEquipment", "PropertyPlantAndEquipmentIncludingRightofuseAssets"), (r"^유형자산$",)) or float("inf"))  # 빌려주는 장비가 유형자산의 몇 %인지
    buy = [ab(num(r.get("thstrm_amount"))) or 0.0 for r in L if r["sj_div"] == "CF" and re.search(r"(렌탈|렌트|운용리스)(용)?자산.*(취득|증가)", re.sub(r"\s", "", r["account_nm"])) and not re.search("감소|처분|부채", r["account_nm"])]
    if buy: d["rent"] = max(d["rent"], sum(buy) / d["capex"] if d["capex"] else 1.0)  # 렌탈회사는 장비를 유형자산에 넣고, 산 돈은 영업활동에 적는다
    d["recv"] = sum(lend) / (pick(L, BS, ("Assets",), (r"^자산총계$",)) or float("inf"))  # 할부·대출 채권이 자산의 몇 %인지
    d["ppe"] = pick(L, BS, ("PropertyPlantAndEquipment", "PropertyPlantAndEquipmentIncludingRightofuseAssets"), (r"^유형자산$",))
    d["ic"] = None if d["ppe"] is None else (d["ppe"] + b(("RightofuseAssets", "RightofuseAssetsThatDoNotMeetDefinitionOfInvestmentProperty"), (r"^사용권자산$",)) + ia
        + b(("TradeAndOtherCurrentReceivables", "CurrentTradeReceivables", "ShortTermTradeReceivable"), (r"^매출채권",), "장기") + b(("Inventories",), (r"^재고자산$",))
        - b(("TradeAndOtherCurrentPayables", "CurrentTradePayables", "TradeAndOtherCurrentPayablesToTradeSuppliers", "ShortTermTradePayables"), (r"^매입채무",), "장기") + les)  # 렌탈로 팔고 아직 못 받은 돈도 외상값처럼 장사에 묶인 돈이다
    return d


def korea(code, cache, years=10, quarters=True, old=False):
    key = os.environ.get("DART_KEY")
    if not key: raise SystemExit("DART_KEY가 없다. opendart.fss.or.kr 에서 무료로 받는다")
    corp = get("https://dart.fss.or.kr/corp/searchExistAll.ax", cache, data=f"textCrpNm={code}").strip()
    if not re.fullmatch(r"\d{8}", corp): raise SystemExit(f"{code}: DART에 없는 종목코드")
    api = lambda p, q: (json.loads(get(f"https://opendart.fss.or.kr/api/{p}.json?crtfc_key={key}&corp_code={corp}&{q}", cache)).get("list") or [])
    info = json.loads(get(f"https://opendart.fss.or.kr/api/company.json?crtfc_key={key}&corp_code={corp}", cache))
    if info.get("acc_mt") not in (None, "12"): raise SystemExit(f"{info.get('corp_name')}: {info['acc_mt']}월 결산이라 아직 자동으로 못 받는다. 공시를 보고 직접 넣는다")
    def warm(qs):  # 하나씩 받으면 오래 걸려 여섯 개씩 미리 받는다. 실패는 아래에서 다시 시도한다
        def f(pq):
            try: api(*pq)
            except (OSError, ValueError): pass
        with ThreadPoolExecutor(6) as e: list(e.map(f, qs))
    y1 = dt.date.today().year; ys = range(max(2015, y1 - years - 1), y1 + 1)
    warm([(p, f"bsns_year={y}&reprt_code={c}" + z) for y in ys for c in ("11011", "11014") if y < y1 or c != "11011" for p, z in (("fnlttSinglAcntAll", "&fs_div=CFS"), ("stockTotqySttus", ""))])
    sym = code + (".KQ" if info.get("corp_cls") == "K" else ".KS")
    notes, sp, now = [], splits(sym, cache), dt.date.today()
    if sp is None: notes.append("액면분할 기록을 못 받음: 주식 수가 갑자기 바뀐 해를 확인")
    def full(y, c):
        for fs in ("CFS", "OFS"):
            L = api("fnlttSinglAcntAll", f"bsns_year={y}&reprt_code={c}&fs_div={fs}")
            if L: return L
        return []
    def rec(y, c, L=None):
        L = L or full(y, c)
        if not L: return None
        end = f"{y}-{Q[c]}"; d = {"end": end, "fy": y, "quarter": c != "11011", "code": c, **kr_line(L, c != "11011")}
        k, s = factor(sp, end), api("stockTotqySttus", f"bsns_year={y}&reprt_code={c}")
        v = {re.sub(r"\s", "", x["se"]): (num(x.get("istc_totqy")), num(x.get("tesstk_co")) or 0) for x in s}
        t = v.get("합계") or (None, 0)
        if t[0] is None:
            w = [x for n, x in v.items() if re.search("보통주|우선주|의결권", n) and x[0]]
            t = (sum(x[0] for x in w), sum(x[1] for x in w)) if w else (None, 0)
        d["sh"] = None if not t[0] else (t[0] - t[1]) * k
        d["eps"] = None if d["eps"] is None else d["eps"] / k
        return d
    last = now.year - 1 if rec_ok(full, now.year - 1, "11011") else now.year - 2
    def back(y):  # 그해 보고서가 자료에 없으면 뒤 보고서의 전기·전전기 칸에서 가져온다
        for b, col in ((1, "frmtrm_amount"), (2, "bfefrmtrm_amount")):
            L = full(y + b, "11011") if y + b <= last else []
            M = [{**r, "thstrm_amount": r.get(col), "thstrm_add_amount": None} for r in L if r["sj_div"] != "SCE"]
            if M and pick(M, ("BS",), ("EquityAttributableToOwnersOfParent", "Equity"), (r"^자본총계$",)) is not None: return M
        return []
    ann, filled = [], []
    for y in range(max(2015, last - years), last + 1):
        r = rec(y, "11011")
        if not r:
            L = back(y)
            if L: r = rec(y, "11011", L); filled.append(str(y))
        if r: ann.append(r)
    for k, r in enumerate(ann):  # 옛 보고서의 주식 수 표가 비어 있으면 바로 다음 해 것
        if not r["sh"] and k + 1 < len(ann) and ann[k + 1]["sh"]: r["sh"] = ann[k + 1]["sh"]; notes.append(f"{r['fy']}년 주식 수가 공시 표에 없어 다음 해 값을 씀")
    if filled: notes.append(f"{', '.join(filled)}년은 뒤 보고서의 전년 칸에서 가져옴")
    dps = {}
    for y in range(last, 2014, -3):  # 보고서 하나에 세 해가 나온다
        for x in api("alotMatter", f"bsns_year={y}&reprt_code=11011"):
            if "주당 현금배당금" in x["se"] and "우선" not in (x.get("stock_knd") or ""):
                for f, b in (("thstrm", 0), ("frmtrm", 1), ("lwfr", 2)):
                    v = num(x.get(f)); dps.setdefault(y - b, (v or 0.0) / factor(sp, f"{y}-12-31") if v or y - b not in dps else dps[y - b])
    for r in ann: r["dps"] = dps.get(r["fy"], 0.0)
    qs, empty, found = [], [], []
    def body(y, near):  # 숫자 자료에 주식 수가 비어 있으면 그 분기보고서 본문에서 찾는다. 자사주를 많이 사고 태우는 회사는 앞 연말 값과 꽤 다르다
        f = pathlib.Path(cache) / f"qsh_{code}_{y}_{cur}.json"
        if f.exists(): return json.loads(f.read_text())
        try: no = [x["rcept_no"] for x in api("stockTotqySttus", f"bsns_year={y}&reprt_code={cur}") + full(y, cur) if x.get("rcept_no")][0]
        except IndexError: return None
        for i in range(3):
            p = subprocess.run(["curl", "-sL", "-m", "120", f"https://opendart.fss.or.kr/api/document.xml?crtfc_key={key}&rcept_no={no}"], capture_output=True)
            try: z = zipfile.ZipFile(io.BytesIO(p.stdout)); break
            except zipfile.BadZipFile: time.sleep(1 + 2 * i)
        else: return None
        b = z.read(min(z.namelist(), key=len))
        try: t = b.decode("utf8")
        except UnicodeDecodeError: t = b.decode("cp949", "replace")
        pf = any("우선" in x["se"] and num(x.get("istc_totqy")) for x in api("stockTotqySttus", f"bsns_year={y - 1}&reprt_code=11011")); v = quarter_shares(t, near, pf); f.write_text(json.dumps(v)); return v
    cur = next((c for c in ("11014", "11012", "11013") if last + 1 <= now.year and rec_ok(full, last + 1, c)), None)
    if cur:
        for y in (range(ann[0]["fy"] + 1, last + 2) if quarters else (last, last + 1)):
            r = rec(y, cur)
            if r and not r["sh"]:  # 분기보고서 주식 수 표가 비어 있으면 바로 앞 연말 주식 수
                r["sh"] = next((a["sh"] for a in ann if a["fy"] == y - 1), None); v = body(y, r["sh"] / factor(sp, r["end"])) if r["sh"] else None
                if v: r["sh"] = v * factor(sp, r["end"]); found.append(r["end"][:7])
                else: empty.append(r["end"][:7])
            if r: r["dps"] = dps.get(y - 1, 0.0); qs.append(r)
        if found: notes.append(f"분기 주식 수를 보고서 본문에서 찾음: {', '.join(found)}")
        if empty: notes.append(f"주식 수가 분기 공시 표에 없어 바로 앞 연말 값을 씀: {', '.join(empty)}")
        notes.append("분기 줄의 배당은 바로 앞 사업연도 배당")
    report_da(corp, key, cache, ann, notes)
    yahoo_da(sym, cache, ann, notes)
    f0 = next((r for r in ann if r["sh"] and r["eq"] is not None), None)
    before = old_korea(corp, key, cache, sp, f0 and {"fy": f0["fy"], "e": f0["eq"] - f0["ia"] - f0["hyb"], "s": f0["sh"], "t": (f0["eq"] - f0["ia"] - f0["hyb"]) / f0["sh"]}, notes) if old and f0 and f0["eq"] - f0["ia"] - f0["hyb"] > 0 else []
    return {"mixed": {"recv": round(ann[-1]["recv"], 4), "rent": round(ann[-1]["rent"], 4), "lease": round(ann[-1]["lease_recv"], 4)}, "old": before, "name": info.get("corp_name"), "sym": sym, "ind": {"land": "KR", "tick": code, "code": info.get("induty_code")}, "unit": "원", "annual": ann, "quarters": qs, "notes": notes, "source": "DART"}


def quarter_shares(text, near, pref=False):
    """분기보고서 본문에서 그때 유통주식 수(발행 − 자사주, 우선주 포함)를 찾는다. pref: 우선주가 있는 회사라 두 숫자의 합만 받는다. near(앞 연말 값)와 너무 다르면 못 찾은 것으로 본다."""
    S = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&\w+;", " ", text)); N = lambda t: [int(x.replace(",", "")) for x in re.findall(r"\d{1,3}(?:,\d{3})+", t)]
    fit = lambda c: min((x for x in c if x and .75 * near < x < 1.3 * near), key=lambda x: abs(x / near - 1), default=None)
    for m in re.finditer(r"기말 ?유통 ?(?:보통)?주식 ?수(?: ?\(단위 ?: ?주\))?((?: [\d,]+){1,3})", S):
        v = N(m.group(1)); x = fit([sum(v[:2])] + ([] if pref else [v[0]]) if v else [])
        if x: return x
    m = re.search(r"발행주식 ?총수 ?\(A\)(.{0,200}?)의결권 ?없는 ?주식 ?수 ?\(B\)(.{0,250})", S)
    if m:
        if pref and "우선" not in m.group(1): return None  # 우선주를 뺀 표
        a, own = sum(N(m.group(1))), max([0] + [n for t in re.findall(r"([\d,]{5,}) ?자기 ?주식", m.group(2)) for n in N(t)])
        t = re.search(r"자기 ?주식 ?수?의? ?기말 ?수량 ([\d,]+)", S)
        return fit([a - (N(t.group(1)) or [own])[0] if t else a - own, a - own])
    return None


def rec_ok(full, y, c): return bool(full(y, c))


DA_NO = r"대손|손상|할인|사채|이자|환입|채권|금융|차금|선급|계약|수익|누계|기타의|이연|개발비상각|영업권상각"


def da_tables(text):
    """보고서 본문의 표에서 상각비를 읽는다. [(현금흐름 조정표인가, [당기, 전기], [유형 당기, 전기])], 원 단위"""
    out, unit = [], 1.0
    for m in re.finditer(r"단위\s*[:：]?\s*(?:<[^>]+>|&nbsp;|\s)*(백만\s*원|천\s*원|억\s*원|원)|<TABLE.*?</TABLE>", text, re.S | re.I):
        if m.group(1):
            unit = {"백만원": 1e6, "천원": 1e3, "억원": 1e8, "원": 1.0}[re.sub(r"\s", "", m.group(1))]; continue
        t = m.group(0)
        u = re.search(r"단위\s*[:：]?\s*(백만\s*원|천\s*원|억\s*원|원)", re.sub(r"<[^>]+>", "", t))
        if u: unit = {"백만원": 1e6, "천원": 1e3, "억원": 1e8, "원": 1.0}[re.sub(r"\s", "", u.group(1))]
        if "상각" not in t: continue
        rows, names = {}, []
        for tr in re.findall(r"<TR.*?</TR>", t, re.S | re.I):
            c = [re.sub(r"&\w+;|\s", "", re.sub(r"<[^>]+>", "", x)) for x in re.findall(r"<T[DHUE]\b.*?</T[DHUE]>", tr, re.S | re.I)]
            n = next((x for x in c if re.search("[가-힣]", x)), ""); names.append(n)
            if not re.search(r"상각비?(\(|$|와|및|,)|감가상각", n) or re.search(DA_NO, n): continue
            v = [num(x.strip("()△-")) for x in c if re.fullmatch(r"[(△-]*[\d,]+(\.\d+)?\)?", x) or x in ("-", "－")]
            v = [0.0 if x is None else x for x in v]
            if len(v) == 3 and v[0] < 100 <= v[1]: v = v[1:]  # 맨 앞이 주석 번호
            if len(v) == 2: rows.setdefault(n, [x * unit for x in v])
        if not rows: continue
        allin = [v for n, v in rows.items() if "감가상각" in n and "무형" in n]
        tang = [v for n, v in rows.items() if not re.search("무형|사용권|리스", n) and ("투자부동산" not in n or "유형" in n)]
        if not allin and not (tang and any("무형" in n for n in rows)): continue
        tot = [max(x) for x in zip(*allin)] if allin and not (tang and any(re.match("무형", n) for n in rows)) else [sum(x) for x in zip(*(v for n, v in rows.items() if not ("감가상각" in n and "무형" in n)))]
        J = "".join(names)
        out.append((bool(re.search("법인세비용", J) and re.search("이자수익|이자비용|금융수익|금융비용|퇴직급여", J)), 2 if re.search("재고|원재료|상품의", J) else 1 if re.search("급여|종업원", J) else 0, tot, [sum(x) for x in zip(*tang)] if tang and not allin else None, any("사용권" in n or "리스" in n for n in rows)))
    return out


def rent_buys(text):
    """렌탈자산을 산 돈을 영업활동에 적은 표에서 [당기, 전기]를 읽는다. 원 단위. 연결이 먼저 나온다"""
    unit = 1.0
    for m in re.finditer(r"단위\s*[:：]?\s*(?:<[^>]+>|&nbsp;|\s)*(백만\s*원|천\s*원|억\s*원|원)|<TR.*?</TR>", text, re.S | re.I):
        if m.group(1): unit = {"백만원": 1e6, "천원": 1e3, "억원": 1e8, "원": 1.0}[re.sub(r"\s", "", m.group(1))]; continue
        row = re.sub(r"<[^>]+>|&nbsp;|\s", "", m.group(0)); u = re.search(r"단위[:：]?(백만원|천원|억원|원)", row)
        if u: unit = {"백만원": 1e6, "천원": 1e3, "억원": 1e8, "원": 1.0}[u.group(1)]
        if "렌탈자산" not in row: continue
        c = [re.sub(r"&\w+;|\s", "", re.sub(r"<[^>]+>", "", x)) for x in re.findall(r"<T[DHUE]\b.*?</T[DHUE]>", m.group(0), re.S | re.I)]
        if not c or not re.fullmatch(r"렌탈자산의?(증가|감소\(증가\)|증가\(감소\)|취득)", c[0]): continue
        v = [abs(num(x.strip("()△-")) or 0) * unit for x in c[1:] if re.search(r"\d", x)]
        if v: return v[:2]
    return None


def report_da(corp, key, cache, ann, notes):
    """현금흐름표에 상각비 줄이 없는 해는 사업보고서 본문의 주석(현금흐름 조정표, 없으면 비용의 성격별 분류)에서 찾는다. 보고서 하나에 두 해가 나온다."""
    miss = {r["fy"] for r in ann if r["da"] is None}
    if not miss: return
    try: L = json.loads(get(f"https://opendart.fss.or.kr/api/list.json?crtfc_key={key}&corp_code={corp}&bgn_de={min(miss)}0101&end_de={dt.date.today():%Y%m%d}&pblntf_detail_ty=A001&last_reprt_at=Y&page_count=100", cache)).get("list") or []
    except (OSError, ValueError): return
    no = {int(m.group(1)): x["rcept_no"] for x in L if (m := re.search(r"\((\d{4})\.12\)", x["report_nm"]))}
    want, left = [], set(miss)
    for y in sorted(miss, reverse=True):
        if y in left and y in no: want.append(y); left -= {y, y - 1}
    want += [y + 1 for y in left if y + 1 in no and y + 1 not in want]
    got, buys = {}, {}
    def one(y):
        f = pathlib.Path(cache) / f"da4_{no[y]}.json"
        if f.exists(): return y, json.loads(f.read_text())
        for i in range(4):
            p = subprocess.run(["curl", "-sL", "-m", "120", f"https://opendart.fss.or.kr/api/document.xml?crtfc_key={key}&rcept_no={no[y]}"], capture_output=True)
            try: z = zipfile.ZipFile(io.BytesIO(p.stdout)); break
            except zipfile.BadZipFile: time.sleep(1 + 2 * i)
        else: return y, None
        T = {}
        for n in z.namelist():
            b = z.read(n)
            try: T[n] = b.decode("utf8")
            except UnicodeDecodeError: T[n] = b.decode("cp949", "replace")
        name = next((n for n in T if "_00761" in n), None) or next((n for n in T if "_" not in n), None) or next(iter(T), None)  # 연결감사보고서 → 사업보고서 본문
        r = da_tables(T[name]) if name else []
        if not r and name: r = next((x for n in T if n != name and (x := da_tables(T[n]))), [])
        r = [r, rent_buys(T[name]) if name else None]
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(r)); return y, r
    def take(ys):
        with ThreadPoolExecutor(4) as e: res = dict(e.map(one, ys))
        for y, r in sorted(res.items(), reverse=True):
            if r is None: continue
            for k, v in enumerate(r[1] or []): buys.setdefault(y - k, v)
            read(y, r[0])
    def read(y, r):
        c = [x for x in r or [] if x[0]] or [x for x in r or [] if x[1] == 2] or sorted((x for x in r or [] if x[1]), key=lambda x: -x[2][0])
        if not c: return
        b = c[0]  # 본문에는 연결이 먼저 나온다. 비용 전체 표가 없으면 가장 큰 것(판매관리비에는 상각비가 일부만 들어 있다)
        for k in (0, 1):
            if y - k in miss and b[2][k] > 0: got.setdefault(y - k, (b[2][k], b[3][k] if b[3] and (b[4] or y - k < 2019) else None))  # 2019년부터는 사용권 상각비가 따로 나와야 설비 몫을 안다
    take(want)
    more = {z for y in miss - set(got) for z in (y, y + 1) if z in no and z not in want}  # 못 읽은 해는 옆 보고서에서 한 번 더
    if more: take(sorted(more))
    ok = []
    for r in ann:
        if r["fy"] in got and r["da"] is None:
            v = got[r["fy"]][0]
            if r["rev"] and not 0 < v < .7 * r["rev"]: continue  # 단위를 잘못 읽은 표
            r["da"], ok = v, ok + [r["fy"]]
            if r["dep"] is None and got[r["fy"]][1]: r["dep"] = got[r["fy"]][1]
    hit = [r for r in ann if r["fy"] in buys and r["capex"] is not None]
    for r in hit: r["capex"] += buys[r["fy"]]; r["rent_buy"] = buys[r["fy"]]
    if hit: notes.append(f"영업활동에 적힌 렌탈자산 구입비를 설비투자에 더함: {hit[0]['fy']}~{hit[-1]['fy']}년 {len(hit)}개 해")
    if ok: notes.append(f"감가상각비를 사업보고서 주석에서 찾음: {min(ok)}~{max(ok)}년 {len(ok)}개 해")


def yahoo_da(sym, cache, ann, notes):
    """현금흐름표에 상각비 줄이 없는 회사가 많다. 그 해만 Yahoo 값으로 채우고 밝힌다."""
    miss = [r for r in ann if r["da"] is None]
    if not miss: return
    try: res = json.loads(get(f"https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{sym}?type=annualDepreciationAndAmortization&period1=1262304000&period2=1999999999", cache))["timeseries"]["result"]
    except (OSError, ValueError, KeyError): res = []
    d = {x["asOfDate"][:4]: x["reportedValue"]["raw"] for r in res for x in r.get("annualDepreciationAndAmortization") or [] if x}
    for r in miss: r["da"] = d.get(str(r["fy"]))
    ok = [r["fy"] for r in miss if r["da"] is not None]; no = [r["fy"] for r in miss if r["da"] is None]
    if ok: notes.append(f"감가상각비를 공시 표에서 못 찾아 Yahoo 값을 씀: {', '.join(map(str, ok))}년")
    if no: notes.append(f"감가상각비 확인 불가: {', '.join(map(str, no))}년")


def old_book(text):
    """옛 사업보고서 본문에서 [당기, 전기] 지배주주 자본과 무형자산(원), 유통주식 수를 읽는다. 요약재무정보의 첫 연결 표, 없으면 별도 표."""
    cell = lambda tr: [re.sub(r"&\w+;|\s", "", re.sub(r"<[^>]+>", "", x)) for x in re.findall(r"<T[DHUE]\b.*?</T[DHUE]>", tr, re.S | re.I)]
    val = lambda x: None if re.fullmatch(r"[-－]?", x) else (lambda v: None if v is None else -v if re.match(r"[△(▲-]", x) else v)(num(re.sub(r"[()△▲-]", "", x)))
    U = {"백만원": 1e6, "천원": 1e3, "억원": 1e8, "원": 1.0, "십억원": 1e9}; unit, found, sh = 1.0, [], None
    for m in re.finditer(r"단위\s*[:：]?\s*(?:<[^>]+>|&nbsp;|\s)*(십억\s*원|백만\s*원|천\s*원|억\s*원|원)|<TABLE.*?</TABLE>", text, re.S | re.I):
        if m.group(1): unit = U[re.sub(r"\s", "", m.group(1))]; continue
        t = m.group(0); T = re.sub(r"<[^>]+>|\s", "", t)
        if sh is None and "유통주식" in T:
            for c in map(cell, re.findall(r"<TR.*?</TR>", t, re.S | re.I)):
                if c and "유통주식" in c[0]:
                    v = [x for x in map(val, c[1:]) if x]; sh = max(v) if v else None
        if "무형" not in T or "자본총계" not in T or "평균잔액" in T: continue  # 은행의 자금조달 표(평균잔액·이자율)에도 두 말이 다 나온다
        u = re.search(r"단위[:：]?(십억원|백만원|천원|억원|원)", T); k = U[u.group(1)] if u else unit
        R = {}
        for c in map(cell, re.findall(r"<TR.*?</TR>", t, re.S | re.I)):
            if len(c) < 2: continue
            n = re.sub(r"^[^가-힣]+", "", c[0]); v = [val(x) for x in c[1:3]]
            q = "eq" if re.match("자본총계", n) else "own" if re.match("지배", n) and "지분" in n and "순이익" not in n else "nci" if re.match("(소수|비지배)", n) and "순이익" not in n else "ia" if re.match("무형자산", n) else None
            if q and q not in R and any(x is not None for x in v): R[q] = (v + [None])[:2]
        if "eq" not in R or "ia" not in R: continue
        o = []
        for i in (0, 1):
            e = R["eq"][i]; w = (R.get("own") or [None] * 2)[i]; z = (R.get("nci") or [None] * 2)[i] or 0
            if e is None: o.append(None); continue
            o.append([(w if w and .5 * e < w <= e else e - z) * k, (R["ia"][i] or 0) * k])
        before = re.sub(r"<[^>]+>|\s", "", text[max(0, m.start() - 3000):m.start()])[-250:]
        found.append(("연결" in before or "own" in R or "nci" in R or "연결" in T, o))
    b = next((o for c, o in found if c), None) or next((o for _c, o in found), None)
    return {"book": b, "sh": sh}


def old_korea(corp, key, cache, sp, first, notes):
    """OpenAPI에 없는 2015년 이전(2006년까지)의 연말 주당 순유형자산. 역대 최저를 2008년 금융위기까지 재는 데만 쓴다."""
    if first is None: return []
    try: L = json.loads(get(f"https://opendart.fss.or.kr/api/list.json?crtfc_key={key}&corp_code={corp}&bgn_de=20070101&end_de={first['fy']}1231&pblntf_detail_ty=A001&last_reprt_at=Y&page_count=100", cache)).get("list") or []
    except (OSError, ValueError): return []
    no = {}
    for x in L:
        m = re.search(r"\((\d{4})\.12\)", x["report_nm"])
        if m and int(m.group(1)) < first["fy"]: no.setdefault(int(m.group(1)), x["rcept_no"])
    def one(y):
        f = pathlib.Path(cache) / f"book_{no[y]}.json"
        if f.exists(): return y, json.loads(f.read_text())
        for i in range(4):
            p = subprocess.run(["curl", "-sL", "-m", "120", f"https://opendart.fss.or.kr/api/document.xml?crtfc_key={key}&rcept_no={no[y]}"], capture_output=True)
            try: z = zipfile.ZipFile(io.BytesIO(p.stdout)); break
            except zipfile.BadZipFile: time.sleep(1 + 2 * i)
        else: return y, None
        n = min(z.namelist(), key=len); b = z.read(n)
        try: t = b.decode("utf8")
        except UnicodeDecodeError: t = b.decode("cp949", "replace")
        r = old_book(t); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(r)); return y, r
    with ThreadPoolExecutor(4) as e: B = {y: r for y, r in e.map(one, sorted(no)) if r}
    out, after, bad, scale = [], first, [], 1.0
    for y in range(first["fy"] - 1, 2005, -1):
        a, b = B.get(y) or {}, B.get(y + 1) or {}
        v = (a.get("book") or [None])[0] or (b.get("book") or [None, None])[1]
        s = (a.get("sh") or b.get("sh") or 0) * factor(sp, f"{y}-12-31") * scale
        if not v or not s or v[0] <= v[1]: bad.append(y); continue
        e = v[0] - v[1]
        while e < after["e"] / 31.6: e *= 1000  # 천원·백만원을 원으로 읽은 표. 뒤 해와 이어지게 천 배씩 맞춘다
        while e > after["e"] * 31.6: e /= 1000
        f = after["s"] / s
        if f >= 1.4 and after["e"] / e < 1 + (f - 1) / 2: scale *= f; s *= f  # 돈이 들어오지 않았는데 주식만 는 해 = 액면분할·무상증자(Yahoo 기록에 빠진 것)
        t = e / s
        if not .25 < t / after["t"] < 4: bad.append(y); continue  # 표를 잘못 읽은 해
        after = {"t": t, "e": e, "s": s}; out.insert(0, {"fy": y, "end": f"{y}-12-31", "tbvps": t})
    if out: notes.append(f"{out[0]['fy']}~{out[-1]['fy']}년 장부는 옛 사업보고서 본문에서 읽음(2010년 전후로 회계 기준이 바뀜). 역대 최저에만 씀")
    if bad and out: notes.append(f"옛 장부를 못 읽은 해: {', '.join(map(str, sorted(bad)))}")
    return out


# ---------- 미국 ----------
TAG = {
    "eq": ("StockholdersEquity",), "eqn": ("StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",), "nci": ("MinorityInterest",), "gw": ("Goodwill",),
    "ix": ("IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"), "ii": ("IndefiniteLivedIntangibleAssetsExcludingGoodwill",), "igw": ("IntangibleAssetsNetIncludingGoodwill",),
    "hyb": ("PreferredStockValue", "PreferredStockValueOutstanding", "PreferredStockIncludingAdditionalPaidInCapitalNetOfDiscount"),
    "rev": ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax", "RevenuesNetOfInterestExpense", "SalesRevenueGoodsNet"),
    "ni": ("NetIncomeLoss", "ProfitLoss"), "nic": ("NetIncomeLossAvailableToCommonStockholdersBasic",), "op": ("OperatingIncomeLoss",),
    "pbt": ("IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest", "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"),
    "tax": ("IncomeTaxExpenseBenefit",), "da": ("DepreciationDepletionAndAmortization",), "da2": ("DepreciationAmortizationAndAccretionNet",), "da3": ("DepreciationAndAmortization",), "dep": ("Depreciation",), "am": ("AmortizationOfIntangibleAssets",),
    "capex_p": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"), "capex_i": ("PaymentsToAcquireIntangibleAssets", "PaymentsForSoftware"),
    "lease": ("FinanceLeasePrincipalPayments", "RepaymentsOfLongTermCapitalLeaseObligations"), "cfo": ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"), "sbc": ("ShareBasedCompensation",),
    "ppe": ("PropertyPlantAndEquipmentNet", "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization"), "rou": ("OperatingLeaseRightOfUseAsset",),
    "stop": ("IncomeLossFromDiscontinuedOperationsNetOfTax", "IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity"), "sold": ("GainLossOnSaleOfBusiness",), "bargain": ("BusinessCombinationBargainPurchaseGainRecognizedAmount",),
    "msr": ("ServicingAssetAtFairValueAmount",), "ar": ("AccountsReceivableNetCurrent", "ReceivablesNetCurrent"), "inv": ("InventoryNet",), "ap": ("AccountsPayableCurrent", "AccountsPayableTradeCurrent")}
PS = {"eps": ("EarningsPerShareDiluted", "EarningsPerShareBasic"), "dps": ("CommonStockDividendsPerShareDeclared", "CommonStockDividendsPerShareCashPaid")}
STOCK = ("eq", "eqn", "nci", "gw", "ix", "ii", "igw", "hyb", "ppe", "rou", "msr", "ar", "inv", "ap")


def sheet(html):
    """SEC가 보고서마다 만들어 두는 표 한 장(R2.htm 같은 것) → (제목, 돈 단위, [(줄 이름, [숫자들])])"""
    tl = re.search(r'<th class="tl".*?</th>', html, re.S); T = re.sub(r"<[^>]+>|\s+", " ", tl.group(0)) if tl else ""
    k = 1e6 if re.search(r"\$ in Millions", T) else 1e3 if re.search(r"\$ in Thousands", T) else 1e9 if re.search(r"\$ in Billions", T) else 1.0
    R = []
    for tr in re.findall(r"<tr.*?</tr>", html.split("<div style=\"display: none;\">")[0], re.S):
        c = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&#160;|&nbsp;", " ", x)).strip() for x in re.findall(r"<td.*?</td>", tr, re.S)]
        v = [(-1 if "(" in x else 1) * float(re.sub(r"[^\d.]", "", x)) if re.fullmatch(r"[$(\s]*[\d,]+(\.\d+)?[)\s]*", x) else 0.0 if re.fullmatch(r"\$?\s*[-—–]", x) else None for x in c[1:] if x and not re.fullmatch(r"\[\d+\]", x)]
        if c: R.append((c[0], v))
    return T, k, R


def from_reports(cik, sub, cache, ua, need):
    """숫자 자료에 없는 것을 보고서 원문의 표에서 직접 읽는다. need = {결산일: {"hyb","gw","sh"}}. 표에 줄이 없으면 우선주는 0(발행 안 함)이다."""
    acc = {}
    def add(r):
        for f, d, a in zip(r["form"], r["reportDate"], r["accessionNumber"]):
            if f in ("10-K", "10-Q"): acc.setdefault(d, a.replace("-", ""))
    add(sub["filings"]["recent"])
    for x in sub["filings"].get("files") or []:
        if any(d not in acc and x["filingFrom"] <= str(dt.date.fromisoformat(d) + dt.timedelta(days=120)) and x["filingTo"] >= d for d in need):
            try: add(json.loads(get(f"https://data.sec.gov/submissions/{x['name']}", cache, ua)))
            except (OSError, ValueError): pass
    def one(d):
        out, want = {}, need[d]
        a = acc.get(d) or next((acc[k] for k in acc if abs((dt.date.fromisoformat(k) - dt.date.fromisoformat(d)).days) <= 7), None)
        if not a: return d, out
        for n in range(2, 9):
            try: T, k, R = sheet(get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{a}/R{n}.htm", cache, ua))
            except OSError: break
            if re.search("parenthetical", T, re.I): continue
            if want & {"hyb", "gw", "ix"} and "bs" not in out and re.search(r"balance sheet|financial condition|financial position", T, re.I) and any(re.match("total assets", q, re.I) for q, _v in R):
                out["bs"] = True
                p = [v[0] * k for q, v in R if re.match(r"(total )?(\w+ )?(preferred|preference) (stock|share)", q, re.I) and v and v[0] is not None]
                t = [v[0] * k for q, v in R if re.match(r"total preferred", q, re.I) and v and v[0]]
                out["hyb"] = t[0] if t else sum(x for x in p if x > 0)
                g = [v[0] * k for q, v in R if re.match(r"goodwill", q, re.I) and v and v[0]]
                if g: out["gw"] = g[0]
                c = next((i for i, (q, _v) in enumerate(R) if "[Member]" in q), len(R)); I = [(i, v[0] * k) for i, (q, v) in enumerate(R) if re.match(r"(other |identifiable |amortizable )*intangible assets", q, re.I) and v and v[0]]
                out["ix"] = sum(v for i, v in I if i < c) or sum(v for i, v in I)  # 전체 줄이 없고 사업부 칸에만 있으면 사업부끼리 더한다
            if "sh" in want and "sh" not in out and re.search(r"earnings|income|operations", T, re.I) and not re.search("comprehensive", T, re.I):
                v = [v[0] for q, v in R if re.search(r"average.*shares.*outstanding", q, re.I) and v and v[0] and v[0] > 1e5]
                if v: out["sh"] = v
            if ("bs" in out or not want & {"hyb", "gw", "ix"}) and ("sh" in out or "sh" not in want): break
        return d, out
    with ThreadPoolExecutor(4) as e: return dict(e.map(one, sorted(need)))


# 지주회사를 새로 세워 신고 번호가 바뀐 회사: 새 번호에는 옛 장부가 없어 옛 번호의 장부를 잇는다
OLD_CIK = {"XOM": 34088, "SYY": 96021}


def fiscal(end):
    """결산일이 어느 해 것인가. 1월이나 2월 첫 주에 끝나면 앞해다(홈디포·로우스·타겟은 해마다 1월 말~2월 초로 날짜가 바뀐다)."""
    return int(end[:4]) - (end[5:7] == "01" or end[5:7] == "02" and int(end[8:]) < 8)


def usa(tick, cache, years=15, quarters=True, old=False):
    ua = os.environ.get("SEC_UA", "buffett-village research contact@example.com")
    m = json.loads(get("https://www.sec.gov/files/company_tickers.json", cache, ua))
    cik = next((v["cik_str"] for v in m.values() if v["ticker"] == tick.upper().replace(".", "-")), None)
    if not cik: raise SystemExit(f"{tick}: SEC 목록에 없는 종목")
    F = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", cache, ua)); sub = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", cache, ua))
    if tick.upper() in OLD_CIK:
        O = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{OLD_CIK[tick.upper()]:010d}.json", cache, ua))["facts"]; N = F["facts"]
        for fam in ("us-gaap", "dei"):
            for t, x in (N.get(fam) or {}).items():
                for u, v in x["units"].items(): O.setdefault(fam, {}).setdefault(t, {"units": {}})["units"].setdefault(u, []).extend(v)
        F["facts"] = O
    if not any(x.get("form", "").startswith("10-K") for t in TAG["ni"] for u in ((F["facts"].get("us-gaap") or {}).get(t) or {"units": {}})["units"].values() for x in u):
        import filings_world
        return filings_world.sec(tick.upper(), cache, years, old, F, sub)  # 20-F를 내는 외국 회사
    G, sp, notes = {**F["facts"]["us-gaap"]}, splits(tick.upper().replace(".", "-"), cache), []
    if sp is None: notes.append("액면분할 기록을 못 받음")
    def rows(tag, unit="USD"):
        return (G.get(tag) or {}).get("units", {}).get(unit) or []
    days = lambda x: (dt.date.fromisoformat(x["end"]) - dt.date.fromisoformat(x["start"])).days
    def series(tags, unit, kind):
        """kind: 'i' 시점 값, 'y' 한 해, 'c' 연초부터 누적(끝날, 날수). 앞에 적힌 이름이 먼저이고 같은 날은 나중에 낸 값이 맞다."""
        out = {}
        for tag in reversed(tags):
            best = {}
            for x in rows(tag, unit):
                if x.get("form", "")[:4] not in ("10-K", "10-Q", "8-K", "10-K"): continue
                if kind == "i": k = x["end"]
                elif "start" not in x: continue
                elif kind == "y":
                    if not 350 <= days(x) <= 380: continue
                    k = x["end"]
                else: k = (x["end"], round(days(x) / 91.3))
                if k not in best or x["filed"] >= best[k]["filed"]: best[k] = x
            out.update({k: (x["val"], x["filed"]) for k, x in best.items()})
        return out
    fye = sorted({x["end"] for t in TAG["ni"] for x in rows(t) if x.get("form", "").startswith("10-K") and "start" in x and 350 <= days(x) <= 380})
    last_k = fye[-1]
    Y, C, I = ({k: series(v, "USD", z) for k, v in TAG.items() if (k in STOCK) == (z == "i")} for z in "yci")
    far = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
    for a, b in list(zip(fye, fye[1:])):  # 중간 몇 해만 순이익을 '보통주 순이익' 이름표로 적은 회사(타겟 2012~2019년): 빠진 해만 그것으로 채운다
        if far(a, b) > 380 and (add := sorted(e for e in Y["nic"] if far(a, e) > 340 and far(e, b) > 340)):
            fye = sorted({*fye, *add}); Y["ni"].update({e: Y["nic"][e] for e in add if e not in Y["ni"]}); C["ni"].update({k: v for k, v in C["nic"].items() if a < k[0] < b and k not in C["ni"]})
            notes.append(f"{fiscal(add[0])}~{fiscal(add[-1])}년 순이익은 보통주 순이익 줄에서 읽음")
    PY, PC = ({k: series(v, "USD/shares", z) for k, v in PS.items()} for z in "yc")
    shI, wsh = series(("CommonStockSharesOutstanding",), "shares", "i"), series(("WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic"), "shares", "y")
    dei = {x["end"]: (x["val"], x["filed"]) for x in ((F["facts"].get("dei") or {}).get("EntityCommonStockSharesOutstanding") or {}).get("units", {}).get("shares", [])}
    wq = series(("WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic"), "shares", "c")
    adj = lambda x, up: None if x is None else x[0] * factor(sp, x[1]) if up else x[0] / factor(sp, x[1])  # 낸 날 뒤에 나눈 것만 맞춘다
    guess, msr = set(), set()
    def rec(end, fl, ps, w):
        s = {k: (I[k].get(end) or (None,))[0] for k in STOCK}
        eq = s["eq"] if s["eq"] is not None else None if s["eqn"] is None else s["eqn"] - (s["nci"] or 0)
        ia = s["igw"] if s["igw"] is not None and s["ix"] is None else (s["gw"] or 0) + (s["ix"] or 0) + ((s["ii"] or 0) if s["ix"] is not None and end not in I["ix"] else 0)
        if s["ix"] and s["msr"] and 0 < s["msr"] < s["ix"]: ia -= s["msr"]; msr.add(end[:4])  # 은행의 대출 관리권은 팔 수 있는 자산이라 빼지 않는다
        near = [k for k in dei if 0 <= (dt.date.fromisoformat(k) - dt.date.fromisoformat(end)).days <= 100]
        sh = adj(shI.get(end), 1) or (adj(dei[min(near)], 1) if near else None)
        if w and sh and sh / w > 50: w = None  # 가중평균을 천 주 단위로 잘못 낸 해
        cov = adj(dei[min(near)], 1) if near else None  # 보고서 표지의 주식 수. 회사가 자사주까지 센 수를 적었거나 합병이 연말에 끝난 해를 가른다
        if sh and cov and .95 < sh / cov < 1.05: pass
        elif sh and cov and w and not .87 < sh / w < 1.15 and .9 < cov / w < 1.1: sh = cov
        elif w and (sh is None or not .5 < sh / w < 1.6): sh = w; guess.add(end[:4])
        cand = [fl("da"), fl("da2"), fl("da3"), None if fl("dep") is None else fl("dep") + (fl("am") or 0)]
        da = max((x for x in cand if x is not None), default=None)  # 일부만 적은 줄이 섞여 있어 가장 큰 것이 전체다
        cp = fl("capex_p"); ni = fl("ni"); pc = fl("nic")
        d = {"end": end, "fy": fiscal(end), "ni_all": ni, "noix": s["ix"] is None and s["igw"] is None, "eq": eq, "ia": ia, "hyb": s["hyb"] or 0.0, "pref": 0.0, "reval": 0.0, "gw": s["gw"], "deal": max(fl("stop") or 0, .78 * (fl("sold") or 0), 0.0), "bargain": max(fl("bargain") or 0, 0.0), "rev": fl("rev"), "ni": pc if pc is not None and ni and 0 < ni - pc < abs(ni) * .5 else ni,
             "op": fl("op") if fl("op") is not None else fl("pbt"), "pbt": fl("pbt"), "tax": fl("tax"), "da": da, "dep": fl("dep"), "capex_p": cp, "capex": None if cp is None else cp + (fl("capex_i") or 0),
             "lease": fl("lease") or 0.0, "cfo": fl("cfo"), "sbc": fl("sbc") or 0.0, "ppe": s["ppe"], "sh": sh, "eps": ps("eps"), "dps": ps("dps") or 0.0}
        d["ap"] = s["ap"]; d["ic"] = None if s["ppe"] is None else s["ppe"] + (s["rou"] or 0) + ia + (s["ar"] or 0) + (s["inv"] or 0) - (s["ap"] or 0)
        return d
    ann = []
    for e in fye[-(years + 1):]:
        r = rec(e, lambda k: (Y[k].get(e) or (None,))[0], lambda k: adj(PY[k].get(e), 0), adj(wsh.get(e), 1))
        if r["eq"] is not None: ann.append({**r, "quarter": False})
    qs, ends = [], sorted({k[0] for k in C["ni"] if k[0] > last_k})
    if ends:
        e = ends[-1]; n = max(k[1] for k in C["ni"] if k[0] == e and k[1] <= 3)
        for b in range(len(ann) if quarters else 2):
            t = dt.date.fromisoformat(e); want = t.replace(year=t.year - b, day=min(t.day, 28))
            c = [k for k in C["ni"] if k[1] == n and abs((dt.date.fromisoformat(k[0]) - want).days) <= 10]
            if not c or c[0][0] not in {**I["eq"], **I["eqn"]}: continue
            k0 = c[0]; r = rec(k0[0], lambda k: (C[k].get(k0) or (None,))[0], lambda k: adj(PC[k].get(k0), 0), adj(wq.get((k0[0], 1)) or wq.get(k0), 1))
            py = next((a for a in ann if 0 < (dt.date.fromisoformat(k0[0]) - dt.date.fromisoformat(a["end"])).days < 366), None)
            pq = next((k for k in PC["dps"] if k[1] == n and 355 <= (dt.date.fromisoformat(k0[0]) - dt.date.fromisoformat(k[0])).days <= 375), None)
            if py and pq and r["dps"]: r["dps"] = py["dps"] + r["dps"] - adj(PC["dps"][pq], 0)
            elif py: r["dps"] = py["dps"]
            qs.append({**r, "quarter": True})
        qs.sort(key=lambda r: r["end"])
    before, had = [], {x["end"] for x in rows("Assets")}
    for e in fye[:-(years + 1)] if old else []:  # 재무상태표가 공시 자료에 있는 해만. 자본 변동표에만 나온 해는 영업권을 몰라 뺀다
        r = rec(e, lambda k: (Y[k].get(e) or (None,))[0], lambda k: adj(PY[k].get(e), 0), adj(wsh.get(e), 1))
        if e in had and r["eq"] is not None and r["sh"]: before.append(r)
    al = sorted(ann + qs + before, key=lambda r: r["end"], reverse=True)
    if any(not r["sh"] for r in ann[-3:]):  # 버크셔처럼 A주·B주를 나눠 적는 회사: 모든 해를 원문의 '지금 종류로 바꾼 평균 주식 수'로 통일한다
        for r in al: r["sh0"], r["sh"] = r["sh"], None
    pd = series(("PreferredStockDividendsIncomeStatementImpact", "DividendsPreferredStock", "DividendsPreferredStockCash", "PreferredStockDividendsAndOtherAdjustments"), "USD", "y")
    lent = set()
    for r in qs:  # 분기 장부에는 외상값을 다른 줄에 섞어 적는 회사(코카콜라)가 있다. 0으로 두면 묶인 돈이 부풀어 바로 앞 연말 값을 쓴다
        z = next((a for a in reversed(ann) if a["end"] < r["end"] and a.get("ap")), None)
        if r.get("ap") is None and r["ic"] is not None and z: r["ic"] -= z["ap"]; lent.add(r["end"][:7])
    if lent: notes.append("외상값(매입채무)이 분기 장부에 따로 없어 바로 앞 연말 값을 씀: " + ", ".join(sorted(lent)))
    pays = {r["fy"] for r in ann if (pd.get(r["end"]) or (0,))[0] > .01 * abs(r.get("ni") or 0) > 0}
    has = {r["fy"] for r in ann if r["hyb"]}
    noix = sum(r["noix"] for r in ann[-5:]) >= 3  # 요즘 무형자산 이름표가 없는 회사
    need, hole, last_gw, G1 = {}, [], None, [r["end"] for r in al if r["gw"]]
    gone = lambda a, b: (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
    near_gw = lambda e: any(0 < gone(x, e) <= 400 for x in G1) or any(gone(x, e) > 0 for x in G1) and any(0 < gone(e, x) <= 1200 for x in G1)  # 바로 앞 해나 앞뒤 해에 영업권이 있을 때만. 손상으로 없어진 영업권을 되살리지 않는다
    for r in al[::-1]:
        if not r["hyb"] and ({r["fy"], r["fy"] - 1} if r in qs else {r["fy"]}) & (pays | has if r in qs else pays): need.setdefault(r["end"], set()).add("hyb")
        if r["gw"]: last_gw = r["gw"]
        elif r["gw"] is None and last_gw and last_gw > .02 * r["eq"] and r["ia"] < last_gw * .5 and near_gw(r["end"]): hole.append(r); need.setdefault(r["end"], set()).add("gw")
        if not r["sh"]: need.setdefault(r["end"], set()).add("sh")
        if noix and r["noix"] and (r["gw"] or 0) > .05 * abs(r["eq"]): need.setdefault(r["end"], set()).add("ix")
    ixs = []
    got = from_reports(cik, sub, cache, ua, need) if need else {}
    read, lost, fill = [], [], []
    for r in al[::-1]:
        w, g = need.get(r["end"], ()), got.get(r["end"], {})
        if "hyb" in w:
            if "bs" in g: r["hyb"] = g["hyb"]; read += [r["end"][:7]] if g["hyb"] else []
            else: lost.append(r["end"][:7])
        if "sh" in w and g.get("sh"): r["sh"] = (min if tick.upper().endswith("-A") else max)(g["sh"]) * factor(sp, r["end"])
        if tick.upper() == "BRK-B" and r["sh"] and r["sh"] < 1e7: r["sh"] *= 1500  # 옛 보고서는 A주로 바꾼 주식 수만 적었다. A주 1 = B주 1,500
        if "sh0" in r: r["sh"] = r["sh"] or (None if any(g2.get("sh") for g2 in got.values()) else r["sh0"])
        if "ix" in w and g.get("ix"): r["ia"] += g["ix"]; ixs.append(r["end"][:7])
        if r in hole:
            v = g.get("gw") or next((q["gw"] for q in al if q["end"] < r["end"] and q["gw"]), None)
            if v: r["ia"] += v; r["gw"] = v; fill += [] if g.get("gw") else [r["end"][:7]]
    big = max((r["sh"] for r in ann[-3:] if r["sh"]), default=None)
    for r in al:  # 주식 수를 천 주 단위로 낸 해. 뒤 해부터 거슬러 오며 천 배씩 맞춘다
        if not r["sh"] or not big: continue
        while r["sh"] > big * 200: r["sh"] /= 1000
        while r["sh"] < big / 200: r["sh"] *= 1000
        big = r["sh"]
    for x, y, z in [*zip(ann, ann[1:], ann[2:]), *zip(qs, qs[1:], qs[2:])]:  # 한 해만 튀었다 돌아온 주식 수 = 일부 종류만 적은 해
        if x["sh"] and z["sh"] and not y["sh"] and .9 < z["sh"] / x["sh"] < 1.1: y["sh"] = (x["sh"] + z["sh"]) / 2; notes.append(f"{y['end'][:7]} 주식 수를 못 찾아 앞뒤 해의 평균을 씀")
        if x["sh"] and y["sh"] and z["sh"] and .9 < z["sh"] / x["sh"] < 1.1 and not .85 < y["sh"] / ((x["sh"] + z["sh"]) / 2) < 1.18:
            y["sh"] = (x["sh"] + z["sh"]) / 2; notes.append(f"{y['end'][:7]} 주식 수가 한 해만 튀어 앞뒤 해의 평균을 씀")
    if ixs: notes.append(f"영업권 말고 다른 무형자산을 보고서 원문에서 읽어 뺌: {ixs[0]}~{ixs[-1]} {len(ixs)}번")
    if read: notes.append(f"우선주 금액을 보고서 원문에서 읽음: {read[0]}~{read[-1]} {len(read)}번")
    if lost: notes.append(f"우선주 금액을 원문에서도 못 찾음({', '.join(lost)}): 재산이 크게 잡혔을 수 있다")
    if fill: notes.append(f"영업권이 자료와 원문 표에 모두 없어 앞 값으로 채움: {', '.join(fill)}")
    spin = series(("StockholdersEquityNoteSpinoffTransaction", "SpinoffTransaction"), "USD", "c")
    for r, p in zip(ann[1:], ann):
        v = max((abs(x[0]) for k, x in spin.items() if p["end"] < k[0] <= r["end"]), default=0)
        if p["eq"] and v > .1 * abs(p["eq"]): r["spin"] = v
    if msr: notes.append("대출 관리권(MSR)은 무형자산에서 빼지 않고 재산으로 둠")
    if guess: notes.append(f"주식 수를 가중평균으로 어림한 해: {', '.join(sorted(guess))}")
    before = [{"fy": r["fy"], "end": r["end"], "tbvps": (r["eq"] - r["ia"] - r["hyb"]) / r["sh"]} for r in before if r["sh"]]
    # 금융이나 빌려주는 장비가 섞였나: 할부금융 채권이 자산의 몇 %인지, 빌려줄 장비를 사는 돈이 설비투자의 몇 %인지. owner_earnings.py가 쓴다
    e, v = ann[-1]["end"], lambda *t: max(((series((k,), "USD", "i").get(ann[-1]["end"]) or (0,))[0] or 0) for k in t)
    ast = v("Assets"); a0 = "FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss"
    recv = max(v("NotesAndLoansReceivableNetCurrent") + v("NotesAndLoansReceivableNetNoncurrent"), v("NotesReceivableNet", a0), v(a0 + "Current") + v(a0 + "Noncurrent"))
    rent = (series(("PaymentsToAcquireEquipmentOnLease",), "USD", "y").get(e) or (0,))[0] or 0
    mixed = {"recv": round(recv / ast, 4) if ast else 0, "rent": round(rent / ann[-1]["capex"], 4) if ann[-1]["capex"] else 0}
    return {"mixed": mixed, "old": before, "name": F.get("entityName"), "sym": tick.upper(), "ind": {"land": "US", "tick": tick.upper(), "code": sub.get("sic")}, "unit": "달러", "annual": ann, "quarters": qs, "notes": notes, "source": "SEC"}


HAND = ("rev", "op", "pbt", "tax", "ni", "eq", "gw", "ix", "ppe", "rou", "ar", "inv", "ap", "da", "capex", "lease", "cfo", "sbc", "sh", "dps", "cogs", "int", "debt", "cash", "soon")


def by_hand(path, land, tick):
    """접속이 막혀 사람이 공시에서 옮겨 적은 장부(hand_US_KO.json). 형식은 village의 references/offline.md. 못 찾은 값은 적지 않는다(0이 아니라 모름)."""
    h = json.loads(pathlib.Path(path).read_text("utf8")); u, A = h.get("unit", 1), []
    for x in sorted(h["annual"], key=lambda x: x["fy"]):
        bad = set(x) - set(HAND) - {"fy", "end", "eps"}
        if bad: raise SystemExit(f"{path}: 모르는 칸 {', '.join(sorted(bad))}")
        r = {k: None if x.get(k) is None else x[k] * (1 if k == "dps" else u) for k in HAND}
        book = None not in (r["ppe"], r["ar"], r["inv"], r["ap"])
        r.update(end=x.get("end") or f"{x['fy']}-12-31", fy=x["fy"], quarter=False, eps=x.get("eps"), ia=(r["gw"] or 0) + (r["ix"] or 0), hyb=0.0, pref=0.0, reval=0.0, deal=0.0, bargain=0.0, dep=None, capex_p=None, dps=r["dps"] or 0.0)
        r["ic"] = r["ppe"] + (r["rou"] or 0) + r["ia"] + r["ar"] + r["inv"] - r["ap"] if book else None
        if r["pbt"] is not None and r["tax"] is not None and r["ni"] is not None and abs(r["pbt"] - r["tax"] - r["ni"]) > .25 * max(abs(r["pbt"]), abs(r["ni"])): print(f"확인: {x['fy']}년 세전이익 − 세금과 순이익이 많이 다르다", file=sys.stderr)
        if r["eps"] and r["sh"] and r["ni"] and not .8 < r["eps"] * r["sh"] / r["ni"] < 1.25: print(f"확인: {x['fy']}년 주당순이익 × 주식 수가 순이익과 안 맞는다. 단위나 액면분할을 확인", file=sys.stderr)
        A.append(r)
    if not A: raise SystemExit(f"{path}: annual이 비어 있다")
    return {"hand": True, "mixed": {}, "old": [], "name": h.get("name") or tick, "sym": tick, "ind": {"land": land, "tick": tick, "code": h.get("code")}, "unit": "원" if land == "KR" else "달러", "annual": A, "quarters": [], "notes": [f"접속이 막혀 공시에서 손으로 옮긴 {A[0]['fy']}~{A[-1]['fy']}년 숫자로 잼"], "source": h.get("source") or "공시"}


def load(land, tick, cache, **k):
    f = pathlib.Path(cache) / f"hand_{land.upper()}_{tick}.json"
    if f.exists(): return by_hand(f, land.upper(), tick)
    if land.upper() in ("HK", "CN"):
        import filings_hk
        return filings_hk.load(land, tick, cache, **k)
    if land.upper() not in ("KR", "US"):
        import filings_world
        return filings_world.load(land.upper(), tick, cache, **k)
    return (korea if land.upper() == "KR" else usa)(tick, cache, **k)


def ttm(D, key):
    """최근 12개월 = 지난 한 해 + 올해 누적 − 작년 같은 때까지. 분기가 없으면 지난 한 해."""
    a, q = D["annual"][-1], D["quarters"]
    if not q or q[-1]["end"] <= a["end"]: return a.get(key)
    c, p = q[-1], next((x for x in q[:-1] if 355 <= (dt.date.fromisoformat(q[-1]["end"]) - dt.date.fromisoformat(x["end"])).days <= 375), None)
    if not p or None in (a.get(key), c.get(key), p.get(key)): return None
    return a[key] + c[key] - p[key]
