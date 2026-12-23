#!/usr/bin/env python3
"""질적분석 보고서 한 장을 만든다. 칸 이름, 순서, 모양은 이 파일이 정하고 글은 quality.json에서 온다.
  python3 render_quality.py quality.json --out quality.html
  python3 render_quality.py --self-test

quality.json (글에는 **굵게**만 쓸 수 있다. answer는 그 칸의 답 한두 문장):
{"name":"회사", "code":"000000.KS", "date":"2026-01-02", "lang":"ko", "headline":"한 줄 결론",
 "summary":["무엇을 팔아 돈을 버나","왜 다른 데로 안 가나","무엇이 무너뜨릴 수 있나","경영진을 믿을 만한가","어떤 자로 재 볼까"],   다섯 답을 이 순서로
 "forces":{"answer":"", "rows":[["기존 경쟁","중간","왜","반대로 보면"], ...]},      세기: 낮음 · 중간 · 높음. 그림 자리가 정해져 있으니 기존 경쟁, 새 경쟁자, 사 가는 쪽, 재료 파는 쪽, 대신할 것 순서로 다섯 줄
 "chain":{"answer":"", "flow":["재료","이 회사","가게","손님"], "me":1,                     me = flow에서 이 회사의 자리(0부터)
          "split":[["단계 이름",25,"어디서 나온 숫자"], ...합계 100], "text":["누가 값을 정하나","3~5년 뒤 돈이 옮겨 갈 곳"], "note":"추정 방법"},   몫을 모르면 숫자 대신 null. 100원을 낸 쪽이 마지막 손님이 아니면 "title":"가게가 낸 100원, 누가 나눠 갖나"처럼 제목을 바꾼다
 "moat":{"answer":"", "stay":[["네트워크","아직 모름","무엇이 좋은가","왜 못 따라 하나 / 약한 점"], 락인, 브랜드], "copy":[비용, 기술, 독점 자원, 일하는 방식],
         "table":{"title":"","head":["",""],"rows":[["",""]],"note":""}},                    확인 정도: 확인됨 · 일부만 확인 · 아직 모름 · 반대 증거 있음. table은 없어도 된다
 "life":{"answer":"", "stage":4, "text":"번 돈을 실제로 그렇게 쓰나"},                      0 창업 · 1 초기 성장 · 2 고성장 · 3 성숙 성장 · 4 성숙 안정 · 5 쇠퇴
 "people":{"answer":"", "rows":[["능력","자사주","확인됨","근거"], ...일곱 줄], "events":[["2026년 3월","무슨 일","어디까지 왔나"]]},   묶음: 능력 · 이해관계 · 신뢰
 "wrong":{"answer":"", "items":["우위를 깨뜨릴 사건"], "watch":["계속 볼 숫자"]},
 "sources":[["이름","https://..."]]}
"lang":"en"이면 칸 이름이 영어로 나온다. 글도 영어로 넣고, 세기는 Low · Medium · High, 확인 정도는 Confirmed · Partly confirmed · Not known yet · Evidence against, 묶음은 Ability · Interests · Integrity로 쓴다.
"""
import argparse, html, json, re

LEVEL = {"낮음": (1, "g"), "중간": (2, "o"), "높음": (3, "r"), "Low": (1, "g"), "Medium": (2, "o"), "High": (3, "r")}
PROOF = {"확인됨": "g", "일부만 확인": "o", "아직 모름": "n", "반대 증거 있음": "r", "Confirmed": "g", "Partly confirmed": "o", "Not known yet": "n", "Evidence against": "r"}
ASK = [("무엇을 팔아 돈을 버나", "How does it make money?"), ("왜 다른 데로 안 가나", "Why don't customers go elsewhere?"), ("무엇이 무너뜨릴 수 있나", "What could bring it down?"),
       ("경영진을 믿을 만한가", "Can management be trusted?"), ("어떤 자로 재 볼까 (임시)", "Which yardstick? (provisional)")]
