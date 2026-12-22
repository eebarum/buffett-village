#!/usr/bin/env python3
"""정량분석 보고서 한 장을 만든다: 수익성 · 성장성 · 안전성 · 자본배분 · 가격.
칸 이름, 순서, 판정은 이 파일이 정한다. 숫자와 글은 report.json에서 온다.
  python3 render_report.py report.json --out report.html
  python3 render_report.py --self-test

report.json:
{"name":"회사", "code":"000000.KS", "lang":"ko", "sub":"2026-01-02 종가 10,000원 · 시가총액 1조 원 · 2025년 3분기 보고서까지", "headline":"한 줄 결론",
 "judge":{"r":0.12, "financial":false,
   "ret":0.17, "ret_med":0.24,            ROIC와 10년 보통 값(중앙값). 금융사는 ROE
   "eps_g10":0.095, "eps_g5":0.06,        주당순이익 성장률. 못 구하면 null
   "cover":126, "no_interest":false, "debt":0.12, "current":6.7, "losses":0,   이자보상배율, 부채비율, 유동비율, 10년 중 적자 횟수
   "capital_ok":null,                     금융사만: 자본비율이 규제 기준을 넉넉히 넘으면 true
   "dollar":1.35, "inc":0.084, "inc_ttm":0.125,   1달러 테스트, 증분 ROE, 최근 1년까지 넣은 증분 ROE
   "price":47200, "buy_line":46688},      매수선은 price_lines.py 값
 "sections":{"profit":{"summary":"한눈에 보기 한 줄","answer":"답 한두 문장","blocks":[...]}, "growth":{}, "safety":{}, "capital":{}, "price":{}},
 "handoff":[["어떤 자로 잴까","역DCF"]], "unknown":["..."], "method":["..."], "sources":"..."}
blocks (글에는 **굵게**만 쓸 수 있다):
 {"t":"lines","title":"","years":[2016],"series":[["장사 돈",[40.1],"b"]],"rule":12,"note":""}   색 b g r
 {"t":"pair","years":[2016],"eps":[1248],"oe":[722],"note":""}    주당순이익과 주당 주주이익, 같은 눈금
 {"t":"bars","title":"","years":[2016],"v":[1],"color":"b","note":""}
 {"t":"table","head":["",""],"rows":[["",""]],"num":true}
 {"t":"band","title":"","min":6.4,"med":10,"max":23.6,"now":15.2,"rank":0.93}
 {"t":"text","s":""} {"t":"note","s":""} {"t":"box","title":"","s":""} {"t":"more","title":"","blocks":[]}
"""
import argparse, html, json, re, sys

W = 400
COL = {"b": "var(--b)", "g": "var(--g)", "r": "var(--r)"}
NAMES = [("profit", "수익성", "잘 벌고, 번 돈이 실제로 남나", "Profitability", "Does it earn well, and does the money stay?"),
         ("growth", "성장성", "얼마나 크고 있나", "Growth", "How fast is it growing?"),
         ("safety", "안전성", "나쁜 해가 와도 버티나", "Safety", "Can it survive a bad year?"),
         ("capital", "자본배분", "남긴 돈을 잘 굴렸나", "Capital allocation", "Did the money it kept work hard?"),
         ("price", "가격", "지금 싼가, 싸 보이는 함정은 아닌가", "Price", "Is it cheap now, or a trap that looks cheap?")]
GOOD, CHECK, WEAK, NA = ("좋음", "Good", "g"), ("확인 필요", "Check", "o"), ("약함", "Weak", "r"), ("잴 수 없음", "Can't be judged", "n")


def judge(j):
    """다섯 칸의 판정. 기준 숫자는 정한 값일 뿐이다."""
    r, out = j.get("r", .12), {}
    a, m = j.get("ret"), j.get("ret_med")
    if a is None or m is None:
        out["profit"] = NA
    else:  # 바라는 수익률을 넘고, 자기 10년 보통 값의 80%는 되나
        n = (a >= r) + (a >= .8 * m)
        out["profit"] = (WEAK, CHECK, GOOD)[n]
    g, h = j.get("eps_g10"), j.get("eps_g5")
    if g is None and h is None:
        out["growth"] = NA
    elif None in (g, h):
        out["growth"] = CHECK
    else:
        out["growth"] = GOOD if min(g, h) >= .05 else WEAK if max(g, h) < 0 else CHECK
    if j.get("financial"):
        ok, loss = j.get("capital_ok"), j.get("losses")
        out["safety"] = NA if ok is None or loss is None else GOOD if ok and loss == 0 else WEAK if not ok else CHECK
    else:
        c, d, q, loss = j.get("cover"), j.get("debt"), j.get("current"), j.get("losses")
        free = j.get("no_interest")
        if None in (d, q, loss) or (c is None and not free):
            out["safety"] = NA
        elif (not free and c < 1) or loss >= 3:
            out["safety"] = WEAK
        else:
            out["safety"] = GOOD if (free or c >= 5) and d <= 1 and q >= 1 and loss == 0 else CHECK
    d, i, t = j.get("dollar"), j.get("inc"), j.get("inc_ttm")
    if d is None or i is None:
        out["capital"] = NA
    else:
        n = (d >= 1) + (i >= r)
        out["capital"] = CHECK if n == 1 or (t is not None and (t >= r) != (i >= r)) else GOOD if n else WEAK
    p, b = j.get("price"), j.get("buy_line")
    out["price"] = NA if not p or not b else ("싸다", "Cheap", "g") if p <= b else ("거의 제값", "Near fair", "o") if p <= b * 1.1 else ("비싸다", "Expensive", "r")
    return out


