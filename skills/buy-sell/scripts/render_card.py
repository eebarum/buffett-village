#!/usr/bin/env python3
"""매수매도 카드 HTML 만들기: render_card.py card.json card.html [--open]

글로 된 카드를 화면에 찍고 HTML 파일을 저장한다. --open이면 기본 브라우저로도 연다.
모양은 assets/card_template.html이 정한다. 틀은 고치지 않는다.

card.json:
{"name":"회사 이름", "code":"000000.KS", "icon":"💾", "currency":"원", "mcap":"1,186조 원",
 "sources":"DART, Yahoo", "sample":false,
 "steps":[["좋은 회사인가","..."],["어떤 자로 잴까","..."],["왜 싼가","..."]], "warning":"",
 "growth":{"label":"한 주당 회사 재산이 얼마나 늘었나","rows":[[2016,100],...],"note":"연말 기준"},
 "lines":"lines.json", "signals":"signals.json",
 "cycle":{"stage":"내리막","why":"...","turn":"","signals":[["이름",true,"이유","값"]]}}

lines와 signals에는 price_lines.py, signals.py를 --out으로 저장한 파일 이름을 적는다(card.json과 같은 폴더 기준).
숫자를 손으로 옮기지 않아도 되고, 그래프 자료도 함께 들어온다.
code, icon, mcap, steps, warning, growth, signals, cycle은 없어도 된다. 없는 칸은 비우거나 "확인 불가"로 나온다.
cycle.stage는 골짜기 근처 · 오르막 · 정상 근처 · 내리막 중 하나. cycle.turn은 해당할 때만 "살 때". "팔 때"는 lines를 보고 저절로 켜지고 꺼진다.
"""
import html, json, os, pathlib, sys, webbrowser

MODE = {"P/TBV": "회사 재산과 비교해서 봄(P/TBV)", "역DCF": "앞으로 벌 돈으로 계산해서 봄(역DCF)"}
STAGES = ("골짜기 근처", "오르막", "정상 근처", "내리막")
TEMPLATE = pathlib.Path(__file__).resolve().parent.parent / "assets" / "card_template.html"


def money(v, cur):
    return f"{v:,.0f}{cur}" if cur in ("원", "엔") else f"{cur}{v:,.2f}"


def rate(rows, years):
    """마지막 해에서 years년 전과 견준 1년 평균 성장률. 못 구하면 None."""
    at = dict(rows); y = rows[-1][0]
    a, b = at.get(y - years), rows[-1][1]
    return (b / a) ** (1 / years) - 1 if years > 0 and a and a > 0 and b > 0 else None


def growth_part(g, dcf):
    title = "① " + ((g or {}).get("label") or ("주주 몫으로 남는 돈이 얼마나 늘었나" if dcf else "한 주당 회사 재산이 얼마나 늘었나"))
    rows = sorted([y, v] for y, v in (g or {}).get("rows", []) if v is not None)
    if len(rows) < 2:
        return {"oneTitle": title}
    n = rows[-1][0] - rows[0][0]
    all_, five = rate(rows, n), rate(rows, 5)
    digit = 0 if max(abs(v) for _, v in rows) >= 1000 else 2
    return {"oneTitle": title, "gBig": f"{n}년 동안 연 {all_*100:.1f}%" if all_ is not None else "성장률 계산 불가",
            "gSub": f"최근 5년은 연 {five*100:.1f}%" if five is not None and n != 5 else "",
            "gNote": (g.get("note") or "연도별 한 주당 금액"),
            "ty": [f"{y % 100:02d}" for y, _ in rows], "tv": [round(v, digit) if digit else round(v) for _, v in rows]}


