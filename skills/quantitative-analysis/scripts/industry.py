#!/usr/bin/env python3
"""회사가 어느 업종인지, 같은 나라의 같은 업종 회사는 어디인지, 업종 값은 얼마인지 보여 준다.
  python3 industry.py KO                       종목코드 또는 영어 회사 이름
  python3 industry.py 005930.KS --data data/   미국 밖은 시장까지(.KS 코스피 .KQ 코스닥 .HK 홍콩 .SZ 선전 .SS 상하이 .T 도쿄)
  python3 industry.py KO --industry "Beverage (Soft)"    업종을 바꿔서 볼 때
  python3 industry.py --self-test
자료: 뉴욕대 다모다란 교수가 해마다 1월에 새로 내는 업종 표. 회사 목록 파일이 커서(약 22MB) --data에 한 번 받아 두고 다시 쓴다. xlrd가 필요하다(pip install xlrd).
업종 값은 미국 회사 숫자다. 업종 이름의 한국어는 references/industries.md에 있다."""
import argparse, html, json, os, re, sys, urllib.request

BASE = "https://pages.stern.nyu.edu/~adamodar/"
PAGES = {"ret": ("roc.html", "Lease Adjusted after-tax ROIC"), "rev_g5": ("histgr.html", "CAGR in Revenues- Last 5 years"), "borrow": ("dbtfund.html", "Book Debt to Capital"), "cover": ("dbtfund.html", "Interest Coverage Ratio")}

EXCHANGE = {"KS": ("KOSE",), "KQ": ("KOSDAQ",), "SZ": ("SZSE",), "SS": ("SHSE",), "HK": ("SEHK",), "T": ("TSE",), "TW": ("TWSE",), "TWO": ("TPEX",), "L": ("LSE",), "DE": ("XTRA", "DB"), "PA": ("ENXTPA",), "AS": ("ENXTAM",), "SW": ("SWX",), "TO": ("TSX",), "AX": ("ASX",), "NS": ("NSEI",), "BO": ("BSE",), "SI": ("SGX",)}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
        return r.read()


def clean(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", x)).replace("\ufffd", " ")).strip()


def table(page):
    return [c for c in ([clean(x) for x in re.findall(r"<t[dh].*?</t[dh]>", r, re.S | re.I)] for r in re.findall(r"<tr.*?</tr>", page, re.S | re.I)) if len(c) > 3]


def value(rows, col, industry):
    """업종 줄의 값. 머리줄에서 열 이름을 찾는다. 못 찾으면 None."""
    norm = lambda s: re.sub(r"[^a-z0-9&]", "", s.lower())
    head = next((r for r in rows if norm(r[0]).startswith("industryname")), None)
    row = next((r for r in rows if norm(r[0]) == norm(industry)), None)
    k = next((i for i, h in enumerate(head or []) if norm(h) == norm(col)), None)
    if row is None or k is None or k >= len(row):
        return None
    m = re.fullmatch(r"(-?[\d.,]+)(%?)", row[k])
    return round(float(m[1].replace(",", "")) / (100 if m[2] else 1), 4) if m else None


def find(rows, q):
    """종목코드가 정확히 맞는 회사, 없으면 이름이 q로 시작하는 회사, 그것도 없으면 이름에 q가 든 회사."""
    q, _, market = q.strip().upper().partition(".")
    if market in EXCHANGE:   # 005930.KS처럼 시장까지 적으면 그 시장에서만 찾는다
        q = q.lstrip("0") if market == "HK" else q
        want = {f"{e}:{'A' if market in ('KS', 'KQ') else ''}{q}" for e in EXCHANGE[market]}
        return [r for r in rows if r["ticker"].upper() in want]
    code = [r for r in rows if r["ticker"].split(":")[-1].upper() == ("A" + q if len(q) == 6 and q[0].isdigit() and r["ticker"].startswith("KO") else q)]
    code = [r for r in code if r["ticker"].startswith(("NYSE", "Nasdaq"))] or code   # 영문 코드가 겹치면 미국 회사
    name = lambda r: r["name"].upper().removeprefix("THE ")
    return code or [r for r in rows if name(r).startswith(q)] or [r for r in rows if q in name(r)]


def companies(folder):
    try:
        import xlrd
    except ImportError:
        sys.exit("xlrd가 필요하다: pip install xlrd. 설치할 수 없으면 references/industries.md에서 업종을 고른다")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "indname.xls")
    if not os.path.exists(path):
        data = get(BASE + "pc/datasets/indname.xls")
        open(path, "wb").write(data)
    s = xlrd.open_workbook(path).sheet_by_index(0)
    head = [str(x).strip() for x in s.row_values(0)]
    at = {k: head.index(n) for k, n in (("name", "Company Name"), ("ticker", "Exchange:Ticker"), ("industry", "Industry Group"), ("country", "Country"))}
    return [{k: str(s.cell_value(i, j)).strip() for k, j in at.items()} for i in range(1, s.nrows)]


def self_test():
    rows = [dict(name="The Coca-Cola Company (NYSE:KO)", ticker="NYSE:KO"), dict(name="Kolon (KOSE:A000001)", ticker="KOSE:A000001"), dict(name="Akora (ASX:AKO)", ticker="ASX:AKO"), dict(name="Other (WSE:KO)", ticker="WSE:KO")]
    assert [r["ticker"] for r in find(rows, "ko")] == ["NYSE:KO"] and find(rows, "000001.KS")[0]["ticker"] == "KOSE:A000001"
    assert find(rows, "Coca-Cola")[0]["ticker"] == "NYSE:KO" and find(rows, "zzz") == [] and find(rows, "000001.SZ") == []
    t = table("<tr><td>Industry  Name</td><td>n</td><td>A B</td><td>C</td></tr><tr><td>Rubber&amp; Tires</td><td>3</td><td>-3.5%</td><td>NA</td></tr>")
    assert value(t, "A B", "Rubber & Tires") == -.035 and value(t, "C", "Rubber& Tires") is None and value(t, "A B", "x") is None
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("company", nargs="?"); p.add_argument("--data", default="data"); p.add_argument("--industry"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        self_test(); sys.exit()
    if not a.company:
        p.error("회사 종목코드나 영어 이름이 필요하다")
    rows = companies(a.data)
    hit = find(rows, a.company)
    if len({r["name"] for r in hit}) != 1:
        print(json.dumps({"찾음": len(hit), "후보": [[r["name"], r["industry"]] for r in hit[:15]], "다음": "종목코드로 다시 찾거나 references/industries.md에서 업종을 고른다"}, ensure_ascii=False, indent=1)); sys.exit(1)
    me, ind = hit[0], a.industry or hit[0]["industry"]
    peers = sorted({r["name"] for r in rows if r["industry"] == ind and r["country"] == me["country"] and r["name"] != me["name"]})
    out, date, seen = {}, None, {}
    for k, (page, col) in PAGES.items():
        try:
            s = seen[page] = seen.get(page) or get(BASE + "New_Home_Page/datafile/" + page).decode("latin-1")
            out[k] = value(table(s), col, ind)
            date = date or next(iter(re.findall(r"(?:January|Jan)\s+(20\d\d)", s)), None)
        except OSError:
            out[k] = None
    print(json.dumps({"회사": me["name"], "파일의 업종": me["industry"], "쓴 업종": ind, "나라": me["country"], "업종 값(미국 회사)": out, "업종 표 기준": date and f"{date}년 1월", "같은 나라 같은 업종": len(peers), "목록": peers[:80]}, ensure_ascii=False, indent=1))