STAGE = [("창업", "Start-up"), ("초기 성장", "Young growth"), ("고성장", "High growth"), ("성숙 성장", "Mature growth"), ("성숙 안정", "Mature stable"), ("쇠퇴", "Decline")]
USE = [("돈을 넣을 때", "Put money in"), ("돈으로 키울 때", "Reinvest"), ("주주에게 돌려줄 때", "Return cash")]
CSS = """:root{color-scheme:light dark;--bg:light-dark(#f2f3f5,#101215);--card:light-dark(#fff,#1c1f24);--t:light-dark(#191f28,#eef0f3);--m:light-dark(#6b7684,#98a1ac);--l:light-dark(#e5e8eb,#2c3036);--tr:light-dark(#eef0f3,#2a2e34);--b:#3182f6;--bd:#1b64da;--g:light-dark(#0f8f47,#3ecb7a);--r:light-dark(#d93a3f,#ff7a7d);--o:light-dark(#c46a00,#ffb35c);--dot:#ff8a00}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--t);font:14px/1.55 Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all;overflow-wrap:break-word}main{max-width:460px;margin:auto;padding:12px 12px 32px}
.c{background:var(--card);border-radius:18px;padding:18px 16px;margin:0 0 10px;scroll-margin-top:10px}h1{font-size:19px;margin:0 0 4px;line-height:1.4}h2{font-size:16px;margin:0;line-height:1.4}h3{font-size:14px;margin:18px 0 6px}p{margin:8px 0;text-wrap:pretty}.s{color:var(--m);font-size:13px}.s p,p.s{line-height:1.5}
.ln{display:flex;flex-wrap:wrap;column-gap:14px}.ans{font-weight:700;font-size:17px;line-height:1.45;margin:10px 0 2px;text-wrap:balance}
.hd{display:flex;justify-content:space-between;align-items:center;gap:10px}.ch{flex:none;font-size:12px;font-weight:600;font-style:normal;padding:3px 9px;border-radius:99px;white-space:nowrap;color:var(--k);background:color-mix(in srgb,var(--k) 13%,var(--card))}.g{--k:var(--g)}.o{--k:var(--o)}.r{--k:var(--r)}.n{--k:var(--m)}
.it{padding:12px 0;border-top:1px solid var(--l)}.it:first-child{border-top:0}.it:last-child{padding-bottom:0}.it b.h{font-size:14.5px}.it p{margin:4px 0 0}
.kv{display:flex;justify-content:space-between;align-items:baseline;gap:14px;padding:8px 0;border-top:1px solid var(--l)}.kv span{flex:none;max-width:58%;color:var(--m)}.kv b{text-align:right;text-wrap:balance}
.q{padding:10px 0;border-top:1px solid var(--l)}.q:first-child{border-top:0}.q:last-child{padding-bottom:0}.q span{display:block;font-size:12.5px;color:var(--m);margin-bottom:1px}
svg{width:100%;height:auto;display:block}ul{padding-left:18px;margin:6px 0}li{margin:4px 0;text-wrap:pretty}details{border-top:1px solid var(--l);margin-top:14px}summary{cursor:pointer;color:var(--b);padding:11px 0 2px;font-size:13.5px}a{color:var(--b)}
.mt{display:inline-flex;gap:3px;margin-right:8px;vertical-align:1px}.mt i{width:16px;height:6px;border-radius:3px;background:var(--tr)}.mt i.on{background:var(--k)}.lv{flex:none;font-size:12.5px;font-weight:600;color:var(--k);white-space:nowrap}
.fl{display:flex;flex-wrap:wrap;gap:6px 4px;align-items:center;margin:12px 0}.fl span{padding:5px 10px;border-radius:99px;background:var(--tr);font-size:13px}.fl span.on{background:var(--b);color:#fff;font-weight:700}.fl i{font-style:normal;color:var(--m)}
.sp{display:flex;gap:2px;height:46px;border-radius:10px;overflow:hidden;margin:14px 0 6px}.sp div{display:flex;align-items:center;justify-content:center;font-weight:700}.sw{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:7px}
.gp{margin:18px 0 0;padding:7px 11px;border-radius:10px;background:var(--tr);font-size:13.5px;font-weight:700}.gp+.it{border-top:0}
.ev{padding:0 0 14px 16px;border-left:2px solid var(--l);position:relative;margin-left:5px}.ev:last-child{padding-bottom:0}.ev:before{content:"";position:absolute;left:-6px;top:5px;width:10px;height:10px;border-radius:50%;background:var(--dot)}.ev p{margin:2px 0 0}
.cap{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:2px 12px;margin:14px 0 8px}.cap b{font-size:15px}.cap span{font-size:12.5px;color:var(--m)}
.x5{display:grid;grid-template-columns:1fr 16px 1.12fr 16px 1fr;gap:3px 2px;align-items:center;text-align:center}.x5>i{font-style:normal;color:var(--m);font-size:12px;line-height:1}.x5 div{border-radius:12px;padding:10px 4px;background:color-mix(in srgb,var(--k) 12%,var(--card));border:1px solid color-mix(in srgb,var(--k) 35%,var(--card))}.x5 b{display:block;font-size:13px;line-height:1.35}.x5 .lv{display:block;margin-top:5px}.x5 .mt{margin:0 5px 0 0}.x5 .mt i{width:11px;background:color-mix(in srgb,var(--k) 20%,var(--card))}.x5 .mt i.on{background:var(--k)}
.bo{display:grid;gap:8px}.bo.two{grid-template-columns:1fr 1fr}.bo.tri{grid-template-columns:1fr 1.25fr 1fr}.bo>div{background:var(--tr);border-radius:14px;padding:11px 8px 8px}.bo h4{margin:0 2px 8px;font-size:13.5px;line-height:1.35}.bo h4 small{display:block;font-weight:500;font-size:11.5px;color:var(--b)}
.tl{background:var(--card);border-radius:10px;padding:8px 9px;margin-top:6px;border-left:4px solid var(--k)}.tl.n{opacity:.72}.tl b{display:block;font-size:13px;line-height:1.35}.tl span{display:block;font-size:11.5px;font-weight:600;color:var(--k);line-height:1.4}
.tb{width:100%;border-collapse:collapse;font-size:13.5px}.tb th{font-weight:500;font-size:12.5px;color:var(--m)}.tb th,.tb td{padding:7px 0 7px 8px;border-bottom:1px solid var(--l);text-align:right}.tb th:first-child,.tb td:first-child{text-align:left;padding-left:0}
.wr{display:grid;grid-template-columns:22px 1fr;gap:8px;margin-top:10px}.wr i{font-style:normal;width:22px;height:22px;border-radius:50%;background:color-mix(in srgb,var(--dot) 16%,var(--card));color:var(--o);font-size:12.5px;font-weight:700;text-align:center;line-height:22px}
@media(max-width:360px){.x5 .mt{display:flex;justify-content:center;margin:0 0 2px}}"""
SHADE = ["var(--bd)", "#6aa8fb", "#bcd9fd", "var(--l)", "var(--tr)"]


