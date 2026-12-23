#!/usr/bin/env python3
"""질적분석 보고서 한 장을 만든다. 칸 이름, 순서, 모양은 이 파일이 정하고 글은 quality.json에서 온다.
  python3 render_quality.py quality.json --out quality.html
  python3 render_quality.py --self-test

quality.json (글에는 **굵게**만 쓸 수 있다. answer는 그 칸의 답 한두 문장):
{"name":"회사", "code":"000000.KS", "date":"2026-01-02", "lang":"ko", "headline":"한 줄 결론",
 "summary":["무엇을 팔아 돈을 버나","왜 다른 데로 안 가나","무엇이 무너뜨릴 수 있나","경영진을 믿을 만한가","어떤 자로 재 볼까"],   다섯 답을 이 순서로
 "forces":{"verdict":"보통", "answer":"", "rows":[["기존 경쟁","중간","왜","반대로 보면"], ...]},      세기: 낮음 · 중간 · 높음 · 판단보류(기준은 references/five-forces.md). 그림 자리가 정해져 있으니 기존 경쟁, 새 경쟁자, 사 가는 쪽, 재료 파는 쪽, 대신할 것 순서로 다섯 줄.
          verdict = 돈 벌기: 쉬움 · 보통 · 어려움
 "chain":{"answer":"", "flow":["재료","이 회사","가게","손님"], "me":1,                     me = flow에서 이 회사의 자리(0부터)
          "split":[["단계 이름",25,"어디서 나온 숫자"], ...합계 100], "text":["누가 값을 정하나","3~5년 뒤 돈이 옮겨 갈 곳"], "note":"추정 방법"},   몫을 모르면 숫자 대신 null. 100원을 낸 쪽이 마지막 손님이 아니면 "title":"가게가 낸 100원, 누가 나눠 갖나"처럼 제목을 바꾼다
          "stages":[["재료","가죽 농장과 바깥 공방","바깥",22,"왜 이 숫자인가"],["공방","장인이 만든다","우리",7,""], ...합계 100],   **이것을 먼저 쓴다.** 재료부터 손님까지 차례로 [단계, 누가 무엇을 하나, 우리·바깥·남음, 100원 중 몫, 설명]. 이 회사가 직접 하는 단계는 "우리", 손님 뒤에 따로 보여 줄 세금과 이익은 "남음"(맨 끝 줄이 이 회사에 남는 돈). 쓰면 flow와 split은 그리지 않는다. 몫을 모르면 null
          "power":[["값을 누가 정하나",""],["누가 없으면 멈추나",""],["3~5년 뒤 돈이 어디로 가나",""]],   stages와 함께 쓰는 세 답
 "moat":{"verdict":"있음", "answer":"", "stay":[["네트워크","아직 모름","무엇이 좋은가","왜 못 따라 하나 / 약한 점"], 락인, 브랜드], "copy":[비용, 기술, 독점 자원, 일하는 방식],
         "table":{"title":"","head":["",""],"rows":[["",""]],"note":""}},                    확인 정도: 확인됨 · 일부만 확인 · 아직 모름 · 반대 증거 있음. table은 없어도 된다.
          verdict = 해자: 있음 · 없음 · 모름. 있음은 확인됨이나 일부만 확인인 줄이 하나는 있어야 한다. 확인됨이 없고 일부만 확인뿐이면 스크립트가 "약한 해자"로 바꿔 쓴다
          반대 증거 있음 = 찾아봤더니 이 강점은 없다(화면에는 없음). 아직 모름 = 자료를 못 찾아 판단하지 못했다
 "life":{"answer":"", "stage":4, "text":"번 돈을 실제로 그렇게 쓰나"},                      0 창업 · 1 초기 성장 · 2 고성장 · 3 성숙 성장 · 4 성숙 안정 · 5 쇠퇴
 "people":{"answer":"", "rows":[["능력","자사주","확인됨","근거"], ...일곱 줄], "events":[["2026년 3월","무슨 일","어디까지 왔나"]]},   묶음: 능력 · 이해관계 · 신뢰. 결론은 자동으로 나온다(반대 증거가 하나라도 있으면 조심)
 화면에는 신호등 말로 바뀌어 나온다. 해자: 강함 · 약함 · 없음 · 모름 / 경영진: 좋음 · 보통 · 주의 · 모름 / 다섯 가지 힘: 안전 · 보통 · 위험
 "next":{"ruler":"역DCF", "why":""},
          ruler = 역DCF · P/TBV · 둘 다 · 멈춤. SKILL.md의 잣대 표로 정한다. 해자가 있는데 P/TBV면 why에 이유를 짧게 쓴다(은행이라서, 값을 시장이 정해서).
 "sources":[["자료 이름","https://...","자료 날짜"]]}   날짜는 그 자료가 나온 날. 규칙은 references/sources.md
"lang":"en"이면 칸 이름이 영어로 나온다. 글도 영어로 넣고, 세기는 Low · Medium · High, 확인 정도는 Confirmed · Partly confirmed · Not known yet · Evidence against, 묶음은 Ability · Interests · Integrity, verdict는 Easy · Average · Hard와 Yes · No · Unknown으로 쓴다.
"""
import argparse, html, json, re

