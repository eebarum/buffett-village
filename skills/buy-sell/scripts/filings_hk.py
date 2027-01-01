#!/usr/bin/env python3
"""홍콩(HK)과 중국 본토(CN) 회사의 장부를 filings.py와 같은 모양으로 만든다. 직접 부르지 않고 tbv.py·owner_earnings.py가 부른다.
  python3 tbv.py HK 0688 · python3 tbv.py HK 2714 · python3 tbv.py CN 600048
출처: 동방재부 F10(datacenter.eastmoney.com). 회사 공시를 항목별로 옮긴 2차 자료라 큰 결정 전에는 공시 원문(hkexnews.hk, cninfo.com.cn)과 견준다.
  - 홍콩 회사 장부도 모두 위안으로 바꿔 놓은 값이다. 결산일 환율로 주가와 같은 돈(홍콩 상장은 홍콩달러, 본토는 위안)으로 맞춘다.
  - 본토와 홍콩에 함께 상장한 회사는 본토 장부를 쓴다. 기록이 더 길고 자세하다. 주가는 물어본 쪽을 쓴다.
  - 환율을 잘못 곱한 결산일은 주당 순자산과 견줘 바로잡고 notes에 밝힌다. 리츠(예: 0823)는 이 자료에 없다.
  - 주식 수는 주식 변동 기록에서 결산일 것을 찾는다. 자사주는 빼지 못한다.
  - 중국 회사의 무형자산에는 땅을 쓸 권리(토지사용권)가 들어 있다. 다른 나라와 같은 규칙으로 빼므로 땅이 많은 회사는 재산이 적게 잡힌다."""
import pathlib, re, subprocess
import datetime as dt, json, statistics as st, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import filings as fl

API = "https://datacenter.eastmoney.com/securities/api/data/v1/get?"
# 홍콩 회사 항목 이름(앞에 있는 것부터 찾고, 튜플 안의 튜플은 더한다)
HK = {"eq": ("股东权益", "归属于母公司股东权益"), "gw": ("商誉",), "ix": ("无形资产",), "gix": ("商誉及无形资产", "无形资产及商誉"), "hyb": (("其他权益工具", "永续债", "优先股", "永续资本证券"),),
      "ppe": (("物业厂房及设备", "固定资产", "在建工程"),), "rou": ("使用权资产",), "ar": (("应收帐款", "应收票据"),), "inv": (("存货", "发展中及待售物业"),), "ap": (("应付帐款", "应付票据"),),
      "rev": ("营业额", "营运收入", "经营收入总额", "收入总额"), "ni": ("股东应占溢利",), "op": ("经营溢利",), "pbt": ("除税前溢利",), "tax": ("税项",), "eps": ("每股摊薄盈利", "每股基本盈利"),
      "da": ("加:折旧及摊销",), "capex_p": ("购建固定资产",), "capex_i": ("购建无形资产及其他资产",), "lease": ("偿还融资租赁",), "cfo": ("经营业务现金净额",), "sbc": ("加:购股权开支",)}
CN = {"eq": ("TOTAL_PARENT_EQUITY",), "gw": ("GOODWILL",), "ix": ("INTANGIBLE_ASSET",), "gix": (), "hyb": ("OTHER_EQUITY_TOOLS", "OTHER_EQUITY_TOOL", ("PREFERRED_SHARES", "PERPETUAL_BOND")), "ppe": (("FIXED_ASSET", "CIP"),),
      "rou": ("USERIGHT_ASSET",), "ar": (("ACCOUNTS_RECE", "NOTE_RECE"),), "inv": ("INVENTORY",), "ap": (("ACCOUNTS_PAYABLE", "NOTE_PAYABLE"),), "rev": ("TOTAL_OPERATE_INCOME", "OPERATE_INCOME"), "ni": ("PARENT_NETPROFIT",),
      "op": ("OPERATE_PROFIT",), "pbt": ("TOTAL_PROFIT",), "tax": ("INCOME_TAX",), "eps": ("DILUTED_EPS", "BASIC_EPS"), "da": (("FA_IR_DEPR", "IA_AMORTIZE", "LPE_AMORTIZE", "USERIGHT_ASSET_AMORTIZE"),), "dep": ("FA_IR_DEPR",),
      "capex_p": ("CONSTRUCT_LONG_ASSET",), "capex_i": (), "lease": (), "cfo": ("NETCASH_OPERATE",), "sbc": ()}


def rows(rep, code, cache):
    out, p = [], 1
    while True:
        r = json.loads(fl.get(API + urllib.parse.urlencode({"reportName": rep, "columns": "ALL", "filter": f'(SECUCODE="{code}")', "pageNumber": p, "pageSize": 500, "source": "F10", "client": "PC"}), cache)).get("result")
        if not r: return out
        out += r["data"]
        if p >= r["pages"]: return out
        p += 1


