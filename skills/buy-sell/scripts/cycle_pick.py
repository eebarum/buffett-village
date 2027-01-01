#!/usr/bin/env python3
"""이 회사는 어떤 사이클을 볼까. 업종 코드로 메인과 보조를 고르고, 값을 받아 칸까지 낸다. 같은 회사면 언제나 같은 답이 나온다.
표는 references/cycle-map.json, 고르는 이유는 references/cycles.md. 한국·미국·홍콩·중국 본토가 된다. 다른 나라는 cycles.md를 읽고 골라 --save 로 저장해 두고 다음부터 그것을 쓴다.

  python3 cycle_pick.py KR 120110 --code 20501 [--export 0.6 --usd-in 0.3] [--no-fetch] [--stages stages.json] [--dcf] [--out pick.json]
  python3 cycle_pick.py US CNX --code 1311
  python3 cycle_pick.py KR 003550 --code 64992 --biz 20202=0.7 26112=0.3     (여러 사업: 업종 코드=영업이익 몫. 가장 큰 사업이 메인)
  python3 cycle_pick.py JP 7203 --main 없음 --also "환율:+:수출이 엔으로 커진다" --save picks.json   (글을 읽고 고른 것을 저장)
  python3 cycle_pick.py --self-test

--code    한국은 DART company.json의 induty_code, 미국은 SEC submissions의 sic, 홍콩·중국은 tbv.py가 알려 주는 업종 이름(ind의 industry, 예: 房地产).
--main    코드로 고른 메인이 이 회사와 다를 때(공시에서 확인한 뒤) 줄 이름으로 바꾼다. "없음"이면 보조만.
--export  달러로 파는 몫, --usd-in 달러로 사는 원료 몫(매출 대비). 차이가 0.2 이상이면 환율을 붙인다. 모르면 주지 않는다: 환율 없이 나온다.
--stages  {"재보험": {"stage": "내리막", "yoy": -12, "asof": "2026-12-10"}} 이미 정한 칸. 있으면 받지 않고 그것을 쓴다. src가 hand인 줄은 이것이 있어야 칸이 나온다.
          "<메인 줄> 공급": {"yoy": 5, "asof": "2026-12", "name": "어미돼지 수"} 와 "<메인 줄> 수요": {…} 를 넣으면 공급·수요 칸에 나온다(표에 hand로 적힌 자리).
  결과의 find에 줄이 있으면 자동으로 못 받은 숫자다. 적힌 곳(at·url·search)에서 take대로 찾아 key 이름으로 --stages에 넣고 다시 돌린다.
  python3 cycle_pick.py --check     (표에 넣은 산업의 공급·수요 칸만 받아 본다)
--save    고른 것(메인·보조)을 파일에 적는다. --picks 로 읽으면 표보다 먼저 쓴다.
결과: status  ok | 보조만 | 확인 필요(코드가 넓어 사업이 갈림: wide 가운데 공시로 골라 --main) | 표에 없음(cycles.md를 읽고 고른다)
      cyc·yoy·cycHead·cycC·four·also 는 render_list.py 의 종목 자료에 그대로 넣는다.
"""
import argparse, csv, datetime, io, json, pathlib, re, shutil, subprocess, sys, tempfile, time, zipfile
import xml.etree.ElementTree as ET
import cycle_stage as cs

ROOT = pathlib.Path(__file__).resolve().parent.parent
FX = "환율"


def table():
    return json.loads((ROOT / "references" / "cycle-map.json").read_text("utf8"))


def by_code(t, land, code):
    """앞자리가 가장 길게 맞는 줄. 홍콩·중국은 숫자 코드가 없어 업종 이름에 든 낱말로 찾는다(표의 앞줄부터)."""
    if land in ("HK", "CN"):
        return next(((k, e) for k, e in t[land].items() if any(w in str(code or "") for w in k.split("|"))), (None, None))
    code = re.sub(r"\D", "", str(code or ""))
    for n in range(len(code), 1, -1):
        if code[:n] in t[land]:
            return code[:n], t[land][code[:n]]
    return None, None


