#!/usr/bin/env python3
"""매수매도 카드 HTML 만들기: render_card.py card.json card.html [--open]

글로 된 카드를 화면에 찍고 HTML 파일을 저장한다. --open이면 기본 브라우저로도 연다.

card.json:
{"name":"회사 이름", "currency":"원", "mcap":"1,186조 원", "sources":"DART, Yahoo", "sample":false,
 "steps":[["좋은 회사인가","..."],["어떤 자로","..."],["왜 싼가","일시적 부침 후보 · ..."]],
 "warning":"", "growth":{"label":"주당 순유형자산","rows":[[2016,100],...]},
 "lines":{price_lines.py 출력}, "signals":{signals.py 출력}, "daily":[["2026-01-02",고,저,종],...],
 "cycle":{"stage":"내리막","why":"...","signals":[["이름 · 값",true,"이유"]]}}
mcap(시가총액, 단위까지 글로), growth, signals, daily, cycle은 없으면 칸을 만들지 않는다.
cycle.stage는 골짜기 근처 · 오르막 · 정상 근처 · 내리막 중 하나. 그래야 원 그림이 나온다.
cycle.turn은 "살 때"나 "팔 때"에 해당할 때만 적는다(없으면 둘 다 회색).
"""
import html, json, os, pathlib, sys, webbrowser

E = lambda s: html.escape(str(s))
MODE = {"P/TBV": "회사 재산과 비교해서 봄(P/TBV)", "역DCF": "앞으로 벌 돈으로 계산해서 봄(역DCF)"}
CSS = """:root{--bg:#f2f4f6;--card:#fff;--tx:#191f28;--sub:#6b7684;--line:#e5e8eb;--buy:#03a35c;--buybg:#dff5ea;--sell:#e03e46;--sellbg:#fde8e9;--ac:#1b64da}
@media(prefers-color-scheme:dark){:root{--bg:#101114;--card:#1c1e23;--tx:#eceef1;--sub:#9aa3ad;--line:#33363d;--buy:#3ecf8e;--buybg:#173a2b;--sell:#ff7b80;--sellbg:#43201f;--ac:#7fb0ff}}
*{box-sizing:border-box}body{margin:0;word-break:keep-all;overflow-wrap:anywhere;background:var(--bg);color:var(--tx);font:15px/1.55 -apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif}
main{max-width:440px;margin:auto;padding:16px;display:grid;gap:12px}section{background:var(--card);border-radius:16px;padding:18px}
h1{font-size:20px;margin:0}h2{font-size:14px;color:var(--sub);font-weight:500;margin:0 0 6px}.big{font-size:22px;font-weight:700;line-height:1.35}
.s{font-size:13px;color:var(--sub)}.warn{background:var(--sellbg);color:var(--sell);font-weight:600}
dl{margin:0;display:grid;grid-template-columns:92px 1fr;gap:8px}dt{color:var(--sub)}dd{margin:0}svg{width:100%;height:auto;display:block;margin:10px 0 4px}
svg text{font-size:11px;fill:var(--sub)}ul{list-style:none;margin:8px 0 0;padding:0}li{margin:6px 0}.on{color:var(--ac);font-weight:600}"""


def money(v, cur):
    return f"{v:,.0f}{cur}" if cur in ("원", "엔") else f"{cur}{v:,.2f}"