def render(d):
    L, cur = d["lines"], d.get("currency", "$")
    if L.get("error"):
        raise SystemExit("가격선 없음: " + L["error"])
    sig = d.get("signals") or {}
    if sig.get("error"):
        sig = {}
    dcf, won = L["mode"] == "역DCF", cur in ("원", "엔")
    num = lambda v: None if v is None else round(v) if won else round(v, 2)
    c = d.get("cycle") or {}
    badges = [[L["zone"] + (" 가격" if L["zone"] == "중간" else ""), "gb" if L["buy_ok"] else "ob" if L["sell_ok"] else "nb"]]
    if c.get("stage"):
        badges.append(["업황 " + c["stage"], "nb"])
    if L.get("turn_sell"):
        badges.append(["업황 꺾임 · 매도선 바뀜", "ob"])
    if d.get("sample"):
        badges.append(["가상의 회사 · 예시 숫자", "ob"])
    r = {"n": d["name"], "icon": d.get("icon", "📊"), "codeTxt": d.get("code", ""), "unit": cur if won else {"$": "달러"}.get(cur, cur),
         "mode": "dcf" if dcf else "ptbv", "p": num(L["price"]), "mc": d.get("mcap"), "badges": badges, "warn": d.get("warning"),
         "headSub": ("매도선 위에 있어요" if L["sell_ok"] else "규칙상 싸다고 보는 가격 아래예요. 사라는 뜻은 아니에요" if L["buy_ok"]
                     else f'규칙상 싸다고 보는 가격까지 {-L["gap_buy"]*100:.0f}% 더 내려가야 해요'),
         "bg": [num(v) for v in L["buy"]], "sg": [num(v) for v in L["sell"]] if L.get("sell") else None,
         "eb": num(L["buy_line"]), "es": num(L.get("sell_line")), "steps": d.get("steps"), **growth_part(d.get("growth"), dcf)}
    near = L.get("gap_sell") is not None and L["gap_sell"] < .05
    if near and not L["buy_ok"]:  # 매도선이 코앞이면 그쪽을 제목으로
        r["big"] = "🔴 매도선 위" if L["sell_ok"] else f'매도선 {money(L["sell_line"], cur)}까지 +{L["gap_sell"]*100:.1f}%'
        r["headSub"] = "규칙상 비싸다고 보는 가격" + ("보다 위예요" if L["sell_ok"] else "에 거의 왔어요") + f'. 매수선까지는 {-L["gap_buy"]*100:.0f}% 내려가야 해요'
    notes = list(L.get("notes", []))
    if dcf:
        ig = L.get("implied_growth")
        r.update(req=None if ig is None else round(ig * 100, 1), rec=round(L["record_growth"] * 100, 1), sub1="앞으로 벌 돈으로 계산")
        notes.insert(0, "위 막대 = 이익이 10년 동안 해마다 커야 하는 속도와 지금까지 큰 속도")
    else:
        ser = L.get("series") or []
        r.update(tbv=L["tbvps"], now=round(L["now_x"], 3), med=round(L["band_x"]["median"], 3), rank=round(L["cheaper_months"] * 100),
                 pm=[x[0] for x in ser], pv=[x[1] for x in ser], pvTxt=f'달마다 회사 재산의 몇 배였나 · {L["months"]}개월')
        notes.insert(0, f'회사 재산 = 빚과 무형자산을 뺀 것. 한 주당 {money(L["tbvps"], cur)} ({L["tbvps_asof"][:4]}년 {int(L["tbvps_asof"][5:7])}월 말)')
    if L.get("turn_sell"):
        notes.insert(0, f'업황이 꺾인 게 확인된 날 가격을 매도선으로 써요(원래 {money(L["sell_line_before_turn"], cur)}). 주가가 업황보다 먼저 움직여서예요')
    r["bandNote"] = " · ".join(notes)
    if sig:
        b, ch, pt = sig["buy"], sig.get("chart"), sig["buy"]["parts"]
        r.update(sig=[b["s1"], b["s2_recent"], b["s3"]], what=[n for k, n in (("stock", "이 주식이 급락"), ("market", "시장 전체가 겁먹음"), ("rule20", "한 달 새 20% 하락")) if pt[k]],
                 sigTxt=("시장 자료가 모자라 시장 분위기는 확인하지 못했어요 · " if pt["market"] is None else "")
                 + ("지금은 주식이 오르기 쉬웠던 계절(11~4월) · " if sig.get("season") else "") + "2·3단계는 분위기 참고예요")
        s = sig["sell"]
        if s["s1"]:
            r["sellSig"] = [[True, "매도 1단계 · 가격이 매도선까지 왔나"], [s["s2_recent"], "매도 2단계 · 사람들이 들떴나"], [s["s3"], "매도 3단계 · 들뜬 게 식기 시작했나"]]
        if ch:
            r.update(d60=ch["dates"], c60=ch["close"], w60=ch["fear"], u60=ch["line"])
    else:
        r.update(what=[], sigTxt="신호 확인 불가")
    if c.get("stage") in STAGES:
        r.update(cyc=c["stage"], cycHead="지금은 " + c["stage"], cycMean=c.get("why", ""), turn="팔 때" if L.get("turn_sell") else "" if L.get("turn_off") and c.get("turn") == "팔 때" else c.get("turn", ""),
                 sigs=[[int(bool(x[1])), x[0], x[3] if len(x) > 3 else "", x[2]] for x in c.get("signals", [])],
                 cycLines=["사이클은 참고예요. 매수선은 바뀌지 않아요"])
    req = f' · 요구수익률 {L["required_return"]*100:.0f}%' if L.get("required_return") else ""
    r["foot"] = ["매수선 = 정한 규칙으로 싸다고 보는 가격 · 매도선 = 비싸다고 보는 가격" + req, "투자 권유가 아니라 정한 규칙으로 점검한 결과예요", "출처: " + d.get("sources", "미기재")]
    data = {"title": d["name"], "date": sig.get("date", ""), "day": sig.get("date", ""), "badges": [], "rows": [r]}
    return TEMPLATE.read_text(encoding="utf-8").replace("__TITLE__", html.escape(d["name"]) + " 매수매도분석") \
        .replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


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
    src = pathlib.Path(args[0])
    data = json.loads(src.read_text(encoding="utf-8"))
    for key in ("lines", "signals"):
        if isinstance(data.get(key), str):
            data[key] = json.loads((src.parent / data[key]).read_text(encoding="utf-8"))
    pathlib.Path(args[1]).write_text(render(data), encoding="utf-8")
    print(text(data))
    path = pathlib.Path(os.path.abspath(args[1]))
    opened = "--open" in sys.argv and webbrowser.open(path.as_uri())
    print(("브라우저로 열었어요: " if opened else "그림 카드 파일: ") + str(path))