# 넣는 말 → (화면에 보이는 말, 영어, 색). 넣는 말은 근거가 얼마나 있나, 보이는 말은 좋은가 나쁜가
LEVEL = {"낮음": ("안전", "Safe", "g"), "중간": ("보통", "Fair", "o"), "높음": ("위험", "Risky", "r"), "판단보류": ("모름", "Unknown", "n")}
MOAT = {"확인됨": ("강함", "Strong", "g"), "일부만 확인": ("약함", "Weak", "o"), "반대 증거 있음": ("없음", "None", "n"), "아직 모름": ("모름", "Unknown", "u")}
TEAM = {"확인됨": ("좋음", "Good", "g"), "일부만 확인": ("보통", "Fair", "o"), "반대 증거 있음": ("주의", "Caution", "r"), "아직 모름": ("모름", "Unknown", "n")}
EASY = {"쉬움": ("돈 벌기 쉬운 시장", "Easy market", "g"), "보통": ("돈 벌기 보통인 시장", "Average market", "o"), "어려움": ("돈 벌기 어려운 시장", "Hard market", "r")}
THIN = ("약한 해자", "Thin moat", "o")
HAVE = {"있음": ("해자 있음", "Has a moat", "g"), "없음": ("해자 없음", "No moat", "r"), "모름": ("해자 아직 모름", "Moat unknown", "n")}
for _t, _en in ((LEVEL, ("Low", "Medium", "High", "Withheld")), (MOAT, ("Confirmed", "Partly confirmed", "Evidence against", "Not known yet")), (TEAM, ("Confirmed", "Partly confirmed", "Evidence against", "Not known yet")),
                (EASY, ("Easy", "Average", "Hard")), (HAVE, ("Yes", "No", "Unknown"))):
    _t.update(zip(_en, list(_t.values())))
ASK = [("무엇을 팔아 돈을 버나", "How does it make money?"), ("왜 다른 데로 안 가나", "Why don't customers go elsewhere?"), ("무엇이 무너뜨릴 수 있나", "What could bring it down?"),
       ("경영진을 믿을 만한가", "Can management be trusted?"), ("어떤 자로 재 볼까 (임시)", "Which yardstick? (provisional)")]
