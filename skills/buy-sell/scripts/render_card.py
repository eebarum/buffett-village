#!/usr/bin/env python3
"""매수매도 카드 HTML 만들기: render_card.py card.json card.html [--open]

글로 된 카드를 화면에 찍고 HTML 파일을 저장한다. --open이면 기본 브라우저로도 연다.
모양은 assets/card_template.html이 정한다. 틀은 고치지 않는다.

card.json:
{"name":"회사 이름", "code":"000000.KS", "icon":"💾", "currency":"원", "mcap":"1,186조 원",
 "sources":[["재무제표","DART 3분기보고서","","2026-11-14 제출"],["주가","Yahoo","","2026-12-21 종가"]], "sample":false,
 "steps":[["좋은 회사인가","이유 한 줄","보통","o"],["어떤 자로 잴까","...","P/TBV","b"],["함정은 아닌가","...","판정 흔들림","o"]], "warning":"",
 "growth":{"label":"한 주당 회사 재산이 얼마나 늘었나","rows":[[2016,100],...],"note":"연말 기준",
           "oe_rows":[[2016,80],...],   역DCF 회사만. 연도별 주당 주주이익(못 구한 해는 뺀다)
           "ttm":{"eps":130,"oe":95,"asof":"2026-09-30"},   역DCF 회사만. 최근 12개월 한 주당 값. 마지막 해 뒤에 TTM 막대로 붙는다(성장률에는 쓰지 않는다). 사업보고서가 가장 최신이면 뺀다
           "compare":{"net_income":[0.10,0.08],"owner_earnings":[0.07,null]}},   compare는 역DCF 회사만. 둘 다 한 주당 [10년, 최근 5년] 성장률, 못 구하면 null. 역DCF 회사의 growth.rows에는 연도별 주당순이익을 넣는다
 "cash":{"years":5,"per100":64,"last":78},   금융사는 뺀다. 순이익 100 가운데 실제로 남은 돈(최근 5년 합, 최근 1년)
           growth.extra2(연한 주황 몫, 사업·지분 거래로 는 재산)와 growth.marks("인수"라고 적을 연도)도 tbv.py가 넣는다
           growth는 파일 이름으로 적는 것이 기본이다: P/TBV는 tbv.py --card 파일, 역DCF는 owner_earnings.py --out 파일. rows·oe_rows·ttm·compare·cash가 함께 들어온다.
           "extra":[[2021,101388],...],"extra_label":"..."   막대에서 주황으로 칠할 몫(재평가로 는 재산, 평소보다 크게 튄 순이익). 위 두 파일이 스스로 넣는다
 "lines":"lines.json", "signals":"signals.json",
 "rote":"rote.json",   P/TBV 회사만. 양적분석의 rote.py가 저장한 파일. 가격 칸에 참고 한 줄이 나온다. 매수선과 신호는 바뀌지 않는다
  "cycle":{"stage":"내리막","yoy":-12.5,"why":"...","signals":[["이름",true,"이유","값"]],
          "chart":{"label":"중국 돼지값(1kg, 위안)","rows":[["2025-01",16.6],...],"cost":11.5,"cost_label":"키우는 값","note":""},   칸을 정한 대표 숫자. 10년치(없으면 있는 만큼, 적어도 2년치), 못 구한 달은 뺀다. 5년 넘게 넣으면 평균선, 흔한 범위, 몇 % 자리인지가 저절로 그려진다. cost는 원가선이 있을 때만
          "also":[["사료 곡물","내리막","좋음","사료값이 1년 전보다 싸져 키우는 값이 줄어든다","옥수수 1톤 212달러(2026년 11월)",-12.5]],   같이 보는 사이클, 두 개까지. references/cycles.md의 표에 있는 것만
          역DCF 회사는 stage 없이 also를 세 개까지 넣고 영향이 가장 큰 것을 맨 앞에 둔다. 근거는 "lead":{"why":"...","hits":[6,9]}, 맨 앞 것의 그래프는 chart
          "next":"다음 칸으로 가려면 무엇이 바뀌어야 하나 한 줄"}}
          산업 줄이 표에 없는 P/TBV 회사도 stage 없이 also에 공통 흐름을 세 개까지 넣는다(역DCF 회사와 같은 모양, lead와 chart도 같다).

steps의 셋째·넷째 값은 결론과 색이다. 색: g 좋음, o 보통·주의, r 나쁨, b 정보, n 모름·해당 없음. signals의 켜짐은 true, false, null(확인 불가).

lines와 signals에는 price_lines.py, signals.py를 --out으로 저장한 파일 이름을 적는다(card.json과 같은 폴더 기준).
숫자를 손으로 옮기지 않아도 되고, 그래프 자료도 함께 들어온다.
code, icon, mcap, steps, warning, growth, signals, cycle은 없어도 된다. 없는 칸은 비우거나 "확인 불가"로 나온다.
cycle.stage는 골짜기 근처 · 오르막 · 정상 근처 · 내리막 중 하나(영어로 Near the bottom · Rising · Near the top · Falling도 된다). 정해 둔 자료가 안 열리면 "출처 없음"(No source)이라고 적고 why에 어느 자료인지 쓴다.
"lang":"en"이면 카드 글자가 영어로 나온다. 적지 않으면 name·steps·warning에 한글이 있는지 보고 정한다.
name, steps, warning, growth.label, cycle처럼 직접 쓰는 글은 그 언어로 써서 넣는다. 영어 카드의 currency는 "$", "₩", "€"처럼 기호로 적는다.
English card: set "lang":"en" and write name/steps/warning/cycle text in English.
"""
import html, json, os, pathlib, re, sys, webbrowser

MODE = {"P/TBV": "회사 재산과 비교해서 봄(P/TBV)", "역DCF": "앞으로 벌 돈으로 계산해서 봄(역DCF)"}
STAGES = ("골짜기 근처", "오르막", "정상 근처", "내리막")
STAGES_EN = ("Near the bottom", "Rising", "Near the top", "Falling")
MODE_EN = {"P/TBV": "measured against its tangible assets (P/TBV)", "역DCF": "measured by future earnings (reverse DCF)"}
WON = ("원", "엔", "₩", "¥")
# price_lines.py가 내는 안내 글의 영어판
NOTES_EN = {
    "성장 반영선은 참고만: 가장 쌌던 달이 성장률을 잴 수 있는 때보다 앞, '쌌던 10%' 선 사용": "Growth-adjusted line is for reference only: the cheapest month came before growth could be measured, so the 'cheapest 10%' line is used",
    "기록이 8년 미만이라 3년 평균을 쓰지 못함": "Under 8 years of records, so 3-year averages were not used",
    "같은 분기의 지난 기록이 모자라 성장률은 연말 기록으로 잼": "Not enough same-quarter history, so growth uses year-end figures",
    "성장 반영 안 함(기록 부족 또는 성장률 2% 이하): '쌌던 10%' 선 사용": "No growth adjustment (short record or growth of 2% or less): the 'cheapest 10%' line is used",
    "자사주 보정: 매수선을 '쌌던 10%' 선으로 유지": "Buyback adjustment: the buy line is kept at the 'cheapest 10%' line",
    "ROIC가 요구수익률 이하: 성장할수록 가치가 줄어드는 회사라 역DCF가 맞는지 다시 확인": "ROIC is at or below your required return, so growth destroys value: check whether reverse DCF is the right yardstick",
    "매도 1차가 '지금까지 속도' 매수선보다 낮음: 입력값과 잣대를 다시 확인": "Sell 1 is below the record-pace buy line: recheck the inputs and the yardstick",
    "한 번뿐인 이익이 연말 줄에만 있어 성장률은 연말 기록으로 잼": "The one-off gain is on the year-end row only, so growth uses year-end figures",
    "한 번뿐인 이익은 성장률에서 뺌": "One-off gains are left out of the growth rate",
    "지금 가격을 설명하는 성장률을 계산 범위 안에서 찾지 못함": "No growth rate within range explains the current price",
}


