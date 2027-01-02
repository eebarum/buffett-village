#!/usr/bin/env python3
"""주당 주주이익(그린월드 방식)을 공시에서 늘 같은 규칙으로 계산한다. price_lines.py dcf에 넣을 숫자와 카드 ①번 그래프 자료가 나온다.
  DART_KEY=… python3 owner_earnings.py KR 041830 --out oe.json [--cache data/]
  python3 owner_earnings.py US KO --out oe.json
  python3 owner_earnings.py US PCAR --fin fin.json --out oe.json      장비를 사서 빌려주는 회사
  python3 owner_earnings.py --self-test

규칙(회사마다 바꾸지 않는다):
  주주이익 = 보통 때 순이익 + 상각비 − 유지 투자 − 리스원금, 주식 수로 나눈다.
  - 보통 때 순이익 = 최근 12개월 매출 × 평소 순이익률. 평소 순이익률 = 10년 가운데 값(중앙값)과 최근 5년 가운데 값의 평균, 단 10년 값보다 높이지 않는다(성장률과 같은 규칙). 10년만 쓰면 이익률이 꺾이는 회사를 비싸게 보고, 그냥 섞으면 요즘만 좋은 회사를 비싸게 보기 때문이다. 자산을 판 해나 큰 손실이 난 해처럼 한 해만 튄 것은 저절로 빠지고, 몇 배부터 튄 것인지 따로 정하지 않아도 된다.
  - 상각비·유지 투자·리스원금 = 최근 10년을 한 덩어리로 더해 매출 합계로 나눈 비율 × 최근 매출. 셋은 같은 해들로 잰다. 설비투자는 몇 해 치를 한꺼번에 하기도 해서 한 해씩 쪼개면 평균도 가운데 값도 틀어진다.
  - 유지 투자 = 10년 투자 합계(유형+무형) − 성장 투자. 성장 투자 = (최근 5년 유형자산 ÷ 매출 평균) × 10년 동안 는 매출. 매출이 줄었으면 성장 투자 0. 0보다 작아지지 않는다. 상각비만큼 올려 잡지 않는다.
  - 기록이 10년이 안 되면 있는 해를 다 쓰고 몇 년치인지 밝힌다. 3년이 안 되면 계산하지 않는다. 5년이 안 되면 믿음이 낮다고 알린다.
  - 금융사(은행·보험·증권)에는 쓰지 않는다.
  - ROIC = 세후 영업이익 ÷ 장사에 묶인 돈(유형·사용권·무형자산 + 매출채권 + 재고 + 리스채권 − 매입채무, 연초와 연말 평균), 최근 5년 평균. 적자 해는 뺀다.
  - 회사 기록 성장률 = 주당순이익 10년(처음 세 해의 가운데 값 → 마지막 세 해의 가운데 값)과 5년(5년 앞 세 해의 가운데 값 → 마지막 세 해의 가운데 값)의 평균, 10년 기록보다 높이지 않는다. 흑자가 5년이 안 되면 매출로 잰다(첫해 → 최근 12개월).
장비를 사서 빌려주는 회사(--fin): 빌려주는 트럭·중장비의 상각비는 이익에 더해지는데 그 장비를 산 돈은 설비투자 줄에 없어 안 빠진다. 그래서 주주이익이 부푼다(파카는 첫 매수선이 약 25% 높게 나왔다).
  빌려줄 장비를 산 돈이 설비투자의 10% 이상이면(한국은 재무상태표에 따로 적은 운용리스·렌탈 자산이 유형자산의 10% 이상이어도) 가격선을 내지 않고 멈춘다. 10%는 정해 둔 값이다.
  그때는 공시에서 빌려주는 장비의 상각비(따로 없으면 그 장비를 가진 금융 부문의 상각비)를 10년치 찾아 fin.json에 넣는다: {"unit": 1000000, "da": {"2016": 537.2, …}}. 추정해서 채우지 않는다. 빠진 해는 상각비·설비투자를 재는 해에서 뺀다.
  장비가 지금만큼 유지된다고 보고, 더하는 상각비와 새로 사는 돈이 서로 지워진다고 여기는 것이다. 금융이 번 순이익은 주주 몫이므로 빼지 않는다.
자기 제품을 렌탈로 파는 회사(코웨이 등): 계약한 해에 이익을 먼저 잡고 돈은 몇 년에 걸쳐 받는다. 아직 못 받은 리스채권을 외상값처럼 장사에 묶인 돈(ROIC)에 넣는다. 안 넣으면 크는 데 드는 돈이 빠져 매수선이 높게 나온다. 렌탈자산을 산 돈을 영업활동에 적는 회사는 그 돈도 설비투자에 더한다. 한국 공시만 자동이다.
돈만 빌려주는 회사(할부·대출 채권이 자산의 10% 이상): 상각비 문제가 없으므로 가격선을 그대로 내고, ROIC에 금융 이익이 섞였다는 것만 알린다. 자산 10%는 사업부를 따로 공시하는 회계기준(IFRS 8, ASC 280)의 선이다.
now: 최근 12개월 순이익률이 계산에 쓴 평소 값보다 5분의 1 넘게 낮으면, 그 이익률이 계속될 때의 첫 매수선(요구수익률 12%, --r로 바꿈)도 함께 낸다. 카드 맨 위에 한 줄로 나온다. 매수선은 바꾸지 않는다. 5분의 1은 정해 둔 값이다.
now_capex: 최근 12개월 설비투자가 매출의 몇 %인지가 10년치의 1.5배를 넘고, 그 투자가 계속되면 주주이익이 5분의 1 넘게 줄 때, 그때의 첫 매수선도 함께 낸다. 최근 유지 투자도 같은 식(투자 − 설비÷매출 × 1년 동안 는 매출)으로 잰다. 10년을 통째로 더하면 갑자기 커진 투자가 묽어지기 때문이다. 이것도 보여 주기만 한다. 1.5배와 5분의 1은 정해 둔 값이다.
spike: 순이익률이 평소의 2배를 넘거나 평소만큼 적자로 튄 해. 계산에는 쓰지 않고, 평소를 넘은 몫(extra)을 카드에서 다른 색으로 칠하는 데만 쓴다."""
import argparse, json, pathlib, statistics as st
import filings as fl
import price_lines as pl

