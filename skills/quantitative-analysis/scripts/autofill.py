#!/usr/bin/env python3
"""보고서의 반복되는 그래프와 표를 계산기 숫자로 채운다. render_report.py가 부른다. 직접 돌리지 않는다.

report.json에 "auto"를 적으면 켜진다. 역DCF 회사는 "auto":"oe.json"(owner_earnings.py가 저장한 파일), P/TBV 회사는 "auto":true. "figures"가 같이 있어야 한다.
  수익성  버는 힘 10년 선(역DCF는 ROIC와 ROE, P/TBV는 ROTE), 영업이익률 선, 순이익 100 중 남은 돈
  성장성  주당순이익과 주당 주주이익 막대, 매출·영업이익·주당순이익·주당 주주이익의 10년·5년 성장률 표
  안전성  순이익이 가장 크게 준 해
  가격    바라는 수익률을 바꾼 표(역DCF만)
여기 있는 것은 손으로 다시 적지 않는다. 글과 이유, 그 밖의 표만 sections의 blocks에 적으면 이 그래프들 뒤에 붙는다.
판정과 매수선은 바꾸지 않는다. 숫자가 없으면 그 그래프를 뺀다. 성장률은 양 끝 세 해의 가운데 값으로 잰다(owner_earnings.py와 같다).
  python3 autofill.py --self-test"""
import pathlib, statistics as st, sys

SIB = pathlib.Path(__file__).resolve().parents[2] / "buy-sell" / "scripts"


def ends(pts):
    """[(해, 값)] → (10년, 5년) 성장률. 양 끝 세 해의 가운데 값. 적자가 끼면 None."""
    p = sorted((y, v) for y, v in pts if v is not None)[-10:]; n = len(p); md = lambda a: st.median(v for _y, v in a)
    g = lambda a, b: (md(b) / md(a)) ** (1 / (b[1][0] - a[1][0])) - 1 if md(a) > 0 and md(b) > 0 and b[1][0] > a[1][0] else None
    return (g(p[:3], p[-3:]) if n >= 6 else None), (g(p[-8:-5], p[-3:]) if n >= 8 else None)


def pct(v, en, none):
    return none if v is None else (f"{v*100:.1f}% a year" if en else f"연 {v*100:.1f}%").replace("-", "−")