def language(d):
    if d.get("lang") in ("ko", "en"):
        return d["lang"]
    return "ko" if re.search("[가-힣]", json.dumps([d.get(k) for k in ("name", "steps", "warning")], ensure_ascii=False)) else "en"


DCF = (("지금까지 속도", "Record pace"), ("점점 식음", "Slowing down"), ("물가만큼", "Inflation only"))   # 역DCF 세 매수선의 이름
LOW_EN = {**{f"{a} 가격": f"{b} price" for a, b in DCF}, "쌌던 10% 구간": "In its cheapest 10%", "10년 최저 아래": "Under the 10-year low", "역대 최저 아래": "Under the all-time low"}


def low_names(L, en):
    """세 선의 이름. 기록이 10년이 안 되면 몇 년인지 적는다. 셋째 선이 둘째와 같은지는 아래 설명에 적는다."""
    a = L.get("low_all") or {}; n = a.get("years", 10)
    return ["Low 10%", f"{n}-yr low", "Record low"] if en else ["쌌던 10%", f"{n}년 최저", "역대 최저"]


def low_note(L, en):
    a = L.get("low_all") or {}; n, f, m = a.get("years", 10), a.get("from", ""), a.get("month", "")
    ym = lambda s: f"{s[:4]}년 {int(s[5:7])}월" if s else ""
    if en:
        return f"Low 10% = the multiple it was at or below in 1 month out of 10 over the last {n} years · {n}-yr low = its lowest month · Record low = the lowest since {f} (hit in {m})" + (". The two lows are the same month" if a.get("same") else "")
    return f"쌌던 10% = 최근 {n}년을 달마다 싼 순서로 세워 10달에 1달꼴로만 있던 배수 · {n}년 최저 = 그중 가장 쌌던 달 · 역대 최저 = 기록이 시작된 {ym(f)}부터 가장 쌌던 달({ym(m)})" + (f". 가장 나빴던 때가 최근 {n}년 안이라 두 선이 같다" if a.get("same") else "")


def zone_en(z):
    if z in LOW_EN:
        return LOW_EN[z]
    m = re.match(r"(매수|매도) (\d)차 구간", z)
    return f'{"Buy" if m[1] == "매수" else "Sell"} zone {m[2]}' if m else "In between" if z == "중간" else z


def stage_ko(s):
    return STAGES[STAGES_EN.index(s)] if s in STAGES_EN else s
TEMPLATE = pathlib.Path(__file__).resolve().parent.parent / "assets" / "card_template.html"


def money(v, cur):
    return f"{v:,.0f}{cur}" if cur in ("원", "엔") else f"{cur}{v:,.0f}" if cur in WON else f"{v:,.2f}{cur}" if re.fullmatch("[가-힣]+", cur) else f"{cur}{v:,.2f}"


def rate(rows, years):
    """마지막 해에서 years년 전과 견준 1년 평균 성장률. 못 구하면 None."""
    at = dict(rows); y = rows[-1][0]
    a, b = at.get(y - years), rows[-1][1]
    return (b / a) ** (1 / years) - 1 if years > 0 and a and a > 0 and b > 0 else None


def cash_note(c, en, book=False):
    """순이익 100 가운데 실제로 남은 돈. 최근 5년이 50 아래면 경고를 붙인다. 가격선은 바꾸지 않는다."""
    if not c or c.get("per100") is None:
        return ""
    y, a, b = c.get("years", 5), round(c["per100"]), c.get("last")
    warn = "⚠ " if a < 50 else ""
    if en:
        return f"{warn}Of every $100 of net income, ${a} was really left over the last {y} years" + (f" (${round(b)} last year)" if b is not None else "") + ((". Check whether it went into equipment, or piled up as unpaid bills and inventory" if book else ". Check whether the spending raised profit") if a < 50 or (b is not None and b < 50) else "")
    return f"{warn}순이익 100원 중 실제로 남은 돈: 최근 {y}년 {a}원" + (f" · 최근 1년 {round(b)}원" if b is not None else "") + ((". 설비에 썼는지, 못 받은 돈이나 재고로 쌓였는지 확인하세요" if book else ". 쓴 돈으로 이익이 늘었는지 확인하세요") if a < 50 or (b is not None and b < 50) else "")


def owner_fallback(rows, oe, cp, en):
    """주당 주주이익 양 끝 평균이 0 이하라 성장률이 없을 때: 10년은 3년 중 가운데 값으로 재고, 그것도 안 되면 이유를 적는다."""
    _ = lambda ko, e: e if en else ko
    ys = sorted(y for y, v in rows if v is not None)
    v = [oe.get(y) for y in ys]
    if len(v) < 6 or None in v:
        return cp, {}, ""
    own, why, notes = list(cp["owner_earnings"]), {}, []
    if own[0] is None:
        a, b, n = sorted(v[:3])[1], sorted(v[-3:])[1], ys[-1] - ys[0] - 2
        if a > 0 and b > 0:
            own[0] = (b / a) ** (1 / n) - 1
            e = [x for _y, x in sorted(rows) if x is not None]
            p, q = sorted(e[:3])[1], sorted(e[-3:])[1]
            same = f"{((q / p) ** (1 / n) - 1) * 100:.1f}%" if p > 0 and q > 0 else None
            notes.append(_("주주이익 10년은 평균이 0 이하라 가운데 값으로 잼" + (f"(순이익도 이렇게 재면 연 {same})" if same else ""),
                           "10y owner earnings use the middle of three years, because the average is zero or less" + (f" (EPS measured the same way: {same} a year)" if same else "")))
        else:
            why[0] = _("남은 돈 없음", "none left")
            notes.append(_("처음엔 남는 돈이 없었음", "No cash was left in the early years") if a <= 0 else _("요즘 남는 돈이 없음", "No cash has been left lately"))
    if own[1] is None:
        why[1] = _("남은 돈 없음", "none left")
        notes.append(_("5년 비교의 처음엔 남는 돈이 없었음", "No cash was left at the start of the 5-year window") if v[-6] + v[-5] <= 0 else _("최근 2년은 남는 돈이 없음", "No cash was left in the last two years"))
    total = sum(x for _y, x in rows if x is not None)
    if notes and total > 0:
        k, per = len(ys), round(sum(v) / total * 100)
        notes.append(_(f"{k}년을 모두 더하면 순이익 100 중 {per} 남음", f"over all {k} years, {per} of every 100 earned was left"))
    return {**cp, "owner_earnings": own}, why, " · ".join(notes)