def tx(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(s)))


def p(s, c=""):
    return f'<p class="{c}">{tx(s)}</p>' if s else ""


def many(v):
    return [v] if isinstance(v, str) else v or []


def curve(k, en):
    pts = [(28, 112), (94, 94), (160, 62), (226, 36), (292, 32), (352, 62)]
    d = f"M{pts[0][0]} {pts[0][1]}" + "".join(f" C{(a[0]+b[0])/2} {a[1]} {(a[0]+b[0])/2} {b[1]} {b[0]} {b[1]}" for a, b in zip(pts, pts[1:]))
    s = ""
    for g in range(3):
        on = g == k // 2
        s += f'<rect x="{3+g*126}" y="6" width="122" height="172" rx="10" fill="{"color-mix(in srgb,var(--b) 10%,var(--card))" if on else "var(--tr)"}"/><text x="{64+g*126}" y="166" text-anchor="middle" font-size="11.5" font-weight="700" fill="{"var(--b)" if on else "var(--m)"}">{USE[g][en]}</text>'
    s += f'<path d="{d}" fill="none" stroke="var(--b)" stroke-width="2.5"/>'
    for i, (x, y) in enumerate(pts):
        on = i == k
        tx_ = STAGE[i][en].split() if en else [STAGE[i][0]]
        s += f'<circle cx="{x}" cy="{y}" r="{8 if on else 4}" fill="{"var(--dot)" if on else "var(--card)"}" stroke="{"var(--card)" if on else "var(--b)"}" stroke-width="2"/>'
        s += "".join(f'<text x="{(34, 97, 160, 219, 287, 346)[i]}" y="{136+j*12}" text-anchor="middle" font-size="11" font-weight="{800 if on else 500}" fill="{"var(--t)" if on else "var(--m)"}">{w}</text>' for j, w in enumerate(tx_))
    return f'<svg viewBox="0 0 380 184" style="margin-top:12px">{s}</svg>'


