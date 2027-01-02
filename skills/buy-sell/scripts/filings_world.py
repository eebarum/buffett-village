#!/usr/bin/env python3
"""미국 10-K를 내지 않는 회사의 순유형자산 기록. filings.load가 부른다. P/TBV 전용이고 주주이익은 재지 않는다(light).
  호주(AU GNC): 거래소(ASX)에 낸 결산 공시 원문에서 회사가 적은 '주당 순유형자산(net tangible assets per share)'을 읽는다.
  20-F 회사(US NU, IN HDFCBANK, TW 2330, JP 7203 …): SEC 숫자 자료로 옛 해를, Yahoo로 마지막 해와 최근 분기를 채운다."""
import datetime as dt, json, re, subprocess, pathlib
from concurrent.futures import ThreadPoolExecutor
import filings as fl

# SEC 티커 → 본국 시장 기호. 장부를 본국 돈으로 내므로 주가도 본국 것을 쓴다
HOME = {"HDB": "HDFCBANK.NS", "IBN": "ICICIBANK.NS", "WIT": "WIPRO.NS", "RDY": "DRREDDY.NS", "TSM": "2330.TW", "TM": "7203.T", "SONY": "6758.T", "MUFG": "8306.T", "SMFG": "8316.T", "MFG": "8411.T", "HMC": "7267.T"}
SUF = {"IN": ".NS", "TW": ".TW", "JP": ".T"}
MON = "January February March April May June July August September October November December".split()


def yahoo(sym, cache, per):
    """{결산일: {eq, gi, sh, ni, pref}}와 돈 단위. 최근 네 해쯤만 나온다"""
    K = {"StockholdersEquity": "eq", "GoodwillAndOtherIntangibleAssets": "gi", "OrdinarySharesNumber": "sh", "NetIncomeCommonStockholders": "ni", "PreferredStockEquity": "pref"}
    u = f"https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{sym}?type={','.join(per + k for k in K)}&period1=946684800&period2=1999999999"
    out, cur = {}, None
    try: R = json.loads(fl.get(u, cache))["timeseries"]["result"]
    except (OSError, ValueError, KeyError): return out, cur
    for x in R:
        k = x["meta"]["type"][0]
        for y in x.get(k) or []:
            if y: out.setdefault(y["asOfDate"], {})[K[k[len(per):]]] = y["reportedValue"]["raw"]; cur = y.get("currencyCode") or cur
    return {e: v for e, v in out.items() if v.get("eq") and v.get("sh")}, cur