def buyback_note(L, cur, en):
    v, g = L["buyback_line"], f'{L["gap_buyback"]*100:+.1f}%'.replace("-", "−")
    return f"The company bought its own shares at {money(v, cur)} on average ({g} from today)" if en else f"회사가 자기 주식을 산 평균가 {money(v, cur)} (지금보다 {g})"


def rote_bars(d, en):
    """지금 배수를 주고 사면 내 돈으로 1년에 몇 %인가: [[이름, %, 평소면 1], ...]. P/TBV만."""
    q, L = d.get("rote") or {}, d["lines"]
    x = L.get("now_x")
    if L["mode"] != "P/TBV" or q.get("last") is None or not x or x <= 0:
        return []
    return ([["Buy now, usual year" if en else "지금 사면(평소)", round(q["mid"] / x * 100, 1), 1]] if q.get("mid") is not None else []) + [["Buy now, last 12m" if en else "지금 사면(최근 1년)", round(q["last"] / x * 100, 1), 0]]


def rote_note(d, en):
    """막대의 뜻풀이."""
    if not rote_bars(d, en):
        return ""
    q = d["rote"]
    pc = lambda v: f"{v*100:.1f}%".replace("-", "−")
    r = ((f"{pc(q['mid'])} in a usual year, " if en else f"평소 {pc(q['mid'])}, ") if q.get("mid") is not None else "") + (f"{pc(q['last'])} in the last 12 months" if en else f"최근 1년 {pc(q['last'])}")
    return f"Buy now = return on tangible book (ROTE: {r}) divided by today's multiple. For reference only" if en else f"지금 사면 = 회사 재산으로 번 비율(ROTE: {r})을 지금 배수로 나눈 것. 참고용"


def warnings(d, en):
    """카드 맨 위 경고: 직접 쓴 글, 장부 경고(price_lines.py의 alerts), 사이클 겹침 경고."""
    out = [d["warning"]] if d.get("warning") else []
    n = d.get("now")
    if n:  # owner_earnings.py가 낸 것: 최근 이익률이 평소보다 많이 낮을 때
        line = None if n["line"] is None else money(n["line"], d.get("currency", ""))
        a, b = f"{n['margin']*100:.0f}%", f"{n['used']*100:.0f}%"
        out.append((f"Net margin over the last 12 months is {a}, below the usual {b} used for the buy lines. " + (f"If {a} lasts, the first buy line would be about {line}" if line else "If it lasts, no buy line can be set")) if en else
                   (f"최근 이익률 {a}는 매수선 계산에 쓴 평소 {b}보다 많이 낮아요. " + (f"지금 이익률이 계속되면 첫 매수선은 약 {line}" if line else "지금 이익률이 계속되면 매수선을 낼 수 없어요")))
    n = d.get("now_capex")
    if n:  # 최근 설비투자가 평소보다 훨씬 많을 때
        line = None if n["line"] is None else money(n["line"], d.get("currency", ""))
        a, b = f"{n['ratio']*100:.0f}%", f"{n['usual']*100:.0f}%"
        out.append((f"Capital spending over the last 12 months is {a} of sales, well above the usual {b}. " + (f"If it lasts, the first buy line would be about {line}" if line else "If it lasts, no buy line can be set")) if en else
                   (f"요즘 설비투자가 매출의 {a}로 평소 {b}보다 훨씬 많아요. " + (f"이대로 계속되면 첫 매수선은 약 {line}" if line else "이대로 계속되면 매수선을 낼 수 없어요")))
    n = d.get("mixed") or {}
    if n.get("stop"):  # 장비를 사서 빌려주는 회사인데 그 장비의 상각비를 아직 안 뺐다
        out.append("This company buys equipment and rents it out. Its depreciation has not been taken out yet, so these buy lines are too high" if en else "장비를 사서 빌려주는 회사예요. 그 장비의 상각비를 아직 빼지 않아 매수선이 실제보다 높아요")
    elif n.get("split"):
        out.append("This company buys equipment and rents it out. Depreciation on that equipment is left out of owner earnings" if en else "장비를 사서 빌려주는 회사예요. 그 장비의 상각비는 빼고 주주이익을 쟀어요")
    if n.get("lent"):
        v = f"{n['recv']*100:.0f}%"
        out.append(f"Customer loans are {v} of assets. Return on capital includes what lending earns, so read it with care" if en else f"할부·대출로 받을 돈이 자산의 {v}예요. ROIC에 금융이 번 돈이 섞여 있어요")
    if n.get("lease", 0) >= .1:
        v = f"{n['lease']*100:.0f}%"
        out.append(f"Money still owed on rental contracts is {v} of assets. Profit is booked before the cash arrives, so that money is counted as tied up in the business" if en else f"렌탈로 팔고 나눠 받을 돈이 자산의 {v}예요. 이익이 현금보다 먼저 잡혀서, 이 돈을 장사에 묶인 돈으로 보고 쟀어요")
    for a in d["lines"].get("alerts") or []:
        if a["kind"] == "shrink":
            v = f'{-a["change"]*100:.0f}'
            out.append(f"Tangible book per share is shrinking ({v}% lower than a year earlier). The buy lines fall with it" if en else f"한 주당 회사 재산이 1년 전보다 {v}% 줄었다. 매수선도 같이 내려간다")
        else:
            n, u = f'{a["now"]*100:.0f}%', f'{a["usual"]*100:.0f}%'
            out.append(f'Boom profits have piled up: tangible book grew {n} in {a["year"]}, against a usual {u}. It can look cheaper than it is' if en else f'호황 이익이 쌓였다: {a["year"]}년에 회사 재산이 {n} 늘었다(보통 {u}). 실제보다 싸 보일 수 있다')
    c = d.get("cycle") or {}
    main = stage_ko(c.get("stage") or "") == "내리막"
    bad = [x[0] for x in also(c.get("also"), en, 3) if x[5] == "r"]
    if main and bad:
        out.append(f"Bad cycles overlap: the main cycle is falling and {' and '.join(bad)} also hurt{'s' if len(bad) == 1 else ''}" if en else f"나쁜 흐름이 겹쳤다: 업황이 내리막이고 같이 보는 사이클({', '.join(bad)})도 나쁨")
    elif len(bad) >= 2:
        out.append(f"Bad cycles overlap: {', '.join(bad)} all hurt right now" if en else f"나쁜 흐름이 겹쳤다: {', '.join(bad)} 모두 나쁨")
    return out


def extra_part(g, rows, en):
    """막대 위쪽을 다른 색으로 칠할 몫: 재평가로 는 재산, 평소보다 크게 튄 순이익. 숫자는 그대로 두고 보여 주기만 한다."""
    x, z, mk = dict((g or {}).get("extra") or []), dict((g or {}).get("extra2") or []), set((g or {}).get("marks") or [])
    m = {"tm": [("deal" if en else "인수") if y in mk else "" for y, _ in rows]} if any(y in mk for y, _ in rows) else {}
    if not any(x.get(y) or z.get(y) for y, _ in rows):
        return m
    part = lambda d: [max(0, min(d.get(y) or 0, v)) if v > 0 else 0 for y, v in rows]
    return {**m, "tx": part(x), **({"tx2": part(z)} if any(z.values()) else {}), "txN": "Orange = one-off or revalued part; light orange = gains from selling or swapping a business or stake" if en else g.get("extra_label") or "주황 = 한 번뿐이거나 다시 매긴 몫"}


