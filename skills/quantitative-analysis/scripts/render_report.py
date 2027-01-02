#!/usr/bin/env python3
"""양적분석 보고서 한 장을 만든다: 수익성 · 성장성 · 안전성 · 자본배분 · 가격.
칸 이름, 순서, 판정은 이 파일이 정한다. 숫자와 글은 report.json에서 온다.
  python3 render_report.py report.json --out report.html
  python3 render_report.py --self-test

report.json:
{"name":"회사", "code":"000000.KS", "lang":"ko", "sub":"2026-01-02 종가 10,000원 · 시가총액 1조 원 · 2025년 3분기 보고서까지", "headline":"한 줄 결론",
 "judge":{"r":0.12, "financial":false,
   "ret":0.17,                            최근 ROIC. 금융사는 ROE
   "ret_mid":0.15, "ret_years":10,        ROIC의 10년 가운데 값과 햇수. 역DCF 회사에서 참고로 보여 준다. P/TBV로 보는 회사는 ret과 ret_mid 대신 rote를 넣는다
   "eps_g10":0.095, "eps_g5":0.06, "rev_g5":0.169, "inflation":0.03,   주당순이익 성장률, 매출 5년 성장률(처음 해 → 마지막 해). 못 구하면 null
   "cover":126, "no_interest":false, "losses":0, "borrow":0.03,   이자보상배율, 10년 중 적자 횟수, 빌린 돈 비율 = 이자 내는 빚(리스 포함) ÷ (그 빚 + 자본)
   "cover_worst":40, "cover_floor":4, "borrow_worst":0.10,   지금을 뺀 지난 10년 중 가장 낮았던 이자보상배율, 그 해에 넘어야 할 선(기본 4), 가장 높았던 빌린 돈 비율
   "capital":{"name":"CET1","now":0.109,"floor":0.10,"trend":[0.116,0.114,0.112,0.112,0.109], "floor_next":[0.105,"2027년 1월"], "base":18240, "mcap":3250, "unit":"억 달러"},   금융사만: 지금 자본비율, 그 회사가 지켜야 할 최소 비율, 최근 분기 흐름(오래된 것부터). 최소 비율의 1.1배 이상이면 넉넉함. base는 위험가중자산(보험은 요구자본), mcap은 같은 단위의 시가총액이고 넣으면 주주환원 여력이 나온다. floor_next는 곧 바뀔 최소 비율
   "dollar":1.35, "inc":0.084,            1달러 테스트, 증분 ROE
   "keep":{"from":2020,"to":2025,"kept":100,"mcap":[300,435],"ni":[30,45],"unit":"억 원"},   자본배분 그림. capital_allocation.py가 찍어 주는 keep을 그대로 넣고 unit만 적는다. dollar, inc와 안 맞으면 멈춘다
   "loss_years":[2020], "span":[2016,2025],   안전성 그림의 10년 적자 칸. 적자였던 해와 살펴본 첫 해·마지막 해
   "price":47200, "buy_line":46688,       매수선은 price_lines.py 값
   "industry":{"name":"국내 경쟁사 3곳", "ret":0.21, "ret_mid":0.18, "rev_g5":0.18, "borrow":0.35, "cover":12}},   같은 방법으로 잰 업종 값. 없는 것은 null. P/TBV로 보는 회사는 ret과 ret_mid(같은 10년의 가운데 값) 모두 ROTE로 잰다. "peers":[["회사", 10년 ROTE, 최근 ROTE, 지금 배수], ...]를 넣으면 가격 칸에 견주는 표가 나온다
 "rote":"rote.json",                         P/TBV 회사만. rote.py가 저장한 파일(같은 폴더). 수익성의 대표 숫자이자 판정 숫자가 되고, 가격 칸에 "지금 사면 1년에 몇 %"가 나온다. 역DCF 회사면 무시한다
 "figures":"fig.json",                       figures.py가 저장한 파일(같은 폴더). judge의 수익성·성장성·안전성 숫자와 industry를 채운다. 같은 이름을 judge에 손으로 적어도 이 파일이 이긴다(null인 것만 손으로 적은 값을 쓴다)
 "auto":"oe.json",                          owner_earnings.py가 저장한 파일(P/TBV 회사는 true). 수익성·성장성·안전성·가격의 반복되는 그래프와 표를 figures와 이 파일로 스스로 채운다. 무엇이 채워지는지는 autofill.py 맨 위. 같은 것을 blocks에 손으로 적지 않는다
 "alloc":"alloc.json",                       allocation.py가 저장한 파일(같은 폴더). 자본배분 칸의 dollar·inc·keep을 채우고, 번 돈을 쓴 곳 표를 붙인다
 "check":"check.json",                       quarter_check.py가 저장한 파일(같은 폴더). 최근 분기가 평소와 크게 다를 때만 수익성 칸 맨 위에 알림이 나온다
 "drivers":"drivers.json",                   drivers.py가 저장한 파일(같은 폴더). 3년 사이 버는 힘이 크게 변했을 때만 수익성 칸에 어디가 변했는지 나온다
 "runway":"runway.json",                     runway.py가 저장한 파일(같은 폴더). 안전성 칸에 버티는 힘(현금, 1년 안에 갚을 빚, 나쁜 해)이 나온다. 판정에는 안 쓴다
 "emp":"emp.json",                           employees.py가 저장한 파일(같은 폴더). 수익성 칸의 자세히에 직원 한 명당 숫자가 붙는다. 판정에는 안 쓴다
 "acq":"acq.json",                           인수가 많은 회사만. acquisition.py가 저장한 파일(같은 폴더). 수익성 칸 끝에 '인수 성적' 그림이 붙는다. show가 false면 아무것도 안 나온다. 수익성 판정은 바꾸지 않는다
 "sections":{"profit":{"summary":"한눈에 보기 한 줄","answer":"답 한두 문장","blocks":[...]}, "growth":{}, "safety":{}, "capital":{}, "price":{}},
 "lines":"lines.json",                       price_lines.py가 저장한 파일(report.json과 같은 폴더). 마지막 칸의 세로 자와 가격 판정에 쓴다. 이것을 넣으면 judge의 price와 buy_line은 이 파일 값으로 바뀐다
 "handoff":[["어떤 자로 잴까","역DCF"]], "unknown":["..."], "method":["..."],
 "sources":[["무엇","어디서","주소","자료 날짜"], ...]}   재무제표·주가·업종 비교 세 줄은 꼭 넣는다. 주소가 없으면 "". 날짜는 자료가 나온 날이나 기준일. 규칙은 references/sources.md
blocks (글에는 **굵게**만 쓸 수 있다):
 {"t":"lines","title":"","years":[2016],"series":[["장사 돈",[40.1],"b"]],"rule":12,"note":""}   색 b g r
 {"t":"pair","years":[2016],"eps":[1248],"oe":[722],"ttm":{"eps":1300,"oe":800,"asof":"2026-09-30"},"note":""}    주당순이익과 주당 주주이익, 같은 눈금. ttm은 최근 12개월(사업보고서가 가장 최신이면 뺀다)
 {"t":"bars","title":"","years":[2016],"v":[1],"color":"b","note":""}
 {"t":"table","head":["",""],"rows":[["",""]],"num":true}
 {"t":"band","title":"","min":6.4,"med":10,"max":23.6,"now":15.2,"rank":0.93}
 {"t":"text","s":""} {"t":"note","s":""} {"t":"box","title":"","s":""} {"t":"more","title":"","blocks":[]}
"""
import argparse, html, json, math, os, re, sys

W = 400
COL = {"b": "var(--b)", "g": "var(--g)", "r": "var(--r)"}
NAMES = [("profit", "수익성", "잘 벌고, 번 돈이 실제로 남나", "Profitability", "Does it earn well, and does the money stay?"),
         ("growth", "성장성", "얼마나 크고 있나", "Growth", "How fast is it growing?"),
         ("safety", "안전성", "나쁜 해가 와도 버티나", "Safety", "Can it survive a bad year?"),
         ("capital", "자본배분", "남긴 돈을 잘 굴렸나", "Capital allocation", "Did the money it kept work hard?"),
         ("price", "가격", "지금 싼가, 싸 보이는 함정은 아닌가", "Price", "Is it cheap now, or a trap that looks cheap?")]
GOOD, MIX, WEAK, NA = ("좋음", "Good", "g"), ("엇갈림", "Mixed", "o"), ("약함", "Weak", "r"), ("잴 수 없음", "Can't be judged", "n")
PASS, FAIL = ("통과", "Pass", "g"), ("미달", "Below", "r")


def rote_of(j):
    """P/TBV 회사의 순유형자산 수익률. 없거나 역DCF 회사면 None."""
    q = j.get("rote") or {}
    return q if q.get("last") is not None and (j.get("lines") or {}).get("mode") == "P/TBV" else None


def earn(j):
    """수익성을 무엇으로 판정하나. P/TBV 회사는 업황을 타므로 10년 가운데 값, 역DCF 회사는 강점이 약해지는지 봐야 하므로 최근 값."""
    ind, q = j.get("industry") or {}, rote_of(j)
    book = j.get("financial") or (j.get("lines") or {}).get("mode") == "P/TBV"
    last = q["last"] if q else j.get("ret")
    mid = q.get("mid") if q else j.get("ret_mid") if (j.get("ret_years") or 0) >= 5 else None
    yrs = q.get("years") if q else j.get("ret_years")
    use = bool(book and mid is not None)
    return dict(book=book, mid=use, a=mid if use else last, peer=ind.get("ret_mid") if use else ind.get("ret"), last=last, med=mid, years=yrs,
                weak=bool(use and last is not None and mid > 0 and last < mid / 2))