def scale(L, cur):
    """왼쪽 싼 쪽, 오른쪽 비싼 쪽. 겹치지 않게 선 이름은 위, 지금 가격은 아래."""
    pts = [L["price"], L["buy_line"], *L["buy"]] + ([L["sell_line"], *L["sell"]] if L.get("sell") else [])
    lo, hi = min(pts), max(pts)
    pad = (hi - lo) * .08 or 1
    X = lambda v: 14 + (v - lo + pad) / (hi - lo + 2 * pad) * 372
    b = X(L["buy_line"])
    o = [f'<rect x="14" y="40" width="{b-14:.1f}" height="14" rx="4" fill="var(--buybg)"/>',
         f'<rect x="{b:.1f}" y="40" width="{386-b:.1f}" height="14" rx="4" fill="var(--line)"/>']
    if L.get("sell_line"):
        x = X(L["sell_line"])
        o.append(f'<rect x="{x:.1f}" y="40" width="{386-x:.1f}" height="14" rx="4" fill="var(--sellbg)"/>')
    for v in L["buy"] + (L.get("sell") or []):
        o.append(f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="42" y2="52" stroke="var(--sub)" opacity=".5"/>')

    def mark(v, col, name):
        x = X(v); a = "start" if x < 70 else "end" if x > 330 else "middle"
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="34" y2="58" stroke="var(--{col})" stroke-width="3"/>'
                 f'<text x="{x:.1f}" y="14" style="text-anchor:{a};fill:var(--{col})">{name}</text>'
                 f'<text x="{x:.1f}" y="28" style="text-anchor:{a}">{E(money(v, cur))}</text>')
    mark(L["buy_line"], "buy", "매수선")
    if L.get("sell_line"):
        mark(L["sell_line"], "sell", "매도선")
    p = X(L["price"]); a = "start" if p < 70 else "end" if p > 330 else "middle"
    o.append(f'<circle cx="{p:.1f}" cy="47" r="7" fill="var(--tx)" stroke="var(--card)" stroke-width="2"/>'
             f'<text x="{p:.1f}" y="76" style="text-anchor:{a};fill:var(--tx);font-weight:600">지금 {E(money(L["price"], cur))}</text>')
    return f'<svg viewBox="0 0 400 82" role="img" aria-label="가격 위치">{"".join(o)}</svg>'


STAGES = ("골짜기 근처", "오르막", "정상 근처", "내리막")


def wheel(stage, turn=None):
    """시계 방향으로 도는 네 칸. 지금 칸만 색을 칠한다."""
    if stage not in STAGES:
        return ""
    o = ['<ellipse cx="200" cy="112" rx="136" ry="80" fill="none" stroke="var(--sub)" stroke-width="1.5" stroke-dasharray="4 5" opacity=".6"/>',
         '<text x="200" y="109" style="text-anchor:middle">돌아가는 방향</text><text x="200" y="126" style="text-anchor:middle">시계 방향 →</text>']
    for name, x, y in (("정상 근처", 200, 32), ("내리막", 336, 112), ("골짜기 근처", 200, 192), ("오르막", 64, 112)):
        on = name == stage
        o.append(f'<rect x="{x-48}" y="{y-17}" width="96" height="34" rx="17" fill="var(--{"ac" if on else "bg"})" stroke="var(--{"ac" if on else "line"})"/>'
                 f'<text x="{x}" y="{y+5}" style="text-anchor:middle;font-size:14px;fill:var(--{"card" if on else "sub"});font-weight:{700 if on else 400}">{name}</text>')
    for name, x, y, col in (("팔 때", 306, 52, "sell"), ("살 때", 94, 172, "buy")):
        on = name == turn
        o.append(f'<rect x="{x-24}" y="{y-12}" width="48" height="24" rx="12" fill="var(--{col+"bg" if on else "card"})"/>'
                 f'<text x="{x}" y="{y+4}" style="text-anchor:middle;font-size:12px;fill:var(--{col if on else "sub"});font-weight:{700 if on else 400}">{name}</text>')
    return f'<svg viewBox="0 0 400 220" role="img" aria-label="업종 사이클: 지금 {E(stage)}">{"".join(o)}</svg>'


def bars(rows):
    m = max([v for _, v in rows if v is not None and v > 0] or [1]); w = 372 / len(rows); o = []
    for i, (y, v) in enumerate(rows):
        x = 14 + i * w
        if v is not None and v > 0:
            h = v / m * 86
            o.append(f'<rect x="{x+w*.15:.1f}" y="{100-h:.1f}" width="{w*.7:.1f}" height="{h:.1f}" rx="3" fill="var(--ac)" opacity="{1 if i==len(rows)-1 else .4}"/>')
        o.append(f'<text x="{x+w/2:.1f}" y="116" style="text-anchor:middle">{str(y)[-2:]}</text>')
    return f'<svg viewBox="0 0 400 120" role="img" aria-label="연도별 성장">{"".join(o)}</svg>'