FIN = {"KR": ("64", "65", "66"), "US": ("60", "61", "62", "63")}
SPIKE = 2.0
MIX = .1  # 빌려주는 장비나 대출이 크다고 보는 선
LOW = .8  # 최근 이익률이 평소의 80% 아래면 now를 낸다


def mean(x): return sum(x) / len(x) if x else None


def cagr(a, b, n): return (b / a) ** (1 / n) - 1 if a and b and a > 0 and b > 0 and n > 0 else None


def left(r):
    """실제로 남은 돈 = 영업현금흐름 − 설비·무형자산 취득 − 리스원금 − 주식보상. 영업활동에서 이미 빠진 렌탈자산 구입비는 두 번 빼지 않는다."""
    return None if None in (r.get("cfo"), r.get("capex")) else r["cfo"] - (r["capex"] - (r.get("rent_buy") or 0)) - (r.get("lease") or 0) - (r.get("sbc") or 0)


def cash_left(D):
    """순이익 100 가운데 실제로 남은 돈. P/TBV 카드(tbv.py --card)도 같은 계산을 쓴다. 자료가 3년이 안 되면 None."""
    A = [r for r in D["annual"] if r.get("rev") and r.get("ni") is not None and left(r) is not None]
    if len(A) < 3: return None
    t = {k: fl.ttm(D, k) for k in ("rev", "ni", "cfo", "capex", "lease", "sbc")} if D.get("quarters") else {"rev": None}
    if t["rev"] is None: t = {**A[-1]}
    t["rent_buy"] = A[-1].get("rent_buy"); tl, L = left(t), A[-5:]; n = sum(r["ni"] for r in L)
    return {"years": len(L), "per100": round(sum(left(r) for r in L) / n * 100) if n > 0 else None, "last": round(tl / t["ni"] * 100) if tl is not None and t["ni"] and t["ni"] > 0 else None}


