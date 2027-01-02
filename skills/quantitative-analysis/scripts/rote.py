#!/usr/bin/env python3
"""순유형자산 수익률(ROTE). P/TBV로 보는 회사에만 쓴다.
  DART_KEY=… python3 rote.py KR 105560 --out rote.json --peers 055550,086790     공시에서 읽어 계산까지 한다. 은행·보험·증권도 된다
  python3 rote.py US WFC --out rote.json                (KR·US·HK·CN. 금융사가 아니면 figures.py가 같은 값을 이미 낸다)
  python3 rote.py rote_in.json --out rote.json          그 밖의 나라는 사람이 숫자를 넣는다
  python3 rote.py --self-test

rote_in.json: 오래된 해부터 [{"fy":2015,"ni":383,"equity":1239,"intangibles":41}, ...]
  ni 지배주주 순이익, equity 연말 지배주주 자본, intangibles 영업권+무형자산(은행은 신종자본증권도 더한다). 단위는 모두 같게.
  첫 해는 다음 해의 평균을 내는 데만 쓴다. 10년을 재려면 11개 연말이 필요하다.
  최근 12개월은 끝에 {"ttm":true,"end":"2026-09-30","ni":1047,"equity":3435,"intangibles":41,"equity0":3967,"intangibles0":41}.
  equity0, intangibles0은 1년 전 같은 분기 말 값이다. 사업보고서가 가장 최신이면 이 줄을 뺀다.
자동으로 읽을 때는 tbv.py와 같은 규칙으로 영업권·무형자산·신종자본증권(미국은 우선주)을 뺀다. 순이익은 지배주주 몫이고 미국은 우선주 배당을 뺀 값이다. 한국 은행의 신종자본증권 이자는 순이익에서 안 빠져 있어 조금 높게 나온다.
--peers를 주면 경쟁사도 같은 방법으로 재서 industry(ret 최근, ret_mid 10년 가운데 값)를 함께 낸다. 두 곳이 안 되면 내지 않는다. 지금 배수는 사람이 넣는다.
ROTE = 순이익 ÷ (연초와 연말 순유형자산의 평균). 순유형자산 = 자본 − 영업권 − 무형자산.
mid는 최근 10년의 가운데 값이다. 5년이 안 되면 null. 지금 가격에 사면 몇 %인지는 카드와 보고서가 lines.json의 지금 배수로 나눠 보여 준다.
이 숫자로 매수선을 긋거나 싸다·비싸다를 판정하지 않는다."""
import argparse, json, statistics as st, sys


def analyze(rows):
    tb = lambda x, k="": x["equity" + k] - (x.get("intangibles" + k) or 0)
    yr = {x["fy"]: x for x in rows if not x.get("ttm")}
    out, notes = [], []
    for y in sorted(yr):
        if y - 1 not in yr or yr[y].get("ni") is None:
            continue
        a, b = tb(yr[y - 1]), tb(yr[y])
        if a <= 0 or b <= 0:
            notes.append(f"{y}년은 순유형자산이 0 이하라 뺌")
            continue
        out.append([y, yr[y]["ni"] / ((a + b) / 2)])
    out = out[-10:]
    last, asof = (out[-1][1], str(out[-1][0])) if out else (None, None)
    for x in rows:
        if x.get("ttm"):
            a, b = tb(x, "0"), tb(x)
            if a > 0 and b > 0:
                last, asof = x["ni"] / ((a + b) / 2), x["end"]
            else:
                last = asof = None
                notes.append("최근 순유형자산이 0 이하라 최근 1년 값을 낼 수 없음")
    if last is None:
        return {"error": "순유형자산 수익률을 계산할 자료가 모자람", "notes": notes}
    if len(out) < 5:
        notes.append("기록이 5년 미만이라 가운데 값을 내지 않음")
    return {"rows": out, "years": len(out), "mid": st.median(v for _y, v in out) if len(out) >= 5 else None, "last": last, "asof": asof, "notes": notes}


def fetch(land, tick, cache):
    import figures as fg, runway as rw
    land = land.upper()
    if land not in fg.FIN: return dict(error="한국·미국·홍콩·중국 본토만 자동으로 읽는다")
    D, _fl = rw.load(land, tick, cache); A = D["annual"]
    q = D["quarters"][-1] if D["quarters"] and D["quarters"][-1]["end"] > A[-1]["end"] else None
    p = next((x for x in D["quarters"] if q and 355 <= (fg.day(q["end"]) - fg.day(x["end"])).days <= 375), None)
    o = analyze([x for x in fg.rote_rows(D, q, p) if x.get("equity") is not None])
    if land == "KR" and not o.get("error") and o["years"] < 10: o = longer(o, tick, cache, rw)
    return dict(o, name=D.get("name") or tick, land=land, tick=tick)