def judge(j):
    """칸마다 (판정, [무엇이 맞고 틀렸나]). 두 잣대로 본다: 요구수익률·물가 같은 고정된 선, 그리고 같은 업종."""
    r, inf, ind, out = j.get("r", .12), j.get("inflation", .03), j.get("industry") or {}, {}

    def two(own, own_txt, peer, peer_txt):
        """own·peer: True/False/None(모름)"""
        why = [(*(own_txt[0 if own else 1] if own is not None else own_txt[2]), own), (*(peer_txt[0 if peer else 1] if peer is not None else ("업종 비교 안 함", "industry not compared")), peer)]
        if own is None:
            return NA, why
        if peer is None:
            return PASS if own else FAIL, why
        return (WEAK, MIX, GOOD)[own + peer], why

    cmp_ = lambda a, b, f: None if a is None or b is None else f(a, b)
    e = earn(j)
    a = e["a"]
    out["profit"] = two(None if a is None else a >= r, (("요구수익률 넘음", "above your required return"), ("요구수익률에 못 미침", "below your required return"), ("수익률 확인 불가", "return not verified")),
                        cmp_(a, e["peer"], lambda x, y: x > y), (("업종보다 높음", "above the industry"), ("업종보다 낮음", "below the industry")))
    if e["weak"]:
        out["profit"][1].append(("지금은 평소의 절반도 못 번다", "now earning less than half its usual rate", False))
    g = [x for x in (j.get("eps_g10"), j.get("eps_g5")) if x is not None]
    out["growth"] = two(None if len(g) < 2 else min(g) > inf, (("물가보다 빠름", "faster than inflation"), ("물가보다 느림", "slower than inflation"), ("성장률 확인 불가", "growth not verified")),
                        cmp_(j.get("rev_g5"), ind.get("rev_g5"), lambda x, y: x > y), (("매출은 업종보다 빠름", "sales growing faster than the industry"), ("매출은 업종보다 느림", "sales growing slower than the industry")))
    loss = j.get("losses")
    if j.get("financial"):
        q = j.get("capital") or {}
        ok = q["now"] >= q["floor"] * 1.1 - 1e-9 if None not in (q.get("now"), q.get("floor")) else None; own = None if ok is None or loss is None else bool(ok and loss == 0)
        txt = (("자본 넉넉, 적자 없음", "well capitalized, no loss years"), ("10년 안에 적자 있었음", "had loss years") if loss else ("최소 자본비율보다 낮음", "below its required capital ratio") if q and None not in (q.get("now"), q.get("floor")) and q["now"] < q["floor"] else ("자본 여유가 얇음", "thin capital cushion"), ("자본비율 확인 불가", "capital ratio not verified"))
    else:
        c = j.get("cover"); free = j.get("no_interest")
        cw, fl, b, bw = j.get("cover_worst"), j.get("cover_floor", 4), j.get("borrow"), j.get("borrow_worst")
        low = min([x for x in (c, cw) if x is not None], default=None)
        new_low = bool((not free and cw is not None and c is not None and c < cw) or (b is not None and bw is not None and b > bw))
        thin = not free and low is not None and low < fl
        if loss or thin or new_low:
            own = False
        else:
            own = None if loss is None or (not free and (c is None or cw is None)) else True
        bad = ("10년 안에 적자 있었음", "had loss years") if loss else ("지금이 10년 중 최악", "worse now than any of the past ten years") if new_low else ("나빴던 해엔 이자 감당 빠듯", "interest cover was thin in its worst year")
        txt = (("최악의 해에도 이자 감당, 적자 없음", "covered interest even in its worst year, no loss years"), bad, ("최악의 해 확인 불가", "worst year not verified"))
    peer, ptxt = None, (("업종보다 튼튼함", "safer than the industry"), ("업종보다 약함", "weaker than the industry"))
    if j.get("financial"):
        peer = cmp_((j.get("capital") or {}).get("now"), ind.get("capital"), lambda x, y: x > y)
        ptxt = (("업종보다 자본 많음", "more capital than the industry"), ("업종보다 자본 적음", "less capital than the industry"))
    else:
        pb = cmp_(j.get("borrow"), ind.get("borrow"), lambda x, y: x < y)
        pc = None if ind.get("cover") is None else True if j.get("no_interest") else cmp_(j.get("cover"), ind.get("cover"), lambda x, y: x > y)
        known = [x for x in (pb, pc) if x is not None]
        peer = all(known) if known else None
        if peer is False:
            ptxt = (ptxt[0], ("업종보다 빚 많고 이자 여유 적음", "more debt and thinner interest cover than the industry") if pb is False and pc is False else ("업종보다 빚 많음", "more debt than the industry") if pb is False else ("업종보다 이자 여유 적음", "thinner interest cover than the industry"))
    out["safety"] = two(own, txt, peer, ptxt)
    d, i = j.get("dollar"), j.get("inc")
    if d is None or i is None:
        out["capital"] = NA, [("유보이익이 작거나 기록이 모자람", "too little kept profit or record to judge", None)]
    else:
        out["capital"] = (WEAK, MIX, GOOD)[(d >= 1) + (i >= r)], [("1달러 테스트 통과", "passes the one-dollar test", True) if d >= 1 else ("1달러 테스트 미달", "fails the one-dollar test", False),
                                                                  ("유보이익 수익률 통과", "new money earns enough", True) if i >= r else ("유보이익 수익률 미달", "new money earns too little", False)]
    p, b = j.get("price"), j.get("buy_line")
    if not p or not b:
        out["price"] = NA, [("매수선 없음", "no buy line", None)]
    else:
        near = low = None
        if (j.get("lines") or {}).get("mode") == "P/TBV":  # 재산으로 재는 회사는 10년 최저를 지났는지로 말한다
            near, low, rec = j["lines"]["buy"]
        adj = (j.get("lines") or {}).get("adjusted")  # 성장 반영선은 금융사에만 있다
        cheap, close = (max(b, low or 0), max(b * 1.1, near or 0)) if adj else (low or b, near or b * 1.1)
        if low:
            out["price"] = (("싸다", "Cheap", "g") if p <= cheap else ("싼 편", "On the low side", "o") if p <= close else ("비싸다", "Expensive", "r")), [
                ("지금이 역대 최저", "at an all-time low", True) if p <= rec else ("10년 최저 아래", "under the 10-year low", True) if p <= low else ("성장 반영 매수선 아래", "under the growth-adjusted buy line", True) if adj and p <= b else ("쌌던 10% 구간", "in its cheapest 10%", None) if p <= close else ("쌌던 10%보다 위", "above its cheapest 10%", False)]
            return out
        out["price"] = (("싸다", "Cheap", "g") if p <= b else ("거의 제값", "Near fair", "o") if p <= b * 1.1 else ("비싸다", "Expensive", "r")), [
            ("매수선 아래", "below the buy line", True) if p <= b else ("매수선에 거의 옴", "close to the buy line", None) if p <= b * 1.1 else ("매수선 위", "above the buy line", False)]
    return out


def tx(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(s)))


def fill(d, f):
    """figures.py의 숫자로 judge를 채운다. 바뀐 것이 있으면 [이름, 손으로 적은 값, 계산 값]으로 돌려준다."""
    J, diff = d["judge"], []
    for k, v in f["judge"].items():
        if v is None and k not in ("eps_g10", "eps_g5"):
            J.setdefault(k, None)
            continue
        o = J.get(k)
        if o is not None and o != v and not (isinstance(v, (int, float)) and isinstance(o, (int, float)) and abs(o - v) <= .1 * max(abs(v), .01)):
            diff.append([k, o, v])
        J[k] = v
    if f.get("industry"):
        J["industry"] = {**(J.get("industry") or {}), **{k: v for k, v in f["industry"].items() if v is not None}}
    if f.get("rote") and not d.get("rote") and not J.get("rote"):
        d["rote"] = f["rote"]
    en = d.get("lang", "ko") == "en"
    d["unknown"] = list(d.get("unknown") or []) + [t[en] for t in f.get("tell") or []]
    if J.get("cover") is None and not J.get("no_interest") and "cover" in (f.get("missing") or []): d["unknown"].append("Interest cover: not found in the filings" if en else "이자보상배수: 공시에서 이자를 찾지 못했어요")
    return diff


def sources(d, en=False):
    """출처를 [이름, 주소, 날짜] 목록으로. 옛 형식(글 한 줄)도 받는다. 빠진 것은 화면에 드러낸다."""
    s = d.get("sources") or []
    s = [["", s, "", None]] if isinstance(s, str) else s
    none = "No source" if en else "출처 없음"
    out = [(f"{x[0]}: {x[1] or none}" if x[0] else x[1], x[2], x[3] if x[3] is None else x[3] or ("" if not x[1] else "no date" if en else "날짜 없음")) for x in ((list(x) + ["", "", ""])[:4] for x in s)]
    return out or [("No sources given" if en else "출처를 적지 않음", "", "")]


def num(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.1f}" if abs(v) >= 10 else f"{v:,.2f}"


def yr(y):
    return f"{y % 100:02d}" if isinstance(y, int) else tx(y)


def bars(xs, vs, col, top=None):
    ok = [v for v in vs if v is not None]
    top = top or max(max(ok), 0) or 1
    k, low = 120 / top, max(0, -min(ok)) * 120 / top
    dark = ' style="filter:brightness(.7)"'
    step = W / len(vs); bw = step * .62; z = 146; s = ""
    for i, (x, v) in enumerate(zip(xs, vs)):
        X = step * i + (step - bw) / 2; mid = X + bw / 2
        s += f'<text class="a" x="{mid:.1f}" y="{z + low + (34 if low else 18):.1f}">{yr(x)}</text>'
        if v is None:
            s += f'<text class="a" x="{mid:.1f}" y="{z - 5}">?</text>'
            continue
        h = max(1, abs(v) * k); y = z - h if v >= 0 else z
        s += f'<rect x="{X:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="3" fill="{COL[col] if v >= 0 else COL["r"]}"{dark if x == "TTM" else ""}/>'
        if len(vs) <= 11 or i == len(vs) - 1:
            s += f'<text class="v{" e" if i == len(vs) - 1 else ""}" x="{mid:.1f}" y="{(y - 6) if v >= 0 else y + h + 15:.1f}">{num(v)}</text>'
    return f'<svg viewBox="0 0 {W} {z + low + (42 if low else 26):.0f}">{s}</svg>'