def split(D, fin):
    """빌려주는 장비의 상각비를 뺀 기록을 만든다. 숫자를 못 찾은 해는 비운다."""
    m = {int(k): v * fin.get("unit", 1) for k, v in (fin.get("da") or {}).items() if v is not None}
    A = [{**r, "da": None if r.get("da") is None or r["fy"] not in m else r["da"] - m[r["fy"]]} for r in D["annual"]]
    if any(r["da"] is not None and r["da"] < 0 for r in A): raise SystemExit("빌려주는 장비의 상각비가 회사 전체보다 크다: fin.json의 단위를 확인")
    return {**D, "annual": A}


def build(D, r_=.12, fin=None):
    notes, warn = [], []
    mx = D.get("mixed") or {}; lent, rented = mx.get("recv", 0) >= MIX, mx.get("rent", 0) >= MIX; stop = rented and not fin
    if fin: D = split(D, fin); notes.append("빌려주는 장비의 상각비를 빼고 주주이익을 잼(산 돈이 설비투자에 안 들어 있어서). 실제로 남은 돈에는 그 장비를 산 돈이 안 빠져 있다")
    elif stop: warn.append(f"빌려주는 장비가 많아 아직 못 잼(설비와 견줘 {mx['rent']:.0%}): 공시에서 그 장비의 상각비를 찾아 --fin으로 넣어야 가격선을 낸다")
    if lent: warn.append(f"할부·대출 채권이 자산의 {mx['recv']:.0%}: ROIC에 금융이 번 돈이 섞여 실제와 다를 수 있다. 가격선은 그대로 냈다" if not stop else f"할부·대출 채권이 자산의 {mx['recv']:.0%}: ROIC에도 금융이 번 돈이 섞여 있다")
    if mx.get("lease", 0) >= MIX: warn.append(f"렌탈로 팔고 나눠 받을 돈이 자산의 {mx['lease']:.0%}: 이익이 현금보다 먼저 잡힌다. 이 돈을 장사에 묶인 돈으로 보고 쟀다")
    A = [r for r in D["annual"] if r["rev"] and r["ni"] is not None and r.get("sh")]
    A = [r for k, r in enumerate(A) if not (k == 0 and len(A) > 1 and r["rev"] < .5 * A[1]["rev"])]  # 상장·분할 첫해처럼 몇 달치뿐인 해
    all_, W = A, A[-10:]
    if len(W) < 3: raise SystemExit("연간 기록이 3년이 안 돼 계산하지 않는다")
    if len(W) < 10: notes.append(f"순이익률 기록 {len(W)}년")
    t = {k: fl.ttm(D, k) for k in ("rev", "ni", "op", "cfo", "capex", "lease", "sbc")}
    if t["rev"] is None: t = {k: A[-1][k] for k in t}; notes.append("최근 12개월을 만들지 못해 지난 사업연도로 계산")
    rev, prev = t["rev"], {r["fy"]: r["rev"] for r in all_}
    m = {r["fy"]: r["ni"] / r["rev"] for r in W}
    P5 = [r["ppe"] / r["rev"] for r in W[-5:] if r["ppe"]]
    dens = mean(P5) or 0.0
    K = [r for r in W if None not in (r["da"], r["capex"]) and r["fy"] - 1 in prev]  # 앞 해 매출을 알아야 는 매출을 안다
    if len(K) < 2: raise SystemExit("상각비나 투자 금액을 2년치도 못 구해 계산하지 않는다: " + " · ".join(D["notes"]))
    if len(K) < 10: notes.append(f"상각비·유지 투자·리스원금은 {K[0]['fy']}~{K[-1]['fy']}년 {len(K)}개 해로 잼")
    if len(K) < 5: warn.append(f"설비투자 기록이 {len(K)}년뿐이라 유지 투자가 크게 빗나갈 수 있다: 가격선의 믿음이 낮다")
    tot = lambda k: sum(r[k] or 0 for r in K); sales = tot("rev")
    grow = dens * max(0.0, sum(r["rev"] - prev[r["fy"] - 1] for r in K))
    da, mt, ls = tot("da") / sales * rev, max(0.0, tot("capex") - grow) / sales * rev, tot("lease") / sales * rev
    if mt == 0: notes.append("기록 전체로 봐도 투자가 는 매출에 필요한 설비보다 적어 유지 투자가 0으로 나옴: 주주이익이 후하게 잡혔을 수 있다")
    sh = (D["quarters"][-1] if D["quarters"] and D["quarters"][-1].get("sh") and D["quarters"][-1]["end"] > A[-1]["end"] else A[-1])["sh"]
    m10 = st.median(m.values()); m5 = st.median(list(m.values())[-5:]); mid = min((m10 + m5) / 2, m10); norm = mid * rev
    c0 = (norm + da - mt - ls) / sh
    # 크게 튄 해
    spike = {}
    for r in W:
        x = m[r["fy"]]
        if mid > 0 and (x > SPIKE * mid or x < -mid): spike[r["fy"]] = (x - mid) * r["rev"] / r["sh"]
    if spike: notes.append(f"순이익이 크게 튄 해: {', '.join(map(str, spike))}. 보통 때 순이익과 성장률을 가운데 값으로 재므로 거의 영향이 없다")
    # ROIC
    ro = []
    for r in W[-5:]:
        p = next((a for a in all_ if a["fy"] == r["fy"] - 1), None)
        if not p or not r["op"] or r["op"] <= 0 or not r["ic"] or not p["ic"] or r["ic"] + p["ic"] <= 0: continue
        x = (r["tax"] or 0) / r["pbt"] if r["pbt"] else .22
        ro.append(r["op"] * (1 - (x if .05 <= x <= .35 else .22)) / ((r["ic"] + p["ic"]) / 2))
    roic = mean(ro)
    if not ro: warn.append("ROIC를 못 구함: 장사에 묶인 돈을 공시에서 직접 확인해야 가격선을 낼 수 있다")
    elif len(ro) < 3: notes.append(f"ROIC 기록 {len(ro)}년뿐: 믿음이 낮다")
    # 성장률: 주당순이익(순이익 ÷ 그해 주식 수, 분할 보정)
    e = {r["fy"]: (r["eps"] if r["eps"] and r["ni"] and .5 < r["eps"] * r["sh"] / r["ni"] < 2 else r["ni"] / r["sh"]) for r in W}
    ys = sorted(e)
    md = lambda k: st.median(e[y] for y in k)  # 한 해만 튄 이익이 양 끝에 걸려도 흔들리지 않게
    g10 = cagr(md(ys[:3]), md(ys[-3:]), ys[-2] - ys[1]) if len(ys) >= 6 else None
    g5 = cagr(md(ys[-8:-5]), md(ys[-3:]), ys[-2] - ys[-7]) if len(ys) >= 8 else None
    g = None if sum(v > 0 for v in e.values()) < 5 or g10 is None and g5 is None else min((g10 + g5) / 2, g10) if None not in (g10, g5) else g10 if g10 is not None else g5
    if g is not None:
        src = "주당순이익 " + " · ".join(f"{n} {v:.1%}" for n, v in (("10년", g10), ("5년", g5)) if v is not None)
    else:
        end = D["quarters"][-1]["end"] if D["quarters"] and D["quarters"][-1]["end"] > A[-1]["end"] and rev != A[-1]["rev"] else A[-1]["end"]
        n = (int(end[:4]) + int(end[5:7]) / 12) - (int(W[0]["end"][:4]) + int(W[0]["end"][5:7]) / 12)
        g = cagr(W[0]["rev"], rev, n) or 0.0; src = f"매출 {W[0]['fy']}년 → 최근 12개월 {g:.1%}"; notes.append("흑자 기록이 짧거나 끊겨 성장률을 매출로 잼")
    if g <= 0: warn.append("기록 성장률이 0% 이하: 가격을 재기 전에 걸러야 하는 회사")
    # 실제로 남은 돈
    L = {r["fy"]: left(r) for r in W}
    oe = {r["fy"]: L[r["fy"]] / r["sh"] for r in W if L[r["fy"]] is not None}
    last5 = [r for r in W[-5:] if L[r["fy"]] is not None]; n5 = sum(r["ni"] for r in last5)
    t["rent_buy"] = A[-1].get("rent_buy")  # 영업활동에서 이미 빠진 렌탈자산 구입비를 두 번 빼지 않는다
    tl = left(t)
    cash = {"years": len(last5), "per100": round(sum(L[r["fy"]] for r in last5) / n5 * 100) if n5 > 0 else None, "last": round(tl / t["ni"] * 100) if tl is not None and t["ni"] and t["ni"] > 0 else None}
    ends = lambda d: [cagr(mean([d[y] for y in k[:3]]), mean([d[y] for y in k[-3:]]), k[-2] - k[1]) if len(k := sorted(d)) >= 6 else None, cagr(mean([d[y] for y in k[-6:-4]]), mean([d[y] for y in k[-2:]]), 4) if len(k) >= 6 else None]
    T = [r for r in W[-3:] if r.get("dep") and r.get("capex_p") is not None]
    if len(T) == 3 and sum(r["capex_p"] for r in T) < sum(r["dep"] for r in T):
        warn.append("최근 3년 동안 설비가 닳는 것보다 투자를 적게 했어요. 투자를 미루는 중이면 주주이익이 실제보다 좋아 보일 수 있어요." + (" 매출도 줄고 있어요." if T[-1]["rev"] < T[0]["rev"] else ""))
    if c0 <= 0: warn.append("주주이익이 0 이하: 역DCF로 재지 않는다")
    if roic is not None and g >= roic: warn.append("기록 성장률이 ROIC 이상: 기록이나 ROIC를 다시 확인")
    dig = 0 if D["unit"] == "원" else 2
    now = nowc = None
    base = tot("capex") / sales
    old = fl.ttm({**D, "annual": [a for a in D["annual"] if a["fy"] < all_[-1]["fy"]], "quarters": D["quarters"][:-1]}, "rev") if len(D["quarters"]) > 1 and D["quarters"][-1]["end"] > A[-1]["end"] else prev.get(A[-1]["fy"] - 1)
    if t["capex"] is not None and old and c0 > 0 and roic and 0 < g < roic and t["capex"] / rev > 1.5 * base:
        m1 = max(0.0, t["capex"] - dens * max(0.0, rev - old)); c2 = (norm + da - m1 - ls) / sh
        if c2 < LOW * c0: nowc = {"ratio": round(t["capex"] / rev, 4), "usual": round(base, 4), "keep": round(m1 / 1e6, 1), "c0": round(c2, 3), "line": round(pl.value(c2, g, roic, r_, fade=.03, hold=pl.HOLD), dig) if c2 > 0 else None}
    tm = t["ni"] / rev if t["ni"] is not None else None
    if tm is not None and mid > 0 and tm < LOW * mid and c0 > 0 and roic and 0 < g < roic:
        c1 = (tm * rev + da - mt - ls) / sh
        now = {"margin": round(tm, 4), "used": round(mid, 4), "c0": round(c1, 3), "line": round(pl.value(c1, g, roic, r_, fade=.03, hold=pl.HOLD), dig) if c1 > 0 else None}
    if stop: now = nowc = None
    rd = lambda v: None if v is None else round(v, dig) if dig else round(v)
    f4 = lambda v: None if v is None else round(v, 4)
    newer = D["quarters"] and D["quarters"][-1]["end"] > A[-1]["end"]
    return {"name": D["name"], "ind": D["ind"], "unit": D["unit"], "asof": (D["quarters"][-1] if newer else A[-1])["end"], "years": f"{W[0]['fy']}~{W[-1]['fy']}",
        "c0": round(c0, 1 if not dig else 3), "growth": f4(g), "growth_src": src, "roic": f4(roic), "norm_eps": rd(norm / sh), "shares": round(sh),
        "capex_years": {"years": f"{K[0]['fy']}~{K[-1]['fy']}", "n": len(K), "total": round(tot("capex") / 1e6, 1), "growth": round(grow / 1e6, 1)},
        "parts": {k: round(v / 1e6, 1) for k, v in (("매출", rev), ("보통 때 순이익", norm), ("상각비", da), ("유지 투자", mt), ("리스원금", ls), ("최근 12개월 순이익", t["ni"] or 0))}, "margin": f4(mid), "margin_10y": f4(m10), "margin_5y": f4(m5), "margin_mean": f4(mean(list(m.values()))),
        "spike": {str(y): rd(v) for y, v in spike.items()}, 
        "card": {"rows": [[y, rd(e[y])] for y in ys], "oe_rows": [[y, rd(v)] for y, v in oe.items()], "extra": [[y, rd(v)] for y, v in spike.items() if v > 0], "extra_label": "주황 = 평소보다 크게 튄 몫",
                 **({"ttm": {"eps": rd(t["ni"] / sh), "oe": rd(None if tl is None else tl / sh), "asof": D["quarters"][-1]["end"]}} if newer and t["ni"] is not None else {}),
                 "compare": {"net_income": [f4(g10), f4(g5)], "owner_earnings": [f4(v) for v in ends(oe)]}},
        "mixed": {**mx, "stop": stop, "lent": lent, "split": bool(fin)}, "cash": cash, "now": now, "now_capex": nowc, "warn": warn, "notes": notes + D["notes"], "next": None if stop or c0 <= 0 or not roic or not 0 < g < roic else f"price_lines.py dcf --c0 {round(c0, 3)} --growth {f4(g)} --roic {f4(roic)} --r 0.12"}