def tx(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(s)))


def num(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.1f}" if abs(v) >= 10 else f"{v:,.2f}"


def yr(y):
    return f"{y % 100:02d}" if isinstance(y, int) else tx(y)


def bars(xs, vs, col, top=None):
    ok = [v for v in vs if v is not None]
    top = top or max(max(ok), 0) or 1
    k, low = 120 / top, max(0, -min(ok)) * 120 / top
    step = W / len(vs); bw = step * .62; z = 146; s = ""
    for i, (x, v) in enumerate(zip(xs, vs)):
        X = step * i + (step - bw) / 2; mid = X + bw / 2
        s += f'<text class="a" x="{mid:.1f}" y="{z + low + (34 if low else 18):.1f}">{yr(x)}</text>'
        if v is None:
            s += f'<text class="a" x="{mid:.1f}" y="{z - 5}">?</text>'
            continue
        h = max(1, abs(v) * k); y = z - h if v >= 0 else z
        s += f'<rect x="{X:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="3" fill="{COL[col] if v >= 0 else COL["r"]}"/>'
        if len(vs) <= 10:
            s += f'<text class="v" x="{mid:.1f}" y="{(y - 6) if v >= 0 else y + h + 15:.1f}">{num(v)}</text>'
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
        top = max([v for v in b["eps"] + b["oe"] if v is not None] + [0]) or 1
        same = _("두 그래프는 눈금이 같아요. ", "Both charts use the same scale. ")
        return (f'<h3>{_("한 주당 순이익", "Earnings per share")}</h3>' + bars(b["years"], b["eps"], "b", top)
                + f'<h3>{_("한 주당 주주이익 (실제로 남은 돈)", "Owner earnings per share (cash actually left)")}</h3>' + bars(b["years"], b["oe"], "g", top)
                + f'<p class="s">{same}{tx(b.get("note", ""))}</p>')
    if t == "table":
        cell = lambda tag, r: "<tr>" + "".join(f"<{tag}>{tx(c)}</{tag}>" for c in r) + "</tr>"
        return title + f'<div class="tw"><table class="{"num" if b.get("num") else ""}">{cell("th", b["head"])}{"".join(cell("td", r) for r in b["rows"])}</table></div>' + note
    if t == "band":
        p = lambda v: 3 + 94 * min(1, max(0, (v - b["min"]) / ((b["max"] - b["min"]) or 1)))
        x = _("배", "x")
        return (f'<div class="bd"><div class="s">{tx(b["title"])}</div><div class="trk"><i style="left:{p(b["med"]):.1f}%"></i><b style="left:{p(b["now"]):.1f}%"></b></div>'
                f'<div class="bl"><span>{_("가장 쌌을 때", "low")} {b["min"]:.1f}{x}</span><span>{_("보통", "usual")} {b["med"]:.1f}{x}</span><span>{_("가장 비쌌을 때", "high")} {b["max"]:.1f}{x}</span></div>'
                + f'<p>{_("지금", "Now")} <b>{b["now"]:.1f}{x}</b> · ' + _(f'이 기간의 <b>{b["rank"]*100:.0f}%</b>가 지금보다 쌌거나 같았어요.', f'at or below today on <b>{b["rank"]*100:.0f}%</b> of days.') + '</p></div>')
    if t in ("text", "note"):
        return f'<p class="{"s" if t == "note" else ""}">{tx(b["s"])}</p>'
    if t == "box":
        return f'<div class="box"><b>{tx(b["title"])}</b><p>{tx(b["s"])}</p></div>'
    if t == "more":
        return f'<details><summary>{_("자세히", "More")}: {tx(b["title"])}</summary>{"".join(block(x, en) for x in b["blocks"])}</details>'
    raise SystemExit("모르는 블록: " + t)


