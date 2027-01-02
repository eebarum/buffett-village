#!/usr/bin/env python3
"""주당 순유형자산(TBV) 기록을 공시에서 늘 같은 규칙으로 만든다. 나온 tbv.json을 price_lines.py가 그대로 읽는다.
  DART_KEY=… python3 tbv.py KR 120110 --out tbv.json [--cache data/]
  python3 tbv.py US WFC --out tbv.json --card tbv_card.json
  python3 tbv.py --self-test

규칙(회사마다 바꾸지 않는다):
  주당 TBV = (지배주주 자본 − 영업권 − 무형자산 − 신종자본증권·우선주) ÷ (발행주식 − 자사주, 우선주 주식 포함)
  - 신종자본증권은 이자를 주는 빚에 가까워 어느 회사든 뺀다. 한국 우선주는 재산을 나눠 갖는 주식이라 주식 수에 넣고, 미국 우선주는 정해진 이자만 받아 자본에서 뺀다.
  - 땅·건물 재평가로 는 자본은 빼지 않고 reval(그때까지 쌓인 주당 금액)로 따로 적는다. 카드 막대에서 다른 색으로 보인다. 그해 는 몫은 one_off에 넣어 성장률에서만 뺀다.
  - 한국은 2015년, 미국은 2009년쯤부터 받을 수 있는 만큼 받는다. 못 받은 해는 비워 둔다.
  - old가 붙은 줄은 그보다 옛날 장부다(한국은 옛 사업보고서 본문에서 2006년까지, 미국은 2008년 말까지 있는 만큼). 역대 최저를 재는 데만 쓰고 성장률과 그래프에는 쓰지 않는다.
  - 사업이나 지분을 팔거나 바꿔 생긴 이익이 그해 자본의 5%를 넘으면 deal(그때까지 쌓인 주당 금액)로 적는다. 진짜 재산이라 빼지 않고 성장률도 그대로 둔다. 카드 막대에서 연한 주황으로 보인다.
  - 영업권이 자본의 5% 넘게 늘었거나 싸게 사서 이익(염가매수차익)이 5%를 넘은 해는 acq = true. 카드에서 연도 밑에 '인수'라고 적는다. 영업권을 빼고 재므로 비싸게 인수하면 그해 재산이 줄어 보인다.
  - 주식 수가 한 해에 1.25배 이상이 되거나 0.8배 이하가 된 해(액면분할은 이미 맞춤), 사업을 떼어 내 자본의 10% 넘게 나간 해는 brk로 적는다. price_lines.py가 그 앞뒤 배수를 견줘 옛 기록을 쓸지 정한다.
  5%는 정해 둔 값이고, 보여 주기만 할 뿐 숫자를 바꾸지 않는다.
check: 사람이 봐야 하는 것(이익이 본업보다 훨씬 큰 해, 주식 수가 갑자기 바뀐 해, 재산이 0 이하인 해). 숫자는 바꾸지 않고 알리기만 한다."""
import argparse, json, pathlib
import filings as fl
import owner_earnings as oe


def one(r):
    if not r.get("sh") or r.get("eq") is None: return None
    return (r["eq"] - r["ia"] - r["hyb"]) / r["sh"]