def lines(xs, series, rule=None):
    al = [v for _, vs, _ in series for v in vs if v is not None] + ([rule] if rule is not None else [])
    mn, mx = min(al), max(al); pad = (mx - mn) * .12 or 1; mn -= pad; R = 78; k = 150 / (mx - mn); n = len(xs)
    X = lambda i: 4 + (W - R - 8) * i / max(1, n - 1); Y = lambda v: 18 + (mx - v) * k; s = ""
    if rule is not None:
        s += f'<line x1="0" x2="{W - R}" y1="{Y(rule):.1f}" y2="{Y(rule):.1f}" stroke="{COL["r"]}" stroke-dasharray="4 4" opacity=".7"/>'
    ends = []
    for name, vs, c in series:
        pts = [(X(i), Y(v)) for i, v in enumerate(vs) if v is not None]
        last = [v for v in vs if v is not None][-1]
        s += f'<polyline fill="none" stroke="{COL[c]}" stroke-width="2.2" stroke-linejoin="round" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/><circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4" fill="{COL[c]}"/>'
        ends.append([pts[-1][1], pts[-1][0], f"{name} {last:.0f}"])
    ends.sort()
    for i in range(1, len(ends)):  # 끝 글자가 겹치지 않게
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 15)
    s += "".join(f'<text class="v l" x="{x + 9:.1f}" y="{y + 4:.1f}">{tx(t)}</text>' for y, x, t in ends)
    every = max(1, round(n / 10))
    s += "".join(f'<text class="a" x="{min(max(X(i), 12), W - R - 8):.1f}" y="188">{yr(x)}</text>' for i, x in enumerate(xs) if i % every == 0)
    return f'<svg viewBox="0 0 {W} 194">{s}</svg>'


def block(b, en):
    _ = lambda ko, e: e if en else ko
    t = b["t"]
    title = f'<h3>{tx(b["title"])}</h3>' if b.get("title") and t not in ("box", "more", "band") else ""
    note = f'<p class="s">{tx(b["note"])}</p>' if b.get("note") else ""
    if t == "lines":
        return title + lines(b["years"], b["series"], b.get("rule")) + note
    if t == "bars":
        return title + bars(b["years"], b["v"], b.get("color", "b")) + note
    if t == "pair":
        m = b.get("ttm") or {}
        if m.get("eps") is not None:
            b = {**b, "years": b["years"] + ["TTM"], "eps": b["eps"] + [m["eps"]], "oe": b["oe"] + [m.get("oe")],
                 "note": _(f"TTM은 최근 12개월({m['asof'][:4]}년 {int(m['asof'][5:7])}월까지)이에요. ", f"TTM is the 12 months to {m['asof'][:7]}. ") + b.get("note", "")}
        top = max([v for v in b["eps"] + b["oe"] if v is not None] + [0]) or 1
        same = _("두 그래프는 눈금이 같아요. ", "Both charts use the same scale. ")
        return (f'<h3>{_("한 주당 순이익", "Earnings per share")}</h3>' + bars(b["years"], b["eps"], "b", top)
                + f'<h3>{_("한 주당 주주이익 (실제로 남은 돈)", "Owner earnings per share (cash actually left)")}</h3>' + bars(b["years"], b["oe"], "g", top)
                + f'<p class="s">{same}{tx(b.get("note", ""))}</p>')
    if t == "table" and len(b["head"]) == 2:  # 두 칸 표는 왼쪽 이름, 오른쪽 값
        h = b["head"]
        return title + '<div class="kvs">' + (f'<div class="kvh"><span>{tx(h[0])}</span><span>{tx(h[1])}</span></div>' if any(h) else "") + "".join(f'<div class="kv"><span>{tx(x)}</span><b>{tx(y)}</b></div>' for x, y in b["rows"]) + "</div>" + note
    if t == "table":
        cell = lambda tag, r: "<tr>" + "".join(f"<{tag}>{tx(c)}</{tag}>" for c in r) + "</tr>"
        return title + f'<div class="tw"><table class="{"num" if b.get("num") else ""}">{cell("th", b["head"])}{"".join(cell("td", r) for r in b["rows"])}</table></div>' + note
    if t == "band":
        p = lambda v: 3 + 94 * min(1, max(0, (v - b["min"]) / ((b["max"] - b["min"]) or 1)))
        x = _("배", "x")
        return (f'<div class="bd"><div class="s">{tx(b["title"])}</div><div class="trk"><i style="left:{p(b["med"]):.1f}%"></i><b style="left:{p(b["now"]):.1f}%"></b><em style="left:{min(88, max(12, p(b["now"]))):.1f}%">{_("지금", "now")} {b["now"]:.1f}{x}</em></div>'
                f'<div class="bl"><span>{_("가장 쌌을 때", "low")} {b["min"]:.1f}{x}</span><span>{_("보통", "usual")} {b["med"]:.1f}{x}</span><span>{_("가장 비쌌을 때", "high")} {b["max"]:.1f}{x}</span></div>'
                + '<p class="s">' + _(f'이 기간의 <b>{b["rank"]*100:.0f}%</b>가 지금보다 쌌거나 같았어요.', f'At or below today on <b>{b["rank"]*100:.0f}%</b> of days.') + '</p></div>')
    if t in ("text", "note"):
        return f'<p class="{"s" if t == "note" else ""}">{tx(b["s"])}</p>'
    if t == "box":
        return f'<div class="box"><b>{tx(b["title"])}</b><p>{tx(b["s"])}</p></div>'
    if t == "more":
        return f'<details><summary>{_("자세히", "More")}: {tx(b["title"])}</summary>{"".join(block(x, en) for x in b["blocks"])}</details>'
    raise SystemExit("모르는 블록: " + t)


CSS = """:root{color-scheme:light dark;--bg:light-dark(#f2f3f5,#101215);--card:light-dark(#fff,#1c1f24);--t:light-dark(#191f28,#eef0f3);--m:light-dark(#6b7684,#98a1ac);--l:light-dark(#e5e8eb,#2c3036);--tr:light-dark(#eef0f3,#2a2e34);--b:#3182f6;--bd:#1b64da;--g:light-dark(#0f8f47,#3ecb7a);--r:light-dark(#d93a3f,#ff7a7d);--o:light-dark(#c46a00,#ffb35c);--dot:#ff8a00;--v:light-dark(#7c4dff,#a78bfa)}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--t);font:14px/1.55 Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all;overflow-wrap:break-word}main{max-width:460px;margin:auto;padding:12px 12px 32px}
.c{background:var(--card);border-radius:18px;padding:18px 16px;margin:0 0 10px;scroll-margin-top:10px}h1{font-size:19px;margin:0 0 4px;line-height:1.4}h2{font-size:16px;margin:0;line-height:1.4}h3{font-size:14px;margin:18px 0 6px}p{margin:8px 0;text-wrap:pretty}.s{color:var(--m);font-size:13px}.s p,p.s{line-height:1.5}
.ln{display:flex;flex-wrap:wrap;column-gap:14px}.ans{font-weight:700;font-size:17px;line-height:1.45;margin:10px 0 2px;text-wrap:balance}
.hd{display:flex;justify-content:space-between;align-items:center;gap:10px}.ch{flex:none;font-size:12px;font-weight:600;font-style:normal;padding:3px 9px;border-radius:99px;white-space:nowrap;color:var(--k);background:color-mix(in srgb,var(--k) 13%,var(--card))}.g{--k:var(--g)}.o{--k:var(--o)}.r{--k:var(--r)}.n{--k:var(--m)}
.it{padding:12px 0;border-top:1px solid var(--l)}.it:first-child{border-top:0}.it:last-child{padding-bottom:0}.it b.h{font-size:14.5px}.it p{margin:4px 0 0}
.kv{display:flex;justify-content:space-between;align-items:baseline;gap:14px;padding:8px 0;border-top:1px solid var(--l)}.kv span{flex:none;max-width:58%;color:var(--m)}.kv b{text-align:right;text-wrap:balance}
.q{padding:10px 0;border-top:1px solid var(--l)}.q:first-child{border-top:0}.q:last-child{padding-bottom:0}.q span{display:block;font-size:12.5px;color:var(--m);margin-bottom:1px}
svg{width:100%;height:auto;display:block}ul{padding-left:18px;margin:6px 0}li{margin:4px 0;text-wrap:pretty}details{border-top:1px solid var(--l);margin-top:14px}summary{cursor:pointer;color:var(--b);padding:11px 0 2px;font-size:13.5px}a{color:var(--b)}
.why{display:flex;flex-wrap:wrap;gap:3px 14px;margin-top:10px;font-size:13px}.why span:before{content:"●";color:var(--k);font-size:9px;margin-right:5px;vertical-align:1.5px}
.big{margin-top:12px}.big b{display:block;font-size:28px;line-height:1.25;letter-spacing:-.01em}.txt{margin:10px 0 0}
.ov a{display:block;color:inherit;text-decoration:none;padding:11px 0;border-top:1px solid var(--l)}.ov a:first-child{border:0}.ov a:last-child{padding-bottom:0}.ov p{margin:2px 0 0}
.hb{display:grid;grid-template-columns:112px 1fr 52px;gap:8px;align-items:center;font-size:13px;margin:6px 0}.hb i{height:10px;background:var(--tr);border-radius:5px;overflow:hidden}.hb i u{display:block;height:100%;border-radius:5px}.hb b{text-align:right}.hbs{margin:14px 0 4px}
.tw{overflow-x:auto;margin:12px 0 0}table{border-collapse:collapse;width:100%;font-size:13.5px}th{text-align:left;color:var(--m);font-weight:500;font-size:12.5px}th,td{padding:8px 8px 8px 0;border-bottom:1px solid var(--l);vertical-align:top}tr:last-child td{border-bottom:0}.num th:not(:first-child),.num td:not(:first-child){text-align:right;white-space:nowrap;padding:8px 0 8px 6px}.num td:nth-child(2){font-weight:700}
.gp{margin:18px 0 0;padding:7px 11px;border-radius:10px;background:var(--tr);font-size:13.5px;font-weight:700}.gp+.it{border-top:0}
.vd{display:flex;align-items:center;gap:9px;font-size:23px;font-weight:800;line-height:1.35;margin:12px 0 0;color:var(--k)}.vd i{width:15px;height:15px;border-radius:50%;background:var(--k);flex:none}.vd+.ans{font-size:15px;font-weight:500;margin-top:6px;text-wrap:pretty}
svg .rn{font-size:15px;font-weight:700;fill:var(--t)}svg .rv{font-size:14px;fill:var(--t);text-anchor:end}svg .rs{font-size:13.5px;font-weight:700;text-anchor:end}svg .rg{font-size:12.5px;font-weight:700;fill:var(--g)}svg .rg.e{text-anchor:end}svg .rp{font-size:13px;font-weight:800;fill:#fff;text-anchor:middle}
.kvs{margin-top:12px}.kvh{display:flex;justify-content:space-between;font-size:12.5px;color:var(--m);padding-bottom:5px}
svg text{font-size:12px;fill:var(--m)}svg .v{text-anchor:middle}svg .v.e{fill:var(--t);font-weight:700}.a{text-anchor:middle}svg .l{text-anchor:start;fill:var(--t);font-weight:700}
.trk{height:12px;border-radius:9px;background:linear-gradient(90deg,color-mix(in srgb,var(--g) 20%,var(--card)) 22%,var(--tr) 22% 78%,color-mix(in srgb,var(--r) 20%,var(--card)) 78%);margin:32px 0 7px;position:relative}.trk i{position:absolute;top:-3px;width:2px;height:18px;background:var(--m)}.trk b{position:absolute;top:-2px;width:16px;height:16px;margin-left:-8px;border-radius:50%;background:var(--dot);border:2px solid var(--card)}.trk em{position:absolute;bottom:17px;transform:translateX(-50%);font-style:normal;font-size:12.5px;font-weight:700;white-space:nowrap}.bl{display:flex;justify-content:space-between;gap:8px;font-size:12px;color:var(--m)}.bl span:nth-child(2){text-align:center}.bl span:last-child{text-align:right}.bd{margin:18px 0 0}
.m2{display:grid;grid-template-columns:1fr 1fr;gap:8px}.mc{background:var(--tr);border-radius:14px;padding:12px 10px 10px;margin-top:12px}.mc>b{display:block;font-size:15px}.mc small{display:block;font-size:12px;color:var(--m)}.mc>p{margin:8px 0 0;font-size:12.5px}.mc>.ok,.mc>.bad{font-size:16px;font-weight:800;color:var(--g)}.mc>.bad{color:var(--r)}
.cv{position:relative;display:flex;gap:7px;align-items:flex-end;height:122px;margin-top:8px;border-bottom:2px solid var(--m)}.cv>div{flex:1;text-align:center}.cv em{display:block;font-style:normal;font-size:13px;font-weight:800;margin-bottom:3px;white-space:nowrap}.cv i{display:block;border-radius:6px 6px 0 0;background:var(--m)}.cv .me i{background:var(--bd)}.cv .in i{background:color-mix(in srgb,var(--b) 32%,var(--card))}.cv s{position:absolute;left:0;right:0;border-top:2px dashed var(--r);z-index:1}
.cn{display:flex;gap:7px;margin-top:5px}.cn span{flex:1;text-align:center;font-size:12px;line-height:1.3;color:var(--m)}.cn .me{color:var(--b);font-weight:700}
.yr{display:grid;grid-template-columns:repeat(10,1fr);gap:5px;margin-top:10px}.yr i{font-style:normal;text-align:center;padding:9px 0;border-radius:8px;font-size:12.5px;font-weight:700;background:color-mix(in srgb,var(--b) 20%,var(--card));color:var(--b)}.yr .bad{background:var(--r);color:#fff}
.kt{margin-top:14px;border-radius:14px;padding:13px 14px;background:#191f28;color:#f9fafb;border:1px solid var(--l)}.kt span{display:block;font-size:12.5px;opacity:.8}.kt b{font-size:23px}
.kp{display:grid;grid-template-columns:1.15fr 1fr;gap:0 16px;align-items:end}.kc{display:flex;gap:16px;align-items:flex-end;height:136px;border-bottom:2px solid var(--m)}.kc>div{flex:1;text-align:center}.kc em{display:block;font-style:normal;font-size:14px;font-weight:800;margin-bottom:3px}.kc i{display:block;background:color-mix(in srgb,var(--m) 38%,var(--card))}.kc div>i:first-of-type{border-radius:6px 6px 0 0}.kc .up{background:var(--bd)}.kr span{display:block;font-size:12.5px;line-height:1.5;color:var(--m)}.kr b{display:block;font-size:27px;line-height:1.3;color:var(--k)}
.box{border-radius:12px;background:var(--tr);padding:12px 14px;margin-top:14px}.box p{margin:4px 0 0}"""