CSS = """:root{color-scheme:light dark;--bg:light-dark(#f2f4f6,#15171a);--card:light-dark(#fff,#1f2226);--t:light-dark(#191f28,#f1f3f5);--m:light-dark(#6b7684,#9aa3ad);--l:light-dark(#e5e8eb,#33383e);--b:light-dark(#3182f6,#5b9dff);--g:light-dark(#0f8a45,#3ecb7a);--r:light-dark(#d93a3f,#ff7a7d);--o:light-dark(#b85c00,#ffab57)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--t);font:16px/1.65 -apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all;overflow-wrap:anywhere}main{max-width:720px;margin:auto;padding:20px 14px 40px}
.c{background:var(--card);border-radius:20px;padding:22px 20px;margin:0 0 14px;scroll-margin-top:10px}h1{font-size:26px;margin:0 0 2px}h2{font-size:21px;margin:0 0 12px;line-height:1.4}h3{font-size:16px;margin:24px 0 8px}p{margin:10px 0}.s{color:var(--m);font-size:14px}
.hd{display:flex;justify-content:space-between;align-items:center;gap:10px}.hd h2{margin:0}.ans{font-weight:700;font-size:17px;margin:12px 0}
.ch{font-size:13px;font-weight:600;font-style:normal;padding:4px 10px;border-radius:99px;white-space:nowrap;color:var(--k);background:color-mix(in srgb,var(--k) 14%,var(--card))}.g{--k:var(--g)}.o{--k:var(--o)}.r{--k:var(--r)}.n{--k:var(--m)}
.ov a{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center;padding:13px 0;border-top:1px solid var(--l);color:inherit;text-decoration:none;font-size:14.5px;line-height:1.45}.ov a:first-child{border:0}.ov b{font-size:16px}
.tw{overflow-x:auto;margin:8px 0 12px}table{border-collapse:collapse;width:100%;font-size:14.5px}th{text-align:left;color:var(--m);font-weight:500;font-size:13px}th,td{padding:9px 8px 9px 0;border-bottom:1px solid var(--l);vertical-align:top}.num th:not(:first-child),.num td:not(:first-child){text-align:right;white-space:nowrap;padding:9px 0 9px 8px}
td b{white-space:nowrap}svg{width:100%;display:block}svg text{font-size:11.5px;fill:var(--m)}svg .v{fill:var(--t);font-weight:600;text-anchor:middle}.a{text-anchor:middle}svg .l{text-anchor:start}
.trk{height:10px;border-radius:9px;background:linear-gradient(90deg,var(--g),var(--l) 45%,var(--r));margin:14px 0 8px;position:relative}.trk i{position:absolute;top:-4px;width:2px;height:18px;background:var(--m)}.trk b{position:absolute;top:-5px;width:20px;height:20px;margin-left:-10px;border-radius:50%;background:var(--b);border:3px solid var(--card)}.bl{display:flex;justify-content:space-between;gap:8px;font-size:12.5px;color:var(--m)}.bd{margin:18px 0}
.box{border:1.5px solid var(--b);border-radius:14px;padding:14px 16px;margin-top:18px}.box p{margin:6px 0 0}ul{padding-left:20px;margin:6px 0}details{border-top:1px solid var(--l);margin-top:14px}summary{cursor:pointer;color:var(--b);padding:12px 0 4px;font-size:15px}
@media(max-width:520px){.c{padding:20px 16px}.num{font-size:12.5px;letter-spacing:-.02em}.num th{font-size:11.5px}.num th:not(:first-child),.num td:not(:first-child){padding-left:5px}.ov a{grid-template-columns:1fr auto;gap:4px 10px}.ov span{grid-row:2;grid-column:1/3;color:var(--m)}}"""