def build(D):
    out, check, run, dig = [], [], 0.0, 0 if D["unit"] == "원" else 2
    rd = lambda v: round(v, dig) if dig else round(v)
    out += [{**x, "tbvps": rd(x["tbvps"]), "old": True} for x in D.get("old") or [] if x["tbvps"] > 0]
    A = [r for r in D["annual"] if one(r) is not None]
    cum, dl = {}, 0.0
    for k, r in enumerate(A):
        v, rv = one(r), r["reval"] / r["sh"]
        run += r["reval"]; cum[r["fy"]] = run
        x = {"fy": r["fy"], "end": r["end"], "tbvps": rd(v), "dps": round(r["dps"], 4), "shares": round(r["sh"] / 1e6, 6)}
        if run / r["sh"] > abs(v) * .005: x["reval"] = rd(run / r["sh"])
        if abs(rv) > abs(v) * .005: x["one_off"] = rd(rv)
        big = .05 * abs(r["eq"])
        if (r.get("deal") or 0) > big: dl += min(r["deal"], max(r["ni"] or 0, 0))
        if dl / r["sh"] > abs(v) * .005: x["deal"] = rd(dl / r["sh"])
        g1, g0 = (r.get("gw"), A[k - 1].get("gw")) if k else (None, None)
        if k and g1 is None and g0 is None: g1, g0 = r["ia"], A[k - 1]["ia"]  # 영업권을 따로 안 적는 회사는 무형자산 전체로 본다
        if k and (g1 or 0) - (g0 or 0) > big or (r.get("bargain") or 0) > big: x["acq"] = True
        z = r["sh"] / A[k - 1]["sh"] if k and r["fy"] == A[k - 1]["fy"] + 1 else 1
        if z >= 1.25 or z <= .8 or r.get("spin"): x["brk"] = "합병이나 큰 증자" if z >= 1.25 else "분할"  # 회사가 달라졌을 수 있는 해
        out.append(x)
        if k and A[k - 1]["ia"] > abs(r["eq"]) * .01 and not r["ia"]: check.append(f"{r['fy']}년 무형자산이 0으로 읽힘: 공시 표를 확인")
        if v <= 0: check.append(f"{r['fy']}년 재산이 0 이하: P/TBV를 쓰지 않는다")
        if k and not .8 < r["sh"] / A[k - 1]["sh"] < 1.25: check.append(f"{r['fy']}년 주식 수가 {r['sh'] / A[k - 1]['sh']:.2f}배: 분할·증자·합병인지 확인")
        if r["ni"] and r["op"] is not None and r["ni"] - max(r["op"], 0) * .78 > abs(v * r["sh"]) * .05:
            check.append(f"{r['fy']}년 순이익이 본업 이익보다 주당 {rd((r['ni'] - max(r['op'], 0) * .78) / r['sh']):,}{D['unit']} 많다: 한 번뿐인 이익이면 그해 one_off에 더한다")
    seen = set()
    for r in D["quarters"]:
        if one(r) is None: continue
        c = cum.get(r["fy"] - 1, 0) + r["reval"]
        x = {"end": r["end"], "tbvps": rd(one(r)), "dps": round(r["dps"], 4), "quarter": True}
        if c / r["sh"] > abs(one(r)) * .005: x["reval"] = rd(c / r["sh"])
        tw = r["reval"] + next((a["reval"] - p["reval"] for a in A if a["fy"] == r["fy"] - 1 for p in D["quarters"] if p["fy"] == r["fy"] - 1), 0)
        if abs(tw / r["sh"]) > abs(one(r)) * .005: x["one_off"] = rd(tw / r["sh"])
        out.append(x)
    z = max((r for r in A + D["quarters"] if one(r) is not None), key=lambda r: r["end"], default=None)
    last = {"end": z["end"], "tbvps": rd(one(z)), "equity": z["eq"], "intangibles": z["ia"], "hybrid": z["hyb"], "shares": z["sh"], "reval": rd((cum.get(z["fy"] - (1 if z["quarter"] else 0), 0) + (z["reval"] if z["quarter"] else 0)) / z["sh"])} if z else None
    return out, last, check