STAGE = [("창업", "Start-up"), ("초기 성장", "Young growth"), ("고성장", "High growth"), ("성숙 성장", "Mature growth"), ("성숙 안정", "Mature stable"), ("쇠퇴", "Decline")]
USE = [("돈을 넣을 때", "Put money in"), ("돈으로 키울 때", "Reinvest"), ("주주에게 돌려줄 때", "Return cash")]
CSS = """:root{color-scheme:light dark;--bg:light-dark(#f2f3f5,#101215);--card:light-dark(#fff,#1c1f24);--t:light-dark(#191f28,#eef0f3);--m:light-dark(#6b7684,#98a1ac);--l:light-dark(#e5e8eb,#2c3036);--tr:light-dark(#eef0f3,#2a2e34);--b:#3182f6;--bd:#1b64da;--g:light-dark(#0f8f47,#3ecb7a);--r:light-dark(#d93a3f,#ff7a7d);--o:light-dark(#c46a00,#ffb35c);--dot:#ff8a00}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--t);font:14px/1.55 Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all;overflow-wrap:break-word}main{max-width:460px;margin:auto;padding:12px 12px 32px}
.c{background:var(--card);border-radius:18px;padding:18px 16px;margin:0 0 10px;scroll-margin-top:10px}h1{font-size:19px;margin:0 0 4px;line-height:1.4}h2{font-size:16px;margin:0;line-height:1.4}h3{font-size:14px;margin:18px 0 6px}p{margin:8px 0;text-wrap:pretty}.s{color:var(--m);font-size:13px}.s p,p.s{line-height:1.5}
.ln{display:flex;flex-wrap:wrap;column-gap:14px}.ans{font-weight:700;font-size:17px;line-height:1.45;margin:10px 0 2px;text-wrap:balance}
.hd{display:flex;justify-content:space-between;align-items:center;gap:10px}.ch{flex:none;font-size:12px;font-weight:600;font-style:normal;padding:3px 9px;border-radius:99px;white-space:nowrap;color:var(--k);background:color-mix(in srgb,var(--k) 13%,var(--card))}.g{--k:var(--g)}.o{--k:var(--o)}.r{--k:var(--r)}.n,.u{--k:var(--m)}
.it{padding:12px 0;border-top:1px solid var(--l)}.it:first-child{border-top:0}.it:last-child{padding-bottom:0}.it b.h{font-size:14.5px}.it p{margin:4px 0 0}
.kv{display:flex;justify-content:space-between;align-items:baseline;gap:14px;padding:8px 0;border-top:1px solid var(--l)}.kv span{flex:none;max-width:58%;color:var(--m)}.kv b{text-align:right;text-wrap:balance}
.q{padding:10px 0;border-top:1px solid var(--l)}.q:first-child{border-top:0}.q:last-child{padding-bottom:0}.q span{display:block;font-size:12.5px;color:var(--m);margin-bottom:1px}
svg{width:100%;height:auto;display:block}ul{padding-left:18px;margin:6px 0}li{margin:4px 0;text-wrap:pretty}details{border-top:1px solid var(--l);margin-top:14px}summary{cursor:pointer;color:var(--b);padding:11px 0 2px;font-size:13.5px}a{color:var(--b)}
.fl{display:flex;flex-wrap:wrap;gap:6px 4px;align-items:center;margin:12px 0}.fl span{padding:5px 10px;border-radius:99px;background:var(--tr);font-size:13px}.fl span.on{background:var(--b);color:#fff;font-weight:700}.fl i{font-style:normal;color:var(--m)}
.sp{display:flex;gap:2px;height:46px;border-radius:10px;overflow:hidden;margin:14px 0 6px}.sp div{display:flex;align-items:center;justify-content:center;font-weight:700}.sw{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:7px}
.gp{margin:18px 0 0;padding:7px 11px;border-radius:10px;background:var(--tr);font-size:13.5px;font-weight:700}.gp+.it{border-top:0}
.ev{padding:0 0 14px 16px;border-left:2px solid var(--l);position:relative;margin-left:5px}.ev:last-child{padding-bottom:0}.ev:before{content:"";position:absolute;left:-6px;top:5px;width:10px;height:10px;border-radius:50%;background:var(--dot)}.ev p{margin:2px 0 0}
.vd{display:flex;align-items:center;gap:9px;font-size:23px;font-weight:800;line-height:1.35;margin:12px 0 0;color:var(--k)}.vd i{width:15px;height:15px;border-radius:50%;background:var(--k);flex:none}.vd+.ans{font-size:15px;font-weight:500;margin-top:6px;text-wrap:pretty}
.top3{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;margin-top:14px}.top3 div{border-radius:12px;padding:9px 6px;text-align:center;background:color-mix(in srgb,var(--k) 12%,var(--card))}.top3 span{display:block;font-size:12px;color:var(--m)}.top3 b{font-size:16px;color:var(--k)}
.cap{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:2px 12px;margin:14px 0 8px}.cap b{font-size:15px}.cap span{font-size:12.5px;color:var(--m)}
.x5{display:grid;grid-template-columns:1fr 16px 1.12fr 16px 1fr;gap:3px 2px;align-items:center;text-align:center}.x5>i{font-style:normal;color:var(--m);font-size:12px;line-height:1}.x5 div{border-radius:12px;padding:10px 4px;background:color-mix(in srgb,var(--k) 12%,var(--card));border:1px solid color-mix(in srgb,var(--k) 35%,var(--card))}.x5 b{display:block;font-size:13px;line-height:1.35}.x5 span{display:block;margin-top:2px;font-size:15px;font-weight:800;color:var(--k)}
.bo{display:grid;gap:8px}.bo.two{grid-template-columns:1fr 1fr}.bo.tri{grid-template-columns:1fr 1.25fr 1fr}.bo>div{background:var(--tr);border-radius:14px;padding:11px 8px 8px}.bo h4{margin:0 2px 8px;font-size:13.5px;line-height:1.35}.bo h4 small{display:block;font-weight:500;font-size:11.5px;color:var(--b)}
.tl{display:flex;justify-content:space-between;align-items:center;gap:4px 6px;flex-wrap:wrap;background:var(--card);border-radius:10px;padding:8px 9px;margin-top:6px;border-left:4px solid var(--k)}.tl.n{opacity:.72}.tl.u{border-left-style:dashed}.tl.u span:after{content:" ?"}
.vc{margin:14px 0 2px}.vc>div{border-radius:14px;padding:11px 13px;background:var(--tr)}.vc>div.me{background:color-mix(in srgb,var(--b) 11%,var(--card));box-shadow:inset 4px 0 var(--b)}.vc>i{display:block;text-align:center;font-style:normal;color:var(--m);font-size:12px;line-height:20px}.vc .hd b{font-size:15px}.vc .hd b+b{font-size:19px}.vc small{display:inline-block;margin-left:7px;font-size:12px;font-weight:600;color:var(--m)}.vc .me small{color:var(--b)}.vc p{margin:3px 0 0}.vc h3{margin:14px 0 6px}.vc .end2{background:none;border:1px solid var(--l);margin-top:6px}.vc .end2:last-child{border:2px solid var(--g)}.vc .end2:last-child .hd b+b{color:var(--g)}.vc .end{background:none;text-align:center;padding:2px;font-weight:700}.tl b{font-size:13px;line-height:1.35}.tl span{flex:none;font-size:13px;font-weight:800;color:var(--k)}
.w3{margin-top:14px;display:grid;gap:7px}.w3>div{display:grid;grid-template-columns:42% 1fr;gap:10px;align-items:center;border-radius:14px;padding:11px 12px;border:2px solid var(--l);color:var(--m)}.w3>div:not(.on){opacity:.55}.w3>div.on{border-color:var(--k);background:color-mix(in srgb,var(--k) 10%,var(--card));color:var(--t)}.w3 span{font-size:13.5px;font-weight:600;line-height:1.4;text-wrap:balance}.w3 b{display:block;font-size:19px;line-height:1.3;font-weight:800}.w3 .on b{color:var(--k)}.w3 small{display:block;font-size:12.5px;line-height:1.4;text-wrap:balance}
.tb{width:100%;border-collapse:collapse;font-size:13.5px}.tb th{font-weight:500;font-size:12.5px;color:var(--m)}.tb th,.tb td{padding:7px 0 7px 8px;border-bottom:1px solid var(--l);text-align:right}.tb th:first-child,.tb td:first-child{text-align:left;padding-left:0}"""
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