def render(d):
    en = d.get("lang", "ko") == "en"
    _ = lambda ko, e: e if en else ko
    v, secs = judge(d["judge"]), d["sections"]
    miss = [k for k, *_n in NAMES if not (secs.get(k) or {}).get("answer")]
    if miss:
        raise SystemExit("빠진 칸: " + ", ".join(miss))
    chip = lambda k: f'<em class="ch {v[k][2]}">{_(v[k][0], v[k][1])}</em>'
    name = lambda n: _(n[1], n[3])
    o = f'<section class="c"><h1>{tx(d["name"])} {_("정량분석", "in numbers")}</h1><div class="s">{tx(d.get("code", ""))} · {tx(d.get("sub", ""))}</div><p class="ans">{tx(d["headline"])}</p></section>'
    o += f'<section class="c"><h2>{_("한눈에 보기", "At a glance")}</h2><div class="ov">' + "".join(f'<a href="#{n[0]}"><b>{name(n)}</b><span>{tx(secs[n[0]].get("summary", ""))}</span>{chip(n[0])}</a>' for n in NAMES) + "</div></section>"
    for i, n in enumerate(NAMES, 1):
        s = secs[n[0]]
        o += f'<section class="c" id="{n[0]}"><div class="hd"><h2>{i}. {name(n)}</h2>{chip(n[0])}</div><div class="s">{_(n[2], n[4])}</div><p class="ans">{tx(s["answer"])}</p>{"".join(block(b, en) for b in s.get("blocks", []))}</section>'
    if d.get("handoff"):
        o += f'<section class="c"><h2>{_("매수매도분석으로 넘기는 것", "Handed to the buy/sell card")}</h2>' + block({"t": "table", "head": [_("무엇", "What"), _("값", "Value")], "rows": d["handoff"]}, en) + "</section>"
    li = lambda xs: "<ul>" + "".join(f"<li>{tx(x)}</li>" for x in xs) + "</ul>"
    rule = _("판정 기준: 수익성은 바라는 수익률과 10년 보통 값의 80%, 성장성은 주당순이익 10년·5년 모두 연 5%, 안전성은 이자의 5배·부채비율 100%·유동비율 1배·적자 0번, 자본배분은 1달러 테스트와 증분 ROE, 가격은 매수선과 그 10% 위. 정한 숫자일 뿐이에요.",
             "How the labels are set: profitability uses your required return and 80% of the 10-year usual level; growth, 5% a year in EPS over both 10 and 5 years; safety, 5x interest, debt up to 100% of equity, current ratio of 1 and no loss years; capital allocation, the one-dollar test and return on new money; price, the buy line and 10% above it. These cut-offs are choices, not laws.")
    o += (f'<section class="c"><h2>{_("아직 모르는 것", "Not known yet")}</h2>{li(d.get("unknown") or [_("없음", "None listed")])}<details><summary>{_("계산 방법과 출처", "Method and sources")}</summary>{li([rule] + d.get("method", []))}<p class="s">{tx(d.get("sources", ""))}</p></details>'
          f'<p class="s">{_("투자 권유가 아니라 공시 숫자를 점검한 결과예요.", "This is a check of reported numbers, not investment advice.")}</p></section>')
    return f'<!DOCTYPE html><html lang="{_("ko", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{tx(d["name"])} {_("정량분석", "in numbers")}</title><style>{CSS}</style></head><body><main>{o}</main></body></html>'


def self_test():
    j = dict(r=.12, ret=.17, ret_med=.24, eps_g10=.095, eps_g5=.06, cover=126, debt=.12, current=6.7, losses=0, dollar=1.35, inc=.084, inc_ttm=.125, price=101, buy_line=100)
    k = lambda **x: {a: b[0] for a, b in judge({**j, **x}).items()}
    assert k() == dict(profit="확인 필요", growth="좋음", safety="좋음", capital="확인 필요", price="거의 제값")
    assert k(price=100)["price"] == "싸다" and k(price=111)["price"] == "비싸다" and k(buy_line=None)["price"] == "잴 수 없음"
    assert k(cover=.9)["safety"] == "약함" and k(cover=None, no_interest=True)["safety"] == "좋음" and k(cover=None)["safety"] == "잴 수 없음"
    assert k(dollar=.5, inc_ttm=None)["capital"] == "약함" and k(inc=.2, inc_ttm=.2)["capital"] == "좋음"
    assert k(ret=.05)["profit"] == "약함" and k(eps_g10=-.1, eps_g5=-.1)["growth"] == "약함"
    s = dict(summary="a", answer="**b** <x>", blocks=[dict(t="pair", years=[2020, 2021, 2022], eps=[1, 2, 3], oe=[-1, None, 2]), dict(t="lines", years=[2020, 2021], series=[["A", [1, 2], "b"], ["B", [1, 2], "g"]], rule=1.5),
             dict(t="more", title="m", blocks=[dict(t="table", head=["h"], rows=[["1"]], num=True), dict(t="band", title="P", min=1, med=2, max=3, now=2, rank=.5)])])
    d = dict(name="Test", headline="h", judge=j, sections={n[0]: s for n in NAMES})
    e = render({**d, "lang": "en"})
    assert "&lt;x&gt;" in render(d) and not re.search("[가-힣]", re.sub(r"<style>.*?</style>", "", e, flags=re.S)), "영어판에 한글"
    print("tests pass")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("json", nargs="?"); p.add_argument("--out", default="report.html"); p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        self_test()
    elif not a.json:
        p.error("report.json이 필요하다")
    else:
        d = json.load(open(a.json, encoding="utf-8")); open(a.out, "w", encoding="utf-8").write(render(d))
        print(json.dumps({k: v[0] for k, v in judge(d["judge"]).items()}, ensure_ascii=False)); print(a.out)