def get(d, names):
    """names 차례로 찾는다. 튜플이면 있는 것을 더한다. 하나도 없으면 None."""
    for n in names:
        v = [d[x] for x in (n if isinstance(n, tuple) else (n,)) if d.get(x) is not None]
        if v: return float(sum(v))
    return None


def chart(sym, cache, ev=""):
    return json.loads(fl.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1=946684800&period2=1999999999&interval=1mo{ev}", cache))["chart"]["result"][0]


def rates(cache):
    """달마다 1위안이 몇 홍콩달러인가. 달러 환율 두 개로 만든다(2001년부터)."""
    f = {}
    for s in ("HKD=X", "CNY=X"):
        r = chart(s, cache)
        f[s] = {(dt.datetime.fromtimestamp(t + 43200, dt.timezone.utc)).strftime("%Y-%m"): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}
    return {m: h / f["CNY=X"][m] for m, h in f["HKD=X"].items() if m in f["CNY=X"]}


def ysym(code): return code.replace(".SH", ".SS")


def near(R, m):
    k = [x for x in R if x <= m]
    return R[max(k)] if k else R[min(R)]


def pick_equity(text, raw, hkd):
    """보고서 원문에서 지배주주 자본을 찾는다. (맞음 여부, 홍콩달러 값 또는 None). raw = 옮긴 자료의 위안 값, hkd = 홍콩달러로 되돌린 값"""
    T = re.sub(r"[ \t]+", " ", text)
    for k in (1, 1e3, 1e6):  # 위안으로 내는 회사: 같은 숫자가 원문에 그대로 있으면 맞는 것
        n = f"{round(raw / k):,}"
        if len(n) >= 6 and re.search(r"(?<![\d,])" + n + r"(?![\d,])", T): return True, None
    best = None
    for x in T.split("\n"):
        if not re.search(r"attributable to .*(owners|shareholders|equity holders|company)|shareholders.? (funds|equity)|total equity", x, re.I) or re.search("profit|loss|income", x, re.I): continue
        for v in re.findall(r"(?<![\d,])\d{1,3}(?:,\d{3})+(?![\d,])", x)[:1]:
            for k in (1, 1e3, 1e6):
                for base in (hkd, raw):
                    q = float(v.replace(",", "")) * k / base
                    if .9 < q < 1.1 and (best is None or abs(q - 1) < abs(best - 1)): best = q
    return (abs(best - 1) < .005, hkd * best) if best else (False, None)


def official(code, end, raw, hkd, cache):
    """홍콩거래소에 낸 그 결산일의 중간·연간 보고서에서 지배주주 자본을 읽는다. 결과는 저장해 두고 다시 받지 않는다."""
    f = pathlib.Path(cache) / f"hkex_{code[:5]}_{end}.json"
    if f.exists(): return json.loads(f.read_text())
    H = "https://www1.hkexnews.hk"; go = lambda u, *o: subprocess.run(["curl", "-sL", "-m", "150", "-A", "Mozilla/5.0", u, *o], capture_output=True).stdout.decode("utf8", "replace")
    try:
        i = next(x["stockId"] for x in json.loads(re.search(r"\((.*)\)", go(f"{H}/search/prefix.do?callback=callback&lang=EN&type=A&name={code[:5]}&market=SEHK"), re.S)[1])["stockInfo"] if x["code"] == code[:5])
        d = dt.date.fromisoformat(end); z = d + dt.timedelta(days=200)
        j = json.loads(go(f"{H}/search/titleSearchServlet.do?sortDir=0&sortByOptions=DateTime&category=0&market=SEHK&stockId={i}&documentType=-1&fromDate={d:%Y%m%d}&toDate={z:%Y%m%d}&title=&searchType=1&t1code=40000&t2Gcode=-2&t2code=-2&rowRange=100&lang=EN"))
        R = [x for x in json.loads(j.get("result") or "null") or [] if re.search(r"interim|annual|half|report", x["TITLE"], re.I) and not re.search(r"sustainab|social|environment|ESG|summary|quarter", x["TITLE"], re.I)]
        pdf = pathlib.Path(cache) / f"hkex_{code[:5]}.pdf"; go(H + R[-1]["FILE_LINK"], "-o", str(pdf))  # 결산 뒤 가장 먼저 나온 보고서
        t = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True).stdout.decode("utf8", "replace"); pdf.unlink(missing_ok=True)
        if len(t) < 20000: return [None, None]
        r = list(pick_equity(t, raw, hkd))
    except (StopIteration, IndexError, TypeError, ValueError, KeyError, OSError): return [None, None]
    f.write_text(json.dumps(r)); return r