def longer(o, tick, cache, rw):
    """은행은 공시 자료가 2021년쯤부터다. 그 전은 배당 공시의 주당순이익과 옛 사업보고서 본문의 주당 순유형자산으로 이어 붙인다."""
    import os
    D, fl = rw.load("KR", tick, cache, old=True); key = os.environ["DART_KEY"]; corp = fl.get("https://dart.fss.or.kr/corp/searchExistAll.ax", cache, data=f"textCrpNm={tick}").strip()
    sp, first, E = fl.splits(D["sym"], cache), D["annual"][0]["fy"], {}
    for y in range(first, 2014, -3):
        for x in json.loads(fl.get(f"https://opendart.fss.or.kr/api/alotMatter.json?crtfc_key={key}&corp_code={corp}&bsns_year={y}&reprt_code=11011", cache)).get("list") or []:
            if "주당순이익" in x["se"] and "별도" not in x["se"]:
                for f, b in (("thstrm", 0), ("frmtrm", 1), ("lwfr", 2)):
                    v = fl.num(x.get(f))
                    if v: E.setdefault(y - b, v / fl.factor(sp, f"{y}-12-31"))
    T = {x["fy"]: x["tbvps"] for x in D.get("old") or []}; T.update({r["fy"]: (r["eq"] - r["ia"] - r["hyb"]) / r["sh"] for r in D["annual"] if r["sh"] and r["eq"] is not None})
    return join(o, analyze([dict(fy=y, ni=E.get(y), equity=T[y]) for y in sorted(T) if y <= first]))


def join(o, old):
    have = {y for y, _v in o["rows"]}; add = [r for r in old.get("rows") or [] if r[0] not in have]
    if not add: return o
    R = sorted(add + o["rows"])[-10:]; add = [r for r in add if r in R]
    n = [x for x in o["notes"] if "5년 미만" not in x] + ([f"{add[0][0]}~{add[-1][0]}년은 배당 공시의 주당순이익과 옛 사업보고서의 주당 순유형자산으로 잼"] if add else [])
    return dict(o, rows=R, years=len(R), mid=st.median(v for _y, v in R) if len(R) >= 5 else None, notes=n)


def peers(P, label=None):
    P = [p for p in P if not p.get("error")]
    md = lambda k: (lambda v: round(st.median(v), 4) if len(v) >= 2 else None)([p[k] for p in P if p.get(k) is not None])
    return dict(name=label or ", ".join(p["name"] for p in P), ret=md("last"), ret_mid=md("mid"), peers=[[p["name"], p["mid"], p["last"], None] for p in P]) if len(P) >= 2 else None


def self_test():
    r = [{"fy": 2014 + i, "ni": n, "equity": 110, "intangibles": 10} for i, n in enumerate((9, 10, 10, 10, 10, 10, 20, 30, 40, 12, 14, 16))]
    x = analyze(r)
    assert x["years"] == 10 and abs(x["mid"] - .13) < 1e-9 and abs(x["last"] - .16) < 1e-9 and x["asof"] == "2025"
    y = analyze(r + [{"ttm": True, "end": "2026-09-30", "ni": 5, "equity": 60, "intangibles": 10, "equity0": 160, "intangibles0": 10}])
    assert abs(y["last"] - .05) < 1e-9 and y["asof"] == "2026-09-30" and y["mid"] == x["mid"]
    assert analyze(r[:4])["mid"] is None and analyze(r[:1]).get("error")
    assert analyze([{**q, "intangibles": 200} if q["fy"] == 2020 else q for q in r])["years"] == 9
    k = join(analyze(r[-3:]), analyze([dict(fy=2014 + i, ni=1, equity=10) for i in range(10)])); assert k["years"] == 10 and k["rows"][0] == [2016, .1] and k["rows"][-1][1] == .16 and len(k["notes"]) == 1 and k["mid"] == .1
    i = peers([dict(name=n, mid=v, last=v) for n, v in (("A", .1), ("B", .2))] + [dict(error="x")], "L"); assert i["name"] == "L" and abs(i["ret_mid"] - .15) < 1e-9 and len(i["peers"]) == 2 and peers([dict(name="A", mid=1, last=1)]) is None
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("json", nargs="?", help="나라(KR·US·HK·CN) 또는 rote_in.json"); p.add_argument("tick", nargs="?"); p.add_argument("--peers"); p.add_argument("--label"); p.add_argument("--cache", default="filings_cache"); p.add_argument("--out"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        self_test()
    elif not a.json:
        p.error("rote_in.json이 필요하다")
    else:
        o = fetch(a.json, a.tick, a.cache) if a.tick else analyze(json.load(open(a.json, encoding="utf-8")))
        if a.tick and a.peers and not o.get("error"):
            P = []
            for t in a.peers.split(","):
                try: P.append(fetch(a.json, t.strip(), a.cache))
                except (Exception, SystemExit) as e: P.append(dict(error=str(e))); print(f"{t}: 못 받음", file=sys.stderr)
            o["industry"] = peers(P, a.label)
        s = json.dumps(o, ensure_ascii=False, indent=1)
        if a.out:
            open(a.out, "w", encoding="utf-8").write(s)
        print(s)