def growth_part(g, dcf, en):
    title = "① " + ((g or {}).get("label") or (("How fast have earnings per share grown?" if dcf else "How fast has tangible book per share grown?") if en else "한 주당 순이익이 얼마나 늘었나" if dcf else "한 주당 회사 재산이 얼마나 늘었나"))
    rows = sorted([y, v] for y, v in (g or {}).get("rows", []) if v is not None)
    if len(rows) < 2:
        return {"oneTitle": title}
    n = rows[-1][0] - rows[0][0]
    all_, five = rate(rows, n), rate(rows, 5)
    digit = 0 if max(abs(v) for _, v in rows) >= 1000 else 2
    return {"oneTitle": title, "gBig": (f"{all_*100:.1f}% a year over {n} years" if en else f"{n}년 동안 연 {all_*100:.1f}%") if all_ is not None else "Growth can't be calculated" if en else "성장률 계산 불가",
            "gSub": (f"Last 5 years: {five*100:.1f}% a year" if en else f"최근 5년은 연 {five*100:.1f}%") if five is not None and n != 5 else "",
            "gNote": (g.get("note") or ("Per share, by year" if en else "연도별 한 주당 금액")),
            "ty": [f"{y % 100:02d}" for y, _ in rows], "tv": [round(v, digit) if digit else round(v) for _, v in rows], **extra_part(g, rows, en)}


def cycle_word(on, stage, en):
    """동그라미 대신 말로: 이 신호가 지금 칸을 가리키나."""
    if on is None:
        return "Unknown" if en else "모름"
    if not on:
        return "Not yet" if en else "아직 아님"
    k = STAGES.index(stage)
    return ("Bottom signal", "Upswing signal", "Peak signal", "Downswing signal")[k] if en else ("골짜기 신호", "오르막 신호", "정상 신호", "내리막 신호")[k]


def next_title(stage, en):
    k = (STAGES.index(stage) + 1) % 4
    return f"What would move it to {STAGES_EN[k].lower()}" if en else f"{STAGES[k]}{'으로' if k in (1, 3) else '로'} 가려면"


def main_tag(pct, en=False):
    """메인 사이클의 1년 전 대비 %(cycle.yoy). 보조와 같은 3% 기준으로 좋음·나쁨·변화 없음을 붙인다. 메인은 파는 값이라 오르면 좋음."""
    if not isinstance(pct, (int, float)):
        return None
    w = ("좋음", "Good", "g") if pct > 3 else ("나쁨", "Bad", "r") if pct < -3 else ("변화 없음", "No change", "n")
    return [w[en] + " " + (f"{pct:+.1f}" if abs(pct) < 10 else f"{pct:+.0f}").replace("-", "−") + "%", w[2]]


def main_one(stage, tag, en=False):
    """칸(높이)과 1년 전 대비(방향)를 합친 한 줄. 골짜기 근처·정상 근처에서만 쓴다. 오르막·내리막은 칸 이름이 이미 방향이다."""
    if not tag or tag[1] == "n":
        return None
    up = tag[1] == "g"
    return {"골짜기 근처": (("낮은 자리에서 오르는 중", "Low, but rising"), ("낮은 자리에서 더 내리는 중", "Low and still falling")),
            "정상 근처": (("높은 자리에서 아직 오르는 중", "High and still rising"), ("높은 자리에서 꺾이는 중", "High, and turning down"))}.get(stage_ko(stage).split("(")[0], ((None,) * 2,) * 2)[not up][en]


def boxes(four, en=False):
    """공급 칸과 수요 칸(cycle_pick.py의 four). 공급은 늘면 빨강·줄면 초록, 수요는 반대. 3% 안이면 변화 없음. [[제목, [[이름, 표시, 색, 달]]]]"""
    if not four:
        return None
    out = []
    for key, title, up_bad in (("sup", ("공급 · 앞으로 나올 양", "Supply"), True), ("dem", ("수요 · 사 가는 양", "Demand"), False)):
        rows = []
        for name, pct, at, note in four.get(key) or []:
            if isinstance(pct, (int, float)):
                d = 0 if abs(pct) <= 3 else 1 if pct > 0 else 2
                rows.append([name, (("변화 없음", "Flat"), ("늘어남", "Up"), ("줄어듦", "Down"))[d][en] + " " + (f"{pct:+.1f}" if abs(pct) < 10 else f"{pct:+.0f}").replace("-", "−") + "%", "n" if not d else "r" if (d == 1) == up_bad else "g", at])
            else:
                rows.append([name, note or ("자료 없음", "No data")[en], "n", at])
        out.append([title[en], rows or [[("자료 없음", "No data")[en], "", "n", ""]]])
    return out


def also(rows, en=False, most=2):
    """같이 보는 사이클: [[이름, 칸, 좋음·나쁨·변화 없음, 이유, 값과 날짜, 1년 전 대비 %(숫자)], ...] 메인이 있으면 두 개, 역DCF는 세 개까지. 좋은지 나쁜지가 빠지면 멈춘다."""
    word = {"좋음": ("좋음", "Good", "g"), "나쁨": ("나쁨", "Bad", "r"), "변화 없음": ("변화 없음", "No change", "n")}
    word.update({"Good": word["좋음"], "Bad": word["나쁨"], "Flat": word["변화 없음"], "No change": word["변화 없음"], "제자리": word["변화 없음"]})   # 예전 낱말 '제자리'도 받는다
    out = []
    if len(rows or []) > most:
        raise SystemExit(f"cycle.also는 {most}개까지다")
    for name, stage, effect, why, *value in rows or []:
        ko = stage_ko(stage)
        if ko not in STAGES:   # 출처 없음
            out.append([name, _none(stage, en), why, "", "", "n"]); continue
        if effect not in word:
            raise SystemExit(f"cycle.also {name}: 셋째 값은 좋음, 나쁨, 변화 없음 중 하나여야 한다")
        pct = value[1] if len(value) > 1 and isinstance(value[1], (int, float)) else None   # 1년 전 대비 %. 있으면 표시 옆에 붙인다
        tag = "" if pct is None else " " + (f"{pct:+.1f}" if abs(pct) < 10 else f"{pct:+.0f}").replace("-", "−") + "%"
        out.append([name, word[effect][en] + tag, why, value[0] if value else "", ko, word[effect][2]])
    return out


def _none(stage, en):
    return ("No source" if en else "출처 없음") if stage in ("출처 없음", "No source") else str(stage)


def lead_line(c, en):
    """영향이 가장 큰 보조에 붙이는 근거 한 줄. lead = {"why": ..., "hits": [맞은 해, 견준 해]}"""
    k = c.get("lead") or {}
    h = k.get("hits")
    n = "" if not h else (f"Profit growth moved the same way in {h[0]} of {h[1]} years" if en else f"견준 {h[1]}년 가운데 {h[0]}년은 영업이익도 같은 쪽으로 움직였다")
    if h and h[0] * 2 <= h[1]:
        n += ". No clear link" if en else ". 뚜렷한 관계는 아니다"
    return [x for x in (k.get("why"), n) if x]


