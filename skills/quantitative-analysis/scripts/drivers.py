#!/usr/bin/env python3
"""버는 힘이 왜 변했나: 3년 사이 ROIC(재산으로 재는 회사는 ROTE)가 3%p 넘게(그리고 예전 값의 10분의 1 넘게) 변했으면 어디가 변했는지 나눈다.
  DART_KEY=… python3 drivers.py KR 041830 --out drivers.json
  python3 drivers.py US KO --out drivers.json      (HK, CN도 된다. 금융사는 만들지 않는다)
  python3 drivers.py --self-test
report.json에 "drivers":"drivers.json"을 적으면, 3%p 넘게 변했을 때만 수익성 칸에 붙는다. 판정과 매수선은 바꾸지 않는다.

규칙(회사마다 바꾸지 않는다):
  지금 = 최근 12개월(못 만들면 지난 사업연도). 3년 전 = 지금에서 3년 앞에 가장 가까운 사업연도
  ROIC = 세금 뺀 영업이익률 × (매출 ÷ 장사에 묶인 돈)
  ROTE = 순이익률 × (매출 ÷ 장사에 묶인 돈) × (장사에 묶인 돈 ÷ 순유형자산). 마지막 조각이 크면 빚을 많이 쓴다는 뜻이다
  몫(%p) = 변한 폭 × ln(조각의 비) ÷ ln(전체의 비). 몫을 다 더하면 변한 폭이 된다. 적자가 끼면 나누지 않는다
  이익률은 매출 100원 중 원가, 그 밖의 비용(판매·관리·연구)으로, 묶인 돈은 설비, 산 회사와 무형자산, 그 밖(외상·재고·빌려 쓰는 자산)으로 더 나눈다
이 계산은 **어디가** 변했는지만 찾는다. **왜**는 공시와 인터넷에서 사람이 찾는다."""
import argparse, json, math, sys
import figures as fg, runway as rw

CUT = .03


def split(now, old, keys):
    """조각들의 곱으로 된 값이 얼마나 변했고 조각마다 몫이 얼마인가. 0 이하가 있으면 None."""
    a, b = math.prod(old[k] for k in keys), math.prod(now[k] for k in keys)
    if min(*(x[k] for x in (now, old) for k in keys)) <= 0: return None
    T = math.log(b / a)
    return {k: (b - a) * math.log(now[k] / old[k]) / T for k in keys} if abs(T) > 1e-9 else None


def point(f, r, z, ic=None):
    """f: 한 해의 흐름(rev, op, tax, pbt, ni), r·z: 끝과 처음 장부."""
    if not f["rev"] or None in (f["op"], r["ic"], z["ic"]): return None
    a = lambda g: (g(r) + g(z)) / 2; I = (ic(r) + ic(z)) / 2 if ic else a(lambda x: x["ic"])
    if I <= 0: return None
    x = (f["tax"] or 0) / f["pbt"] if f["pbt"] else .22; tb = a(lambda x: x["eq"] - x["ia"] - x["hyb"]) if None not in (r["eq"], z["eq"]) else 0
    o = dict(nm=f["op"] * (1 - (x if .05 <= x <= .35 else .22)) / f["rev"], turn=f["rev"] / I, om=f["op"] / f["rev"], net=None if f["ni"] is None else f["ni"] / f["rev"], lev=I / tb if tb > 0 else None)
    p, i = (a(lambda x: x[k] or 0) if None not in (r[k], z[k]) else None for k in ("ppe", "ia")); c = 100 / f["rev"]
    return dict(o, tied=I * c, ppe=None if p is None else p * c, ia=None if i is None else i * c, rest=None if None in (p, i) else (I - p - i) * c, roic=o["nm"] * o["turn"], rote=f["ni"] / tb if tb > 0 and f["ni"] is not None else None)