def pick(table, v, what):
    if v not in table:
        raise SystemExit(f"{what}에 쓸 수 없는 말: {v} (쓸 수 있는 말: {', '.join(table)})")
    return table[v]


def item(name, level, good, but, but_label):
    c = pick(PROOF, level, "확인 정도")
    return f'<div class="it"><div class="hd"><b class="h">{tx(name)}</b><em class="ch {c}">{tx(level)}</em></div>{p(good)}{p((but_label + ": " if but_label else "") + but, "s") if but else ""}</div>'


def cap(name, right=""):
    return f'<div class="cap"><b>{name}</b><span>{right}</span></div>'


def tally(levels):
    """확인 정도를 세어 "확인됨 1 · 일부만 확인 3"처럼 적는다."""
    return " · ".join(f"{k} {levels.count(k)}" for k in PROOF if k in levels)


def tile(name, level):
    return f'<div class="tl {pick(PROOF, level, "확인 정도")}"><b>{tx(str(name).split("(")[0].strip())}</b><span>{tx(level)}</span></div>'


def meter(k):
    return '<span class="mt">' + "".join(f'<i class="{"on" if j < k else ""}"></i>' for j in range(3)) + "</span>"


def cross(rows):
    """가운데에 기존 경쟁, 위 새 경쟁자, 오른쪽 사 가는 쪽, 왼쪽 재료 파는 쪽, 아래 대신할 것."""
    if len(rows) != 5:
        return ""
    def box(i, area):
        k, c = pick(LEVEL, rows[i][1], "세기")
        return f'<div class="{c}" style="grid-area:{area}"><b>{tx(rows[i][0])}</b><span class="lv">{meter(k)}{tx(rows[i][1])}</span></div>'
    ar = lambda s, area: f'<i style="grid-area:{area}">{s}</i>'
    return '<div class="x5">' + box(1, "1/3") + ar("▼", "2/3") + box(3, "3/1") + ar("▶", "3/2") + box(0, "3/3") + ar("◀", "3/4") + box(2, "3/5") + ar("▲", "4/3") + box(4, "5/3") + "</div>"