def item(table, en, name, level, good, but=""):
    v = pick(table, level, "확인 정도")
    return f'<div class="it"><div class="hd"><b class="h">{tx(name)}</b><em class="ch {v[2]}">{v[en]}</em></div>{p(good)}{p(but, "s") if but else ""}</div>'


def cap(name, right=""):
    return f'<div class="cap"><b>{name}</b><span>{right}</span></div>'


def tile(table, en, name, level):
    v = pick(table, level, "확인 정도")
    return f'<div class="tl {v[2]}"><b>{tx(str(name).split("(")[0].strip())}</b><span>{v[en]}</span></div>'


def verdict(v, en):
    return f'<div class="vd {v[2]}"><i></i>{v[en]}</div>'


def team(rows):
    """경영진 결론. 반대 증거가 하나라도 있으면 조심, 없고 확인된 것이 넷 이상이면 믿을 만함."""
    c = [pick(TEAM, r[2], "확인 정도")[2] for r in rows]
    return ("조심해서 볼 경영진", "Handle with care", "r", "조심", "Care") if "r" in c else ("믿을 만한 경영진", "Trustworthy", "g", "좋음", "Good") if c.count("g") >= 4 else ("더 확인할 경영진", "Needs more checking", "o", "확인 필요", "Check")


def cross(rows, en):
    """가운데에 기존 경쟁, 위 새 경쟁자, 오른쪽 사 가는 쪽, 왼쪽 재료 파는 쪽, 아래 대신할 것."""
    if len(rows) != 5:
        return ""
    def box(i, area):
        v = pick(LEVEL, rows[i][1], "세기")
        return f'<div class="{v[2]}" style="grid-area:{area}"><b>{tx(rows[i][0])}</b><span>{v[en]}</span></div>'
    ar = lambda s, area: f'<i style="grid-area:{area}">{s}</i>'
    return '<div class="x5">' + box(1, "1/3") + ar("▼", "2/3") + box(3, "3/1") + ar("▶", "3/2") + box(0, "3/3") + ar("◀", "3/4") + box(2, "3/5") + ar("▲", "4/3") + box(4, "5/3") + "</div>"


def check(d):
    """정해 둔 증거 기준(references/seven-moat.md, five-forces.md)에 어긋나면 멈춘다."""
    for r in d["moat"].get("stay", []) + d["moat"].get("copy", []):
        if pick(MOAT, r[1], "확인 정도")[2] == "g" and not re.search(r"\d", " ".join(map(str, r[2:]))):
            raise SystemExit(f"{r[0]}: 확인됨이면 이유에 숫자와 기간이 있어야 한다(references/seven-moat.md)")
    lv = [pick(LEVEL, r[1], "세기")[2] for r in d["forces"]["rows"]]
    if len(lv) == 5:
        want = "o" if lv.count("n") > 1 else "gorrrr"[max(0, lv.count("r") - 1)]
        if pick(EASY, d["forces"].get("verdict"), "forces.verdict")[2] != want:
            raise SystemExit(f"다섯 가지 힘: 높음 {lv.count('r')}개, 판단보류 {lv.count('n')}개면 시장은 '{ {'g': '쉬움', 'o': '보통', 'r': '어려움'}[want] }'이어야 한다(references/five-forces.md)")