DCF = (("지금까지 속도", "Record pace"), ("점점 식음", "Slowing down"), ("물가만큼", "Inflation only"))   # 역DCF 세 매수선의 이름. render_card.py와 같다


def where(J, en):
    """지금 가격이 어느 선 밑인가. (말, 색)"""
    L, p, b = J.get("lines") or {}, J.get("price"), J.get("buy_line")
    if not p or not b:
        return ("no buy line could be set" if en else "매수선을 정하지 못했다"), "n"
    buy, dcf = L.get("buy"), L.get("mode") != "P/TBV"
    k = sum(p <= x for x in buy) if buy else int(p <= b)
    if L.get("sell_line") and p >= L["sell_line"]:
        return ("above the sell line" if en else "매도선 위다"), "r"
    if k:
        n = ((f"under the {DCF[k-1][1].lower()} line" if en else f"'{DCF[k-1][0]}' 매수선 아래다") if buy else "under the buy line" if en else "매수선 아래다") if dcf else (("in its cheapest 10%", "under its 10-year low", "at an all-time low") if en else ("쌌던 10% 구간이다", "10년 최저 아래다", "지금이 역대 최저다"))[k - 1]
        return n, "g" if dcf or k > 1 or p <= b else "o"
    if p <= b:
        return ("under the growth-adjusted buy line" if en else "성장 반영 매수선 아래다"), "g"
    return ("still above the buy lines" if en else "아직 매수선 위다"), "o" if p <= b * 1.1 else "r"


def ruler(J, en):
    """세로 자. 매수매도 카드와 같은 그림: 선은 늘 같은 자리, 지금 가격과 성장 반영 매수선만 움직인다."""
    L, p, b = J.get("lines") or {}, J.get("price"), J.get("buy_line")
    if not L.get("buy") or not p:
        return ""
    _ = lambda ko, e: e if en else ko
    dcf, bg, es = L["mode"] != "P/TBV", L["buy"], L.get("sell_line")
    es = es if es and es > bg[0] * 1.01 else None
    ys = [104, 152, 200]
    pts = ([(es, 34)] if es else []) + list(zip(bg, ys))

    def at(v):
        if v >= pts[0][0]:
            return 14 if es else max(20, 104 - math.log(v / pts[0][0]) / math.log(2) * 70)
        for (a, y), (c, z) in zip(pts, pts[1:]):
            if v >= c:
                return y + math.log(a / v) / math.log(a / c) * (z - y)
        return min(230, 200 + math.log(pts[-1][0] / v) / math.log(1.1) * 24)

    f = lambda v: f"{v:,.0f}" if v >= 1000 else f"{v:,.2f}"
    mx = lambda v, x, y: "" if dcf or not L.get("tbvps") else f'<text x="{x}" y="{y+20}" style="text-anchor:end">{v / L["tbvps"]:.2f}{_("배", "x")}</text>'
    def line(y, n, v, ok, txt, c, eq=""):
        g = (v / p - 1) * 100
        return (f'<line x1="122" x2="142" y1="{y}" y2="{y}" stroke="{c}" stroke-width="2.5"/><text x="152" y="{y+5}" class="rn"{" style=font-size:13px" if en or dcf else ""}>{n}</text><text x="{310 if dcf else 296}" y="{y+5}" class="rv">{f(v)}</text>{mx(v, 296, y)}'
                f'<text x="378" y="{y+5}" class="rs" style="fill:{c if ok else "var(--m)"}">{txt if ok else ("+" if g > 0 else "−") + f"{abs(g):.1f}%"}</text>' + (f'<text x="152" y="{y+20}" class="rg">= {eq}</text>' if eq else ""))
    mix = lambda k: f"color-mix(in srgb,var(--g) {k}%,var(--card))"
    s = '<rect x="126" y="6" width="12" height="232" rx="6" fill="var(--tr)"/>' + ('<rect x="126" y="6" width="12" height="28" rx="6" fill="color-mix(in srgb,var(--r) 25%,var(--card))"/>' if es else "")
    s += "".join(f'<rect x="126" y="{y}" width="12" height="{238-y}" rx="6" fill="{mix(k)}"/>' for y, k in zip(ys, (18, 38, 72)))
    if es:
        s += line(34, _("매도선", "Sell line"), es, p >= es, _("넘음", "above"), "var(--r)")
    yrs = (L.get("low_all") or {}).get("years", 10)  # 기록이 10년이 안 되면 몇 년인지 이름에 적는다(매수매도 카드와 같다)
    names = [_(a, b) for a, b in DCF] if dcf else [_("쌌던 10%", "Low 10%"), _(f"{yrs}년 최저", f"{yrs}-yr low"), _("역대 최저", "Record low")]
    same = next((k for k, x in enumerate(bg) if abs(b / x - 1) < .003), None)
    tag = _("성장 반영 매수선", "growth-adjusted line") if L.get("adjusted") else ""
    for k in range(3):
        s += line(ys[k], names[k], bg[k], p <= bg[k], _("지남 ✓", "passed ✓"), "var(--g)", tag if same == k else "")
    if L.get("adjusted") and same is None:
        # 금융사: 모든 선을 값 순서대로 같은 간격의 가로선으로 세운다. 성장 반영선은 보라 점선이다
        rows = [(v, names[n], "var(--g)", 0, tag if same == n else "") for n, v in enumerate(bg)]
        if es:
            rows.append((es, _("매도선", "Sell line"), "var(--r)", 0, ""))
        rows.append((b, _("성장 반영선", "Growth line"), "var(--v)", 1, ""))
        rows.sort(key=lambda x: -x[0])
        top, gap = 34 if es else 58, 46
        yy = [top + gap * n for n in range(len(rows))]
        H = yy[-1] + 44
        def at2(v):
            if v >= rows[0][0]:
                return top - 20 if v > rows[0][0] * 1.001 else top
            for n in range(len(rows) - 1):
                a, c = rows[n][0], rows[n + 1][0]
                if v >= c:
                    return yy[n] + (math.log(a / v) / math.log(a / c) if a > c else 0) * gap
            return min(H - 14, yy[-1] + math.log(rows[-1][0] / v) / math.log(1.1) * 24)
        Y = {n: yy[[r[1] for r in rows].index(n)] for n in names}
        s = f'<rect x="126" y="6" width="12" height="{H-12}" rx="6" fill="var(--tr)"/>'
        s += "".join(f'<rect x="126" y="{Y[n]}" width="12" height="{H-6-Y[n]}" rx="6" fill="{mix(w)}"/>' for n, w in zip(names, (18, 38, 72)))
        for (v, n, c, dash, eq), y in zip(rows, yy):
            hit = p >= v if c == "var(--r)" else p <= v
            g = (v / p - 1) * 100
            s += f'<line x1="118" x2="146" y1="{y}" y2="{y}" stroke="{c}" stroke-width="3"{" stroke-dasharray=" + chr(34) + "6 3" + chr(34) if dash else ""}/><text x="154" y="{y+5}" class="rn" style="font-size:{13 if en else 14}px{";fill:" + c if dash else ""}">{n}</text><text x="300" y="{y+5}" class="rv">{f(v)}</text>{mx(v, 300, y)}' + \
                 f'<text x="378" y="{y+5}" class="rs" style="fill:{c if hit else "var(--m)"}">{(_("넘음", "above") if c == "var(--r)" else _("지남 ✓", "passed ✓")) if hit else ("+" if g > 0 else "−") + f"{abs(g):.1f}%"}</text>' + (f'<text x="154" y="{y+20}" class="rg">= {eq}</text>' if eq else "")
        y = at2(p)
        s += f'<rect x="6" y="{y-14:.1f}" width="104" height="28" rx="14" fill="var(--dot)"/><text x="58" y="{y+5:.1f}" class="rp">{_("지금", "now")} {f(p)}</text><circle cx="132" cy="{y:.1f}" r="8" fill="var(--dot)" stroke="var(--card)" stroke-width="2.5"/>'
        return f'<svg viewBox="0 0 384 {H}" style="margin:14px 0 4px">{s}</svg>'
    y = at(p)
    s += f'<rect x="6" y="{y-14:.1f}" width="104" height="28" rx="14" fill="var(--dot)"/><text x="58" y="{y+5:.1f}" class="rp">{_("지금", "now")} {f(p)}</text><circle cx="132" cy="{y:.1f}" r="8" fill="var(--dot)" stroke="var(--card)" stroke-width="2.5"/>'
    return f'<svg viewBox="0 0 384 244" style="margin:14px 0 4px">{s}</svg>'