def cycle_chart(c):
    """달(YYYY-MM)이나 분기(YYYY-Qn) 자료. 빠진 때는 자리를 비워 둔다."""
    rows = sorted([str(k), v] for k, v in (c or {}).get("rows", []) if v is not None)
    if len(rows) < 2:
        return None
    at = lambda k: int(k[:4]) * 4 + int(k[6]) - 1 if "Q" in k else int(k[:4]) * 12 + int(k[5:7]) - 1
    a = at(rows[0][0])
    per, vs = (4 if "Q" in rows[0][0] else 12), [v for k, v in rows if at(k) > at(rows[-1][0]) - 10 * (4 if "Q" in k else 12)]
    long = {}
    if at(rows[-1][0]) - a >= 5 * per - 1 and len(vs) >= 4 * per:  # 5년 넘게 있으면 최근 10년(기록이 짧으면 있는 만큼) 안의 자리를 보여 준다
        q = sorted(vs)
        yrs = min(10, round((at(rows[-1][0]) - a + 1) / per))
        long = {"avg": sum(vs) / len(vs), "lo": q[round(.2 * (len(q) - 1))], "hi": q[round(.8 * (len(q) - 1))], "pct": round(sum(x < rows[-1][1] for x in vs) / (len(vs) - 1) * 100), "yrs": yrs}
    return {**long, "label": c.get("label", ""), "v": [[at(k) - a, round(v, 3)] for k, v in rows], "n": at(rows[-1][0]) - a + 1, "a": rows[0][0], "z": rows[-1][0],
            "cost": c.get("cost"), "cl": c.get("cost_label", ""), "note": c.get("note", "")}