def render(d):
    en = int(d.get("lang", "ko") == "en")
    _ = lambda ko, e: e if en else ko
    miss = [k for k in ("summary", "forces", "chain", "moat", "life", "people", "next") if not d.get(k)]
    if miss:
        raise SystemExit("빠진 칸: " + ", ".join(miss))
    if len(d["summary"]) != 5:
        raise SystemExit("summary는 다섯 답이어야 한다")
    ev, mv, tv = pick(EASY, d["forces"].get("verdict"), "forces.verdict"), pick(HAVE, d["moat"].get("verdict"), "moat.verdict"), team(d["people"]["rows"])
    proof = [pick(MOAT, r[1], "확인 정도")[2] for r in d["moat"].get("stay", []) + d["moat"].get("copy", [])]
    if mv[2] == "g" and "g" not in proof and "o" in proof:
        mv = THIN
    if mv[2] == "g" and not any(pick(MOAT, r[1], "확인 정도")[2] in "go" for r in d["moat"].get("stay", []) + d["moat"].get("copy", [])):
        raise SystemExit("해자 있음인데 확인된 줄이 하나도 없다")
    sec = lambda t, f, x, body, vd="": f'<section class="c"><h2>{t}</h2><div class="s">{f}</div>{vd}{p(x.get("answer"), "ans")}{body}</section>'
    o = f'<section class="c"><h1>{tx(d["name"])} {_("질적분석", "· Quality")}</h1><div class="s ln"><span>{tx(d.get("code", ""))}</span><span>{tx(d.get("date", ""))}{_(" 기준", "")}</span></div>{p(d["headline"], "ans")}<div class="top3">' + "".join(f'<div class="{c}"><span>{a}</span><b>{w}</b></div>' for a, w, c in (
        (_("시장", "Market"), {"g": _("쉬움", "Easy"), "o": _("보통", "Average"), "r": _("어려움", "Hard")}[ev[2]], ev[2]), (_("해자", "Moat"), {"g": _("있음", "Yes"), "o": _("약함", "Thin"), "r": _("없음", "No"), "n": _("모름", "Unknown")}[mv[2]], mv[2]), (_("경영진", "Management"), tv[3 + en], tv[2]))) + "</div></section>"
    o += f'<section class="c"><h2>{_("1분 요약", "In one minute")}</h2><div>' + "".join(f'<div class="q"><span>{a[en]}</span>{tx(b)}</div>' for a, b in zip(ASK, d["summary"])) + "</div></section>"
    more = lambda body: f'<details><summary>{_("하나씩 이유 보기", "See the reasons one by one")}</summary>{body}</details>'
    # 다섯 가지 힘
    b = ""
    for n, lv, why, but in d["forces"]["rows"]:
        lv = pick(LEVEL, lv, "세기")
        b += f'<div class="it"><div class="hd"><b class="h">{tx(n)}</b><em class="ch {lv[2]}">{lv[en]}</em></div>{p(why)}{p(_("반대로 보면: ", "On the other hand: ") + but, "s") if but else ""}</div>'
    o += sec(_("돈 벌기 쉬운 시장인가", "Is this an easy market to make money in?"), "5 Forces", d["forces"], cap(_("다섯 가지 힘", "Five forces"), _("빨강 = 이익을 많이 뺏긴다", "Red = eats a lot of profit")) + cross(d["forces"]["rows"], en) + more(b), verdict(ev, en))
    # 밸류체인
    x = d["chain"]; sp = x.get("split") or []; known = [r for r in sp if r[1] is not None]
    if known and len(known) == len(sp) and abs(sum(r[1] for r in sp) - 100) > .5:
        raise SystemExit("chain.split의 합계가 100이 아니다")
    st = x.get("stages") or []
    if st:
        if all(r[3] is not None for r in st) and abs(sum(r[3] for r in st) - 100) > .5:
            raise SystemExit("chain.stages의 합계가 100이 아니다")
        mine = [r[2] in ("우리", "own") for r in st]
        if not any(mine):
            raise SystemExit("chain.stages: 이 회사가 하는 단계를 하나는 '우리'로 적는다")
        sp = known = []
    b = '<div class="fl">' + "<i>→</i>".join(f'<span class="{"on" if i == x.get("me") else ""}">{tx(n)}</span>' for i, n in enumerate(x.get("flow", []))) + "</div>" if x.get("flow") and not st else ""
    cash = lambda v: _("모름", "unknown") if v is None else _(f"{v:g}원", f"${v:g}")
    if st:
        who = tx(d["name"].split("(")[0].strip())
        last = (ord(who[-1]) - 44032) % 28 if "가" <= who[-1] <= "힣" else 0
        tag = lambda r: _(f"{who}{'이' if last else '가'} 직접", f"{who} itself") if r[2] in ("우리", "own") else _("바깥 회사", "outside") if r[2] in ("바깥", "outside") else ""
        row = lambda r: f'<div class="{"me" if r[2] in ("우리", "own") else "end2" if r[2] in ("남음", "left") else ""}"><div class="hd"><b>{tx(r[0])}<small>{tag(r)}</small></b><b>{cash(r[3])}</b></div>{p(r[1])}{p(r[4] if len(r) > 4 else "", "s")}</div>'
        left = [r for r in st if r[2] in ("남음", "left")]
        b += '<div class="vc">' + "<i>▼</i>".join(row(r) for r in st if r not in left) + f'<i>▼</i><div class="end">{_("손님이 100원을 낸다", "The customer pays $100")}</div>' + (f'<h3>{_("위의 몫을 빼면", "After the shares above")}</h3>' + "".join(map(row, left)) if left else "") + "</div>"
        b += "".join(f'<div class="q"><span>{tx(a)}</span>{tx(t)}</div>' for a, t in x.get("power", []))
    if known:
        b += '<div class="sp">' + "".join(f'<div style="flex:{r[1] if r[1] is not None else max(1, 100-sum(k[1] for k in known))};background:{SHADE[min(i, 4)]};color:{"#fff" if i == 0 else "#191f28" if i < 3 else "var(--t)"}">{cash(r[1]) if (r[1] or 0) >= 8 else ""}</div>' for i, r in enumerate(sp)) + "</div>"
    b += "".join(f'<div class="it"><div class="hd"><b class="h"><i class="sw" style="background:{SHADE[min(i, 4)]}"></i>{tx(n)}</b><b>{cash(v)}</b></div>{p(s, "s")}</div>' for i, (n, v, s) in enumerate(sp))
    b += "".join(p(t) for t in many(x.get("text")))
    if x.get("note"):
        b += f'<details><summary>{_("이 숫자를 어떻게 구했나", "How these numbers were worked out")}</summary>{p(x["note"], "s")}</details>'
    o += sec(tx(x["title"]) if x.get("title") else _("손님이 낸 100원, 누가 나눠 갖나", "Who shares the customer's $100?"), _("밸류체인", "Value chain"), x, b)
    # 해자
    x = d["moat"]; b = ""; al = x.get("stay", []) + x.get("copy", [])
    top = cap(_(f"해자 {len(al)}가지", f"{len(al)} moats"), _("일곱 개가 다 있을 필요는 없다. 강함 하나면 해자다", "One strong box is a moat. No company needs all seven")) + '<div class="bo two">' + "".join(f'<div><h4>{q}</h4>{"".join(tile(MOAT, en, r[0], r[1]) for r in x.get(k, []))}</div>' for k, q in (("stay", _("손님이 못 떠나나", "Customers can't leave?")), ("copy", _("남이 못 따라 하나", "Rivals can't copy?")))) + "</div>"
    for k, t in (("stay", _("손님이 못 떠나나", "Are customers unable to leave?")), ("copy", _("남이 못 따라 하나", "Are rivals unable to copy it?"))):
        b += f'<div class="gp">{t}</div>' + "".join(item(MOAT, en, *r) for r in x.get(k, []))
    if x.get("table"):
        t = x["table"]; row = lambda g, r: "<tr>" + "".join(f"<{g}>{tx(c)}</{g}>" for c in r) + "</tr>"
        b += f'<h3>{tx(t.get("title", ""))}</h3><table class="tb">{row("th", t["head"])}{"".join(row("td", r) for r in t["rows"])}</table>{p(t.get("note"), "s")}'
    o += sec(_("손님이 못 떠나나, 남이 못 따라 하나", "Are customers unable to leave? Are rivals unable to copy it?"), "7 Moat", x, top + p(_("강함 = 숫자로 확인함 · 약함 = 근거가 일부뿐 · 없음 = 찾아보니 이 강점은 없음 · 모름 = 자료를 못 찾음", "Strong = proven in numbers · Weak = only partly proven · None = checked, not there · Unknown = no data found"), "s") + more(b), verdict(mv, en))
    x = d["life"]
    if x.get("stage") not in range(6):
        raise SystemExit("life.stage는 0~5")
    o += sec(_("이 회사는 지금 몇 살쯤인가", "How old is this business?"), _("회사 나이 여섯 단계 (다모다란)", "Six life-cycle stages (Damodaran)"), x, curve(x["stage"], en) + "".join(p(t) for t in many(x.get("text"))))
    # 경영진
    x = d["people"]; b, last = "", None
    ask = {"능력": "돈을 잘 쓰나", "이해관계": "주주와 같이 버나", "신뢰": "말한 대로 하나", "Ability": "Spends well?", "Interests": "Earns with owners?", "Integrity": "Keeps its word?"}
    gs = list(dict.fromkeys(r[0] for r in x["rows"]))
    top = cap(_(f"경영진 점검 {len(x['rows'])}가지", f"{len(x['rows'])} management checks"), _("빨강이 있으면 이유를 꼭 본다", "Always read the red ones")) + f'<div class="bo {"tri" if len(gs) == 3 else "two"}">' + "".join(f'<div><h4>{tx(g)}<small>{ask.get(g, "")}</small></h4>{"".join(tile(TEAM, en, r[1], r[2]) for r in x["rows"] if r[0] == g)}</div>' for g in gs) + "</div>"
    for g, n, lv, why in x["rows"]:
        if g != last:
            b += f'<div class="gp">{tx(g)}</div>'; last = g
        b += item(TEAM, en, n, lv, why)
    b = top + more(b)
    if x.get("events"):
        b += f'<h3 style="margin:22px 0 10px">{_("큰 사건", "Major events")}</h3>' + "".join(f'<div class="ev"><div class="s">{tx(a)}</div><b>{tx(t)}</b>{p(s, "s")}</div>' for a, t, s in x["events"])
    o += sec(_("경영진의 능력, 이해관계, 신뢰는 어떤가", "How are management's ability, interests and integrity?"), _("능력 · 이해관계 · 신뢰", "Ability · Interests · Integrity"), x, b, verdict(tv, en))
    # 다음 단계: 두 갈래 가운데 이 회사가 어느 쪽인가
    x = d["next"]; rl = {"Reverse DCF": "역DCF", "Both": "둘 다", "Stop": "멈춤"}.get(x.get("ruler"), x.get("ruler"))
    if rl not in ("역DCF", "P/TBV", "둘 다", "멈춤"):
        raise SystemExit("next.ruler는 역DCF · P/TBV · 둘 다 · 멈춤")
    if (rl == "역DCF" and mv[2] not in "go") or (rl == "P/TBV" and mv[2] in "go" and not x.get("why")):
        raise SystemExit("해자 결론과 자가 안 맞는다. 해자가 있는데 P/TBV면 why에 이유를 쓴다")
    a, z = rl in ("역DCF", "둘 다"), rl in ("P/TBV", "둘 다")
    ways = [("g", a, _("해자가 있다", "Has a moat"), _("역DCF", "Reverse DCF"), _("앞으로 벌 돈으로 잰다. 값이 맞으면 오래 들고 갈 후보", "Measure by future earnings. At the right price, a long-term candidate")),
            ("o", z, _("해자는 없고 공장, 농장, 배로 번다", "No moat, earns from factories, farms or ships"), "P/TBV", _("가진 재산으로 잰다. 사이클을 보며 쌀 때 사서 비쌀 때 판다", "Measure by what it owns. Watch the cycle, buy low and sell high")),
            ("r", rl == "멈춤", _("해자도 재산도 없다", "Neither moat nor assets"), _("멈춤", "Stop"), _("잴 자가 없다. 다른 회사를 본다", "No yardstick fits. Look at another company"))]
    b = '<div class="w3">' + "".join(f'<div class="{"on " + c if on else ""}"><span>{q}</span><div><b>{r}</b><small>{s}</small></div></div>' for c, on, q, r, s in ways) + "</div>"
    if rl != "P/TBV" or not x.get("why"):
        b += p(_("은행·보험·증권은 해자가 있어도 P/TBV로 잰다", "Banks, insurers and brokers use P/TBV even with a moat"), "s")
    last = d["name"].split("(")[0].strip()[-1:]
    nm = _(d["name"] + ("은 " if "가" <= last <= "힣" and (ord(last) - 0xAC00) % 28 else "는 " if "가" <= last <= "힣" else ": "), d["name"] + ": ")
    say = {"역DCF": _("역DCF로 잰다", "go to reverse DCF"), "P/TBV": _("P/TBV로 잰다", "go to P/TBV"), "둘 다": _("아직 몰라 둘 다 재 본다", "not settled, so measure both"), "멈춤": _("잴 자가 없어 여기서 멈춘다", "stop here, no yardstick fits")}[rl]
    vd = f'<div class="vd {"g" if rl == "역DCF" else "o" if rl != "멈춤" else "r"}" style="font-size:20px"><i></i><span>{tx(nm)}{say}</span></div>'
    o += sec(_("그래서 어떻게 볼까", "So how should I look at it?"), _("질적분석의 결론, 양적분석으로 넘어가기", "From quality to numbers"), {"answer": x.get("why", "")}, b, vd)
    src = d.get("sources") or []
    link = lambda n, u: f'<a href="{html.escape(u)}">{tx(n)}</a>' if re.match("https?://", u or "") else tx(n)
    o += (f'<section class="c"><h2>{_("출처", "Sources")}</h2><ul>' + "".join(f'<li>{link(n, u)} · {tx(t or _("날짜 없음", "no date"))}</li>' for n, u, t in ((list(x) + ["", ""])[:3] for x in src)) + ("" if src else f'<li>{_("출처를 적지 않음", "No sources given")}</li>') + "</ul>"
          + p(_('투자 권유가 아니라 공시와 기사로 회사를 점검한 결과예요. "모름"은 이번에 확인하지 못했다는 뜻이에요.', 'This is a check of filings and press, not investment advice. "Unknown" means it could not be verified this time.'), "s") + "</section>")
    return f'<!DOCTYPE html><html lang="{_("ko", "en")}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{tx(d["name"])} {_("질적분석", "· Quality")}</title><style>{CSS}</style></head><body><main>{o}</main></body></html>'