def merged(d):
    """가격선 파일을 judge에 합친다. 보고서와 터미널에 찍는 판정이 같은 것을 쓰게 한다."""
    L = d.get("lines")
    return {**d, "judge": {**d["judge"], "lines": L, "price": L["price"], "buy_line": L["buy_line"]}} if isinstance(L, dict) and not L.get("error") else d


def render(d):
    en = d.get("lang", "ko") == "en"
    _ = lambda ko, e: e if en else ko
    d = merged(d)
    v, secs = judge(d["judge"]), d["sections"]
    miss = [k for k, *_n in NAMES if not (secs.get(k) or {}).get("answer")]
    if miss:
        raise SystemExit("빠진 칸: " + ", ".join(miss))
    chip = lambda k: f'<em class="ch {v[k][0][2]}">{_(v[k][0][0], v[k][0][1])}</em>'
    why = lambda k: '<div class="why">' + "".join(f'<span class="{"n" if w[2] is None else "g" if w[2] else "r"}">{tx(_(w[0], w[1]))}</span>' for w in v[k][1]) + "</div>"
    name = lambda n: _(n[1], n[3])
    J, ind = d["judge"], d["judge"].get("industry") or {}
    pc = lambda x: f"{x*100:.1f}%"
    cuts = lambda s: '<div class="s ln">' + "".join(f"<span>{tx(x)}</span>" for x in str(s).split(" · ") if x.strip()) + "</div>"

    def big(k):
        """칸마다 가장 먼저 볼 숫자 하나. 판정에 쓴 값을 그대로 보여 준다."""
        lab = val = None
        q = rote_of(J)
        if k == "profit" and q:
            mid = q.get("mid")
            lab = _("회사 재산으로 1년에 번 비율 (순유형자산 수익률, ROTE), ", "Return on tangible book (ROTE), ") + (_(f"{q['years']}년 가운데 값", f"{q['years']}-year median") if mid is not None else _("최근 1년", "last 12 months"))
            low = [] if mid is None else [_("최근 1년은 ", "Last 12 months: ") + pc(q["last"])]
            low.append(_("판정과 업종 비교는 10년 가운데 값으로 해요", "The label and industry comparison use the median") if mid is not None else _("기록이 짧아 판정은 최근 1년 값으로 해요", "Short record, so the label uses the last 12 months"))
            return f'<div class="big"><span class="s">{lab}</span><b>{pc(q["last"] if mid is None else mid)}</b></div><p class="s">{" · ".join(low)}</p>'.replace(">-", ">−")
        if k == "profit" and J.get("ret") is not None:
            lab, val = _("주주 돈으로 1년에 번 비율 (ROE)", "Return on shareholders' money (ROE)") if J.get("financial") else _("장사에 넣은 돈으로 1년에 번 비율 (ROIC)", "Return on money in the business (ROIC)"), pc(J["ret"])
        elif k == "growth" and None not in (J.get("eps_g10"), J.get("eps_g5")):  # 판정은 둘 중 느린 쪽으로 한다
            g, five = min(J["eps_g10"], J["eps_g5"]), J["eps_g5"] < J["eps_g10"]
            lab, val = _("한 주당 순이익, ", "Earnings per share, ") + (_("최근 5년 동안", "last 5 years") if five else _("10년 동안", "10 years")), _(f"연 {pc(g)}", f"{pc(g)} a year").replace("-", "−")
        elif k == "safety" and not J.get("financial"):
            if J.get("no_interest"):
                lab, val = _("내야 할 이자", "Interest to pay"), _("없음", "None")
            elif J.get("cover_worst") is not None:
                lab, val = _("가장 나빴던 해에 번 돈은 이자의", "Interest cover in the worst year"), f"{J['cover_worst']:.1f}{_('배', 'x')}".replace("-", "−")
        elif k == "safety" and (J.get("capital") or {}).get("now") is not None:
            q = J["capital"]
            lab, val = _(f"손실을 버틸 자기 돈 비율 ({q.get('name', '자본비율')})", f"Own money to absorb losses ({q.get('name', 'capital ratio')})"), pc(q["now"])
        elif k == "capital" and J.get("dollar") is not None and J.get("inc") is not None:
            lab, val = _("회사 값이 늘어난 만큼은 남긴 돈의", "Value added per $1 kept"), _(f"{J['dollar']:.2f}배", f"${J['dollar']:.2f}")
        elif k == "price" and J.get("price") and J.get("buy_line"):
            g, Q = J["buy_line"] / J["price"] - 1, J.get("lines") or {}
            if Q.get("mode") == "P/TBV" and not Q.get("adjusted"):  # 세 선만 쓰는 회사는 10년 최저와 견준다
                g = J["price"] / Q["buy"][1] - 1
            lab, val = _("10년 최저 가격과 견주면", "Compared with the 10-year low") if Q.get("mode") == "P/TBV" and not Q.get("adjusted") else _("지금 가격에서 성장 반영 매수선까지", "From today's price to the growth-adjusted buy line") if (J.get("lines") or {}).get("adjusted") else _("지금 가격에서 가장 가까운 매수선까지", "From today's price to the nearest buy line") if Q.get("mode") == "역DCF" else _("지금 가격에서 매수선까지", "From today's price to the buy line"), f"{'+' if g > 0 else '−' if g < 0 else ''}{abs(g)*100:.1f}%"
        more = _(f"{J['ret_years']}년 가운데 값은 {pc(J['ret_mid'])}. 판정은 최근 값으로 해요", f"{J['ret_years']}-year median: {pc(J['ret_mid'])}. The label uses the latest figure") if k == "profit" and val and J.get("ret_mid") is not None and (J.get("ret_years") or 0) >= 5 else ""
        return f'<div class="big"><span class="s">{lab}</span><b>{val}</b></div>' + (f'<p class="s">{more}</p>' if more else "") if val else ""

    def yours():
        """가격 칸: 지금 배수를 주고 사면 내 돈으로 1년에 몇 %인가(ROTE ÷ 배수). 참고 숫자이고 매수선과 판정에는 쓰지 않는다."""
        q, x = rote_of(J), (J.get("lines") or {}).get("now_x")
        if not q or not x or x <= 0:
            return ""
        rows = ([(_("평소만큼 벌 때", "In a usual year"), q["mid"] / x, "g")] if q.get("mid") is not None else []) + [(_("최근 1년 이익", "Last 12 months"), q["last"] / x, "b")]
        top = max([v for _n, v, _c in rows] + [.001])
        p2 = lambda v: pc(v).replace("-", "−")
        out = f'<h3>{_("지금 가격에 사면 내 돈으로 1년에", "What your money earns a year at today’s price")}</h3><div class="hbs">' + "".join(f'<div class="hb"><span>{n}</span><i><u style="width:{max(2, max(0, v) / top * 100):.0f}%;background:var(--{c})"></u></i><b>{p2(v)}</b></div>' for n, v, c in rows) + "</div>"
        ps = [p for p in ind.get("peers") or [] if p[3] and p[3] > 0]
        if ps and q.get("mid") is not None:
            tab = [[d["name"], q["mid"], q["last"], x]] + ps
            tab.sort(key=lambda p: -(p[1] or 0) / p[3])
            mult = lambda v: f"{v:.2f}" + _("배", "x")
            out += block({"t": "table", "head": ["", "ROTE", _("배수", "Multiple"), _("평소", "Usual"), _("최근", "Latest")], "rows": [[p[0], pc(p[1]), mult(p[3]), p2(p[1] / p[3]), p2(p[2] / p[3])] for p in tab], "num": True}, en)
        return out + f'<p class="s">{_("ROTE ÷ 지금 배수. 같은 업종끼리 견주는 참고 숫자이고 매수선과 판정에는 쓰지 않아요.", "ROTE ÷ today’s multiple. For comparing companies in the same industry only. It never moves the buy line or the label.")}</p>'

    def room():
        """주주환원 여력: 지켜야 할 자본비율 위로 남은 돈."""
        q = J.get("capital") or {}
        if not J.get("financial") or None in (q.get("now"), q.get("floor"), q.get("base"), q.get("mcap")):
            return ""
        u, f = q.get("unit", ""), lambda fl: (q["now"] - fl) * q["base"]
        say = lambda x: (_("없음", "none") if x <= 0 else _(f"약 {x:,.0f}{u} (시가총액의 {x/q['mcap']*100:.1f}%)", f"about {x:,.0f} {u} ({x/q['mcap']*100:.1f}% of market cap)"))
        rows = [[_("지켜야 할 선 위로 남은 돈", "Capital above the required minimum"), say(f(q["floor"]))]]
        if q.get("floor_next"):
            rows.append([_(f"{q['floor_next'][1]} 새 기준으로는", f"Under the {q['floor_next'][1]} rule"), say(f(q["floor_next"][0]))])
        return block({"t": "table", "head": ["", ""], "rows": rows}, en) + f'<p class="s">{_("배당과 자사주로 돌려줄 수 있는 돈의 윗선이에요. 전부 돌려준다는 뜻은 아니에요.", "The upper limit for dividends and buybacks, not a promise to pay it all.")}</p>'

    def compare(k):
        """이 회사, 업종, 바라는 선을 막대로 견준다."""
        me, Q = _("이 회사", "This company"), J.get("capital") or {}
        e = earn(J)
        y = _(f" {e['years']}년", f", {e['years']}y") if e["mid"] else ""
        now = [(_("이 회사 최근", "This company, now"), e["last"], "b")] if e["mid"] else []
        rows = {"profit": [(me + y, e["a"], "b"), (_("업종", "Industry") + y, e["peer"], "m"), *now, (_("내가 바라는 선", "My required return"), J.get("r", .12), "dot")],
                "safety": [(me, Q.get("now"), "b"), (_("업종", "Industry"), ind.get("capital"), "m"), (_("지켜야 할 선", "Required minimum"), Q.get("floor"), "dot")] if J.get("financial") else [],
                "growth": [(_("최근 5년", "Last 5 years"), J.get("eps_g5"), "b"), (_("10년", "10 years"), J.get("eps_g10"), "b"), (_("물가", "Inflation"), J.get("inflation", .03), "dot")]}.get(k, [])
        rows = [x for x in rows if x[1] is not None]
        if len(rows) < 2:
            return ""
        top = max(x[1] for x in rows) or 1
        return '<div class="hbs">' + "".join(f'<div class="hb"><span>{a}</span><i><u style="width:{max(2, max(0, x) / top * 100):.0f}%;background:var(--{c})"></u></i><b>{pc(x)}</b></div>' for a, x, c in rows) + "</div>"

    money = lambda x: _(f"{x:,.0f}" if abs(x) >= 10 else f"{x:,.1f}", f"{x:,.0f}" if abs(x) >= 10 else f"{x:,.1f}")

    def cols(title, sub, vals, f, line=None, foot=""):
        """최악의 해 · 지금 · 같은 업종을 세운 막대로 견준다."""
        vals = [x for x in vals if x[1] is not None]
        if len(vals) < 2:
            return ""
        top = max([x[1] for x in vals] + [line or 0]) or 1
        h = lambda x: max(3, max(0, x) / top * 92)
        return (f'<div class="mc"><b>{title}</b><small>{sub}</small><div class="cv">' + (f'<s style="bottom:{h(line):.0f}px"></s>' if line else "")
                + "".join(f'<div class="{c}"><em>{f(x)}</em><i style="height:{h(x):.0f}px{";background:var(--r)" if line and x < line else ""}"></i></div>' for _n, x, c in vals)
                + '</div><div class="cn">' + "".join(f'<span class="{c}">{n}</span>' for n, _x, c in vals) + f'</div><p class="s">{foot}</p></div>')

    def safe():
        """안전성 그림: 이자보상배수, 부채비율, 10년 적자."""
        N = (_("최악의 해", "Worst year"), _("지금", "Now"), _("같은 업종", "Industry")); C = ("w", "me", "in")
        out = ""
        if not J.get("financial"):
            debt = lambda x: None if x is None or x >= 1 else x / (1 - x) * 100
            fl = J.get("cover_floor", 4)
            cov = "" if J.get("no_interest") else cols(_("이자보상배수", "Interest cover"), _("번 돈이 이자의 몇 배", "Profit ÷ interest"), list(zip(N, (J.get("cover_worst"), J.get("cover"), ind.get("cover")), C)),
                       lambda x: (f"{x:.0f}" if abs(x) >= 20 else f"{x:.1f}").replace("-", "−") + _("배", "x"), fl, _(f"높을수록 안전. 점선 {fl:g}배 밑이면 주의", f"Higher is safer. Below the {fl:g}x line is a warning"))
            deb = cols(_("부채비율", "Debt"), _("내 돈 100원에 빚이 몇 원", "Debt per $100 of own money"), list(zip(N, (debt(J.get("borrow_worst")), debt(J.get("borrow")), debt(ind.get("borrow"))), C)),
                       lambda x: _(f"{x:.0f}원", f"${x:.0f}"), None, _("낮을수록 안전. 이자 내는 빚만 센다", "Lower is safer. Counts only debt that bears interest"))
            out = f'<div class="m2">{cov}{deb}</div>' if cov or deb else ""
        a, z = J.get("span") or (None, None); bad = J.get("loss_years")
        if a and bad is not None:
            if J.get("losses") is not None and len(bad) != J["losses"]:
                raise SystemExit("loss_years의 개수와 losses가 다르다")
            out += (f'<div class="mc"><b>{_(f"{z-a+1}년 적자", f"Loss years in {z-a+1}")}</b><small>{_("손해 본 해가 있었나", "Did it ever lose money?")}</small><div class="yr">' + "".join(f'<i class="{"bad" if y in bad else ""}">{y % 100:02d}</i>' for y in range(a, z + 1))
                    + f'</div><p class="{"bad" if bad else "ok"}">{_(f"적자 {len(bad)}번", f"{len(bad)} loss year" + ("" if len(bad) == 1 else "s"))}</p></div>')
        return out

    def kept():
        """자본배분 그림: 남긴 돈 → 시가총액·순이익이 늘어난 만큼 → 결과."""
        q = J.get("keep")
        if not q or J.get("dollar") is None or J.get("inc") is None:
            return ""
        K, (m0, m1), (n0, n1), u = q["kept"], q["mcap"], q["ni"], q.get("unit", "")
        if abs((m1 - m0) / K - J["dollar"]) > max(.05, abs(J["dollar"]) * .03) or abs((n1 - n0) / K - J["inc"]) > .005:
            raise SystemExit("keep의 숫자와 dollar, inc가 안 맞는다")
        r = J.get("r", .12); Y = [_(f"{q['from']}년", str(q["from"])), _(f"{q['to']}년", str(q["to"]))]
        def step(name, a, b, res, ok, line):
            top = max(a, b, 0) or 1; h = lambda x: max(2, max(0, x) / top * 104); up = b - a
            grow = f'<i class="up" style="height:{h(up):.0f}px"></i>' if up > 0 else ""
            return (f'<h3>{name}</h3><div class="kp"><div class="kc"><div><em>{money(a)}</em><i style="height:{h(a):.0f}px"></i></div><div><em>{money(b)}</em>{grow}<i style="height:{h(min(a, b)):.0f}px"></i></div></div>'
                    f'<div class="kr {"g" if ok else "r"}"><span>{_("늘어난 만큼", "Increase")} {"+" if up >= 0 else "−"}{money(abs(up))}<br>÷ {_("남긴 돈", "money kept")} {money(K)}</span><b>{res}</b><span>{line}</span></div>'
                    f'<div class="cn"><span>{Y[0]}</span><span>{Y[1]}</span></div></div>')
        gap = q["to"] - q["from"]  # 파이썬 3.12 전에는 f-string 안에 같은 따옴표를 겹쳐 쓸 수 없다
        return (f'<div class="kt"><span>{_(f"{gap}년 동안 배당과 자사주를 빼고 회사에 남긴 돈", f"Kept in the business over {gap} years, after dividends and buybacks")}</span><b>{money(K)}{_("", " ")}{tx(u)}</b></div>'
                + step(_("시가총액(회사 전체의 값)이 얼마나 늘었나", "How much did market value grow?"), m0, m1, _(f"{J['dollar']:.{1 if abs(J['dollar']) >= 1 else 2}f}배", f"{J['dollar']:.{1 if abs(J['dollar']) >= 1 else 2}f}x"), J["dollar"] >= 1, _("1배를 넘으면 통과", "Above 1x passes"))
                + step(_("순이익(1년에 번 돈)이 얼마나 늘었나", "How much did yearly profit grow?"), n0, n1, f"{J['inc']*100:.0f}%", J["inc"] >= r, _(f"바라는 {r*100:g}%를 넘으면 통과", f"Above your {r*100:g}% passes"))
                + f'<p class="s">{_("단위는 ", "In ")}{tx(u)}{_(". 순이익은 처음과 마지막 3년 평균이에요.", ". Profit is the average of the first and last three years.")}</p>')

    def deals():
        q = d.get("acq") or {}
        if not q.get("show"):
            return ""
        from acquisition import card
        return card(q, en)

    o = f'<section class="c"><h1>{tx(d["name"])} {_("양적분석", "in numbers")}</h1>{cuts(d.get("code", "") + " · " + d.get("sub", ""))}<p class="ans">{tx(d["headline"])}</p></section>'
    o += f'<section class="c"><h2>{_("한눈에 보기", "At a glance")}</h2><div class="ov">' + "".join(f'<a href="#{n[0]}"><div class="hd"><b>{name(n)}</b>{chip(n[0])}</div><p class="s">{tx(secs[n[0]].get("summary", ""))}</p></a>' for n in NAMES) + "</div></section>"
    for i, n in enumerate(NAMES, 1):
        s = secs[n[0]]
        o += f'<section class="c" id="{n[0]}"><div class="hd"><h2>{i}. {name(n)}</h2>{chip(n[0])}</div><div class="s">{_(n[2], n[4])}</div>{big(n[0])}{why(n[0])}{yours() if n[0] == "price" else ""}<p class="txt">{tx(s["answer"])}</p>{compare(n[0])}{safe() + room() if n[0] == "safety" else kept() if n[0] == "capital" else ""}{"".join(block(b, en) for b in s.get("blocks", []))}{deals() if n[0] == "profit" else ""}</section>'
    src = lambda n, u, t: (f'<a href="{html.escape(u)}">{tx(n)}</a>' if re.match("https?://", u or "") else tx(n)) + (f" · {tx(t)}" if t else "")
    li = lambda xs: "<ul>" + "".join(f"<li>{tx(x)}</li>" for x in xs) + "</ul>"
    ind = (d["judge"].get("industry") or {}).get("name")
    pr, pi = d["judge"].get("r", .12) * 100, d["judge"].get("inflation", .03) * 100
    fl = d["judge"].get("cover_floor", 4)
    rule = _(f"판정 기준: 수익성·성장성·안전성은 고정된 선과 업종, 두 잣대로 본다. 둘 다 맞으면 좋음, 하나면 엇갈림, 둘 다 아니면 약함. 고정된 선은 요구수익률 {pr:g}%, 물가 {pi:g}%(주당순이익 10년·5년 모두), 10년 중 최악의 해 이자보상배율 {fl:g}배와 10년 적자 0번이고, 지금이 그 최악의 해보다 나쁘면 미달이다. 업종은 ROIC(재산으로 재는 회사는 ROTE), 매출 5년 성장률, 이자보상배율과 빌린 돈 비율을 견준다. 재산으로 재는 회사는 수익성을 10년 가운데 값으로, 앞으로 벌 돈으로 재는 회사는 최근 값으로 판정한다. 자본배분은 1달러 테스트 1과 유보이익 수익률(증분 ROE) {pr:g}%, 가격은 매수선과 그 10% 위",
             f"How the labels are set: profitability, growth and safety use two yardsticks, a fixed line and the industry. Both met is Good, one is Mixed, none is Weak. Fixed lines: your required return of {pr:g}%, inflation of {pi:g}% (EPS over both 10 and 5 years), interest cover of {fl:g}x in the worst of the past ten years with no loss year, and nothing worse now than in that worst year. The industry is compared on ROIC (ROTE for companies measured against tangible book), five-year sales growth, interest cover and borrowing. Profitability uses the 10-year median for companies measured against tangible book and the latest figure for those valued on future earnings. Capital allocation uses the one-dollar test and {pr:g}% on new money. Price uses the buy line and 10% above it")
    rule += _(f". 비교한 업종: {ind}", f". Industry compared: {ind}") if ind else _(". 업종은 비교하지 않음", ". No industry comparison")
    # 질적분석의 마지막 칸과 같은 모양: 결론 → 두 갈래 → 아직 모르는 것
    last = d["name"].split("(")[0].strip()
    ko = "가" <= last[-1:] <= "힣"
    sub = _(last + (("은 " if (ord(last[-1]) - 0xAC00) % 28 else "는 ") if ko else ": "), last + ": ")
    word, tone = where(J, en)
    cap = v["capital"][0] is WEAK
    end = f'<div class="vd {tone}" style="font-size:20px"><i></i><span>{tx(sub)}{word}</span></div>' + ruler(J, en)
    if d.get("handoff"):
        end += block({"t": "table", "head": ["", ""], "rows": d["handoff"]}, en)
    if cap:
        end += f'<p style="color:var(--r);font-weight:600">{_("1달러 테스트와 유보이익 수익률이 둘 다 미달이다. 함정일 수 있다", "Both capital tests failed. It may be a trap")}</p>'
    o += (f'<section class="c"><h2>{_("그래서 어떻게 볼까", "So how should I look at it?")}</h2><div class="s">{_("양적분석의 결론, 매수매도분석으로 넘어가기", "From numbers to the buy/sell card")}</div>{end}<div class="gp">{_("아직 모르는 것", "Not known yet")}</div>{li(d.get("unknown") or [_("없음", "None listed")])}<details><summary>{_("계산 방법과 출처", "Method and sources")}</summary>{li([rule] + d.get("method", []))}<ul>{"".join(f"<li>{src(*x)}</li>" for x in sources(d, en))}</ul></details>'
          f'<p class="s">{_("투자 권유가 아니라 공시 숫자를 점검한 결과예요.", "This is a check of reported numbers, not investment advice.")}</p></section>')
    return f'<!DOCTYPE html><html lang="{_("ko", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{tx(d["name"])} {_("양적분석", "in numbers")}</title><style>{CSS}</style></head><body><main>{o}</main></body></html>'