def render(d):
    en = int(d.get("lang", "ko") == "en")
    _ = lambda ko, e: e if en else ko
    miss = [k for k in ("summary", "forces", "chain", "moat", "life", "people", "wrong") if not d.get(k)]
    if miss:
        raise SystemExit("빠진 칸: " + ", ".join(miss))
    if len(d["summary"]) != 5:
        raise SystemExit("summary는 다섯 답이어야 한다")
    sec = lambda t, f, x, body: f'<section class="c"><h2>{t}</h2><div class="s">{f}</div>{p(x.get("answer"), "ans")}{body}</section>'
    o = f'<section class="c"><h1>{tx(d["name"])} {_("질적분석", "· Quality")}</h1><div class="s ln"><span>{tx(d.get("code", ""))}</span><span>{tx(d.get("date", ""))}{_(" 기준", "")}</span></div>{p(d["headline"], "ans")}</section>'
    o += f'<section class="c"><h2>{_("1분 요약", "In one minute")}</h2><div>' + "".join(f'<div class="q"><span>{a[en]}</span>{tx(b)}</div>' for a, b in zip(ASK, d["summary"])) + "</div></section>"
    more = lambda body: f'<details><summary>{_("하나씩 이유 보기", "See the reasons one by one")}</summary>{body}</details>'
    # 다섯 가지 힘
    b = ""
    for n, lv, why, but in d["forces"]["rows"]:
        k, c = pick(LEVEL, lv, "세기")
        b += f'<div class="it {c}"><div class="hd"><b class="h">{tx(n)}</b><span class="lv">{meter(k)}{tx(lv)}</span></div>{p(why)}{p(_("반대로 보면: ", "On the other hand: ") + but, "s") if but else ""}</div>'
    o += sec(_("돈 벌기 쉬운 시장인가", "Is this an easy market to make money in?"), "5 Forces", d["forces"], cap(_("다섯 가지 힘", "Five forces"), _("칸이 찰수록 이익을 깎는다", "Fuller = eats more profit")) + cross(d["forces"]["rows"]) + more(b))
    # 밸류체인
    x = d["chain"]; sp = x.get("split") or []; known = [r for r in sp if r[1] is not None]
    if known and len(known) == len(sp) and abs(sum(r[1] for r in sp) - 100) > .5:
        raise SystemExit("chain.split의 합계가 100이 아니다")
    b = '<div class="fl">' + "<i>→</i>".join(f'<span class="{"on" if i == x.get("me") else ""}">{tx(n)}</span>' for i, n in enumerate(x.get("flow", []))) + "</div>" if x.get("flow") else ""
    cash = lambda v: _("모름", "unknown") if v is None else _(f"{v:g}원", f"${v:g}")
    if known:
        b += '<div class="sp">' + "".join(f'<div style="flex:{r[1] if r[1] is not None else max(1, 100-sum(k[1] for k in known))};background:{SHADE[min(i, 4)]};color:{"#fff" if i == 0 else "#191f28" if i < 3 else "var(--t)"}">{cash(r[1]) if (r[1] or 0) >= 8 else ""}</div>' for i, r in enumerate(sp)) + "</div>"
    b += "".join(f'<div class="it"><div class="hd"><b class="h"><i class="sw" style="background:{SHADE[min(i, 4)]}"></i>{tx(n)}</b><b>{cash(v)}</b></div>{p(s, "s")}</div>' for i, (n, v, s) in enumerate(sp))
    b += "".join(p(t) for t in many(x.get("text")))
    if x.get("note"):
        b += f'<details><summary>{_("이 숫자를 어떻게 구했나", "How these numbers were worked out")}</summary>{p(x["note"], "s")}</details>'
    o += sec(tx(x["title"]) if x.get("title") else _("손님이 낸 100원, 누가 나눠 갖나", "Who shares the customer's $100?"), _("밸류체인", "Value chain"), x, b)
    # 해자
    x = d["moat"]; b = ""; al = x.get("stay", []) + x.get("copy", [])
    top = cap(_(f"해자 {len(al)}가지", f"{len(al)} moats"), tally([r[1] for r in al])) + '<div class="bo two">' + "".join(f'<div><h4>{q}</h4>{"".join(tile(r[0], r[1]) for r in x.get(k, []))}</div>' for k, q in (("stay", _("손님이 못 떠나나", "Customers can't leave?")), ("copy", _("남이 못 따라 하나", "Rivals can't copy?")))) + "</div>"
    for k, t in (("stay", _("손님이 못 떠나나", "Are customers unable to leave?")), ("copy", _("남이 못 따라 하나", "Are rivals unable to copy it?"))):
        b += f'<div class="gp">{t}</div>' + "".join(item(*r, "") for r in x.get(k, []))
    if x.get("table"):
        t = x["table"]; row = lambda g, r: "<tr>" + "".join(f"<{g}>{tx(c)}</{g}>" for c in r) + "</tr>"
        b += f'<h3>{tx(t.get("title", ""))}</h3><table class="tb">{row("th", t["head"])}{"".join(row("td", r) for r in t["rows"])}</table>{p(t.get("note"), "s")}'
    o += sec(_("손님이 못 떠나나, 남이 못 따라 하나", "Are customers unable to leave? Are rivals unable to copy it?"), "7 Moat", x, top + more(b))
    x = d["life"]
    if x.get("stage") not in range(6):
        raise SystemExit("life.stage는 0~5")
    o += sec(_("이 회사는 지금 몇 살쯤인가", "How old is this business?"), _("회사 나이 여섯 단계 (다모다란)", "Six life-cycle stages (Damodaran)"), x, curve(x["stage"], en) + "".join(p(t) for t in many(x.get("text"))))
    # 경영진
    x = d["people"]; b, last = "", None
    ask = {"능력": "돈을 잘 쓰나", "이해관계": "주주와 같이 버나", "신뢰": "말한 대로 하나", "Ability": "Spends well?", "Interests": "Earns with owners?", "Integrity": "Keeps its word?"}
    gs = list(dict.fromkeys(r[0] for r in x["rows"]))
    top = cap(_(f"경영진 점검 {len(x['rows'])}가지", f"{len(x['rows'])} management checks"), tally([r[2] for r in x["rows"]])) + f'<div class="bo {"tri" if len(gs) == 3 else "two"}">' + "".join(f'<div><h4>{tx(g)}<small>{ask.get(g, "")}</small></h4>{"".join(tile(r[1], r[2]) for r in x["rows"] if r[0] == g)}</div>' for g in gs) + "</div>"
    for g, n, lv, why in x["rows"]:
        if g != last:
            b += f'<div class="gp">{tx(g)}</div>'; last = g
        b += item(n, lv, why, "", "")
    b = top + more(b)
    if x.get("events"):
        b += f'<h3 style="margin:22px 0 10px">{_("큰 사건", "Major events")}</h3>' + "".join(f'<div class="ev"><div class="s">{tx(a)}</div><b>{tx(t)}</b>{p(s, "s")}</div>' for a, t, s in x["events"])
    o += sec(_("경영진의 능력, 이해관계, 신뢰는 어떤가", "How are management's ability, interests and integrity?"), _("능력 · 이해관계 · 신뢰", "Ability · Interests · Integrity"), x, b)
    x = d["wrong"]; w = " · ".join(many(x.get("watch")))
    b = "".join(f'<div class="wr"><i>{i}</i><span>{tx(t)}</span></div>' for i, t in enumerate(x.get("items", []), 1))
    b += f'<div class="gp">{_("계속 볼 숫자", "Numbers to watch")}</div><ul>' + "".join(f"<li>{tx(t)}</li>" for t in many(x.get("watch"))) + "</ul>" if w else ""
    o += sec(_("내 생각이 틀렸다면 무엇 때문일까", "If I'm wrong, why?"), _("통합 검증", "Final check"), x, b)
    src = d.get("sources") or []
    link = lambda n, u: f'<a href="{html.escape(u)}">{tx(n)}</a>' if re.match("https?://", u or "") else tx(n)
    o += (f'<section class="c"><h2>{_("출처", "Sources")}</h2><ul>' + "".join(f'<li>{link(n, u)}</li>' for n, u in src) + "</ul>"
          + p(_('투자 권유가 아니라 공시와 기사로 회사를 점검한 결과예요. "아직 모름"은 이번에 확인하지 못했다는 뜻이에요.', 'This is a check of filings and press, not investment advice. "Not known yet" means it could not be verified this time.'), "s") + "</section>")
    return f'<!DOCTYPE html><html lang="{_("ko", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{tx(d["name"])} {_("질적분석", "· Quality")}</title><style>{CSS}</style></head><body><main>{o}</main></body></html>'