def self_test():
    P, L = ["Confirmed", "Partly confirmed", "Not known yet", "Evidence against"], ["Low", "Medium", "High"]
    d = dict(name="Test", code="T", date="2026-01-02", lang="en", headline="**h** <x>", summary=["a"] * 5, forces=dict(verdict="Easy", answer="a", rows=[["f", l, "w", "b"] for l in L]),
             chain=dict(answer="a", flow=["x", "y"], me=0, split=[["x", 60, "s"], ["y", 40, "s"]], text="t", note="n"), moat=dict(verdict="Yes", answer="a", stay=[["m", v, "g", ""] for v in P], copy=[], table=dict(title="t", head=["a", "b"], rows=[["1", "2"]])),
             life=dict(answer="a", stage=4, text="t"), people=dict(answer="a", rows=[["Ability", "n", "Confirmed", "e"]], events=[["2026", "e", "s"]]), next=dict(ruler="Reverse DCF"), sources=[["s", "https://x.y", "2026-01-02"], ["b", "javascript:1"]])
    e = render(d)
    assert "&lt;x&gt;" in e and "javascript" not in e and not re.search("[가-힣]", re.sub(r"<style>.*?</style>", "", e, flags=re.S)), "영어판에 한글"
    assert team([["", "", "Evidence against"]])[2] == "r" and team([["", "", "Confirmed"]] * 4)[2] == "g" and team([["", "", "Not known yet"]])[2] == "o"
    assert '<a href="https://x.y">s</a> · 2026-01-02' in e and "b · no date" in e and "출처를 적지 않음" in render({**d, "lang": "ko", "sources": []})
    assert "질적분석" in render({**d, "lang": "ko"})
    s = {**d, "chain": dict(answer="a", stages=[["a", "b", "outside", 40, "c"], ["d", "e", "own", 30, ""], ["f", "g", "left", 30, ""]], power=[["q", "a"]])}
    assert "Test itself" in render(s) and "After the shares above" in render(s)
    thin = {**d, "moat": dict(verdict="Yes", answer="a", stay=[["m", "Partly confirmed", "g", ""]])}
    assert "Thin moat" in render(thin) and "Has a moat</div>" not in render(thin) and "Has a moat</div>" in e
    for bad in ({"chain": {**d["chain"], "split": [["x", 60, "s"]]}}, {"chain": {"stages": [["a", "b", "own", 60, ""]]}}, {"chain": {"stages": [["a", "b", "outside", 100, ""]]}}, {"life": {"stage": 9}}, {"forces": {"rows": [["f", "?", "w", "b"]]}}, {"moat": None}, {"next": {"ruler": "P/TBV"}}, {"next": {"ruler": "?"}}, {"moat": {**d["moat"], "verdict": "?"}}, {"moat": {"verdict": "Yes", "stay": [["m", "Not known yet", "", ""]]}}):
        try:
            render({**d, **bad})
        except SystemExit:
            continue
        raise AssertionError(bad)
    F5 = lambda *l: {**d, "moat": dict(verdict="Yes", answer="a", stay=[["m", "Confirmed", "5 years", ""]]), "forces": {**d["forces"], "verdict": "Average", "rows": [["f", x, "w", "b"] for x in l]}}
    check(F5("High", "High", "Low", "Low", "Medium")); check(F5("Withheld", "Withheld", "Low", "Low", "Low"))
    G = lambda good: {**F5("High", "High", "Low", "Low", "Medium"), "moat": dict(verdict="Yes", answer="a", stay=[["m", "Confirmed", good, ""]])}
    check(G("5 years"))
    for bad in (F5("High", "High", "High", "Low", "Low"), F5("Low", "Low", "Low", "Low", "High"), G("strong")):
        try:
            check(bad)
        except SystemExit:
            continue
        raise AssertionError("기준에 어긋난 보고서를 통과시켰다")
    print("tests pass")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("json", nargs="?"); a.add_argument("--out", default="quality.html"); a.add_argument("--self-test", action="store_true")
    v = a.parse_args()
    if v.self_test:
        self_test()
    elif not v.json:
        a.error("quality.json이 필요하다")
    else:
        d = json.load(open(v.json, encoding="utf-8")); check(d); open(v.out, "w", encoding="utf-8").write(render(d)); print(v.out)