def analyze(D, X, fl, cost=None):
    """cost(end) → 그날까지 12개월의 dict(rev, cogs, op, cost) 또는 None"""
    A = [r for r in D["annual"] if r["rev"]]; by = {r["fy"]: r for r in A}; K = ("rev", "op", "tax", "pbt", "ni")
    Q = [q for q in D["quarters"] if q["end"] > A[-1]["end"]]; q = Q[-1] if Q else None
    p = next((x for x in D["quarters"] if q and 355 <= (fg.day(q["end"]) - fg.day(x["end"])).days <= 375), None)
    t = {k: fl.ttm(D, k) for k in K} if q and p else {}
    def ic(x):  # figures.py와 같다: 분기 장부에 리스로 빌린 자산이 없으면 지난 연말 값을 더한다
        a = next((X[r["end"]].get("rou") for r in reversed(A) if r["end"] <= x["end"]), None); return x["ic"] + (a or 0 if X[x["end"]].get("rou") is None and a else 0)
    now = point(t, q, p, ic) if t.get("op") is not None and t.get("rev") else None; end = q["end"] if now else A[-1]["end"]
    if not now: now = point(A[-1], A[-1], by.get(A[-1]["fy"] - 1) or {"ic": None})
    if not now: return dict(error="최근 장사에 묶인 돈이나 영업이익을 못 읽음")
    old = None
    for r in sorted(A, key=lambda r: abs((fg.day(end) - fg.day(r["end"])).days - 1096)):
        if abs((fg.day(end) - fg.day(r["end"])).days - 1096) > 200: break
        z = by.get(r["fy"] - 1); old = z and point(r, r, z)
        if old: y = r["fy"]; e0 = r["end"]; break
    if not old: return dict(error="3년 전 기록이 없음")
    for o, e in ((now, end), (old, e0)):
        c = cost(e) if cost else None
        if c and c["rev"] and abs(c["op"] / c["rev"] - o["om"]) < .01: o.update(cogs=c["cogs"] / c["rev"], other=c["cost"] / c["rev"])
    out = dict(end=end, from_fy=y, now={k: fg.r4(v) for k, v in now.items()}, old={k: fg.r4(v) for k, v in old.items()})
    for k, ks in (("roic", ("nm", "turn")), ("rote", ("net", "turn", "lev"))):
        if None in (now[k], old[k]) or any(x[j] is None for x in (now, old) for j in ks): continue
        d = now[k] - old[k]; s = split(now, old, ks)
        out[k] = dict(now=fg.r4(now[k]), old=fg.r4(old[k]), diff=fg.r4(d), big=abs(d) >= max(CUT, .1 * abs(old[k])), parts=s and {j: fg.r4(v) for j, v in s.items()})
    return out


def run(land, tick, cache):
    land = land.upper()
    if land not in fg.FIN: return dict(error="한국·미국·홍콩·중국 본토만 된다")
    D, fl = rw.load(land, tick, cache)
    if rw.fin(D, land): return dict(error="금융사에는 쓰지 않는다")
    import quarter_check as qc
    X, _t = fg.us_extra(D, fl, tick, cache) if land == "US" else fg.kr_extra(D, fl, tick, cache) if land == "KR" else fg.east_extra(D, land, cache)
    try: S = rw.periods(qc, D, fl, land, tick, cache)
    except (OSError, ValueError, KeyError, StopIteration): S = []
    f = analyze(D, X, fl, lambda e: rw.window(S, e))
    return f if f.get("error") else dict(f, name=D.get("name") or tick, land=land, tick=tick)


def blocks(q, book=False, en=False):
    """3%p 넘게 안 변했으면 빈 목록."""
    k = "rote" if book else "roic"; g = q.get(k)
    if not g or not g["big"]: return []
    _ = lambda a, b: b if en else a; pc = lambda v: f"{v * 100:.1f}%".replace("-", "−"); pp = lambda v: f"{'+' if v >= 0 else '−'}{abs(v) * 100:.1f}" + _("%p", " pts")
    N, O = q["now"], q["old"]; up = g["diff"] > 0; y = q["from_fy"]; what = _("재산(순유형자산) 100원으로 번 돈", "Return on tangible equity") if book else _("장사에 넣은 돈 100원으로 번 돈", "Return on capital")
    s = _(f"{what}이 {y}년 {pc(g['old'])}에서 최근 1년 {pc(g['now'])}로 {'올랐어요' if up else '내렸어요'}. ", f"{what} went from {pc(g['old'])} in {y} to {pc(g['now'])} over the last year. ")
    L = dict(nm=_("이익률(매출에서 남기는 몫)", "Margin"), net=_("순이익률(매출에서 남기는 몫)", "Net margin"), turn=_("같은 돈으로 올린 매출", "Sales per unit of capital"), lev=_("빚을 쓴 정도", "Use of debt")); P = g["parts"]
    if P:
        top = max((x for x in P if (P[x] > 0) == up), key=lambda x: abs(P[x])); lo = [x for x in P if x != top and (P[x] > 0) != up and abs(P[x]) >= .01]
        s += _(f"가장 큰 까닭은 **{L[top]}**이에요({pp(P[top])}).", f"The biggest driver was **{L[top].lower()}** ({pp(P[top])}).")
        if lo: s += _(f" {', '.join(L[x] for x in lo)}은 거꾸로 움직였어요({', '.join(pp(P[x]) for x in lo)}).", f" {', '.join(L[x] for x in lo)} pulled the other way ({', '.join(pp(P[x]) for x in lo)}).")
        if book and up and top == "lev": s += _(" 장사가 나아진 것이 아니라 빚을 더 써서 오른 것이라 질이 낮은 개선이에요.", " This came from more debt, not a better business.")
    else: s += _("적자가 끼어 있어 몫을 나누지 못했어요.", "A loss year is involved, so the change cannot be split.")
    won = lambda v: _(f"{v:.0f}원", f"${v:.0f}").replace("-", "−"); R = []
    def row(n, a, f):
        if a in N and N.get(a) is not None and O.get(a) is not None: R.append([n, f(O[a]), f(N[a])])
    h = lambda v: won(v * 100)
    row(_("매출 100원 중 원가", "Of $100 of sales: cost of sales"), "cogs", h); row(_("매출 100원 중 판매·관리·연구비", "selling, admin and research"), "other", h); row(_("매출 100원 중 영업이익", "operating profit"), "om", h)
    if book: row(_("매출 100원 중 순이익", "net profit"), "net", h)
    row(_("매출 100원을 올리는 데 묶인 돈", "Capital tied up per $100 of sales"), "tied", won); row(_("· 그중 설비", "· plant and equipment"), "ppe", won); row(_("· 산 회사와 무형자산", "· acquired businesses and intangibles"), "ia", won); row(_("· 외상·재고와 그 밖", "· receivables, stock and other"), "rest", won)
    tail = [dict(t="note", s=_("묶인 돈의 '그 밖'이 마이너스면 재고와 외상보다 나중에 줄 돈이 더 많다는 뜻이에요. 남의 돈으로 장사하는 셈이에요.", "A negative 'other' means it owes suppliers more than it has in stock and receivables."))] if min(N.get("rest") or 0, O.get("rest") or 0) < 0 else []
    if P: R += [[_(f"몫: {L[x]}", f"Share: {L[x]}"), "", pp(P[x])] for x in P]
    return [dict(t="text", s=_("**어디가 변했나:** ", "**What changed:** ") + s), dict(t="more", title=_("3년 전과 나란히 보기", "Side by side with three years ago"), blocks=[dict(t="table", head=["", _(f"{y}년", str(y)), _("최근 1년", "Last year")], rows=R, num=True)] + tail)]