def spark(daily, L, cur):
    c = [r[3] for r in daily[-60:]]; lo, hi = min(c), max(c)
    cap = f'<div class="s">최근 {len(c)}거래일 주가 · 가장 높았을 때 {E(money(hi, cur))} · 가장 낮았을 때 {E(money(lo, cur))}</div>'
    if lo * .8 <= L["buy_line"] <= hi * 1.2:
        lo, hi = min(lo, L["buy_line"]), max(hi, L["buy_line"])
    Y = lambda v: 10 + (hi - v) / ((hi - lo) or 1) * 80
    X = lambda i: 14 + i / max(len(c) - 1, 1) * 372
    o = '<polyline fill="none" stroke="var(--tx)" stroke-width="2" points="' + " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(c)) + '"/>'
    if lo <= L["buy_line"] <= hi:
        o += f'<line x1="14" x2="386" y1="{Y(L["buy_line"]):.1f}" y2="{Y(L["buy_line"]):.1f}" stroke="var(--buy)" stroke-dasharray="4 4"/>'
    return f'<svg viewBox="0 0 400 100" role="img" aria-label="최근 60거래일 종가">{o}<circle cx="386" cy="{Y(c[-1]):.1f}" r="4" fill="var(--tx)"/></svg>{cap}'


def render(d):
    L, cur = d["lines"], d.get("currency", "$")
    if L.get("error"):
        raise SystemExit("가격선 없음: " + L["error"])
    out = []
    sec = lambda t, b, c="": out.append(f'<section class="{c}">{f"<h2>{E(t)}</h2>" if t else ""}{b}</section>')
    sig = d.get("signals") or {}
    if sig.get("error"):
        sig = {}
    sec("", f'<h1>{E(d["name"])}</h1><div class="s">{E(sig.get("date", ""))} 종가 {E(money(L["price"], cur))} · {E(MODE.get(L["mode"], L["mode"]))}</div>'
        + (f'<div class="s">시가총액 {E(d["mcap"])}</div>' if d.get("mcap") else "")
        + ('<div class="s"><b>가상의 회사, 예시 숫자입니다</b></div>' if d.get("sample") else ""))
    if d.get("warning"):
        sec("", E(d["warning"]), "warn")
    if d.get("steps"):
        sec("먼저 확인한 것", "<dl>" + "".join(f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a, b in d["steps"]) + "</dl>")
    pos = "매수선 아래에 있어요" if L["buy_ok"] else "매도선 위에 있어요" if L["sell_ok"] else f'매수선까지 {-L["gap_buy"]*100:.0f}% 더 내려가야 해요'
    if L["mode"] == "P/TBV":
        note = f'빚을 뺀 회사 재산(순유형자산)의 {L["now_x"]:.2f}배 가격이에요. 지난 {L["months"]}개월 중 지금보다 쌌던 달은 {L["cheaper_months"]*100:.0f}%'
    elif L.get("implied_growth") is not None:
        note = f'지금 가격이 맞으려면 이익이 10년간 연 {L["implied_growth"]*100:.1f}% 커야 해요. 회사 기록은 연 {L["record_growth"]*100:.1f}%'
    else:
        note = ""
    sec("지금 가격은 싼가", f'<div class="big">{pos}</div>' + scale(L, cur) + f'<div class="s">{E(note)}</div>'
        + "".join(f'<div class="s">{E(n)}</div>' for n in L.get("notes", [])))
    g = d.get("growth")
    if g:
        g = dict(g, rows=sorted(g["rows"]))
        r = [x for x in g["rows"] if x[1] is not None]
        n = r[-1][0] - r[0][0]
        big = f'{n}년 동안 연 {((r[-1][1]/r[0][1])**(1/n)-1)*100:.1f}% 성장' if n > 0 and r[0][1] > 0 and r[-1][1] > 0 else "성장률 계산 불가"
        sec(g["label"], f'<div class="big">{big}</div>' + bars(g["rows"]))
    c = d.get("cycle")
    if c:
        sec("업종 사이클, 지금 어디쯤인가", wheel(c["stage"], c.get("turn")) + f'<div class="big">지금은 {E(c["stage"])}</div><div class="s">{E(c.get("why", ""))}</div><ul>'
            + "".join(f'<li><span class="{"on" if on else ""}">{"●" if on else "○"} {E(n)}</span><div class="s">{E(w)}</div></li>' for n, on, w in c.get("signals", [])) + '</ul><div class="s">사이클은 참고예요. 매수선은 바뀌지 않아요</div>')
    if sig:
        def row(t, on):
            return f'<li class="{"on" if on else ""}">{"●" if on else "○"} {t}</li>'
        b = sig["buy"]
        body = (spark(d["daily"], L, cur) if d.get("daily") else "") + "<ul>" + row("1단계 · 가격이 매수선까지 왔나", b["s1"]) \
            + row("2단계 · 최근 열흘 안에 사람들이 겁에 질렸나", b["s2_recent"]) + row("3단계 · 겁이 가라앉기 시작했나", b["s3"]) + "</ul>"
        s = sig["sell"]
        if s["s1"]:
            body += "<ul>" + row("매도 1단계 · 가격이 매도선까지 왔나", True) + row("매도 2단계 · 최근 열흘 안에 과열됐나", s["s2_recent"]) + row("매도 3단계 · 과열이 식기 시작했나", s["s3"]) + "</ul>"
        if any(b["parts"][k] is None for k in b["parts"]):
            body += '<div class="s">시장 자료가 모자라 시장 공포는 확인하지 못했어요</div>'
        sec("지금인가", body)
    r = f' · 요구수익률 {L["required_return"]*100:.0f}%' if L.get("required_return") else ""
    out.append(f'<div class="s">매수선은 정한 규칙으로 싸다고 보는 가격, 매도선은 비싸다고 보는 가격이에요. 사거나 팔라는 뜻은 아니에요{r}<br>출처: {E(d.get("sources", "미기재"))}</div>')
    return f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(d["name"])} 매수매도분석</title><style>{CSS}</style></head><body><main>{"".join(out)}</main></body></html>'


