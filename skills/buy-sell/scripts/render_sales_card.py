#!/usr/bin/env python3
"""매출로 보는 회사의 카드 HTML: render_sales_card.py card.json card.html

매수선이 없는 카드다. sales_growth.py의 결과가 `매출` 또는 `잴 수 없음`일 때만 쓴다. 나머지 회사는 render_card.py를 쓴다.
색과 글꼴은 assets/card_template.html의 것을 그대로 빌린다.

card.json:
{"lang":"ko", "name":"회사 이름", "code":"ABC", "icon":"🚀", "unit":"달러", "mcap":"386억 달러", "day":"2026-12-24 종가",
 "sales":"sales.json", "result":"result.json",        sales_growth.py에 넣은 파일과 --out으로 받은 파일
 "money":["억 달러",100],                              돈을 보여 줄 단위와 나누는 수(sales.json이 백만 달러면 억 달러는 100)
 "ttm_label":"2026년 9월까지 1년", "notes":["..."], "sources":[["재무제표","SEC 10-Q","","2026-11-09 제출"],...]}
영어 카드는 "lang":"en", "unit":"$", "money":["$B",1000]처럼 쓴다."""
import html, json, os, re, sys

E_ = lambda s: html.escape(str(s))
HERE = os.path.dirname(os.path.abspath(__file__))


def css():
    t = open(os.path.join(HERE, "..", "assets", "card_template.html"), encoding="utf-8").read()
    return re.search(r"<style>(.*?)</style>", t, re.S).group(1)


def pct(x, sign=False):
    s = f"{abs(x) * 100:.0f}%"
    return ("−" if x < -.005 else "+" if sign else "") + s


def times(x):
    return f"{x:,.0f}" if x >= 10 else f"{x:.1f}"


def bars(rows, label, cash):
    """해마다의 막대. rows: [[이름, 값, 강조]]. 0 아래도 그린다."""
    hi, lo = max([v for _n, v, _b in rows] + [0]), min([v for _n, v, _b in rows] + [0])
    n, H, top = len(rows), 92, 16
    span = (hi - lo) or 1
    k = H / span
    bw = min(44, 300 / n)
    gap = (360 - bw * n) / (n + 1)
    zero = top + hi * k
    s = f'<line x1="10" x2="370" y1="{zero:.1f}" y2="{zero:.1f}" stroke="var(--line)"/>'
    for i, (name, v, last) in enumerate(rows):
        x = 10 + gap + (bw + gap) * i
        h = max(1.5, abs(v) * k)
        y = zero - h if v >= 0 else zero
        c = ("var(--bd)" if last else "var(--b)") if v >= 0 else "color-mix(in srgb,var(--rd) 45%,var(--card))"
        s += f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="3" fill="{c}"/>'
        s += f'<text class="t c {"b" if last else ""}" x="{x + bw / 2:.1f}" y="{y - 4 if v >= 0 else y + h + 11:.1f}">{cash(v)}</text>'
        s += f'<text class="t c" x="{x + bw / 2:.1f}" y="{top + H + 28}">{E_(name)}</text>'
    return f'<svg viewBox="0 0 380 {top + H + 34}" role="img" aria-label="{E_(label)}">{s}</svg>'