def dividends(sym, cache):
    try: r = json.loads(fl.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=20y&interval=1mo&events=div", cache))["chart"]["result"][0]
    except (OSError, ValueError, KeyError, TypeError, IndexError): return [], None
    return [(dt.datetime.fromtimestamp(int(v["date"]) + 43200, dt.timezone.utc).strftime("%Y-%m-%d"), v["amount"]) for v in ((r.get("events") or {}).get("dividends") or {}).values()], r["meta"].get("currency")


def rec(end, fye, eq, ia, sh, ni, dv, gw=None, hyb=0.0):
    back = str(int(end[:4]) - 1) + end[4:]
    return {"end": end, "fy": int(end[:4]), "quarter": end[5:7] != fye, "eq": eq, "ia": ia, "hyb": hyb, "pref": 0.0, "reval": 0.0, "sh": sh, "ni": ni, "op": None, "gw": gw, "deal": 0.0, "bargain": 0.0, "dps": sum(x for w, x in dv if back < w <= end)}


def pack(R, years, old, **k):
    """연말 줄과, 가장 최근 분기와 같은 달의 지난 분기 줄로 나눈다"""
    ann = [r for r in R if not r["quarter"]]
    if not ann: raise SystemExit("연간 장부를 찾지 못함")
    new = max(R, key=lambda r: r["end"])
    qs = [r for r in R if r["quarter"] and r["end"][5:7] == new["end"][5:7]] if new["quarter"] else []
    before, ann = ann[:-(years + 1)], ann[-(years + 1):]
    return {"old": [{"fy": r["fy"], "end": r["end"], "tbvps": (r["eq"] - r["ia"] - r["hyb"]) / r["sh"]} for r in before] if old else [], "annual": ann, "quarters": [q for q in qs if q["end"] > ann[0]["end"]], "light": True, **k}


def nta(text):
    """결산 공시 본문 → [(주당 순유형자산, 앞 결산 값)]. 회사마다 문장이 달라 '주당'이 붙은 숫자를 모두 읽는다"""
    out, T = [], re.sub(r"\s+", " ", text)
    for m in re.finditer(r"(?:net tangible assets?(?: \(NTA\))?|NTA)(?: backing)?(?: \(NTA\))? per (?:ordinary |stapled )?(?:share|security)(.{0,110})", T, re.I):
        n = re.search(r"(?:\$ ?)?(\d+\.\d+)( ?(?:cents|c\b))?", m.group(1))
        if not n or re.search(r"20[12]\d", m.group(1)[:n.start()]) or not re.fullmatch(r"[\sa-z:$(),.\-–A-Z]*", m.group(1)[:n.start()]): continue
        k = .01 if n.group(2) else 1.0; p = re.search(r"\$? ?(\d+\.\d+)", m.group(1)[n.end():])
        out.append((float(n.group(1)) * k, float(p.group(1)) * k if p else None))
    return out


def asx(t, cache, years, old):
    C = pathlib.Path(cache); C.mkdir(parents=True, exist_ok=True); docs, y1 = [], dt.date.today().year
    def lst(y, n=2):
        try: return fl.get(f"https://www.asx.com.au/asx/v2/statistics/announcements.do?by=asxCode&asxCode={t}&timeframe=Y&year={y}" + (f"&d={dt.date.today():%Y%m}" if y >= y1 - 1 else ""), cache, html=True, tries=n)
        except OSError: return ""
    if not lst(y1, 1) and not lst(y1 - 1, 1): raise SystemExit(f"{t}: 호주 거래소 사이트가 지금 답하지 않는다. 회사에 공시가 없다는 뜻이 아니니 나중에 다시 돌린다")
    with ThreadPoolExecutor(4) as e: P = list(e.map(lst, range(max(2005, y1 - years - 6), y1 + 1)))
    for h in P:
        for tr in re.findall(r"<tr.*?</tr>", h, re.S):
            x = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", tr)).strip(); a, d = re.search(r"idsId=(\w+)", tr), re.search(r"(\d\d)/(\d\d)/(\d{4})", x)
            if a and d and re.search(r"Appendix 4[ED]|Annual Report|Full Year|Half.?Year|Preliminary Final|Interim (?:Financial )?Report|Financial Report|FY\d\d.*Result", x, re.I) and not re.search(r"present|webcast|transcript|date of|notice|governance|briefing|teleconf|AGM|meeting", x, re.I):
                docs.append((f"{d[3]}-{d[2]}-{d[1]}", a[1], x))
    def one(q):
        day, i, x = q; f = C / f"asx3_{i}.json"
        if f.exists(): return json.loads(f.read_text())
        ua = ["curl", "-sL", "-m", "90", "-A", "Mozilla/5.0"]
        h = subprocess.run(ua + [f"https://www.asx.com.au/asx/v2/statistics/displayAnnouncement.do?display=pdf&idsId={i}"], capture_output=True).stdout.decode("utf8", "replace")
        u = re.search(r'name="pdfURL" value="([^"]+)"', h)
        if not u: return None
        pdf = C / f"{i}.pdf"; subprocess.run(ua + [u[1], "-o", str(pdf)], capture_output=True)
        s = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True).stdout.decode("utf8", "replace") if pdf.exists() else ""; pdf.unlink(missing_ok=True)
        v, lim = nta(s), dt.date.fromisoformat(day)
        E = [dt.date(int(c), MON.index(b) + 1, int(a)) for a, b, c in re.findall(r"(\d{1,2}) (" + "|".join(MON) + r") (20\d\d)", re.sub(r"\s+", " ", s[:60000])) if 28 <= int(a) <= 31 and not (int(a) > 30 and MON.index(b) + 1 in (4, 6, 9, 11, 2))]
        E = [z for z in E if 0 < (lim - z).days < 130 and (z + dt.timedelta(days=1)).day == 1]
        r = [str(max(set(E), key=E.count)), v, None, bool(re.search(r"4E|Annual|Full Year|Preliminary Final", x, re.I)), day] if v and E else None
        f.write_text(json.dumps(r)); return r
    if subprocess.run(["which", "pdftotext"], capture_output=True).returncode: raise SystemExit("pdftotext가 없다. poppler-utils를 먼저 설치한다")
    with ThreadPoolExecutor(4) as e: got = [r for r in e.map(one, sorted(docs)) if r]
    if not got: raise SystemExit(f"{t}: 거래소 공시에서 주당 순유형자산을 찾지 못함")
    m = [r[0][5:7] for r in got if r[3]]; fye = max(set(m), key=m.count) if m else "06"; sym = t + ".AX"
    sp, (dv, _c) = fl.splits(sym, cache), dividends(sym, cache); by, bad = {}, []
    prev = [(e, p / fl.factor(sp, day)) for e, v, _p, _a, day in got for _v, p in v if p]
    same = lambda e, x: sum(0 < (dt.date.fromisoformat(z) - dt.date.fromisoformat(e)).days < 380 and abs(p / x - 1) < .03 for z, p in prev)
    for e, v, _p, _a, day in sorted(got, key=lambda r: (r[0], r[4])):
        c = [(x / fl.factor(sp, day), p) for x, p in v if x]
        ok = [x for x, p in c if same(e, x)] or [x for x, p in c if p and 1 / 3 < x / p * 1.0 < 3]  # 뒤 공시의 '지난해' 칸과 맞는 숫자를 먼저, 없으면 지난해 값이 나란히 적힌 숫자
        if ok: by.setdefault(e, []).append(ok[0])
    R = [rec(e, fye, max(set(v), key=v.count), 0.0, 1.0, None, dv) for e, v in sorted(by.items())]
    med = sorted(r["eq"] for r in R)[len(R) // 2]
    for r in [r for r in R if not .05 < r["eq"] / med < 20]: R.remove(r); bad.append(r["end"][:7])
    A = [r for r in R if not r["quarter"]]
    for a, b in zip(A, A[1:]):
        if b["fy"] == a["fy"] + 1 and b["eq"] < .75 * a["eq"]: b["spin"] = a["eq"] - b["eq"]  # 사업을 떼어 냈거나 크게 잃은 해. 배수까지 달라졌을 때만 기록을 끊는다
    ys = {r["fy"] for r in A}; first = max(ys) if ys else 0
    while first - 1 in ys: first -= 1
    if not ys or max(ys) - first < 4 or max(ys) < y1 - 1: raise SystemExit(f"{t}: 거래소 공시에서 이어지는 다섯 해를 읽지 못함. 공시를 보고 tbv.json을 직접 만든다")
    hole = [y for y in range(A[0]["fy"], A[-1]["fy"]) if y not in ys]; R = [r for r in R if r["fy"] >= first]
    notes = ["주당 순유형자산은 회사가 거래소 결산 공시에 적은 값(영업권·무형자산을 뺀 것)"] + ([f"공시에서 못 읽은 해가 있어 {first}년부터만 씀: {', '.join(map(str, hole))}"] if hole else []) + ([f"잘못 읽힌 값이라 뺀 결산일: {', '.join(bad)}"] if bad else [])
    return pack(R, years, old, name=t, sym=sym, ind={"land": "AU", "tick": t, "code": None}, unit="호주달러", notes=notes, source="ASX")


def sec(tick, cache, years, old, F, sub):
    """20-F를 내는 회사. 본국 시장 기호가 HOME에 없고 장부 돈이 주가 돈과 다르면 재지 않는다"""
    X, sym = F["facts"].get("ifrs-full") or F["facts"].get("us-gaap") or {}, HOME.get(tick, tick)
    eqs = {u: v for t in ("EquityAttributableToOwnersOfParent", "StockholdersEquity", "Equity") for u, v in (X.get(t) or {}).get("units", {}).items()}
    dv, quote = dividends(sym, cache); Y, cur = yahoo(sym, cache, "annual"); Q, _c = yahoo(sym, cache, "quarterly")
    unit = quote if quote in eqs else None
    if eqs and not unit: raise SystemExit(f"{tick}: 장부는 {'·'.join(eqs)}, 주가는 {quote}라 자동으로 못 잰다. 본국 시장 기호를 filings_world.py의 HOME에 넣거나 공시를 보고 직접 만든다")
    if not eqs and cur != quote: raise SystemExit(f"{tick}: 공시 숫자 자료가 없고 Yahoo 장부도 {cur}라 주가({quote})와 맞지 않는다")
    def tag(*T, u=unit, flow=False):
        o = {}
        for t in reversed(T):
            best = {}
            for x in (X.get(t) or {}).get("units", {}).get(u) or []:
                if flow != ("start" in x) or flow and not 350 <= (dt.date.fromisoformat(x["end"]) - dt.date.fromisoformat(x["start"])).days <= 380: continue
                if x["end"] not in best or x["filed"] >= best[x["end"]][1] and x["val"]: best[x["end"]] = (x["val"], x["filed"])
            o.update(best)
        return o
    eq = tag("EquityAttributableToOwnersOfParent", "StockholdersEquity", "Equity"); gw, both = tag("Goodwill"), tag("IntangibleAssetsAndGoodwill", "IntangibleAssetsNetIncludingGoodwill"); ix = tag("IntangibleAssetsOtherThanGoodwill", "IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet")
    ni = tag("ProfitLossAttributableToOwnersOfParent", "NetIncomeLoss", "ProfitLoss", flow=True); sh = tag("NumberOfSharesOutstanding", "CommonStockSharesOutstanding", u="shares"); w = tag("WeightedAverageShares", "WeightedAverageNumberOfSharesOutstandingBasic", u="shares", flow=True)
    fye = max((e[5:7] for e in ni or Y), key=[e[5:7] for e in ni or Y].count); sp, notes, guess, R = fl.splits(sym, cache), [], [], {}
    adj = lambda x: x[0] * fl.factor(sp, x[1])
    W = {e: adj(v) for e, v in w.items() if v[0] > 1e6}
    for e in sorted(e for e in eq if e[5:7] == fye):
        s = Y.get(e, {}).get("sh") or (adj(sh[e]) if e in sh and sh[e][0] > 1e6 else None)
        if not s and e in W:
            n = next((v for k, v in sorted(W.items()) if k > e), None); s = n if n and n > 1.25 * W[e] else W[e]; guess.append(e[:4])  # 상장이나 합병이 연말에 몰린 해는 다음 해 평균이 연말 주식 수에 가깝다
        if not s: continue
        i = both[e][0] if e in both else (gw.get(e) or (0,))[0] + (ix.get(e) or (0,))[0]
        R[e] = rec(e, fye, eq[e][0], i, s, (ni.get(e) or (None,))[0], dv, (gw.get(e) or (None,))[0])
    add = [e for e in Y if e not in R]
    for src in (Y, Q):
        for e, v in src.items():
            if e not in R and (src is Y or e > max(R)): R[e] = rec(e, fye, v["eq"], v.get("gi") or 0.0, v["sh"], v.get("ni"), dv, None, v.get("pref") or 0.0)
    if add: notes.append(f"SEC 숫자 자료에 없는 {', '.join(e[:4] for e in sorted(add))}년은 Yahoo 장부로 채움")
    if any(r["quarter"] for r in R.values()): notes.append("최근 분기는 Yahoo 장부")
    if guess: notes.append(f"주식 수를 가중평균으로 어림한 해: {', '.join(guess)}")
    U = {"USD": "달러", "INR": "루피", "TWD": "대만달러", "JPY": "엔"}
    return pack([R[e] for e in sorted(R)], years, old, name=F.get("entityName") or tick, sym=sym, ind={"land": "US", "tick": tick, "code": sub.get("sic")}, unit=U.get(quote, quote), notes=notes, source="SEC 20-F")


def load(land, tick, cache, years=15, old=False, **_k):
    t = tick.upper().split(".")[0]
    if land == "AU": return asx(t, cache, years, old)
    adr = next((k for k, v in HOME.items() if v == t + SUF.get(land, "?")), None)
    if not adr: raise SystemExit(f"{land} {t}: 아직 자동으로 못 받는 회사. 공시를 보고 tbv.json을 직접 만든다")
    D = fl.usa(adr, cache, years=years, old=old); D["ind"] = {"land": land, "tick": t, "code": D["ind"]["code"]}
    return D


def self_test():
    assert nta("Net Tangible Assets per share: $5.42 (2014: $5.64)") == [(5.42, 5.64)]
    assert nta("The Company's net tangible\n assets per share was $1.66 as at 31 March 2016, compared to $1.43") == [(1.66, 1.43)]
    assert nta("Net tangible assets per share 1.66 1.43 0.23 16%") == [(1.66, 1.43)] and nta("NTA per share - $ $2.39 $2.59")[0][0] == 2.39
    assert abs(nta("Net tangible assets per share 266.0 cents 250.0 cents")[0][0] - 2.66) < 1e-9 and nta("Net tangible assets include land") == []
    r = lambda e, q=False: {**rec(e, "09", 10.0, 1.0, 1.0, None, [("2020-05-01", .5)]), "quarter": q}
    D = pack([r("2019-09-30"), r("2020-03-31", True), r("2020-09-30"), r("2021-03-31", True)], 15, True, name="x")
    assert [len(D[k]) for k in ("old", "annual", "quarters")] == [0, 2, 2] and D["annual"][1]["dps"] == .5 and D["annual"][0]["dps"] == 0
    print("filings_world tests pass")


if __name__ == "__main__":
    self_test()