def text(d):
    """그림을 못 보여 주는 터미널용 카드."""
    L, cur, W = d["lines"], d.get("currency", "$"), 34
    sig = d.get("signals") or {}
    out = [f'■ {d["name"]} · {money(L["price"], cur)} · ' + (f'시가총액 {d["mcap"]} · ' if d.get("mcap") else "") + f'{MODE.get(L["mode"], L["mode"])}' + (" · 가상의 예시" if d.get("sample") else "")]
    if d.get("warning"):
        out.append("⚠ " + d["warning"])
    out += [f"  {a}: {b}" for a, b in d.get("steps", [])]
    ends = [L["price"], L["buy_line"]] + ([L["sell_line"]] if L.get("sell_line") else [])
    lo, hi = min(ends) * .9, max(ends) * 1.1
    at = lambda v: min(W - 1, int((v - lo) / (hi - lo) * W))
    bar = ["─"] * W
    bar[at(L["buy_line"])] = "┃"
    if L.get("sell_line"):
        bar[at(L["sell_line"])] = "┃"
    bar[at(L["price"])] = "●"
    out.append("  싸다 " + "".join(bar) + " 비싸다")
    out.append(f'  매수선 {money(L["buy_line"], cur)}' + (f' · 매도선 {money(L["sell_line"], cur)}' if L.get("sell_line") else "")
               + (" · 지금 매수선 아래" if L["buy_ok"] else " · 지금 매도선 위" if L["sell_ok"] else f' · 매수선까지 {-L["gap_buy"]*100:.0f}% 더 내려가야 함'))
    if d.get("cycle"):
        now = d["cycle"]["stage"]
        out.append("  업종 사이클: " + (" → ".join(f"[●{x}]" if x == now else x for x in STAGES) + " → (다시 처음)" if now in STAGES else now))
    if sig.get("buy"):
        b = sig["buy"]
        out.append("  매수 신호: " + "  ".join(f'{"●" if on else "○"} {n}' for n, on in (("가격", b["s1"]), ("겁에 질림", b["s2_recent"]), ("가라앉기 시작", b["s3"]))))
    return "\n".join(out)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--open"]
    if len(args) != 2:
        raise SystemExit(__doc__)
    data = json.load(open(args[0], encoding="utf-8"))
    page = render(data)
    open(args[1], "w", encoding="utf-8").write(page)
    print(text(data))
    path = pathlib.Path(os.path.abspath(args[1]))
    opened = "--open" in sys.argv and webbrowser.open(path.as_uri())
    print(("브라우저로 열었어요: " if opened else "그림 카드 파일: ") + str(path))