def self_test():
    r = lambda y, eq, rv=0, sh=10, ni=5, q=False: {"fy": y, "end": f"{y}-{'09-30' if q else '12-31'}", "quarter": q, "eq": eq, "ia": 10, "hyb": 20, "reval": rv, "sh": sh, "ni": ni, "op": 10, "dps": 1}
    D = {"unit": "달러", "annual": [r(2023, 130), r(2024, 180, 40), r(2025, 190)], "quarters": [r(2025, 185, q=True), r(2026, 200, q=True)]}
    o, z, c = build(D)
    assert [x["tbvps"] for x in o] == [10, 15, 16, 15.5, 17] and o[1]["reval"] == 4 and o[1]["one_off"] == 4 and o[2]["reval"] == 4 and "one_off" not in o[2]
    D["annual"][1].update(deal=30, ni=40, gw=20); D["annual"][0]["gw"] = 5; o2 = build(D)[0]
    assert o2[1]["deal"] == 3 and o2[2]["deal"] == 3 and o2[1]["acq"] and "acq" not in o2[2] and o2[1]["tbvps"] == 15
    D["annual"][1].update(deal=0, ni=5, gw=0); D["annual"][2]["gw"] = 0
    assert z["tbvps"] == 17 and z["reval"] == 4 and not c and o[4]["quarter"] and o[4]["reval"] == 4
    D["old"] = [{"fy": 2008, "end": "2008-12-31", "tbvps": 7}]; assert build(D)[0][0] == {"fy": 2008, "end": "2008-12-31", "tbvps": 7, "old": True}; D["old"] = []
    D["annual"][2]["sh"] = 20; D["annual"][1]["ni"] = 60
    assert len(build(D)[2]) == 2
    assert build(D)[0][2]["brk"] == "합병이나 큰 증자" and "brk" not in o2[1]
    Q = fl.quarter_shares
    assert Q("<TD>기말 유통주식수(단위: 주)</TD><TD>5,718,607,814</TD><TD>802,371,203</TD>", 6630180138, True) == 6520979017 and Q("기말 유통보통주식수 158,065,851 가중평균", 168434674) == 158065851
    assert Q("발행주식총수(A) 보통주 1,000,000 - 우선주 100,000 의결권없는 주식수(B) 보통주 50,000 자기주식", 1060000) == 1050000 and Q("기말 유통주식수 5,000", 1e6) is None
    row = lambda *c: "<TR>" + "".join(f"<TD>{x}</TD>" for x in c) + "</TR>"  # 은행의 자금조달 표를 재무상태표로 읽지 않는다
    funds = "(K-IFRS 연결기준)<TABLE>" + row("구분", "평균잔액") + row("무형자산", "97,821") + row("자본총계", "3,965,938") + "</TABLE>"
    book = "(단위 : 백만원)<TABLE>" + row("무형자산", "20", "10") + row("지배기업주주지분", "90", "80") + row("자본총계", "100", "85") + "</TABLE>"
    assert fl.old_book(funds + book)["book"] == [[90e6, 20e6], [80e6, 10e6]]
    print("tbv tests pass")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("land", nargs="?"); ap.add_argument("tick", nargs="?"); ap.add_argument("--out", default="tbv.json"); ap.add_argument("--card", help="카드 ①번 그래프 자료를 저장할 파일. card.json의 growth에 이 이름을 적는다"); ap.add_argument("--cache", default="filings"); ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test: return self_test()
    if (a.land or "").upper() not in ("KR", "US", "HK", "CN", "AU", "IN", "TW", "JP") or not a.tick: ap.error("KR, US, HK, CN, AU, IN, TW, JP 가운데 하나와 종목코드. 다른 나라는 공시를 보고 tbv.json을 직접 만든다")
    D = fl.load(a.land, a.tick, a.cache, old=True); rows, last, check = build(D); mine = [x for x in rows if not x.get("old")]
    pathlib.Path(a.out).write_text(json.dumps(rows, ensure_ascii=False), "utf8")
    if a.card:
        c = str(D["ind"].get("code") or "")  # 금융사는 영업현금흐름에 예금과 대출이 섞여 뜻이 없다
        bank = c.startswith(oe.FIN.get(a.land.upper(), ("-",))) or any(w in (D["ind"].get("industry") or "") for w in ("银行", "保险", "证券", "金融"))
        ex = [[x["fy"], x["reval"]] for x in mine if "fy" in x and x.get("reval", 0) > 0]
        pathlib.Path(a.card).write_text(json.dumps({"cash": None if bank else oe.cash_left(D), "card": {"rows": [[x["fy"], x["tbvps"]] for x in mine if "fy" in x][-11:], "extra": ex, "extra2": [[x["fy"], x["deal"]] for x in rows if "fy" in x and x.get("deal")], "marks": [x["fy"] for x in rows if x.get("acq")],
            "extra_label": " · ".join(t for t, on in (("주황 = 땅·건물 값을 다시 매겨 는 몫", ex), ("연한 주황 = 사업이나 지분을 팔거나 바꿔 는 몫", any(x.get("deal") for x in rows))) if on)}}, ensure_ascii=False), "utf8")
    print(json.dumps({"name": D["name"], "ind": D["ind"], **({"twin": D["twin"]} if D.get("twin") else {}), "last": last, "years": [(x["fy"], x["tbvps"], x.get("reval", 0)) for x in rows if "fy" in x], "check": check, "notes": D["notes"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