def self_test():
    def r(y, rev, ni, **k):
        return {"fy": y, "end": f"{y}-12-31", "rev": rev, "ni": ni, "op": ni * 1.25, "pbt": ni * 1.25, "tax": ni * .25, "da": rev * .05, "dep": rev * .04, "capex": rev * .06, "capex_p": rev * .05, "lease": rev * .01, "cfo": ni + rev * .05, "sbc": 0, "ppe": rev * .5, "ic": rev * .5, "sh": 10, "eps": None, **k}
    D = {"name": "가", "ind": {}, "unit": "달러", "notes": [], "quarters": [], "annual": [r(y, 1000, 100) for y in range(2015, 2026)]}
    o = build(D)
    assert abs(o["c0"] - (100 + 50 - 60 - 10) / 10) < 1e-9 and o["growth"] == 0 and abs(o["roic"] - .2) < 1e-9 and not o["spike"]
    assert o["cash"]["per100"] == 80 and cash_left(D) == o["cash"]
    D["annual"][5] = r(2020, 1000, 500); o = build(D)
    assert o["spike"] == {"2020": 40} and o["c0"] == 8 and o["growth"] == 0 and o["card"]["extra"] == [[2020, 40]]
    D["annual"][5] = r(2020, 1000, -150); assert build(D)["spike"] == {"2020": -25}
    G = {**D, "annual": [r(y, 1000 * 1.1 ** (y - 2015), 100 * 1.1 ** (y - 2015)) for y in range(2015, 2026)]}; o = build(G)
    assert abs(o["growth"] - .1) < 1e-3 and 10 < o["c0"] * 10 / (1000 * 1.1 ** 10) * 100 < 13.6
    q = lambda y, v: {**r(y, v, v / 10), "end": f"{y}-09-30", "quarter": True}
    D["annual"][5] = r(2020, 1000, 100); D["quarters"] = [q(2025, 700), q(2026, 900)]
    assert build(D)["parts"]["매출"] == round(1200 / 1e6, 1) and fl.ttm(D, "rev") == 1200
    H = {**G, "annual": [dict(x) for x in G["annual"]]}; assert build(H)["now"] is None
    H["annual"][-1]["ni"] *= .5; w = build(H); assert w["now"]["line"] < pl.value(w["c0"], w["growth"], w["roic"], fade=.03, hold=pl.HOLD) and abs(w["now"]["margin"] - .05) < 1e-6
    H = {**G, "annual": [dict(x) for x in G["annual"]]}; assert build(H)["now_capex"] is None
    H["annual"][-1]["capex"] *= 2.2; w = build(H); assert w["now_capex"]["line"] < pl.value(w["c0"], w["growth"], w["roic"], fade=.03, hold=pl.HOLD) and w["now"] is None
    H = {**G, "annual": [{**x, "ni": x["rev"] * (.2 if x["fy"] < 2021 else .1)} for x in G["annual"]]}; w = build(H); assert abs(w["margin"] - .125) < 1e-9  # 꺾인 회사: 10년 .15, 5년 .10의 평균
    H = {**G, "annual": [{**x, "ni": x["rev"] * (.1 if x["fy"] < 2021 else .2)} for x in G["annual"]]}; w = build(H); assert w["margin"] == w["margin_10y"] < w["margin_5y"]  # 요즘만 좋은 회사: 10년에서 멈춤
    M = {**G, "mixed": {"recv": 0, "rent": .5}}; L = {**G, "mixed": {"recv": .3, "rent": 0}}; o, w, l = build(G), build(M), build(L)
    assert w["next"] is None and w["warn"] and l["next"] == o["next"] and l["c0"] == o["c0"] and l["warn"] and not o["warn"]
    f = {"da": {str(y): 10 for y in range(2015, 2026)}}; w = build(M, fin=f); assert w["next"] and w["c0"] < o["c0"] and w["roic"] == o["roic"] and w["growth"] == o["growth"]
    del f["da"]["2020"]; assert build(M, fin=f)["capex_years"]["n"] == 9
    R = {**G, "annual": [{**x, "capex": x["capex"] + 7, "rent_buy": 7} for x in G["annual"]]}; assert build(R)["cash"]["per100"] == build(G)["cash"]["per100"] and build(R)["c0"] < build(G)["c0"]
    print("owner_earnings tests pass")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("land", nargs="?"); ap.add_argument("tick", nargs="?"); ap.add_argument("--out", default="oe.json"); ap.add_argument("--cache", default="filings"); ap.add_argument("--r", type=float, default=.12, help="요구수익률"); ap.add_argument("--fin", help="빌려주는 장비의 상각비 파일"); ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test: return self_test()
    if (a.land or "").upper() not in ("KR", "US", "HK", "CN") or not a.tick: ap.error("KR, US, HK, CN 가운데 하나와 종목코드. 다른 나라는 공시를 보고 직접 계산한다")
    D = fl.load(a.land, a.tick, a.cache)
    if D.get("light"): raise SystemExit("이 회사는 순유형자산만 자동으로 받는다. 주주이익은 공시를 보고 직접 넣는다")
    c = str(D["ind"]["code"] or "")
    if c.startswith(FIN.get(a.land.upper(), ("-",))) or any(w in (D["ind"].get("industry") or "") for w in ("银行", "保险", "证券", "金融")): print("주의: 금융사·지주회사 업종 코드다. 은행·보험·증권이면 이 계산을 쓰지 않는다", file=__import__("sys").stderr)
    o = build(D, a.r, json.loads(pathlib.Path(a.fin).read_text("utf8")) if a.fin else None); pathlib.Path(a.out).write_text(json.dumps(o, ensure_ascii=False), "utf8"); print(json.dumps(o, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