def render(d):
    L, cur, en = d["lines"], d.get("currency", "$"), language(d) == "en"
    _ = lambda ko, e: e if en else ko
    if en:
        cur = {"원": "₩", "엔": "¥"}.get(cur, cur)
    if L.get("error"):
        raise SystemExit("가격선 없음: " + L["error"])
    sig = d.get("signals") or {}
    if sig.get("error"):
        sig = {}
    dcf, won = L["mode"] == "역DCF", cur in WON
    num = lambda v: None if v is None else round(v) if won else round(v, 2)
    c = dict(d.get("cycle") or {})
    if dcf and c.get("stage"):
        raise SystemExit("역DCF 회사에는 메인 사이클(cycle.stage)을 넣지 않는다. cycle.also에 보조를 세 개까지 넣는다")
    if c.get("stage"):
        c["stage"] = stage_ko(c["stage"])
    stage = STAGES_EN[STAGES.index(c["stage"])] if en and c.get("stage") in STAGES else c.get("stage")
    badges = [[_(L["zone"] + (" 가격" if L["zone"] == "중간" else ""), zone_en(L["zone"])), "gb" if L["buy_ok"] else "ob" if L["sell_ok"] else "nb"]]
    if c.get("stage"):
        badges.append([_("업황 ", "Cycle: ") + stage, "nb"])
    if d.get("sample"):
        badges.append([_("가상의 회사 · 예시 숫자", "Fictional company · made-up numbers"), "ob"])
    r = {"n": d["name"], "icon": d.get("icon", "📊"), "codeTxt": d.get("code", ""), "unit": cur if won or en else {"$": "달러"}.get(cur, cur),
         "mode": "dcf" if dcf else "ptbv", "p": num(L["price"]), "mc": d.get("mcap"), "badges": badges, "warns": warnings(d, en),
         "headSub": (_("매도선 위에 있어요", "Above the sell line") if L["sell_ok"] else _("규칙상 싸다고 보는 가격 아래예요. 사라는 뜻은 아니에요", "Below the price the rules call cheap. That is not a recommendation to buy") if L["buy_ok"]
                     else _(f'규칙상 싸다고 보는 가격까지 {-L["gap_buy"]*100:.0f}% 더 내려가야 해요', f'It would have to fall another {-L["gap_buy"]*100:.0f}% to reach the price the rules call cheap')),
         "bg": [num(v) for v in L["buy"]], "sg": [num(v) for v in L["sell"]] if L.get("sell") else None,
         "eb": num(L["buy_line"]), "es": num(L.get("sell_line")), "steps": d.get("steps"), "bn": [x[en] for x in DCF] if dcf else low_names(L, en),
         "adj": bool(L.get("adjusted")), "bl": _("성장 반영 매수선", "growth-adjusted buy line") if L.get("adjusted") else _("매수선", "buy line") if dcf else _("쌌던 10%", "cheapest-10% line"), **growth_part(d.get("growth"), dcf, en)}
    cp = (d.get("growth") or {}).get("compare")
    oe = dict((d.get("growth") or {}).get("oe_rows") or [])
    if dcf and oe and r.get("ty"):  # 연도별 주당 주주이익 막대: 순이익 막대와 같은 해
        ys = sorted(y for y, v in d["growth"]["rows"] if v is not None)
        r["ov"] = [None if oe.get(y) is None else round(oe[y], 0 if max(map(abs, r["tv"])) >= 1000 else 2) for y in ys]
    ttm = (d.get("growth") or {}).get("ttm") or {}
    if dcf and r.get("ty") and ttm.get("eps") is not None:  # 최근 12개월 막대는 그림에만 붙인다
        q = lambda v: None if v is None else round(v, 0 if max(map(abs, r["tv"])) >= 1000 else 2)
        y, m = int(ttm["asof"][:4]), int(ttm["asof"][5:7])
        r.update(ttm=1, ty=r["ty"] + ["TTM"], tv=r["tv"] + [q(ttm["eps"])])
        if r.get("ov"):
            r["ov"].append(q(ttm.get("oe")))
        r["gNote"] += _(f" · TTM = 최근 12개월({y}년 {m}월까지)", f" · TTM = the 12 months to {ttm['asof'][:7]}")
    if dcf and cp:
        pct = lambda v: None if v is None else round(v * 100, 1)
        why = {}
        if oe and None in (cp.get("owner_earnings") or []):
            cp, why, r["cn"] = owner_fallback(d["growth"]["rows"], oe, cp, en)
        r["cmp"] = [[_(f"{ko} {'10년' if i == 0 else '5년'}", f"{e}, {'10y' if i == 0 else '5y'}"), pct(cp[k][i]), own, why.get(i) if own else None]
                    for i in (0, 1) for k, ko, e, own in (("net_income", "주당순이익", "EPS", 0), ("owner_earnings", "주당 주주이익", "Owner earnings", 1)) if cp.get(k)]
        ni = cp.get("net_income") or [None, None]  # 큰 숫자도 막대와 같은 값으로 맞춘다
        if ni[0] is not None:
            r["gBig"] = _(f"10년 동안 연 {ni[0]*100:.1f}%", f"{ni[0]*100:.1f}% a year over 10 years")
        if ni[1] is not None:
            r["gSub"] = _(f"최근 5년은 연 {ni[1]*100:.1f}%", f"Last 5 years: {ni[1]*100:.1f}% a year")
    if cash_note(d.get("cash"), en):
        r["gNote"] = " · ".join(x for x in (r.get("gNote"), cash_note(d["cash"], en, not dcf)) if x)
    near = L.get("gap_sell") is not None and L["gap_sell"] < .05
    if near and not L["buy_ok"]:  # 매도선이 코앞이면 그쪽을 제목으로
        r["big"] = _("🔴 매도선 위", "🔴 Above the sell line") if L["sell_ok"] else f'+{L["gap_sell"]*100:.1f}%'
        r["bigL"] = "" if L["sell_ok"] else _(f'매도선 {money(L["sell_line"], cur)}까지', f'To the sell line ({money(L["sell_line"], cur)})')
        r["headSub"] = _("규칙상 비싸다고 보는 가격" + ("보다 위예요" if L["sell_ok"] else "에 거의 왔어요") + f'. 매수선까지는 {-L["gap_buy"]*100:.0f}% 내려가야 해요',
                         ("Above" if L["sell_ok"] else "Close to") + f' the price the rules call expensive. The buy line is {-L["gap_buy"]*100:.0f}% lower')
    if not dcf and "big" not in r:  # P/TBV: 사라 말라가 아니라 지금 어느 선 밑인지를 크게 쓴다
        near, low, under = L["buy"]
        p, names = L["price"], r["bn"]
        k = 3 if p <= under else 2 if p <= low else 1 if p <= near else 0
        r["pos"] = [_("아직 세 선 위", "Above all three lines"), _("쌌던 10% 구간", "In its cheapest 10%"), _(f"{names[1]} 아래", f"Under the {names[1]}"), _("지금이 역대 최저", "At an all-time low")][k]
        r["posOk"] = k > 0 or L["buy_ok"]
        gap = lambda v: f'{(v / p - 1) * 100:.1f}%'.replace("-", "−")
        nxt = _(f'다음 선은 {names[k]} {money(L["buy"][k], cur)}, {gap(L["buy"][k])}', f'Next line: {names[k].lower()} {money(L["buy"][k], cur)}, {gap(L["buy"][k])}') if k < 3 else _("세 선을 모두 지났어요", "It has passed all three lines")
        if L.get("adjusted") and not L["buy_ok"] and k < 3 and L["buy_line"] > L["buy"][k]:  # 금융사는 더 가까운 성장 반영 매수선을 가리킨다
            nxt = _(f'다음 선은 성장 반영 매수선 {money(L["buy_line"], cur)}, {gap(L["buy_line"])}', f'Next line: growth-adjusted line {money(L["buy_line"], cur)}, {gap(L["buy_line"])}')
        if L.get("adjusted") and L["buy_ok"] and k == 0:
            r["pos"], nxt = _("성장 반영 매수선 아래", "Under the growth-adjusted line"), _("빨리 크는 회사라 매수선이 세 선보다 위에 있어요", "A fast grower, so its line sits above the three")
        r["headSub"] = nxt + _(". 어느 선에서 살지는 스스로 정해요", ". Which line to act on is your call")
        badges.pop(0)
    if en and L.get("cut"):
        c = L["cut"]; L = {**L, "notes": [f"The company changed in {c['year']} ({'merger or large share issue' if '합병' in c['why'] else 'spin-off or split-up'}) and its usual multiple went from {c['before']:.2f}x to {c['after']:.2f}x, so only the {L['months']} months since are used" + (" (short record)" if L["months"] < 60 else "")] + L["notes"][1:]}
    notes = [(re.sub(r"성장 반영선은 참고만: 견줄 기록이 (\d+)개월뿐\(5년 미만\), '쌌던 10%' 선 사용", r"Growth-adjusted line is for reference only: just \1 months to compare (under 5 years), so the 'cheapest 10%' line is used",
              re.sub(r"기록이 5년 미만이라 있는 (\d+)년으로 성장률을 잼", r"Under 5 years of records, so growth uses the \1 years available", NOTES_EN.get(x, x))) if en else x) for x in L.get("notes", [])]
    if L.get("growth_ref"):
        notes.append(_(f'참고: 성장 반영선 {money(L["growth_ref"]["buy"], cur)}', f'Reference: growth-adjusted line {money(L["growth_ref"]["buy"], cur)}'))
    if L.get("buyback_line"):
        notes.insert(0, buyback_note(L, cur, en))
    if dcf:
        ig = L.get("implied_growth")
        r.update(req=None if ig is None else round(ig * 100, 1), rec=round(L["record_growth"] * 100, 1), sub1=_("앞으로 벌 돈으로 계산", "measured by future earnings"))
        notes.insert(0, _("지금까지 속도 = 지금까지 큰 속도로 5년 더 크고 그 뒤 해마다 식어 10년째 3%가 되면 맞는 가격 · 점점 식음 = 지금부터 바로 해마다 줄어 10년째 3%가 되면 맞는 가격 · 물가만큼 = 물가(3%)만큼만 커도 맞는 가격",
                          "Record pace = fair if it grows as it has for 5 more years, then fades to 3% by year 10 · Slowing down = fair if that pace starts fading now and reaches 3% by year 10 · Inflation only = fair even if it only grows 3% a year"))
        notes.insert(0, _("위 막대 = 이익이 10년 동안 해마다 커야 하는 속도와 지금까지 큰 속도", "Bars = yearly growth today's price needs for 10 years vs. growth so far"))
    else:
        ser = L.get("series") or []
        gr = L.get("growth") or {}
        if gr.get("long") is not None:  # 큰 숫자는 매수선에 쓰는 것과 같은 배당 포함 성장률
            n, a, b, f = gr["long_years"], gr["long"] * 100, gr.get("long_ex_div"), gr.get("5y")
            r["gBig"] = _(f"{n}년 동안 연 {a:.1f}% (배당 포함)", f"{a:.1f}% a year over {n} years, dividends included")
            bits = [] if b is None else [_(f"재산만 연 {b*100:.1f}% · 배당 연 {a-b*100:.1f}%", f"Book alone {b*100:.1f}% · dividends {a-b*100:.1f}%")]
            r["gSub"] = " · ".join(bits + ([] if f is None else [_(f"최근 5년은 연 {f*100:.1f}%", f"last 5 years {f*100:.1f}%")]))
        r.update(tbv=L["tbvps"], now=round(L["now_x"], 3), med=round(L["band_x"]["median"], 3), rank=round(L["cheaper_months"] * 100),
                 pm=[x[0] for x in ser], pv=[x[1] for x in ser], pvTxt=_(f'달마다 회사 재산의 몇 배였나 · {L["months"]}개월', f'Price as a multiple of tangible book, {L["months"]} months'))
        notes.insert(0, _(f'회사 재산 = 빚과 무형자산을 뺀 것. 한 주당 {money(L["tbvps"], cur)} ({L["tbvps_asof"][:4]}년 {int(L["tbvps_asof"][5:7])}월 말)',
                          f'Tangible book = assets minus debts and intangibles. {money(L["tbvps"], cur)} per share as of {L["tbvps_asof"]}'))
        notes.append(low_note(L, en))
        if L.get("cut"):
            c = L["cut"]; notes.append(_(f'끊지 않고 옛 기록까지 이으면 매수선은 {" · ".join(money(x, cur) for x in c["full_buy"])}', f'With the older record included, the lines would be {" · ".join(money(x, cur) for x in c["full_buy"])}'))
        if not L.get("adjusted") and not L.get("financial"):
            notes.append(_("성장 속도는 선에 넣지 않는다. 업황을 타는 회사는 불황에 가장 느려 보이기 때문이다", "Growth is left out of the lines, because a cyclical company looks slowest in a downturn"))
        if L.get("adjusted"):
            notes.append(_("성장 반영 매수선 = 회사가 크는 속도까지 넣은 선. 빨리 크면 올라가고 느려지면 내려간다", "Growth-adjusted buy line = a line that includes how fast the company grows. It rises for a fast grower and falls when growth slows"))
    if rote_note(d, en):
        notes.insert(1, rote_note(d, en))
        r["yl"] = rote_bars(d, en)
    if dcf:
        notes.append(_("세 선 모두 매수선이에요. 어디서 살지는 직접 정하세요", "All three are buy lines. You decide where to buy"))
    r["bandNote"] = " · ".join(notes)
    if sig:
        b, ch, pt = sig["buy"], sig.get("chart"), sig["buy"]["parts"]
        r.update(sig=[b["s1"], b["s2_recent"], b["s3"]], what=[n for k, n in (("stock", _("이 주식이 급락", "sharp drop in this stock")), ("market", _("시장 전체가 겁먹음", "the whole market is scared")), ("rule20", _("한 달 새 20% 하락", "down 20% within a month"))) if pt[k]],
                 sigTxt=(_("시장 자료가 모자라 시장 분위기는 확인하지 못했어요 · ", "Not enough market data to read the overall mood · ") if pt["market"] is None else "")
                 + (_("지금은 주식이 오르기 쉬웠던 계절(11~4월) · ", "Historically the stronger season for stocks (Nov-Apr) · ") if sig.get("season") else "") + _("2·3단계는 분위기 참고예요", "Steps 2 and 3 only describe the mood"))
        s = sig["sell"]
        if s["s1"]:
            r["sellSig"] = [[True, _("매도 1단계 · 가격이 매도선까지 왔나", "Sell step 1 · Has the price reached the sell line?")], [s["s2_recent"], _("매도 2단계 · 사람들이 들떴나", "Sell step 2 · Are people euphoric?")], [s["s3"], _("매도 3단계 · 들뜬 게 식기 시작했나", "Sell step 3 · Is the euphoria cooling?")]]
        if ch:
            r.update(d60=ch["dates"], c60=ch["close"], w60=ch["fear"], u60=ch["line"])
    else:
        r.update(what=[], sigTxt=_("신호 확인 불가", "Signals not verified"))
    if c.get("stage") in STAGES:
        r.update(cyc=c["stage"], cycHead=_("지금은 ", "Now: ") + stage, cycTag=main_tag(c.get("yoy"), en), cycOne=main_one(c["stage"], main_tag(c.get("yoy"), en), en), cycMean=c.get("why", ""),
                 sigs=[[None if x[1] is None else int(bool(x[1])), x[0], x[3] if len(x) > 3 else "", x[2], cycle_word(x[1], c["stage"], en)] for x in c.get("signals", [])],
                 cycC=cycle_chart(c.get("chart")), subs=also(c.get("also"), en), boxes=boxes(c.get("four"), en), cycNext=c.get("next"), cycNextT=next_title(c["stage"], en),
                 cycLines=[_("사이클은 참고예요. 매수선은 바뀌지 않아요", "The cycle is context only. It never moves the buy line")])
    elif c.get("also") and (dcf or not c.get("stage")):   # 역DCF 회사, 또는 산업 줄이 표에 없어 공통 흐름만 붙인 P/TBV 회사
        r.update(alone=True, subs=also(c["also"], en, 3), lead=lead_line(c, en), cycC=cycle_chart(c.get("chart")),
                 cycLines=([] if dcf else [_("이 회사의 산업은 아직 사이클 표에 없어요. 여러 산업에 걸치는 흐름만 붙였어요", "This company's industry has no row in the cycle table yet. Only the cross-industry cycles are shown")])
                 + [_("사이클은 참고예요. 매수선은 바뀌지 않아요", "Cycles are context only. They never move the buy lines")])
    elif c.get("stage"):   # 출처 없음 · 확인 불가: 칸이 말없이 사라지지 않게 보여 준다
        r.update(cycNo=_("출처 없음", "No source") if c["stage"] in ("출처 없음", "No source") else str(c["stage"]), cycMean=c.get("why", ""))
    req = _(" · 요구수익률", " · required return") + f' {L["required_return"]*100:.0f}%' if L.get("required_return") else ""
    req += _(" · 10년 뒤 성장", " · growth after year 10:") + f' {L["terminal"]*100:.0f}%' if L.get("terminal") is not None else ""
    r["foot"] = [_("매수선 = 정한 규칙으로 싸다고 보는 가격 · 매도선 = 비싸다고 보는 가격", "Buy line = the price the rules call cheap · Sell line = the price they call expensive") + req, _("투자 권유가 아니라 정한 규칙으로 점검한 결과예요", "Not investment advice. This is the result of checking a company against fixed rules"), _("출처: ", "Sources: ") + src_line(d.get("sources"), en)]
    data = {"lang": "en" if en else "ko", "title": d["name"], "date": sig.get("date", ""), "day": sig.get("date", ""), "badges": [], "rows": [r]}
    return TEMPLATE.read_text(encoding="utf-8").replace("__TITLE__", html.escape(d["name"]) + _(" 매수매도분석", " · Buy/Sell Card")).replace("__LANG__", "en" if en else "ko") \
        .replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