def load(land, tick, cache, years=15, quarters=True, old=False):
    t, land, notes = tick.upper().split(".")[0], land.upper(), []
    if land == "HK": code, sym = t.zfill(5) + ".HK", str(int(t)).zfill(4) + ".HK"
    else:
        t = t.zfill(6); code = t + (".SH" if t[0] in "659" else ".BJ" if t[0] in "48" else ".SZ"); sym = ysym(code)
    a, name, ind = None if land == "HK" else code, None, None
    if land == "HK":
        p = rows("RPT_HKF10_INFO_ORGPROFILE", code, cache)
        if not p: raise SystemExit(f"{tick}: 홍콩 상장 회사 목록에 없는 코드")
        name, ind = p[0]["SECURITY_NAME_ABBR"], p[0]["BELONG_INDUSTRY"]
        q = json.loads(fl.get(API + urllib.parse.urlencode({"reportName": "RPT_F10_ORG_BASICINFO", "columns": "SECUCODE,STR_CODEH", "filter": f'(STR_CODEH="{code}")', "pageNumber": 1, "pageSize": 5, "source": "F10", "client": "PC"}), cache)).get("result")
        if q and q["data"]: a = q["data"][0]["SECUCODE"]; notes.append(f"본토에도 상장한 회사라 본토({a}) 장부를 씀")
    if a:
        p = rows("RPT_F10_ORG_BASICINFO", a, cache)
        if not p: raise SystemExit(f"{tick}: 중국 상장 회사 목록에 없는 코드")
        name, ind = name or p[0]["SECURITY_NAME_ABBR"], p[0].get("EM2016") or ind
    T, by = CN if a else HK, {}
    if a:
        for k in "GBIS":  # 일반 · 은행 · 보험 · 증권
            R = [rows(f"RPT_F10_FINANCE_{k}{x}", a, cache) for x in ("BALANCE", "INCOME", "CASHFLOW")]
            if R[0]: break
        for x in R:
            for r in x: by.setdefault(r["REPORT_DATE"][:10], {}).update({c: v for c, v in r.items() if isinstance(v, (int, float))})
        fye, eq_h = "12-31", rows("RPT_F10_EH_EQUITY", a, cache); S = sorted((r["END_DATE"][:10], r["TOTAL_SHARES"]) for r in eq_h if r["TOTAL_SHARES"])
    else:
        with ThreadPoolExecutor(3) as e: R = list(e.map(lambda x: rows(f"RPT_HKF10_FN_{x}_PC", code, cache), ("BALANCE", "INCOME", "CASHFLOW")))
        for x in R:
            for r in x:
                if r["AMOUNT"] is not None: by.setdefault(r["REPORT_DATE"][:10], {})[r["STD_ITEM_NAME"]] = r["AMOUNT"]
        # 옮기면서 환율을 잘못 곱한 해를 바로잡는다: 주당 순자산으로 되짚은 자본이 그때만 어긋나면 그 결산일 숫자를 모두 그 비율로 고친다
        K = {r["REPORT_DATE"][:10]: r["BPS"] * r["ISSUED_COMMON_SHARES"] / r["TOTAL_PARENT_EQUITY"] for r in rows("RPT_HKF10_FN_MAININDICATOR", code, cache) if r.get("BPS") and r.get("ISSUED_COMMON_SHARES") and (r.get("TOTAL_PARENT_EQUITY") or 0) > 0}
        fixed, ds = [], sorted(K)
        for i, e in enumerate(ds):
            side = [K[x] for x in ds[max(0, i - 2):i] + ds[i + 1:i + 3]]
            if e in by and side and max(side) / min(side) < 1.02 and .02 < abs(K[e] / st.median(side) - 1) < .15:
                z = K[e] / st.median(side); by[e] = {n: v * z for n, v in by[e].items()}; fixed.append(f"{e[:7]}({z - 1:+.0%})")
            elif e in by and K[e] < .985: by[e].setdefault("其他权益工具", (1 - K[e]) * (get(by[e], HK["eq"]) or 0))  # 주당 순자산이 늘 자본보다 작은 회사: 그 차이가 신종자본증권·우선주
        if fixed: notes.append("출처가 환율을 잘못 곱한 결산일을 바로잡음: " + ", ".join(fixed))
        fye = max((r["FISCAL_YEAR"] for r in R[0]), key=[r["FISCAL_YEAR"] for r in R[0]].count) if R[0] else "12-31"
        fye = "%02d-%02d" % tuple(map(int, fye.split("-")))
        S = sorted((r["CHANGE_DATE"][:10], r["TOTAL_SHARES"]) for r in rows("RPT_HKF10_INFO_EQUITY", code, cache) if r["TOTAL_SHARES"] and r["CHANGE_DATE"])
    if not by or not S: raise SystemExit(f"{tick}: 장부나 주식 수 기록을 못 받음")
    FX = rates(cache) if land == "HK" else None; fx = lambda e: near(FX, e[:7]) if FX else 1.0
    sp = fl.splits(ysym(a) if a else sym, cache)  # 함께 상장한 회사는 본토 주식의 분할 기록이 더 길다
    if sp is None: notes.append("액면분할 기록을 못 받음: 주식 수가 갑자기 바뀐 해를 확인")
    dv = [(dt.datetime.fromtimestamp(int(x["date"]) + 28800, dt.timezone.utc).strftime("%Y-%m-%d"), x["amount"]) for x in (chart(sym, cache, "&events=div").get("events") or {}).get("dividends", {}).values()]
    back = lambda e: str(int(e[:4]) - 1) + e[4:]

    def rec(end):
        d, k = by[end], fx(end)
        g = lambda n, z=None: z if (v := get(d, T.get(n, ()))) is None else v * k
        eq = g("eq")
        if eq is None: return None
        s = [n for w, n in S if w <= end]; sh = (s[-1] if s else S[0][1]) * fl.factor(sp, end)
        gix = g("gix"); ia = gix if gix is not None else (g("gw") or 0) + (g("ix") or 0)
        ppe, cp, ni, op = g("ppe"), g("capex_p"), g("ni"), g("op")
        cp = None if cp is None else abs(cp); ci = abs(g("capex_i") or 0)
        r = {"end": end, "fy": int(end[:4]), "quarter": end[5:] != fye, "eq": eq, "ia": ia, "hyb": g("hyb") or 0.0, "pref": 0.0, "reval": 0.0,
             "gw": g("gw"), "deal": 0.0, "bargain": 0.0, "rev": g("rev"), "ni": ni, "op": op if op is not None else g("pbt"), "pbt": g("pbt"), "tax": g("tax"), "da": g("da"), "dep": g("dep"), "capex_p": cp,
             "capex": None if cp is None and not ci else (cp or 0) + ci, "lease": abs(g("lease") or 0), "cfo": g("cfo"), "sbc": g("sbc") or 0.0, "ppe": ppe, "sh": sh,
             "eps": ni / sh if ni is not None else None, "dps": sum(x for w, x in dv if back(end) < w <= end)}
        r["ic"] = None if ppe is None else ppe + (g("rou") or 0) + ia + (g("ar") or 0) + (g("inv") or 0) - (g("ap") or 0)
        return r
    ann = [r for e in sorted(by) if e[5:] == fye and (r := rec(e))]
    if not ann: raise SystemExit(f"{tick}: 연간 장부를 찾지 못함")
    before, ann = [r for r in ann[:-(years + 1)]], ann[-(years + 1):]
    qs, late = [], max((e for e in by if e > ann[-1]["end"] and get(by[e], T["eq"]) is not None), default=None)
    if late:
        e = late
        for _ in range(len(ann) if quarters else 2):
            if e in by and (r := rec(e)): qs.insert(0, r)
            e = back(e)
    if all(r["da"] is None for r in ann[-5:]): notes.append("감가상각비가 자료에 없음: 주주이익은 공시를 보고 직접 넣는다")
    if land == "HK":  # 매수선은 최근 장부로 정해지므로 그 숫자만은 거래소 원문과 맞춘다
        z = (qs or ann)[-1]; ok, v = official(code, z["end"], z["eq"] / fx(z["end"]), z["eq"], cache)
        if ok: notes.append(f"최근 장부({z['end'][:7]})는 홍콩거래소 원문과 같음")
        elif v: notes.append(f"최근 장부({z['end'][:7]})가 홍콩거래소 원문과 {z['eq'] / v - 1:+.1%} 달라 원문 숫자로 바꿈"); z["eq"] = v
        else: notes.append(f"최근 장부({z['end'][:7]})를 홍콩거래소 원문에서 못 찾아 옮긴 자료를 그대로 씀")
    if land == "HK": notes.append("동방재부가 위안으로 바꿔 놓은 장부를 결산일 환율로 홍콩달러로 되돌림")
    return {"old": [{"fy": r["fy"], "end": r["end"], "tbvps": (r["eq"] - r["ia"] - r["hyb"]) / r["sh"]} for r in before if r["sh"]] if old else [], "name": name, "sym": sym,
            "twin": ysym(a) if a and land == "HK" else None, "ind": {"land": land, "tick": sym.split(".")[0], "code": None, "industry": ind}, "unit": "홍콩달러" if land == "HK" else "위안", "annual": ann, "quarters": qs, "notes": notes, "source": "동방재부"}