def blocks(fig, oe=None, lines=None, r=.12, en=False, unit=None):
    """칸 이름 → 앞에 붙일 블록"""
    _ = lambda ko, e: e if en else ko
    Y, out, L = fig.get("years") or [], {k: [] for k in ("profit", "growth", "safety", "price")}, lines or {}
    book = L.get("mode") == "P/TBV"; p1 = lambda v: None if v is None else round(v * 100, 1)
    roe = {b["fy"]: b["ni"] / ((a["equity"] + b["equity"]) / 2) for a, b in zip(Y, Y[1:]) if b["fy"] == a["fy"] + 1 and a.get("equity") and b.get("equity") and a["equity"] > 0 and b["equity"] > 0}
    # 수익성
    if book:
        R = ((fig.get("rote") or {}).get("rows") or [])
        if len(R) >= 2:
            out["profit"].append(dict(t="lines", title=_("회사 재산 100원으로 1년에 번 돈", "Earned a year on each 100 of tangible book"), years=[y for y, _v in R], series=[["ROTE", [p1(v) for _y, v in R], "b"]], rule=p1(r),
                                      note=_(f"점선은 바라는 {r*100:.0f}%예요.", f"The dashed line is your required {r*100:.0f}%.")))
    else:
        R = [y for y in Y if y.get("roic") is not None]
        if len(R) >= 2:
            ser = [[_("장사 돈", "Business"), [p1(y["roic"]) for y in R], "b"]]
            if sum(y["fy"] in roe for y in R) >= 2: ser.append([_("주주 돈", "Equity"), [p1(roe.get(y["fy"])) for y in R], "g"])
            out["profit"].append(dict(t="lines", title=_("넣은 돈 100원으로 1년에 번 돈", "Earned a year on each 100 put in"), years=[y["fy"] for y in R], series=ser, rule=p1(r),
                                      note=_("장사 돈 = 장사에 넣은 돈 100원으로 번 돈(ROIC)" + (", 주주 돈 = 주주 돈 100원으로 번 돈(ROE)" if len(ser) > 1 else "") + f". 점선은 바라는 {r*100:.0f}%예요.",
                                             "Business = return on money in the business (ROIC)" + (", equity = return on shareholders' money (ROE)" if len(ser) > 1 else "") + f". The dashed line is your required {r*100:.0f}%.")))
    M, t = [(y["fy"], y["margin"]) for y in Y if y.get("margin") is not None], fig.get("ttm") or {}
    if len(M) >= 2:
        tail = t.get("rev") and t.get("op") is not None
        if tail: M = M + [(int(t["end"][:4]) if int(t["end"][:4]) > M[-1][0] else M[-1][0] + 1, t["op"] / t["rev"])]
        out["profit"].append(dict(t="lines", title=_("매출 100원에서 남는 영업이익", "Operating profit on each 100 of sales"), years=[y for y, _v in M], series=[[_("이익률", "Margin"), [p1(v) for _y, v in M], "b"]],
                                  note=_(f"마지막 점은 {t['end'][:4]}년 {int(t['end'][5:7])}월까지 최근 12개월이에요.", f"The last point is the 12 months to {t['end'][:7]}.") if tail else ""))
    c = (oe or {}).get("cash") or {}
    if c.get("per100") is not None and not book:
        five, last = c["per100"], c.get("last"); n = c.get("years", 5)
        out["profit"].append(dict(t="text", s=_(f"**번 돈이 현금으로 남나:** 최근 {n}년 순이익 100원 중 {five}원" + (f", 최근 1년은 {last}원" if last is not None else "") + "이 남았어요. 설비투자, 리스료, 주식으로 준 보상까지 뺀 금액이에요.",
                                                f"**Does profit turn into cash?** Of every 100 of net profit, {five} was left over the last {n} years" + (f" and {last} over the last 12 months" if last is not None else "") + ", after capital spending, leases and stock pay.").replace("-", "−")))
    # 성장성
    K = (oe or {}).get("card") or {}; no = _("비교할 수 없음", "n/a")
    if K.get("rows") and not book:
        by = dict(K.get("oe_rows") or []); b = dict(t="pair", years=[y for y, _v in K["rows"]], eps=[v for _y, v in K["rows"]], oe=[by.get(y) for y, _v in K["rows"]], note="")
        if K.get("ttm"): b["ttm"] = K["ttm"]
        out["growth"].append(b)
    rows = [[n, *(pct(v, en, no) for v in ends([(y["fy"], y.get(k)) for y in Y]))] for n, k in ((_("매출", "Sales"), "rev"), (_("영업이익", "Operating profit"), "op"))]
    j = fig.get("judge") or {}; rows.append([_("주당 순이익", "Earnings per share"), pct(j.get("eps_g10"), en, no), pct(j.get("eps_g5"), en, no)])
    w = ((K.get("compare") or {}).get("owner_earnings") or [None, None]) if K else None
    if w and not book: rows.append([_("주당 주주이익", "Owner earnings per share"), *(pct(v, en, no) for v in w)])
    if Y and any(x != no for x in sum((q[1:] for q in rows), [])):
        out["growth"].append(dict(t="table", head=["", _("10년", "10 years"), _("5년", "5 years")], rows=rows, num=True, note=""))
        end = _("양 끝 세 해의 가운데 값으로 쟀어요.", "Measured between the medians of the first and last three years.")
        if len(Y) < 10: end += _(f" 기록이 {len(Y)}년뿐이라 10년 칸은 있는 해로만 쟀어요.", f" Only {len(Y)} years on record, so the 10-year column uses those.")
        if j.get("rev_g5") is not None: end += _(f" 판정에 쓰는 매출 성장률은 5년 전과 지난해를 그대로 견준 연 {p1(j['rev_g5'])}%예요.", f" The label uses sales growth from five years ago to last year: {p1(j['rev_g5'])}% a year.").replace("-", "−")
        out["growth"].append(dict(t="note", s=end))
    # 안전성
    D = [(b["ni"] / a["ni"] - 1, b["fy"]) for a, b in zip(Y, Y[1:]) if a["ni"] > 0 and b["fy"] == a["fy"] + 1]
    if D:
        v, y = min(D); txt = _("줄어든 해 없음", "never fell") if v >= 0 else _(f"{y}년 적자로 돌아섬", f"{y}, turned to a loss") if v <= -1 else _(f"{y}년 {v*100:.0f}%", f"{y}, {v*100:.0f}%").replace("-", "−")
        out["safety"].append(dict(t="table", head=["", ""], rows=[[_("순이익이 가장 크게 준 해", "Worst year for net profit"), txt]]))
    # 가격
    nx = (oe or {}); c0, g, ro, pr = nx.get("c0"), nx.get("growth"), nx.get("roic"), L.get("price")
    if not book and L.get("buy") and None not in (c0, g, ro, pr):
        sys.path.insert(0, str(SIB)); import price_lines as pl
        gT, T = L.get("terminal", .03), []
        base = pl.dcf(c0, g, ro, pr, r=r, gT=gT)
        if not base.get("error") and abs(base["buy"][0] / L["buy"][0] - 1) < .01:  # 가격선을 만든 숫자와 같은 oe.json일 때만
            big = max(L["buy"][0], pr) >= 1000; f = lambda v: (f"{v:,.0f}" if big else f"{v:,.2f}")
            u = unit if unit is not None else {"원": "원", "달러": "달러"}.get(nx.get("unit"), ""); f = (lambda h: lambda v: ("$" + h(v)) if en and u == "달러" else h(v) + (u if not en else ""))(f)
            for x in (r - .02, r, r + .02):
                q = pl.dcf(c0, g, ro, pr, r=x, gT=gT); ig = q.get("implied_growth") if not q.get("error") else None
                T.append([f"{x*100:.0f}%", _("못 잼", "n/a") if q.get("error") else f(q["buy"][0]), _("못 잼", "n/a") if ig is None else pct(ig, en, no)])
            out["price"].append(dict(t="more", title=_("바라는 수익률을 바꾸면", "If you want a different return"), blocks=[dict(t="table", head=[_("바라는 수익률", "Required return"), _("첫 매수선", "First buy line"), _("필요한 성장", "Growth needed")], rows=T, num=True)]))
    return out