def src_line(s, en=False):
    """[[무엇, 어디서, 주소, 자료 날짜], ...]를 카드 아래 한 줄로. 글로 적은 옛 형식도 받는다."""
    if not s:
        return "not given" if en else "미기재"
    return s if isinstance(s, str) else " · ".join(f'{x[0]} {x[1]} ({(list(x) + ["", ""])[3] or ("no date" if en else "날짜 없음")})' if x[1] else f'{x[0]}: {"no source" if en else "출처 없음"}' for x in s)


def ruler(L, W=34):
    ends = [L["price"], L["buy_line"]] + ([L["sell_line"]] if L.get("sell_line") else [])
    lo, hi = min(ends) * .9, max(ends) * 1.1
    at = lambda v: min(W - 1, int((v - lo) / (hi - lo) * W))
    bar = ["─"] * W
    for v in ends[1:]:
        bar[at(v)] = "┃"
    bar[at(L["price"])] = "●"
    return "".join(bar)


def text_en(d):
    """The terminal card in English."""
    L, cur = d["lines"], {"원": "₩", "엔": "¥"}.get(d.get("currency", "$"), d.get("currency", "$"))
    sig, c = d.get("signals") or {}, d.get("cycle")
    out = [f'■ {d["name"]} · {money(L["price"], cur)} · ' + (f'market cap {d["mcap"]} · ' if d.get("mcap") else "") + MODE_EN.get(L["mode"], L["mode"]) + (" · fictional example" if d.get("sample") else "")]
    out += ["⚠ " + x for x in warnings(d, True)]
    out += [f"  {a}{'' if a.endswith('?') else ':'} " + (f"[{x[0]}] " if x else "") + b for a, b, *x in d.get("steps", [])]
    if cash_note(d.get("cash"), True):
        out.append("  " + cash_note(d["cash"], True, L["mode"] != "역DCF"))
    out.append(f"  Cheap {ruler(L)} Expensive")
    if L["mode"] == "P/TBV":
        out.append("  " + " · ".join(f"{n} {money(v, cur)}" for n, v in zip(low_names(L, True), L["buy"])) + f' · now: {zone_en(L["zone"])}')
        if L.get("buyback_line"):
            out.append("  " + buyback_note(L, cur, True))
        if rote_note(d, True):
            out.append("  " + " · ".join(f"{a} {b:.1f}%" for a, b, _m in rote_bars(d, True)) + " · " + rote_note(d, True))
    if L["mode"] == "역DCF":
        out.append("  " + " · ".join(f"{DCF[i-1][1]} {money(v, cur)} ({(v / L['price'] - 1) * 100:+.0f}%)" for i, v in enumerate(L["buy"], 1)) + " · you decide where to buy")
    out.append(f'  {"Growth-adjusted buy line" if L.get("adjusted") else "Nearest buy line (record pace)" if L["mode"] == "역DCF" else "Buy line"} {money(L["buy_line"], cur)}' + (f' · Sell line {money(L["sell_line"], cur)}' if L.get("sell_line") else "")
               + (" · now below the buy line" if L["buy_ok"] else " · now above the sell line" if L["sell_ok"] else f' · must fall {-L["gap_buy"]*100:.0f}% more to reach the buy line'))
    if c and (L["mode"] == "역DCF" or not c.get("stage")):
        out += [("  Matters most " if i == 0 else "  Also watch ") + f"{a[0]}: [{a[1]}] {a[2]}" + (f" · {a[3]}" if a[3] else "") for i, a in enumerate(also(c.get("also"), True, 3))]
    elif c:
        now = stage_ko(c["stage"])
        out.append("  Industry cycle: " + (" → ".join(f"[●{e}]" if k == now else e for k, e in zip(STAGES, STAGES_EN)) + " → (repeats)" if now in STAGES else now))
        out += [f"    Also watch {a[0]}: [{a[1]}] {a[2]}" + (f" · {a[3]}" if a[3] else "") for a in also(c.get("also"), True)]
    if sig.get("buy"):
        b = sig["buy"]
        out.append("  Buy signals: " + "  ".join(f'{"●" if on else "○"} {n}' for n, on in (("price", b["s1"]), ("fear", b["s2_recent"]), ("fear fading", b["s3"]))))
    return "\n".join(out)