def self_test():
    P, L = ["Confirmed", "Partly confirmed", "Not known yet", "Evidence against"], ["Low", "Medium", "High"]
    d = dict(name="Test", code="T", date="2026-01-02", lang="en", headline="**h** <x>", summary=["a"] * 5, forces=dict(answer="a", rows=[["f", l, "w", "b"] for l in L]),
             chain=dict(answer="a", flow=["x", "y"], me=0, split=[["x", 60, "s"], ["y", 40, "s"]], text="t", note="n"), moat=dict(answer="a", stay=[["m", v, "g", ""] for v in P], copy=[], table=dict(title="t", head=["a", "b"], rows=[["1", "2"]])),
             life=dict(answer="a", stage=4, text="t"), people=dict(answer="a", rows=[["Ability", "n", "Confirmed", "e"]], events=[["2026", "e", "s"]]), wrong=dict(answer="a", items=["i"], watch=["w"]), sources=[["s", "https://x.y"], ["b", "javascript:1"]])
    e = render(d)
    assert "&lt;x&gt;" in e and "javascript" not in e and not re.search("[가-힣]", re.sub(r"<style>.*?</style>", "", e, flags=re.S)), "영어판에 한글"
    assert "질적분석" in render({**d, "lang": "ko"})
    for bad in ({"chain": {**d["chain"], "split": [["x", 60, "s"]]}}, {"life": {"stage": 9}}, {"forces": {"rows": [["f", "?", "w", "b"]]}}, {"moat": None}):
        try:
            render({**d, **bad})
        except SystemExit:
            continue
        raise AssertionError(bad)
    print("tests pass")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("json", nargs="?"); a.add_argument("--out", default="quality.html"); a.add_argument("--self-test", action="store_true")
    v = a.parse_args()
    if v.self_test:
        self_test()
    elif not v.json:
        a.error("quality.json이 필요하다")
    else:
        d = json.load(open(v.json, encoding="utf-8")); open(v.out, "w", encoding="utf-8").write(render(d)); print(v.out)