def pick(t, land, tick, code=None, biz=None, main=None, also=None, export=None, usd_in=None, dcf=False, picks=None):
    own = (picks or {}).get(f"{land}:{tick}") or (None if main or biz else t["company"].get(f"{land}:{tick}"))
    r = {"land": land, "tick": tick, "code": code, "main": None, "also": [], "notes": []}
    if biz:
        code = max(biz, key=biz.get)
        r["notes"].append(f"이익이 가장 큰 사업의 코드 {code} ({biz[code]:.0%})")
    if own:
        e, r["from"] = own, "저장된 선택"
        if own.get("dem"): r["dem_own"] = own["dem"]
        if own.get("why"): r["notes"].append(own["why"])
    elif land not in t or land not in ("KR", "US", "HK", "CN"):
        e, r["from"] = {}, "직접 고름"
        if not main: return {**r, "status": "표에 없음"}
    else:
        k, e = by_code(t, land, code)
        r["from"] = f"업종 코드 {k}" if k else "직접 고름"
        if e is None and not main: return {**r, "status": "표에 없음"}
        e = e or {}
        if e.get("note") and not main: r["notes"].append(e["note"])
        if "wide" in e and not main: return {**r, "status": "확인 필요", "wide": e["wide"]}
    m = main if main else e.get("main")
    if m == "없음": m = None
    if m and m not in t["series"]: raise SystemExit(f"표에 없는 줄: {m}. 있는 줄: {', '.join(t['series'])}")
    a = also if also is not None else e["also"] if "also" in e and (not main or main == "없음") else t["also"].get(m, []) if m else []
    a = [list(x) for x in a]
    if export is not None and land == "KR":  # 달러로 파는 몫에서 달러로 사는 몫을 뺀다
        net = export - (usd_in or 0)
        if abs(net) >= .2:
            a = [x for x in a if x[0] != FX]
            fx = [FX, "+" if net > 0 else "-", "달러로 판 돈이 원화로 커진다" if net > 0 else "달러로 사 오는 원료가 비싸진다"]
            a.insert(1 if a else 0, fx)
    if dcf and m:  # 역DCF 회사는 메인을 두지 않고 맨 앞 보조로 내린다
        a.insert(0, [m, "+", "파는 것의 값이 오른다"]); m = None
    r["main"], r["also"] = m, a[:3 if not m else 2]
    r["status"] = "ok" if m else "보조만" if r["also"] else "사이클 없음"
    return r


def get(url):
    """curl이 프록시와 인증서를 알아서 쓴다. 두 번 해 보고 안 되면 예외."""
    for i in range(3):
        p = subprocess.run(["curl", "-sfL", "-m", "40", *([] if "stlouisfed" in url else ["-A", "Mozilla/5.0"]), url], capture_output=True)
        if p.returncode == 0 and p.stdout: return p.stdout.decode("utf8", "replace")
        time.sleep(1 + i)
    raise OSError("출처 없음")


def monthly(pairs, now):
    """일별이면 월평균. 끝나지 않은 달은 뺀다."""
    d = {}
    for k, v in pairs:
        d.setdefault(k[:7], []).append(v)
    return [[k, sum(v) / len(v)] for k, v in sorted(d.items()) if k < now]


def page(url, out=None):
    """받은 것을 바이트로 돌려준다(엑셀용)."""
    p = subprocess.run(["curl", "-sfL", "-m", "60", "-A", "Mozilla/5.0", url], capture_output=True)
    if p.returncode or not p.stdout: raise OSError("출처 없음")
    return p.stdout