def text(d):
    """그림을 못 보여 주는 터미널용 카드."""
    if language(d) == "en":
        return text_en(d)
    L, cur, W = d["lines"], d.get("currency", "$"), 34
    sig = d.get("signals") or {}
    out = [f'■ {d["name"]} · {money(L["price"], cur)} · ' + (f'시가총액 {d["mcap"]} · ' if d.get("mcap") else "") + f'{MODE.get(L["mode"], L["mode"])}' + (" · 가상의 예시" if d.get("sample") else "")]
    out += ["⚠ " + x for x in warnings(d, False)]
    out += [f"  {a}: " + (f"[{x[0]}] " if x else "") + b for a, b, *x in d.get("steps", [])]
    if cash_note(d.get("cash"), False):
        out.append("  " + cash_note(d["cash"], False, L["mode"] != "역DCF"))
    out.append("  싸다 " + ruler(L, W) + " 비싸다")
    if L["mode"] == "P/TBV":
        out.append("  " + " · ".join(f"{n} {money(v, cur)}" for n, v in zip(low_names(L, False), L["buy"])) + f' · 지금 위치: {"지금이 역대 최저" if L["zone"] == "역대 최저 아래" else L["zone"]}')
        if L.get("buyback_line"):
            out.append("  " + buyback_note(L, cur, False))
        if rote_note(d, False):
            out.append("  " + " · ".join(f"{a} {b:.1f}%" for a, b, _m in rote_bars(d, False)) + " · " + rote_note(d, False))
    if L["mode"] == "역DCF":
        out.append("  " + " · ".join(f"{DCF[i-1][0]} {money(v, cur)}({(v / L['price'] - 1) * 100:+.0f}%)" for i, v in enumerate(L["buy"], 1)) + " · 어디서 살지는 직접 정한다")
    out.append(f'  {"성장 반영 매수선" if L.get("adjusted") else "가장 가까운 매수선(지금까지 속도)" if L["mode"] == "역DCF" else "매수선(쌌던 10%)"} {money(L["buy_line"], cur)}' + (f' · 매도선 {money(L["sell_line"], cur)}' if L.get("sell_line") else "")
               + ((" · 지금 이 선 아래" if L["mode"] == "역DCF" else " · 지금 매수선 아래") if L["buy_ok"] else " · 지금 매도선 위" if L["sell_ok"] else f' · {"이 선" if L["mode"] == "역DCF" else "매수선"}까지 {-L["gap_buy"]*100:.0f}% 더 내려가야 함'))
    if d.get("cycle") and (L["mode"] == "역DCF" or not d["cycle"].get("stage")):
        out += [("  영향이 가장 큰 사이클 " if i == 0 else "  같이 보는 사이클 ") + f"{a[0]}: [{a[1]}] {a[2]}" + (f" · {a[3]}" if a[3] else "") for i, a in enumerate(also(d["cycle"].get("also"), False, 3))]
    elif d.get("cycle"):
        now = stage_ko(d["cycle"]["stage"])
        out.append("  업종 사이클: " + (" → ".join(f"[●{x}]" if x == now else x for x in STAGES) + " → (다시 처음)" if now in STAGES else now))
        out += [f"    같이 보는 사이클 {a[0]}: [{a[1]}] {a[2]}" + (f" · {a[3]}" if a[3] else "") for a in also(d["cycle"].get("also"))]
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
    if isinstance(data.get("growth"), str):  # tbv.py --card 나 owner_earnings.py --out 이 저장한 파일
        o = json.loads((src.parent / data["growth"]).read_text(encoding="utf-8")); data["growth"] = o["card"]; data["now"] = o.get("now"); data["now_capex"] = o.get("now_capex"); data["mixed"] = o.get("mixed")
        if o.get("cash") and not data.get("cash"):
            data["cash"] = o["cash"]
    for key in ("lines", "signals", "rote"):
        if isinstance(data.get(key), str):
            data[key] = json.loads((src.parent / data[key]).read_text(encoding="utf-8"))
    pathlib.Path(args[1]).write_text(render(data), encoding="utf-8")
    print(text(data))
    path = pathlib.Path(os.path.abspath(args[1]))
    opened = "--open" in sys.argv and webbrowser.open(path.as_uri())
    en = language(data) == "en"
    print((("Opened in your browser: " if en else "브라우저로 열었어요: ") if opened else ("Card file: " if en else "그림 카드 파일: ")) + str(path))