def add(d, fig, oe):
    """d(report.json)의 칸에 붙인다. 맨 앞 알림 상자 뒤, 손으로 쓴 것 앞."""
    B = blocks(fig, oe, d["judge"].get("lines"), d["judge"].get("r", .12), d.get("lang", "ko") == "en")
    for k, b in B.items():
        if not b or not d["sections"].get(k): continue
        old = d["sections"][k].get("blocks") or []; at = 0
        while at < len(old) and old[at].get("t") == "box": at += 1
        d["sections"][k]["blocks"] = old[:at] + b + old[at:]
    return {k: len(b) for k, b in B.items()}


def self_test():
    Y = [dict(fy=2016 + i, roic=.2 + .01 * i, margin=.1, rev=100 * 1.1 ** i, op=10 * 1.1 ** i, ni=(8 if i != 4 else 4) * 1.1 ** i, equity=50 * 1.05 ** i) for i in range(10)]
    a, b = ends([(y["fy"], y["rev"]) for y in Y]); assert abs(a - .1) < 1e-9 and abs(b - .1) < 1e-9 and ends([(2020, 1), (2021, 2)]) == (None, None) and ends([(2016 + i, -1) for i in range(9)]) == (None, None)
    F = dict(years=Y, judge=dict(eps_g10=.1, eps_g5=None, rev_g5=.1), ttm=dict(rev=300, op=33, end="2026-09-30"), rote=dict(rows=[[2024, .1], [2025, .2]]))
    sys.path.insert(0, str(SIB)); import price_lines as pl
    O = dict(unit="달러", c0=5., growth=.08, roic=.3, cash=dict(years=5, per100=60, last=-10), card=dict(rows=[[2024, 4], [2025, 5]], oe_rows=[[2025, 3]], ttm=dict(eps=6, oe=4, asof="2026-09-30"), compare=dict(owner_earnings=[None, .02])))
    L = pl.dcf(5., .08, .3, 90.)
    for en in (False, True):
        x = blocks(F, O, L, .12, en); assert [len(x[k]) for k in ("profit", "growth", "safety", "price")] == [3, 3, 1, 1]
        t = x["price"][0]["blocks"][0]["rows"]; assert [r[0] for r in t] == ["10%", "12%", "14%"] and ("$" in t[0][1]) == en
        assert x["growth"][0]["oe"] == [None, 3] and "−10" in x["profit"][2]["s"] and x["profit"][1]["years"][-1] == 2026 and "2020" in x["safety"][0]["rows"][0][1]
    assert not blocks(F, {**O, "c0": 9.}, L)["price"]  # 다른 oe.json이면 표를 만들지 않는다
    k = blocks(F, None, dict(mode="P/TBV", buy=[1, 1, 1], price=1)); assert k["profit"][0]["series"][0][0] == "ROTE" and not k["price"] and len(k["growth"]) == 2
    d = dict(judge=dict(r=.12, lines=L), sections={n: dict(blocks=[dict(t="box"), dict(t="text", s="손")]) for n in ("profit", "growth", "safety", "price")}); add(d, F, O)
    assert [z["t"] for z in d["sections"]["profit"]["blocks"]] == ["box", "lines", "lines", "text", "text"]
    print("tests pass")


if __name__ == "__main__":
    self_test() if "--self-test" in sys.argv else print(__doc__)