def xlsx(raw_bytes, sheet):
    """엑셀 한 장을 [{열 번호: 값}]으로 읽는다. 따로 설치할 것이 없게 표준 도구만 쓴다."""
    z = zipfile.ZipFile(io.BytesIO(raw_bytes)); n = {"s": "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"}["s"]
    wb, rel = ET.fromstring(z.read("xl/workbook.xml")), ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rid = next(x.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id") for x in wb.iter(n + "sheet") if x.get("name") == sheet)
    path = next(x.get("Target") for x in rel if x.get("Id") == rid).lstrip("/"); path = path if path.startswith("xl/") else "xl/" + path
    st = ["".join(q.text or "" for q in x.iter(n + "t")) for x in ET.fromstring(z.read("xl/sharedStrings.xml"))] if "xl/sharedStrings.xml" in z.namelist() else []
    out = []
    for row in ET.fromstring(z.read(path)).iter(n + "row"):
        d = {}
        for c in row.iter(n + "c"):
            v = c.find(n + "v")
            if v is None or v.text is None: continue
            k = 0
            for ch in re.match("[A-Z]+", c.get("r"))[0]: k = k * 26 + ord(ch) - 64
            d[k - 1] = st[int(v.text)] if c.get("t") == "s" else v.text
        out.append(d)
    return out


def ers(s):
    """미국 농무부 월평균 값. id = 파일/열 번호/그 열 제목에 있어야 할 말."""
    f, col, word = s["id"].split("/"); col = int(col); base = "https://www.ers.usda.gov"
    m = re.search(rf'href="(/media/\d+/{f}\.xlsx[^"]*)"', get(base + "/data-products/livestock-and-meat-domestic-data"))
    if not m: raise OSError("출처 없음")
    R = xlsx(page(base + m[1]), "Historical")
    if not any(word.lower() in str(x.get(col, "")).lower() for x in R[:5]): raise OSError("표 모양이 바뀜")
    out = []
    for x in R:
        try: d, v = int(float(x[0])), float(x[col])
        except (KeyError, ValueError): continue
        if d > 30000: out.append([str(datetime.date(1899, 12, 30) + datetime.timedelta(d))[:7], v])
    return out


def rvd(s):
    """홍콩 차향물업고가서 민간 주택 가격 지수(모든 크기)."""
    return [[f"{x[0][3:]}-{x[0][:2]}", float(x[15])] for x in csv.reader(io.StringIO(get(f"https://www.rvd.gov.hk/datagovhk/{s['id']}.csv"))) if len(x) > 15 and re.fullmatch(r"\d\d-\d{4}", x[0])]


def fdic(s):
    """미국 은행 전체의 분기 순이자마진: (이자 수입 − 이자 비용) × 4 ÷ 이자를 버는 자산 평균. FDIC 은행별 자료의 합. FDIC 발표치와 0.0몇 %p 다를 수 있다."""
    j = json.loads(get("https://banks.data.fdic.gov/api/financials?filters=REPDTE:%5B20140930%20TO%2020991231%5D&agg_by=REPDTE&agg_sum_fields=INTINC,EINTEXP,ERNAST&agg_limit=200&limit=1"))
    d = {x["data"]["REPDTE"]: (x["data"]["sum_INTINC"] - x["data"]["sum_EINTEXP"], x["data"]["sum_ERNAST"]) for x in j["data"]}; k = sorted(d)
    return [[f"{b[:4]}-Q{int(b[4:6]) // 3}", round((d[b][0] - (0 if b[4:] == "0331" else d[a][0])) * 400 / ((d[a][1] + d[b][1]) / 2), 3)] for a, b in zip(k, k[1:])]


def cn70(s):
    """중국 70개 도시 새집값 1년 전 대비 %의 단순 평균. 지난 달들은 표에 적어 둔 값(seed), 그 뒤는 통계국 발표에서 받는다."""
    base, have, got = "https://www.stats.gov.cn/english/PressRelease/", dict(s["seed"]), {}; last = max(have)
    for i in range(12):
        for u in re.findall(r'href="\./([^"]+)"[^>]*>[^<]*70 (?:Medium|Large)', get(base + ("" if not i else f"index_{i}.html"))):
            h = get(base + u); m = re.search(r"70 (?:Medium|Large)[\w\s-]*?Cities in (\w+) (20\d\d)", re.sub(r"<[^>]+>|&nbsp;", " ", h)); v = []
            if not m or m[1] not in MON: continue
            for tr in re.findall(r"<tr.*?</tr>", re.findall(r"<table.*?</table>", h, re.S)[0], re.S):
                c = [re.sub(r"\s+", " ", re.sub("<[^>]+>|&nbsp;", " ", x)).strip() for x in re.findall(r"<td.*?</td>", tr, re.S)]
                v += [float(q[2]) for q in (c[:len(c) // 2], c[len(c) // 2:]) if len(q) >= 3 and re.match("[A-Z]", q[0]) and re.fullmatch(r"\d+\.\d+", q[2])]
            if len(v) >= 60: got[f"{m[2]}-{MON[m[1]]:02d}"] = round(sum(v) / len(v) - 100, 2)
        if got and min(got) <= last: break
    if not got: raise OSError("출처 없음")
    return sorted([k, v] for k, v in {**have, **got}.items())


MORE = {"ers": ers, "rvd": rvd, "fdic": fdic, "cn70": cn70}


def fetch(t, name, now, _cache={}):
    if name in _cache: return _cache[name]
    s, y = t["series"][name], int(now[:4]) - 11
    def fred(i):
        rows = list(csv.reader(io.StringIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}&cosd={y}-01-01"))))[1:]
        return monthly([(a, float(b)) for a, b in (x[:2] for x in rows) if b not in ("", ".")], now)
    def ecos(i):  # 열쇠 없는 견본 주소는 한 번에 열 달씩만 준다
        tb, item, *cur = i.split("/"); out = []
        months = [f"{a}{b:02d}" for a in range(y, int(now[:4]) + 1) for b in range(1, 13) if f"{a}-{b:02d}" < now]
        for k in range(0, len(months), 10):
            c = months[k:k + 10]
            j = json.loads(get(f"https://ecos.bok.or.kr/api/StatisticSearch/sample/json/kr/1/10/{tb}/M/{c[0]}/{c[-1]}/{item}" + (f"/{cur[0]}" if cur else "")))
            out += [[x["TIME"][:4] + "-" + x["TIME"][4:], float(x["DATA_VALUE"])] for x in j.get("StatisticSearch", {}).get("row", []) if x["DATA_VALUE"]]
        return sorted(out)
    if s["src"] == "fred": rows = fred(s["id"])
    elif s["src"] == "ecos": rows = ecos(s["id"])
    elif s["src"] == "ratio":
        a, b = (dict(ecos(x.split(":", 1)[1])) for x in s["of"]); rows = [[k, a[k] / b[k] * 100] for k in sorted(a) if b.get(k)]
    elif s["src"] == "roni":
        sea = {n: i + 1 for i, n in enumerate("DJF JFM FMA MAM AMJ MJJ JJA JAS ASO SON OND NDJ".split())}
        rows = [[f"{p[1]}-{sea[p[0]]:02d}", float(p[2])] for p in (l.split() for l in get("https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt").splitlines()) if len(p) == 3 and p[0] in sea]
        rows = [r for r in rows if int(r[0][:4]) >= y]
    elif s["src"] in MORE: rows = [x for x in MORE[s["src"]](s) if x[0] >= str(y) and ("Q" in x[0] or x[0] < now)]
    else: raise OSError("값 넣기 전")
    if len(rows) < 24: raise OSError("출처 없음")
    _cache[name] = rows
    return rows


def blend(series):
    """원료 여럿을 같은 무게로 섞는다(첫 달 = 100)."""
    ks = sorted(set.intersection(*(set(dict(s)) for s in series))); d = [dict(s) for s in series]
    return [[k, sum(x[k] / x[ks[0]] for x in d) / len(d) * 100] for k in ks]


def stage(t, name, now, given, off):
    """[줄 이름, 칸, 1년 전 대비 %, 달, 자료]"""
    names = name if isinstance(name, list) else [name]
    label = " + ".join(re.sub(r" (수출값|수입값|국내값)$", "", t["series"][n]["name"]) for n in names) + (" 값" if len(names) > 1 else "")
    if len(names) == 1:
        label = t["series"][name if isinstance(name, str) else names[0]]["name"]
        g = given.get(names[0])
        if g: return label, g.get("stage"), g.get("yoy"), g.get("asof", ""), None
    if off: return label, None, None, "", None
    try:
        rows = [fetch(t, n, now) for n in names]
    except (OSError, KeyError, ValueError, IndexError) as e:
        return label, str(e) if isinstance(e, OSError) else "못 받음", None, "", None
    rows = rows[0] if len(rows) == 1 else blend(rows)
    o = t["series"][names[0]].get("mode", "").split() if len(names) == 1 else []
    mode = "points" if "points" in o else "rate" if "rate" in o else "ratio"
    s = cs.run(rows, yoy="yoy" in o, mode=mode, invert="invert" in o)
    return label, s["stage"], s["yoy"] if mode in ("ratio", "rate") else None, s["asof"], rows


def raw(t, ref, now):
    """'fred:XX' 나 'ecos:표/항목/구분' 하나를 받는다."""
    src, i = ref.split(":", 1); t["series"].setdefault(ref, {"name": ref, "src": src, "id": i})
    return fetch(t, ref, now)


EU = "BE BG CZ DK DE EE IE GR ES FR HR IT CY LV LT LU HU MT NL AT PL PT RO SI SK FI SE".split()


def china(now, title="Industrial Production Operation in", _c={}):
    """중국 국가통계국 월간 발표(처음 값은 '이달의 공업 생산') 표: {품목이나 업종: 1년 전 대비 %}. 표가 이미 전년비를 낸다."""
    if title in _c: return _c[title]
    base = "https://www.stats.gov.cn/english/PressRelease/"
    m = re.search(r'href="\./([^"]+)"[^>]*>[^<]*' + title + r' ([^<]*)', get(base))
    if not m: raise OSError("출처 없음")
    d = {}
    for tr in re.findall(r"<tr.*?</tr>", get(base + m[1]), re.S):
        c = [re.sub(r"\s+", " ", re.sub("<[^>]+>|&nbsp;", " ", x)).strip() for x in re.findall(r"<td.*?</td>", tr, re.S)]
        if len(c) >= 3 and re.fullmatch(r"-?\d+(\.\d+)?", c[2]): d.setdefault(re.sub(r"^Of which: | \(.*$", "", c[0]), float(c[2]))
    _c[title] = d, m[2].strip()
    return _c[title]


def made(t, w, land, now):
    """그 나라가 1년 전보다 몇 % 더 만들었나. (%, 달). 공개 자료가 없는 나라는 None."""
    if land == "CN":
        d, at = china(now); return (d[w["CN"]], at) if w.get("CN") in d else None
    if land == "KR": ref = f"ecos:901Y032/{w['KR']}/1"
    elif land == "US": ref = f"fred:{w['US']}"
    elif land in EU:
        j = json.loads(get(f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_inpr_m?geo={land}&nace_r2={w['EU']}&s_adj=CA&unit=I21&indic_bt=PRD&lastTimePeriod=16&format=JSON"))
        ix = {i: k for k, i in j["dimension"]["time"]["category"]["index"].items()}; rows = sorted([ix[int(i)], v] for i, v in j["value"].items())
        return year(rows)
    else: return None
    return year(raw(t, ref, now))


def raw(t, ref, now):
    """'fred:XX' 나 'ecos:표/항목/구분' 하나를 받는다."""
    src, i = ref.split(":", 1); t["series"].setdefault(ref, {"name": ref, "src": src, "id": i})
    return fetch(t, ref, now)


def year(rows):
    d = dict(rows); e = rows[-1][0]; b = d.get(f"{int(e[:4]) - 1}{e[4:]}")
    return ((rows[-1][1] / b - 1) * 100, e) if b else None


def lands(t, main, own):
    """자기 나라 + 많이 파는 나라 1·2등."""
    w = t["world"].get(main)
    if not w: return []
    sh = dict(map(tuple, w["rank"]))
    return [(own, sh.get(own, 0))] + [(a, b) for a, b in w["rank"] if a != own][:2]


MON = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}

def ym(at):
    a = str(at).split(); return f"{a[1]}-{MON[a[0]]:02d}" if len(a) == 2 and a[0] in MON else at


def capex(j):
    """Yahoo 분기 설비투자 → (1년 전 같은 분기 대비 %, 분기 끝 달). 같은 분기가 없으면 ValueError."""
    v = {x["asOfDate"][:7]: abs(x["reportedValue"]["raw"]) for q in j["timeseries"]["result"] for x in q.get("quarterlyCapitalExpenditure", []) if x}
    k = max(v); b = v.get(f"{int(k[:4]) - 1}{k[4:]}")
    if not b: raise ValueError("1년 전 분기 없음")
    return (v[k] / b - 1) * 100, k


def layers(txt):
    """미국 농무부 Chickens and Eggs 글 → (먹는 계란을 낳는 닭의 1년 전 대비 %, 달). 표의 마지막 'Layers on <달> 1' 묶음을 읽는다."""
    m = list(re.finditer(r"Layers on (\w+) 1 .*?\n.*?Total layers.*?\n\s*Table egg type[ .]*1,000:\s*([\d,]+)\s+([\d,]+)", txt))[-1]
    a, b = (float(x.replace(",", "")) for x in m.groups()[1:])
    y = int(re.search(r"Total layers in the United States on \w+ 1, (\d{4})", txt)[1])
    return (b / a - 1) * 100, f"{y}-{MON[m[1]]:02d}"


def hk_supply():
    """홍콩 주택국 분기 PDF: 앞으로 3~4년 새 집. (1년 전 대비 %, 분기 끝 달). pdftotext나 pypdf 가운데 있는 것을 쓴다."""
    base = "https://www.hb.gov.hk/eng/publications/housing/private/pshpm/"
    at = max(re.findall(r"stat(\d{6})\.pdf", get(base + "index.html")))
    def units(k):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "a.pdf"
            if subprocess.run(["curl", "-sfL", "-m", "60", "-A", "Mozilla/5.0", "-o", str(f), f"{base}stat{k}.pdf"]).returncode: raise OSError("출처 없음")
            if shutil.which("pdftotext"): x = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True).stdout
            else:
                try: import pypdf
                except ImportError: raise OSError("PDF를 읽을 도구 없음")
                x = "\n".join(p.extract_text() for p in pypdf.PdfReader(str(f)).pages[:3])
        m = re.search(r"that may be\s+([\d,]+)\s+units", x) or re.search(r"Out of ([\d,]+) units", x)
        if not m: raise ValueError("표 모양이 바뀜")
        return float(m[1].replace(",", ""))
    return (units(at) / units(f"{int(at[:4]) - 1}{at[4:]}") - 1) * 100, f"{at[:4]}-{at[4:]}"


def one(t, name, ref, now):
    """[이름, 1년 전 대비 %, 달, 덧말]. 앞머리마다 받는 곳이 다르다(cycle-map.json의 '_'). hand = 자동으로 못 받아 찾아서 --stages로 넣는 자리."""
    if ref == "hand": return [name, None, "", "자료 없음"]
    try:
        if ref.startswith("cn:"):
            d, at = china(now); return [name, d[ref[3:]], ym(at), ""]
        if ref.startswith("lv:"):
            k, v = raw(t, ref[3:], now)[-1]; return [name, None, k, f"{v:+.1f}"]
        src, _, i = ref.partition(":")
        if src == "cnre":
            d, at = china(now, "Investment in Real Estate Development from January to"); return [name, d[i], ym(at), ""]
        if src == "hk": return [name, *hk_supply(), ""]
        if src == "capex": return [name, *capex(json.loads(get(f"https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{i}?symbol={i}&type=quarterlyCapitalExpenditure&period1=1500000000&period2={int(time.time())}"))), ""]
        if src == "usda":
            base = "https://esmis.nal.usda.gov"; k = max(re.findall(r"/sites/default/release-files/\d+/ckeg(\d\d)(\d\d)\.txt", h := get(base + "/publication/chickens-and-eggs")), key=lambda x: x[::-1])
            return [name, *layers(get(base + re.search(rf"/sites/default/release-files/\d+/ckeg{k[0]}{k[1]}\.txt", h)[0])), ""]
        if src == "diff":
            a, b = (dict(raw(t, "fred:" + x, now)) for x in i.split("-")); v = year([[k, a[k] - b[k]] for k in sorted(a) if k in b])
        else: v = year(raw(t, ref, now))
        return [name, v[0], v[1], ""] if v else [name, None, "", "자료 없음"]
    except (OSError, KeyError, ValueError, IndexError, TypeError, AttributeError): return [name, None, "", "못 받음"]


def boxes(t, r, now, given, off):
    """공급 칸과 수요 칸: {"sup": [[이름, 1년 전 대비 %, 달, 덧말]], "dem": [...]}. 칸과 매수선은 바꾸지 않는다.
    나라마다 따로 적고 평균 내지 않는다(한 나라가 늘고 다른 나라가 줄면 평균은 0이 되어 둘 다 가려진다).
    표(four)에 정한 숫자가 있으면 그것, 없으면 공급은 자기 나라와 많이 파는 나라 1·2등이 만든 양 + 자기 나라의 재고와 공장.
    재고가 는 뒤 여섯 달에서 1년 사이 값이 내린 업종이 더 많았지만(한국 13개 중 9~10개) 힘은 약하고 반대인 업종도 있다."""
    m, own, f = r["main"], r["land"], t["four"].get(r["main"]) or {}
    want, out, see = {"sup": f.get("sup") or [], "dem": r.get("dem_own") or f.get("dem") or []}, {}, (t["supply"].get(r["main"]) or {}).get("see")
    for key, word in (("sup", "공급"), ("dem", "수요")):
        g = given.get(f"{m} {word}") or {}
        if g.get("yoy") is not None or g.get("text"):
            name = g.get("name") or next((n for n, x in want[key] if x == "hand"), see if key == "sup" and see else word)
            out[key] = [[name, g.get("yoy"), g.get("asof", ""), g.get("text", "")]] + ([] if off else [one(t, n, x, now) for n, x in want[key] if x != "hand"])
        else: out[key] = [one(t, n, x, now) for n, x in want[key] if x == "hand" or not off]
    if want["sup"] or given.get(f"{m} 공급"): return out
    if not off:
        for c, _sh in lands(t, m, own):
            nm = t["land_name"].get(c, c) + " 생산"
            try: v = made(t, t["world"][m], c, now)
            except (OSError, KeyError, ValueError): out["sup"].append([nm, None, "", "못 받음"]); continue
            out["sup"].append([nm, v[0], ym(v[1]), ""] if v else [nm, None, "", "자료 없음"])
        for kind, nm in (("inv", "재고"), ("cap", "공장(생산능력)")):
            if own not in t["stock"]: break
            mp, c = t["stock"][own][kind], re.sub(r"\D", "", str(r.get("code") or ""))
            k = next((c[:n] for n in range(len(c), 1, -1) if c[:n] in mp), None)
            if not k: continue
            nm = {"15": "새집 재고(몇 달 치)", "42": "대형 트럭 판매", "60": "은행 대출"}.get(k, "재고(매출 몇 달 치)" if kind == "inv" else nm) if own == "US" else nm
            x = one(t, f"{t['land_name'].get(own, own)} {nm}", mp[k], now)
            if x[1] is not None: out["sup"].append(x)
    return out


def card(t, r, now, given=None, off=False):
    """고른 것 → render_list.py 종목 자료 조각."""
    given = given or {}
    r["cycLines"] = []
    if r["main"]:
        lb, st, yoy, at, rows = stage(t, r["main"], now, given, off)
        r.update(cyc=st, yoy=yoy, cycHead=f"{lb} · {at}" if at else lb, test=bool(t["series"][r["main"]].get("test")))
        if rows: r["cycC"] = {"label": lb, "rows": rows[-120:]}
    out = []
    for n, sign, why in r["also"]:
        lb, st, yoy, at, rows = stage(t, n, now, given, off)
        up = yoy
        if up is None and rows and not isinstance(n, list):  # 0을 오가는 숫자는 %가 없다. 1년 전보다 올랐나만 본다
            d = dict(rows); k = rows[-1][0]; b = d.get(f"{int(k[:4]) - 1}{k[4:]}")
            up = None if b is None else (99 if rows[-1][1] > b else -99)
            if up is not None and "invert" in t["series"][n].get("mode", ""): up = -up
        w = None if up is None else "변화 없음" if abs(up) <= 3 else "좋음" if (up > 0) == (sign == "+") else "나쁨"
        out.append([lb, st or "칸 없음", w or "확인 불가", f"오르면 {why}. 지금은 1년 전보다 내렸다" if up is not None and up < -3 else why, at, yoy])
    r["alsoPick"], r["also"] = r["also"], out
    if r["main"]:  # 네 칸: 가격(메인) · 공급 · 수요 · 그 외 하나. 수요 쪽 보조는 수요 칸으로 옮긴다
        b = boxes(t, r, now, given, off)
        dem = [x for x, p in zip(out, r["alsoPick"]) if p[1] == "+" and isinstance(p[0], str) and p[0] in t["demand"]]
        if not b["dem"]: b["dem"] = [[x[0], x[5], x[4], "" if x[5] is not None else x[1] if x[1] != "칸 없음" else "자료 없음"] for x in dem]
        r["also"], r["four"] = [x for x in out if x not in dem][:1], b
        r["find"] = [{"name": n, "key": f"{r['main']} {w}", **t["find"][n]} for k, w in (("sup", "공급"), ("dem", "수요")) for n, x in (t["four"].get(r["main"]) or {}).get(k, []) if x == "hand" and not any(z[0] == n and (z[1] is not None or z[3] != "자료 없음") for z in b[k])]
    # 메인과 보조 가운데 자동으로 못 받는 줄: 볼 곳은 cycles.md 표에 있다. 찾아서 {"stage","yoy","asof"}로 넣는다
    r["find"] = [{"name": t["series"][n]["name"], "key": n, "at": f"references/cycles.md 표의 '{n}' 줄에 적힌 곳", "url": "", "take": "최신값의 1년 전 대비 %와 날짜. 칸은 cycle_stage.py로 정한다"}
                 for n in dict.fromkeys(x for x in [r["main"], *(p[0] for p in r["alsoPick"])] if isinstance(x, str)) if t["series"].get(n, {}).get("src") == "hand" and n not in given] + r.get("find", [])
    return r


def self_test():
    t = table(); S = t["series"]
    for land in ("KR", "US"):
        for k, e in t[land].items():
            assert k.isdigit() and ("main" in e or "wide" in e), k
            for x in [e.get("main")] + e.get("wide", []): assert x is None or x in S, (k, x)
            if e.get("main"): assert e["main"] in t["also"] or "also" in e, e["main"]
    for l in list(t["also"].values()) + [e.get("also", []) for q in ("KR", "US", "HK", "CN", "company") for e in filter(None, t[q].values())]:
        for n, sign, why in l:
            assert sign in "+-" and why and all(x in S for x in (n if isinstance(n, list) else [n])), n
    P = lambda *a, **k: pick(t, *a, **k)
    assert P("KR", "1", "24121")["main"] == "열연" and P("KR", "1", "241")["main"] == "열연"
    assert P("KR", "1", "262")["status"] == "확인 필요" and P("KR", "1", "99")["status"] == "표에 없음" and P("JP", "1", "1")["status"] == "표에 없음"
    assert P("KR", "1", "47122")["status"] == "보조만"
    assert P("US", "CNX", "1311")["main"] == "가스" and P("US", "XX", "1311")["main"] == "원유" and P("US", "HCI", "6331")["main"] is None
    assert P("KR", "1", "64992", biz={"20201": .2, "2211": .8})["main"] == "타이어"
    a = P("KR", "1", "205", export=.6, usd_in=.3)["also"]; assert a[0][0] == "합성수지원료" and a[1][:2] == [FX, "+"]
    assert P("KR", "1", "205", export=.4, usd_in=.3)["also"][-1][0] != FX and P("KR", "1", "205", export=0, usd_in=.3)["also"][1][1] == "-"
    d = P("KR", "1", "205", dcf=True); assert d["main"] is None and d["also"][0][0] == "화학섬유"
    assert P("JP", "7", main="없음", also=[[FX, "+", "x"]])["status"] == "보조만"
    assert P("JP", "7", picks={"JP:7": {"main": None, "also": [[FX, "+", "x"]]}})["also"][0][0] == FX
    c = card(t, P("US", "HCI", "6331"), "2026-12", {"재보험": {"stage": "내리막", "yoy": -12, "asof": "2026-12"}}, True)
    assert c["also"][0][1:3] == ["내리막", "좋음"] and c["also"][1][1] == "칸 없음"
    for land in ("HK", "CN"):
        for e in filter(None, t[land].values()):
            for x in [e.get("main")] + e.get("wide", []): assert x is None or x in S, x
    assert P("CN", "600048", "房地产-房地产开发")["main"] == "부동산(중국)" and P("HK", "9999", "地产")["status"] == "확인 필요" and P("HK", "0016", "地产")["main"] == "부동산(홍콩)" and P("HK", "2714", "养殖")["main"] == "돼지(중국)"
    assert P("HK", "1", "食品饮料")["status"] == "보조만" and P("HK", "1", "航天")["status"] == P("HK", "1", "非银金融-保险")["status"] == "표에 없음"
    assert all(k in S for k in t["supply"])
    z = lambda m, g: boxes(t, {"main": m, "land": "KR", "code": "241"}, "2026-12", g, True)
    assert z("해운", {"해운 공급": {"yoy": 9, "asof": "2026-12"}})["sup"] == [[t["supply"]["해운"]["see"], 9, "2026-12", ""]] and z("해운", {})["sup"] == [] and z("타이어", {}) == {"sup": [], "dem": []}
    assert z("재보험", {"재보험 수요": {"yoy": 5}})["dem"][0][:2] == ["재보험을 사려는 양", 5] and z("주택(미국)", {}) == {"sup": [], "dem": []} and ym("November 2026") == "2026-11"
    for k, f in t["four"].items():
        assert k in S and f["land"] and all(x == "hand" or x.split(":")[0] in ("fred", "ecos", "cn", "lv", "cnre", "hk", "usda", "capex", "diff") for q2 in ("sup", "dem") for _n, x in f.get(q2, [])), k
        assert all(n in t["find"] for q2 in ("sup", "dem") for n, x in f.get(q2, []) if x == "hand"), k
    assert all(k in S for k in t["demand"]) and all(v["src"] in ("fred", "ecos", "ratio", "roni", "hand", *MORE) for v in S.values())
    z = io.BytesIO(); w = zipfile.ZipFile(z, "w"); X = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    w.writestr("xl/workbook.xml", f'<workbook {X} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="H" r:id="a"/></sheets></workbook>')
    w.writestr("xl/_rels/workbook.xml.rels", '<R><x Id="a" Target="worksheets/s.xml"/></R>'); w.writestr("xl/sharedStrings.xml", f"<sst {X}><si><t>New York</t></si></sst>")
    w.writestr("xl/worksheets/s.xml", f'<worksheet {X}><sheetData><row><c r="AC1" t="s"><v>0</v></c></row><row><c r="A2"><v>46327</v></c><c r="AC2"><v>1.5</v></c></row></sheetData></worksheet>'); w.close()
    assert xlsx(z.getvalue(), "H") == [{28: "New York"}, {0: "46327", 28: "1.5"}]
    j = lambda *v: {"timeseries": {"result": [{"quarterlyCapitalExpenditure": [{"asOfDate": d, "reportedValue": {"raw": x}} for d, x in v]}]}}
    assert capex(j(("2025-09-30", -10), ("2026-06-30", -9), ("2026-09-30", -15))) == (50.0, "2026-09")
    e = "Total layers in the United States on December 1, 2026 totaled\nLayers on November 1    :\n  Total layers ....1,000:  9  9\n    Table egg type ....1,000:  100  107  107\nLayers on December 1    :\n  Total layers ....1,000:  9  9\n    Table egg type ....1,000:  200  210  105\n"
    assert round(layers(e)[0], 6) == 5 and layers(e)[1] == "2026-12"
    a = card(t, P("HK", "2714", "农林牧渔-畜牧业-养殖"), "2026-12", {}, True)
    assert [x["key"] for x in a["find"]][0] == "돼지(중국)" and a["find"][-1]["key"] == "돼지(중국) 공급" and all(x["key"] != "돼지(중국) 공급" for x in card(t, P("HK", "2714", "农林牧渔-畜牧业-养殖"), "2026-12", {"돼지(중국) 공급": {"yoy": -10.7}}, True)["find"])
    a = card(t, P("HK", "0688", "地产"), "2026-12", {"부동산(중국)": {"stage": "골짜기 근처", "yoy": -2.5, "asof": "2026-11"}, "내수(중국)": {"stage": "골짜기 근처", "yoy": 0.5}}, True)
    assert a["four"]["sup"] == [] and len(a["also"]) == 1 and a["also"][0][0] == S["달러"]["name"] and a["cycLines"] == []
    assert card(t, P("KR", "120110"), "2026-12", {}, True)["dem_own"][0][0] == "한국 자동차 생산"
    assert lands(t, "열연", "KR") == [("KR", 9), ("CN", 30), ("JP", 14)] and lands(t, "메모리", "US")[1:] == [("KR", 28), ("CN", 27)] and lands(t, "금", "US") == []
    assert all(k in S for k in t["world"]) and year([["2025-01", 100], ["2026-01", 105]])[1] == "2026-01"
    assert monthly([("2026-11-01", 1), ("2026-11-02", 3), ("2026-12-01", 9)], "2026-12") == [["2026-11", 2]]
    print("all tests pass")


def check():
    """표(four)에 넣은 산업의 공급·수요 칸을 받아 찍는다. 추적 예약이 날마다 돌려 빈칸과 갑자기 튄 값을 본다."""
    t, now = table(), time.strftime("%Y-%m"); out = {}
    for m, f in t["four"].items():
        b = boxes(t, {"main": m, "land": f["land"], "code": f.get("code")}, now, {}, False)
        out[m] = {k: [[n, None if v is None else round(v, 1), a, x] for n, v, a, x in rows] for k, rows in b.items()}
        lb, st, yo, at, _r = stage(t, m, now, {}, False)
        out[m] = {"price": [[lb, yo, at, "찾아 넣는 값" if t["series"][m].get("src") == "hand" else st]], **out[m]}
    print(json.dumps(out, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("land", nargs="?"); ap.add_argument("tick", nargs="?"); ap.add_argument("--code"); ap.add_argument("--biz", nargs="+")
    ap.add_argument("--main"); ap.add_argument("--also", nargs="*"); ap.add_argument("--export", type=float); ap.add_argument("--usd-in", type=float)
    for f in ("--stages", "--picks", "--save", "--out"): ap.add_argument(f)
    for f in ("--dcf", "--no-fetch", "--self-test", "--check"): ap.add_argument(f, action="store_true")
    o = ap.parse_args()
    if o.self_test: return self_test()
    if o.check: return check()
    if not (o.land and o.tick): ap.error("나라와 종목이 있어야 한다")
    load = lambda p: json.loads(pathlib.Path(p).read_text("utf8")) if p and pathlib.Path(p).exists() else {}
    t, now = table(), time.strftime("%Y-%m")
    also = None if o.also is None else [x.split(":", 2) for x in o.also]
    for x in also or []:
        if len(x) != 3 or x[0] not in t["series"] or x[1] not in ("+", "-"): ap.error(f"--also 는 줄:+또는-:이유. 표에 있는 줄만: {':'.join(x)}")
    r = pick(t, o.land.upper(), o.tick.upper(), o.code, {k: float(v) for k, v in (x.split("=") for x in o.biz)} if o.biz else None, o.main, also, o.export, o.usd_in, o.dcf, load(o.picks))
    if o.save and r["status"] in ("ok", "보조만", "사이클 없음"):
        p = load(o.save); p[f"{r['land']}:{r['tick']}"] = {"main": r["main"], "also": r["also"], "why": "직접 고름 " + time.strftime("%Y-%m-%d")}
        pathlib.Path(o.save).write_text(json.dumps(p, ensure_ascii=False, indent=1), "utf8")
    if r["status"] in ("ok", "보조만"): r = card(t, r, now, load(o.stages), o.no_fetch)
    s = json.dumps(r, ensure_ascii=False)
    if o.out: pathlib.Path(o.out).write_text(s, "utf8")
    r.pop("cycC", None); print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