def self_test():
    I = dict(name="x", ret=.217, rev_g5=.184, borrow=.357)
    j = dict(r=.12, ret=.173, eps_g10=.095, eps_g5=.06, rev_g5=.169, cover=126, cover_worst=40, losses=0, borrow=.03, borrow_worst=.1, dollar=1.35, inc=.084, price=101, buy_line=100, industry=I)
    k = lambda **x: {a: b[0][0] for a, b in judge({**j, **x}).items()}
    assert k() == dict(profit="엇갈림", growth="엇갈림", safety="좋음", capital="엇갈림", price="거의 제값")
    assert k(price=100)["price"] == "싸다" and k(price=111)["price"] == "비싸다" and k(buy_line=None)["price"] == "잴 수 없음"
    n = k(industry=None); assert (n["profit"], n["growth"], n["safety"]) == ("통과",) * 3 and k(industry=None, ret=.05)["profit"] == "미달"
    assert k(cover=.9)["safety"] == "엇갈림" and k(cover=.9, borrow=.5)["safety"] == "약함" and k(cover=None, cover_worst=None, no_interest=True)["safety"] == "좋음" and k(cover=None)["safety"] == "잴 수 없음"
    assert k(cover_worst=None)["safety"] == "잴 수 없음" and k(cover_worst=2)["safety"] == "엇갈림" and k(cover_worst=4)["safety"] == "좋음" and k(cover_worst=3.9)["safety"] == "엇갈림"
    assert k(cover=30)["safety"] == "엇갈림" and k(borrow=.2)["safety"] == "엇갈림"   # 지금이 10년 중 최악
    P = lambda c: {**I, "cover": c}
    assert k(industry=P(12))["safety"] == "좋음" and k(industry=P(200))["safety"] == "엇갈림" and k(industry=P(200), cover_worst=2)["safety"] == "약함"
    assert k(losses=1, borrow=.5)["safety"] == "약함" and k(financial=True)["safety"] == "잴 수 없음"
    B = lambda n, **x: judge({**j, "financial": True, "capital": dict(now=n, floor=.1), "industry": None, **x})["safety"]
    assert B(.11)[0] is PASS and B(.109)[1][0][0] == "자본 여유가 얇음" and B(.09)[1][0][0] == "최소 자본비율보다 낮음" and B(.12, losses=1)[1][0][0] == "10년 안에 적자 있었음"
    assert B(.12, industry=dict(capital=.13))[0] is MIX
    assert k(ret=.05)["profit"] == "약함" and k(ret=.3)["profit"] == "좋음" and k(eps_g10=None)["growth"] == "잴 수 없음"
    assert k(dollar=.5)["capital"] == "약함" and k(inc=.2)["capital"] == "좋음" and k(inc=None)["capital"] == "잴 수 없음"
    s = dict(summary="a", answer="**b** <x>", blocks=[dict(t="pair", years=[2020, 2021, 2022], eps=[1, 2, 3], oe=[-1, None, 2], ttm=dict(eps=4, oe=1, asof="2023-09-30")), dict(t="lines", years=[2020, 2021], series=[["A", [1, 2], "b"], ["B", [1, 2], "g"]], rule=1.5),
             dict(t="more", title="m", blocks=[dict(t="table", head=["h"], rows=[["1"]], num=True), dict(t="band", title="P", min=1, med=2, max=3, now=2, rank=.5)])])
    P3 = dict(mode="P/TBV", buy=[110, 100, 90], sell=[200, 220, 240], buy_line=90, sell_line=200, adjusted=True)
    assert [k(lines=P3, buy_line=90, price=x)["price"] for x in (89, 99, 105, 130)] == ["싸다", "싸다", "싼 편", "비싸다"] and k(lines=P3, buy_line=120, price=118)["price"] == "싸다"
    N3 = {**P3, "adjusted": False, "buy_line": 110}
    assert [k(lines=N3, buy_line=110, price=x)["price"] for x in (99, 105, 130)] == ["싸다", "싼 편", "비싸다"]
    assert [where(dict(lines=P3, price=x, buy_line=90), 0) for x in (99, 89)] == [("10년 최저 아래다", "g"), ("지금이 역대 최저다", "g")] and where(dict(lines=P3, price=201, buy_line=90), 0)[1] == "r"
    assert all(ruler(dict(lines={**P3, **x}, price=y, buy_line=z), e) for x in ({}, dict(sell_line=None), dict(mode="역DCF")) for y in (20, 95, 130, 900) for z in (90, 125) for e in (0, 1))
    assert all("성장 반영선" in ruler(dict(lines={**P3, "tbvps": 100}, price=y, buy_line=125), 0) for y in (20, 95, 130, 900))
    d = dict(name="Test", headline="h", lines={**P3, "price": 99}, judge=j, sections={n[0]: s for n in NAMES})
    cap = dict(name="CET1", now=.109, floor=.1, base=18240, mcap=3250, unit="억 달러", floor_next=[.105, "2027년 1월"])
    pic = render({**d, "lang": "en", "judge": {**j, "inc": .15, "loss_years": [], "span": [2016, 2025], "keep": dict([("from", 2020), ("to", 2025)], kept=100, mcap=[300, 435], ni=[30, 45], unit="X")}})
    assert all(x in pic for x in ('class="kt"', 'class="yr"', 'class="m2"')) and not re.search("[가-힣]", re.sub(r"<style>.*?</style>", "", pic, flags=re.S)), "영어판에 한글"
    for bad in (dict(keep=dict([("from", 2020), ("to", 2025)], kept=100, mcap=[300, 400], ni=[30, 45])), dict(loss_years=[2020], span=[2016, 2025])):
        try:
            render({**d, "judge": {**j, "inc": .15, **bad}})
        except SystemExit:
            continue
        raise AssertionError(bad)
    fin = render({**d, "judge": {**j, "financial": True, "capital": cap}})
    assert "약 164억 달러" in fin and "약 73억 달러" in fin and "지켜야 할 선 위로" not in render(d)
    e = render({**d, "lang": "en"})
    assert "&lt;x&gt;" in render(d) and not re.search("[가-힣]", re.sub(r"<style>.*?</style>", "", e, flags=re.S)), "영어판에 한글"
    assert sources({}) == [("출처를 적지 않음", "", "")] and sources({"sources": "a"}) == [("a", "", None)]
    g = render({**d, "sources": [["주가", "Yahoo", "https://x.y", "2026-01-02 종가"], ["재무제표", "<b>", "javascript:1", ""]]})
    assert '<a href="https://x.y">주가: Yahoo</a> · 2026-01-02 종가' in g and "javascript" not in g and "재무제표: &lt;b&gt; · 날짜 없음" in g
    assert sources({"sources": [["주가", "", "", ""]]}) == [("주가: 출처 없음", "", "")]
    q = dict(mid=.39, last=.28, years=10, asof="2026-09-30")
    pt = {**d, "lines": {**P3, "price": 99, "now_x": 4}, "judge": {**j, "rote": q}}
    a, b = render(pt), render({**pt, "lang": "en", "judge": {**pt["judge"], "financial": True, "ret": None}})
    assert "39.0%" in a and "9.8%" in a and "7.0%" in a and "(ROIC)" not in a and "ROTE" in b and not re.search("[가-힣]", re.sub(r"<style>.*?</style>", "", b, flags=re.S))
    M = {**j, "ret": None, "rote": q, "lines": P3, "industry": {**I, "ret": .1, "ret_mid": .2, "peers": [["Peer", .2, .1, 2]]}}
    assert judge(M)["price"] == judge({**j, "lines": P3})["price"] and k(**M)["profit"] == "좋음" and k(**{**M, "industry": {**I, "ret_mid": .5}})["profit"] == "엇갈림"
    assert k(**{**M, "industry": I})["profit"] == "통과"   # 업종 10년 값이 없으면 1년 값과 섞지 않는다
    assert k(**{**M, "rote": {**q, "mid": None}})["profit"] == "좋음" and judge({**M, "rote": {**q, "last": .1}})["profit"][1][-1][2] is False and judge(M)["profit"][1][-1][2] is True
    w = render({**pt, "lang": "en", "judge": {**M, "rote": {**q, "last": .1}}}); assert "half its usual" in w and "Peer" in w and not re.search("[가-힣]", re.sub(r"<style>.*?</style>", "", w, flags=re.S))
    assert judge({**j, "rote": q, "lines": P3, "financial": True, "ret": .05, "industry": None})["profit"][0] is PASS
    assert k(**{**j, "ret_mid": .05, "ret_years": 10})["profit"] == k()["profit"] and "가운데 값은 5.0%" in render({**d, "lines": None, "judge": {**j, "ret_mid": .05, "ret_years": 10}})
    assert "내 돈으로 1년에" not in render({**pt, "lines": {**P3, "mode": "역DCF", "price": 99}}) and "내 돈으로 1년에" not in render(d)
    assert "가운데 값</span>" not in render({**pt, "judge": {**j, "rote": {**q, "mid": None}}})
    u = dict(judge=dict(ret=.05, cover=None, eps_g5=.06)); z = fill(u, dict(judge=dict(ret=.2, cover=3, eps_g5=None, borrow=None), industry=dict(name="P", ret=.1, cover=None), rote=dict(mid=.1, last=.1)))
    assert z == [["ret", .05, .2], ["eps_g5", .06, None]] and u["judge"]["cover"] == 3 and u["judge"]["eps_g5"] is None and u["judge"]["industry"] == dict(name="P", ret=.1) and u["rote"]["mid"] == .1
    A = dict(show=True, r=.12, years=[2020, 2021, 2022, 2023], inc=[10.0, 11.0, 12.0, 13.0], core=None, deals=[dict(fy=2021, amount=3.0, cash=True, name="", what="", src="")], impaired=0, verdict="bad", reason=None, m3=5.0, prev=None, core3=None, core_prev=None, core_down=None, warn=["impair"], cur=["달러", "$"])
    assert "인수 성적" in render({**d, "acq": A}) and "인수 성적" not in render({**d, "acq": dict(show=False)}) and "인수 성적" not in render(d)
    x = render({**d, "acq": A, "lang": "en"}); assert "acquisitions" in x and not re.search("[가-힣]", re.sub(r"<style>.*?</style>", "", x, flags=re.S))
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("json", nargs="?"); p.add_argument("--out", default="report.html"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        self_test()
    elif not a.json:
        p.error("report.json이 필요하다")
    else:
        d = json.load(open(a.json, encoding="utf-8"))
        if len(sources(d)) < 3 or any(x[2] in (None, "날짜 없음") for x in sources(d)):
            print("알림: 출처가 모자라다. 재무제표·주가·업종 비교 세 줄에 날짜까지 넣는다(references/sources.md)", file=sys.stderr)
        if isinstance(d.get("lines"), str):
            d["lines"] = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), d["lines"]), encoding="utf-8"))
            if not d["lines"].get("error"):
                d["judge"].update(lines=d["lines"], price=d["lines"]["price"], buy_line=d["lines"]["buy_line"])
        if isinstance(d.get("figures"), str):
            f = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), d["figures"]), encoding="utf-8"))
            for k, o, v in fill(d, f):
                print(f"알림: {k}는 손으로 적은 {o} 대신 계산기 값 {v}를 썼다", file=sys.stderr)
            if f.get("missing"):
                print("알림: 공시에서 못 읽은 숫자 " + ", ".join(f["missing"]), file=sys.stderr)
        q = d.pop("rote", None)
        if isinstance(q, str):
            q = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), q), encoding="utf-8"))
        if q:
            d["judge"]["rote"] = q
            if q.get("industry") and not (d["judge"].get("industry") or {}).get("ret_mid"): d["judge"]["industry"] = {**{k: v for k, v in q["industry"].items() if k != "peers"}, **(d["judge"].get("industry") or {})}
        if isinstance(d.get("alloc"), str):
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import allocation
            f = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), d["alloc"]), encoding="utf-8")); j, b = allocation.for_report(f, d.get("lang", "ko") == "en")
            for k in ("dollar", "inc"):
                o, v = d["judge"].get(k), j[k]
                if o is not None and (v is None or abs(o - v) > .1 * max(abs(v), .01)):
                    print(f"알림: {k}는 손으로 적은 {o} 대신 계산기 값 {v}를 썼다", file=sys.stderr)
            d["judge"].update(j)
            if d["sections"].get("capital"): d["sections"]["capital"]["blocks"] = b + (d["sections"]["capital"].get("blocks") or [])
            if f.get("missing"): print("알림: 자본배분에서 못 읽은 숫자 " + ", ".join(f["missing"]), file=sys.stderr)
        if isinstance(d.get("check"), str):
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import quarter_check
            f = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), d["check"]), encoding="utf-8")); en = d.get("lang", "ko") == "en"
            if d["sections"].get("profit"): d["sections"]["profit"]["blocks"] = quarter_check.blocks(f, en) + (d["sections"]["profit"].get("blocks") or [])
            for x in f["alerts"]:
                d["sources"] = list(d.get("sources") or []) + [[("Unusual quarter" if en else "이상한 분기 이유")] + list(y) for y in ((x.get("why") or {}).get("src") or [])]
                if not x.get("why"): print(f"알림: 이상한 분기의 이유({x['key']})가 비어 있다. 분기보고서와 인터넷에서 찾아 --why로 넣는다", file=sys.stderr)
        for k, sec in (("drivers", "profit"), ("runway", "safety")):
            if isinstance(d.get(k), str) and d["sections"].get(sec):
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import drivers, runway
                f = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), d[k]), encoding="utf-8")); en = d.get("lang", "ko") == "en"
                b = drivers.blocks(f, (d["judge"].get("lines") or {}).get("mode") == "P/TBV", en) if k == "drivers" else runway.blocks(f, en)
                old = d["sections"][sec].get("blocks") or []; at = sum(x.get("t") == "box" for x in old[:3]) if k == "drivers" else 0
                d["sections"][sec]["blocks"] = old[:at] + b + old[at:]
        if d.get("auto"):
            if not isinstance(d.get("figures"), str): raise SystemExit("auto를 쓰려면 figures 파일이 있어야 한다")
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import autofill
            rd = lambda x: json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), x), encoding="utf-8"))
            f = rd(d["figures"]); f.setdefault("rote", None); f["rote"] = f["rote"] or d["judge"].get("rote")
            print("자동으로 채운 것: " + json.dumps(autofill.add(d, f, rd(d["auto"]) if isinstance(d["auto"], str) else None), ensure_ascii=False), file=sys.stderr)
        if isinstance(d.get("emp"), str):
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import employees
            f = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), d["emp"]), encoding="utf-8"))
            if d["sections"].get("profit"): d["sections"]["profit"]["blocks"] = (d["sections"]["profit"].get("blocks") or []) + employees.blocks(f, d.get("lang", "ko") == "en")
        if isinstance(d.get("acq"), str):
            d["acq"] = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.json)), d["acq"]), encoding="utf-8"))
        page = render(d)
        open(a.out, "w", encoding="utf-8").write(page)
        print(json.dumps({k: v[0][0] for k, v in judge(merged(d)["judge"]).items()}, ensure_ascii=False)); print(a.out)