def self_test():
    sys.path.insert(0, str(fg.SIB)); import filings as fl
    s = split(dict(a=.2, b=2), dict(a=.1, b=2), ("a", "b")); assert abs(s["a"] - .2) < 1e-9 and abs(s["b"]) < 1e-9 and split(dict(a=-1, b=2), dict(a=1, b=2), ("a", "b")) is None
    R = lambda y, op=100., ic=500., q=False, f=1.: dict(fy=y, end=f"{y}-{'09-30' if q else '12-31'}", quarter=q, rev=1000. * f, op=op * f, tax=25. * f, pbt=100. * f, ni=op * .75 * f, ic=ic, ppe=ic * .6, ia=ic * .2, eq=400., hyb=0.)
    D = dict(annual=[R(y, 50. if y <= 2023 else 100., 500.) for y in range(2019, 2026)], quarters=[R(2025, 100., 500., True, .75), R(2026, 100., 500., True, .75)]); X = {r["end"]: {} for r in D["annual"] + D["quarters"]}
    a = analyze(D, X, fl, lambda e: dict(rev=1000., cogs=600. if e > "2024" else 650., op=100. if e > "2024" else 50., cost=300.)); assert a["from_fy"] == 2023 and abs(a["roic"]["now"] - .15) < 1e-3 and a["roic"]["big"] and abs(a["roic"]["parts"]["nm"] - .075) < 1e-3 and a["now"]["cogs"] == .6 and a["now"]["ppe"] == 30 and abs(sum(a["rote"]["parts"].values()) - a["rote"]["diff"]) < 3e-4
    D["annual"] = [R(y) for y in range(2019, 2026)]; b = analyze(D, X, fl); assert not blocks(dict(b, land="KR")) and not b["roic"]["big"]
    D["annual"] = [R(y, -50. if y == 2023 else 100.) for y in range(2019, 2026)]; c = analyze(D, X, fl); assert c["roic"]["parts"] is None
    for x in (a, c):
        for bk in (False, True):
            for en in (False, True): assert len(blocks(x, bk, en)) == 2
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("land", nargs="?"); p.add_argument("tick", nargs="?"); p.add_argument("--out", default="drivers.json"); p.add_argument("--cache", default="filings_cache"); p.add_argument("--book", action="store_true", help="재산(P/TBV)으로 보는 회사: 화면에 ROTE를 보여 준다"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test: self_test(); raise SystemExit
    if not a.tick: p.error("나라와 종목코드가 필요하다")
    q = run(a.land, a.tick, a.cache)
    if q.get("error"): print("만들지 않음:", q["error"]); raise SystemExit(1)
    json.dump(q, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1); B = blocks(q, a.book); g = q.get("rote" if a.book else "roic")
    if not g: print(q["name"], "자료가 모자라 못 잼"); raise SystemExit
    if not B: print(q["name"], f"{q['from_fy']}년 {g['old']:.1%} → 지금 {g['now']:.1%}: 크게 변하지 않아 보고서에 안 나온다"); raise SystemExit
    print(q["name"], B[0]["s"].replace("**", ""))
    for r in B[1]["blocks"][0]["rows"]: print("  " + " | ".join(r))
    print("  → 이유는 사업보고서와 인터넷에서 찾아 글로 적는다. 짐작을 이유로 쓰지 않는다")