def render(d, sales, res):
    en = d.get("lang") == "en"
    _ = lambda k, e: e if en else k
    if res["route"] not in ("매출", "잴 수 없음"):
        raise SystemExit(f'이 회사는 {res["route"]}로 본다({res["why"]}). render_card.py를 쓴다')
    if not d.get("mcap") or not d.get("sources"):
        raise SystemExit("mcap과 sources를 넣는다")
    if sales.get("price") is None:
        raise SystemExit("sales.json에 price(종가)를 넣는다")
    unit, div = d["money"]
    cash = lambda v: ("−" if v < 0 else "") + (f"{abs(v) / div:,.0f}" if abs(v) / div >= 10 else f"{abs(v) / div:.1f}")
    won = lambda v: f"${v / div:,.1f}B" if en and unit == "$B" else f"{cash(v)}{unit}"
    price = f'{d["unit"]}{sales["price"]:,.2f}' if en else f'{sales["price"]:,.2f}'.rstrip("0").rstrip(".") + d["unit"]
    kv = lambda a: '<div class="kvs">' + "".join(f'<div class="kv"><span>{E_(x[0])}</span><b>{E_(x[1])}{f"<i>{E_(x[2])}</i>" if len(x) > 2 and x[2] else ""}</b></div>' for x in a) + "</div>"
    card = lambda title, body: f'<div class="cd"><h2>{E_(title)}</h2>{body}</div>'
    ok = res["route"] == "매출"
    ni = sorted(sales["net_income"])[-10:]
    good, n = sum(v > 0 for _y, v in ni), len(ni)

    if ok:
        gs = [x["growth"] for x in res["rows"]]
        have = [g for g in gs if g is not None]
        lo, hi = (min(have), max(have)) if have else (None, None)
        rec = res["record"]
        base = rec["3y"] if rec["3y"] is not None else rec["1y"]
        if not have:
            big = _("설명할 성장률이 없어요", "No growth rate explains it")
        elif None in gs and any(x["status"] == "above" for x in res["rows"]):
            big = _(f"해마다 {pct(lo)} 넘게", f"Over {pct(lo)} a year")
        elif pct(lo) == pct(hi):
            big = _(f"해마다 {pct(lo)}", f"{pct(lo)} a year")
        else:
            big = _(f"해마다 {pct(lo)}~{pct(hi)}", f"{pct(lo)}–{pct(hi)} a year")
        lead = _(f'지금 값에 사서 해마다 {res["required_return"]*100:.0f}%를 벌려면 매출이 10년 동안', f'To earn {res["required_return"]*100:.0f}% a year from today\'s price, sales must grow for 10 years by')
        r3 = _("최근 3년은", "The last 3 years:") if rec["3y"] is not None else _("최근 1년은", "The last year:")
        cmpr = (_(f"{r3} 해마다 {pct(base)}", f"{r3} {pct(base)} a year") if base is not None else "")
        if have and base is not None:
            one_ = rec["1y"]
            if None not in gs and hi <= base:
                cmpr += _(". 필요한 속도가 지금까지 속도 안에 있어요", ". The pace needed is within what it has done")
            elif lo > max(base, one_):
                cmpr += _(f", 최근 1년은 {pct(one_)}. 지금까지보다 더 빨라야 해요" if rec["3y"] is not None else ". 지금까지보다 더 빨라야 해요", f"; last year {pct(one_)}. It must speed up" if rec["3y"] is not None else ". It must speed up")
            elif None not in gs and one_ >= hi:
                cmpr += _(f", 최근 1년은 {pct(one_)}. 요즘보다 느려도 되지만 10년을 이어가야 해요", f"; last year {pct(one_)}. It can slow a little but must last 10 years")
            else:
                two = _(f", 최근 1년은 {pct(one_)}", f"; last year {pct(one_)}") if rec["3y"] is not None else ""
                cmpr += two + (_(". 요즘 속도로는 모자라요", ". Its recent pace is not enough") if one_ < lo else _(". 나중 이익률에 따라 갈려요", ". It depends on the later margin"))
    else:
        lead, big, cmpr = "", _("잴 수 없음", "Can't be measured"), _("적자가 많은데 매출도 줄고 있어 가격을 재지 않아요", "Mostly loss-making and sales are shrinking, so no price is worked out")
    badge = f'<span class="bd nb">{_("매수선 없음", "No buy line")}</span><span class="bd ob">{_(f"최근 {n}년 중 흑자 {good}년", f"Profit in {good} of last {n} years")}</span>'
    head = f'<div class="cd"><h1>{E_(d.get("icon", ""))} {E_(d["name"])} ({E_(d["code"])})</h1><div>{badge}</div>'
    head += (f'<div class="s" style="margin-top:12px">{E_(lead)}</div>' if lead else "") + f'<div class="big" style="font-size:28px;margin:2px 0 4px">{E_(big)}</div><div class="s bal">{E_(cmpr)}</div>'
    head += kv([[_("종가", "Close"), price, d["day"]], [_("재는 법", "Measured by"), _("매출", "Sales") if ok else _("없음", "None")], [_("시가총액", "Market cap"), d["mcap"]]]) + "</div>"

    # ① 매출과 순이익
    rv = [[str(y), v, False] for y, v in sorted(sales["revenue"])[-6:]] + [[_("최근 1년", "Last 12m"), sales["revenue_ttm"], True]]
    one = sales["revenue_ttm"] / sales["revenue_prev_ttm"] - 1
    b1 = f'<div class="big">{_(f"최근 1년 {pct(one, True)}", f"{pct(one, True)} in the last year")}</div><div class="s">{_("매출", "Sales")} ({E_(unit)})</div>' + bars(rv, _("해마다 매출", "Sales by year"), cash)
    np_ = [[str(y), v, False] for y, v in ni[-6:]]
    b1 += f'<div class="s" style="margin-top:12px">{_("순이익", "Net income")} ({E_(unit)}) · {_("0 아래는 적자", "below zero = loss")}</div>' + bars(np_, _("해마다 순이익", "Net income by year"), cash)
    b1 += f'<div class="s">{E_(d["ttm_label"])}</div>' if d.get("ttm_label") else ""
    out = head + card(_("① 매출은 크고 있나", "① Are sales growing?"), b1)

    if ok:
        # ② 필요한 성장률
        rec = res["record"]
        tops = [x["growth"] for x in res["rows"] if x["growth"] is not None] + [v for v in (rec["1y"], rec["3y"]) if v is not None]
        mx = max(tops + [.01])
        EN = {"업종 평균으로 내려감": "Falls to industry average", "그 중간": "Halfway", "지금 이익률 그대로": "Stays as it is now",
              "업종 평균의 절반": "Half the industry average", "업종 평균": "Industry average", "업종 평균의 1.5배": "1.5x the industry average"}

        def bar(name, sub, g, color, none=""):
            w = 0 if g is None else max(2, max(g, 0) / mx * 100)
            return (f'<div style="margin-top:12px"><div class="qh"><span style="font-size:13.5px;font-weight:600">{E_(name)}</span><b style="font-size:14px;white-space:nowrap">{pct(g) if g is not None else E_(none)}</b></div>'
                    f'<div class="hb" style="display:block;margin:5px 0 3px"><span class="tr" style="display:block"><span style="width:{w:.0f}%;background:{color}"></span></span></div>' + (f'<div class="s" style="font-size:12.5px">{E_(sub)}</div>' if sub else "") + "</div>")
        now = res["margin_now"] * 100
        nowt = f"{now:.1f}%".replace("-", "−")
        b2 = (f'<div class="nx" style="margin:0 0 12px"><span class="s">{_("지금 영업이익률", "Operating margin now")}</span><b style="font-size:20px">{nowt}</b><span class="s">'
              + (_(f"매출 100원에서 {now:.0f}원이 남아요", f"${now:.0f} left from each $100 of sales") if now >= 0 else _(f"매출 100원마다 {-now:.0f}원을 손해 봐요", f"${-now:.0f} lost on each $100 of sales"))
              + _(f' · 업종 평균 {sales["industry"]["margin"]*100+1e-9:.1f}%', f' · industry average {sales["industry"]["margin"]*100+1e-9:.1f}%') + "</span></div>")
        b2 += f'<div class="s">{_("10년 뒤 이익률이 얼마냐에 따라 필요한 매출 성장률이 달라져요. 그보다 덜 크면 버는 돈도 적어져요", "The sales growth needed depends on the margin in year 10. If sales grow less, you earn less")}</div>'
        for x in res["rows"]:
            m = round(x["margin"] * 100 + 1e-9, 1)
            nm = f'{EN[x["name"]]}: {m:.1f}% margin' if en else f'{x["name"]}: 이익률 {m:.1f}%'
            if x["growth"] is not None:
                sub = _(f'매출이 해마다 {pct(x["growth"])} 커야 해요. 10년 뒤 지금의 {times(x["times"])}배', f'Sales must grow {pct(x["growth"])} a year, to {times(x["times"])}x today')
            else:
                sub = _("해마다 150%씩 커도 그만큼 못 벌어요", "Even 150% a year would not be enough") if x["status"] == "above" else _("매출이 크게 줄어도 지금 주가보다 값이 높아요. 입력값을 다시 확인하세요", "Worth more than today's price even if sales fall; check the inputs")
            b2 += bar(nm, sub, x["growth"], "var(--b)", _("안 됨", "None") if x["status"] == "above" else _("확인 필요", "Check"))
        b2 += f'<div class="sbh">{_("이 회사가 실제로 큰 속도", "How fast it has actually grown")}</div>'
        b2 += bar(_("최근 1년", "Last year"), "", rec["1y"], "var(--gr)") + (bar(_("최근 3년", "Last 3 years"), "", rec["3y"], "var(--gr)", "?") if rec["3y"] is not None else "")
        out += card(_(f'② 해마다 {res["required_return"]*100:.0f}%를 벌려면 얼마나 커야 하나', f'② Growth needed to earn {res["required_return"]*100:.0f}% a year'), b2)
    # ③ 버틸 돈
    rw = res.get("runway") if ok else ({"burn": max(0, -sales["cash_flow_ttm"]), "years": sales["cash"] / -sales["cash_flow_ttm"] if sales["cash_flow_ttm"] < 0 else None} if sales.get("cash_flow_ttm") is not None and sales.get("cash") is not None else None)
    if rw is None:
        b3 = f'<div class="big">{_("확인 불가", "Not verified")}</div>'
    elif rw["years"] is None:
        b3 = f'<div class="big">{_("쓰는 돈보다 버는 돈이 많아요", "It brings in more cash than it spends")}</div>'
    else:
        y = rw["years"]
        yy = _("10년 넘게", "Over 10 years") if y > 10 else _(f"약 {y:.1f}년", f"About {y:.1f} years")
        b3 = f'<div class="big">{yy}</div><div class="s">{_("지금처럼 돈을 쓰면 가진 현금으로 버티는 기간", "How long its cash lasts at the current rate of spending")}</div>'
        z = rw.get("years_after_debt")
        if z is not None and z < min(y, 10):
            left = _(f"약 {z:.1f}년으로 줄어요", f"about {z:.1f} years") if z >= .1 else _("남는 현금이 거의 없어요", "almost nothing")
            due = won(rw["debt_due"])
            say = _(f"1년 안에 갚아야 할 수 있는 빚 {due}을 다 갚으면 {left}", f"If it repays the {due} of debt that may fall due within a year, that leaves {left}")
            b3 += f'<div class="wn">⚠ {say}</div>'
    a = []
    if sales.get("cash") is not None:
        a.append([_("가진 현금", "Cash"), won(sales["cash"])])
    if sales.get("debt") is not None:
        a.append([_("이자 내는 빚", "Interest-bearing debt"), won(sales["debt"]) if sales["debt"] else _("없음", "None")])
    if sales.get("cash_flow_ttm") is not None:
        v = sales["cash_flow_ttm"]
        a.append([_("1년에 모자란 돈", "Cash shortfall per year") if v < 0 else _("1년에 남은 돈", "Cash left per year"), won(abs(v))])
    sg = res.get("share_growth")
    if sg:
        a.append([_("주식 수", "Share count"), _(f'해마다 {pct(sg["yearly"], True)}', f'{pct(sg["yearly"], True)} a year'), f'{sg["from"]}~{sg["to"]}'])
    out += card(_("③ 그때까지 버틸 돈이 있나", "③ Can it last that long?"), b3 + kv(a) + (f'<div class="s" style="margin-top:8px">{_("주식 수가 늘면 한 주의 몫이 줄어요", "More shares means a smaller slice per share")}</div>' if sg and sg["yearly"] > .005 else ""))
    foot = []
    if ok:
        i = sales["industry"]
        iname = i.get("name_en", i["name"]) if en else i["name"]
        foot.append(_(f'셈: 바라는 수익률 {res["required_return"]*100:.0f}%, 10년 뒤 성장 {res["terminal"]*100:.0f}%, 세율 {res["tax"]*100:.0f}%, 넣은 돈 1원당 매출 {i["sales_to_capital"]}원({iname} 업종). 이익률은 지금에서 10년째까지 고르게 바뀐다고 봄.',
                      f'Assumes: {res["required_return"]*100:.0f}% required return, {res["terminal"]*100:.0f}% growth after year 10, {res["tax"]*100:.0f}% tax, ${i["sales_to_capital"]} of sales per $1 invested ({iname}). Margin moves evenly from now to year 10.'))
    foot += d.get("notes", [])
    foot += [" · ".join(str(x) for x in s if x) for s in d["sources"]]
    foot.append(_("생각의 출처: 앨프리드 래퍼포트·마이클 모부신(주가에 담긴 기대 읽기), 애스워스 다모다란(업종 숫자), 브라이언 페롤디(회사 단계마다 다른 잣대)",
                  "Ideas from: Alfred Rappaport and Michael Mauboussin (expectations in price), Aswath Damodaran (industry figures), Brian Feroldi (valuation by stage)"))
    foot.append(_("규칙을 점검한 결과이며 사거나 팔라는 뜻이 아니에요.", "A check against set rules, not advice to buy or sell."))
    return (f'<!DOCTYPE html><html lang="{"en" if en else "ko"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E_(d["name"])}</title><style>{css()}</style></head>'
            f'<body><div class="w">{out}<div class="ft">{"".join(f"<div>{E_(x)}</div>" for x in foot)}</div></div></body></html>')


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    p = os.path.dirname(os.path.abspath(sys.argv[1]))
    load = lambda f: json.load(open(os.path.join(p, f), encoding="utf-8"))
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    open(sys.argv[2], "w", encoding="utf-8").write(render(d, load(d["sales"]), load(d["result"])))
    print("저장:", sys.argv[2])
