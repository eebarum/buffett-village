"""make_example.py와 같은 가상의 해운회사로 질적분석·양적분석 보고서를 만든다. 모든 숫자는 지어낸 예시다.
Reports for the same fictional shipping company. Every number is made up."""
import os
import make_example as X
import render_report
import sys
sys.path.insert(0, os.path.join(X.root, "skills", "qualitative-analysis", "scripts"))
import render_quality
import autofill, rote

SH = 1.2395   # 억 주
NI = [-400, 900, 1000, 1100, 1300, 1400, 1500, 2900, 3100, 2500]        # 억 원, 2016~2025
OE = [-900, 300, 500, 600, 800, 800, 900, 1900, 2100, 1600]
YS = list(range(2016, 2026))
REV = [7200, 8600, 9100, 9400, 9300, 10800, 11900, 15200, 16400, 14700]
OP = [-150, 1150, 1280, 1400, 1620, 1800, 1950, 3500, 3750, 3080]
TB = {t["fy"]: t["tbvps"] * SH for t in X.tbv if not t.get("quarter")}
ROTE = rote.analyze([{"fy": y, "ni": NI[y - 2016] if y > 2015 else None, "equity": TB[y]} for y in range(2015, 2026)])
G10, G5 = autofill.ends(list(zip(YS, NI)))
FIG = {"years": [{"fy": y, "rev": r, "op": o, "ni": n, "equity": TB[y], "margin": o / r} for y, r, o, n in zip(YS, REV, OP, NI)], "rote": ROTE, "judge": {"eps_g10": G10, "eps_g5": G5, "rev_g5": (REV[-1] / REV[-6]) ** .2 - 1}}
MADE = {0: ["지어낸 숫자", "", "2026-11-27"], 1: ["made-up numbers", "", "2026-11-27"]}


def quality(en):
    _ = lambda k, e: e if en else k
    lo, mid, hi = _("낮음", "Low"), _("중간", "Medium"), _("높음", "High")
    yes, part, no, unk = _("확인됨", "Confirmed"), _("일부만 확인", "Partly confirmed"), _("반대 증거 있음", "Evidence against"), _("아직 모름", "Not known yet")
    A, I, T = _("능력", "Ability"), _("이해관계", "Interests"), _("신뢰", "Integrity")
    me, out, left = "우리", "바깥", "남음"
    return {"name": _("예시해운 (가상)", "Example Shipping (fictional)"), "code": _("가상의 회사", "Fictional company"), "date": "2026-11-27", "lang": "en" if en else "ko",
        "headline": _("배로 곡물과 철광석을 날라 준다. 남이 못 따라 할 강점은 없고, 운임이 이익을 정한다.", "It carries grain and iron ore. No edge rivals can't copy, and freight rates decide the profit."),
        "summary": [_("화물 주인에게 뱃삯을 받는다. 매출의 7할이 철광석과 석탄이다", "Cargo owners pay freight. Iron ore and coal bring in 70% of sales"),
                    _("붙잡을 이유가 거의 없다. 더 싼 배가 있으면 옮긴다", "Little holds them. They switch when a cheaper ship turns up"),
                    _("새 배가 한꺼번에 쏟아져 운임이 떨어지는 것", "Too many new ships arriving at once and pushing rates down"),
                    _("큰 문제는 안 보인다. 나쁜 해에도 빚을 먼저 줄였다", "No major red flags. It paid down debt even in bad years"),
                    _("P/TBV. 배가 돈을 벌어 주고 값은 시장이 정하기 때문이다", "P/TBV. Ships earn the money and the market sets the price")],
        "forces": {"verdict": _("어려움", "Hard"), "answer": _("운임은 시장이 정해요. 호황에 다 같이 배를 늘려서 스스로 값을 떨어뜨려요.", "The market sets freight rates. In good times everyone orders ships, which pushes rates down."), "rows": [
            [_("기존 경쟁", "Existing rivals"), hi, _("배가 비슷해서 값으로만 겨룬다", "Ships are alike, so they compete on price alone"), _("큰 배 몇 척은 갈 수 있는 항구가 달라 덜 겨룬다", "A few large ships serve ports others can't reach")],
            [_("새 경쟁자", "New entrants"), mid, _("돈만 있으면 배를 살 수 있다", "Anyone with money can buy a ship"), _("새 배는 주문하고 3년을 기다린다", "A new ship takes three years to arrive")],
            [_("사 가는 쪽", "Buyers"), hi, _("큰 철강회사가 여러 배를 놓고 고른다", "Large steel makers choose among many ships"), _("절반은 5년 넘는 장기 계약이다", "Half the sales are on contracts over five years")],
            [_("재료 파는 쪽", "Suppliers"), mid, _("기름값은 그대로 받아들여야 한다", "Fuel prices must be accepted as they are"), _("장기 계약에서는 기름값을 손님이 낸다", "On long contracts the customer pays for fuel")],
            [_("대신할 것", "Substitutes"), lo, _("바다 건너 무거운 짐을 나를 다른 방법이 없다", "Nothing else can carry heavy cargo across oceans"), _("손님이 가까운 광산으로 바꾸면 거리가 준다", "Buyers can switch to closer mines, which shortens trips")]]},
        "chain": {"title": _("화물 주인이 낸 100원, 누가 나눠 갖나", "Who shares $100 of freight?"), "answer": _("100원을 받으면 14원이 남아요. 배값과 기름값이 절반을 넘어요.", "Out of $100, about $14 is left. Ships and fuel take over half."),
            "stages": [[_("배", "Ships"), _("조선소에서 사 오고 해마다 값이 닳는다", "Bought from shipyards, and they wear out every year"), out, 30, _("지어낸 숫자", "made-up number")],
                       [_("기름", "Fuel"), _("정유회사가 판다", "Sold by refiners"), out, 26, ""],
                       [_("운항", "Running the ships"), _("선원이 배를 몰고 고친다", "Crews sail and repair the ships"), me, 22, ""],
                       [_("항구", "Ports"), _("항구에 내는 돈", "Fees paid to ports"), out, 8, ""],
                       [_("이 회사에 남는 돈", "Left for the company"), _("이자와 세금까지 내고 남은 돈", "After interest and tax"), left, 14, ""]],
            "power": [[_("값을 누가 정하나", "Who sets the price?"), _("시장이 정한다. 배가 남으면 떨어지고 모자라면 오른다", "The market. Rates fall when ships are idle and rise when they are short")],
                      [_("누가 없으면 멈추나", "Who is it stuck without?"), _("꼭 한 곳은 없다. 조선소도 정유회사도 여러 곳이다", "No single one. There are many shipyards and refiners")],
                      [_("3~5년 뒤 돈이 어디로 가나", "Where does the money go in 3 to 5 years?"), _("새 배가 계속 나오면 화물 주인 쪽으로 간다", "To cargo owners, if new ships keep coming")]],
            "note": _("가상의 회사, 지어낸 숫자예요.", "A fictional company with made-up numbers.")},
        "moat": {"verdict": _("없음", "No"), "answer": _("오래 막아 줄 강점은 찾지 못했어요. 좋은 회사일 수는 있어도 값을 스스로 정하지는 못해요.", "No lasting edge was found. It may be run well, but it can't set its own prices."),
            "stay": [[_("네트워크", "Network"), no, _("손님이 늘어도 배가 더 좋아지지 않는다", "More customers don't make the ships better"), _("같은 항로를 여러 회사가 다닌다", "Many companies sail the same routes")],
                     [_("락인", "Lock-in"), no, _("장기 계약이 끝나면 바로 옮길 수 있다", "Customers can leave when the contract ends"), _("지난 5년 계약 셋 가운데 하나가 다른 회사로 갔다", "One in three contracts moved to a rival in five years")],
                     [_("브랜드", "Brand"), no, _("이름을 보고 뱃삯을 더 내는 손님이 없다", "No one pays more for the name"), _("운임이 시장 평균과 같다", "Its rates match the market average")]],
            "copy": [[_("비용", "Cost"), no, _("하루 운항비가 경쟁사와 3% 안에서 같다", "Daily running cost is within 3% of rivals"), _("10% 넘게 싸야 강점으로 본다", "It has to be over 10% cheaper to count")],
                     [_("기술", "Technology"), no, _("누구나 같은 조선소에서 같은 배를 산다", "Anyone can buy the same ship from the same yard"), ""],
                     [_("독점 자원", "Exclusive resources"), unk, _("전용 부두 한 곳을 빌려 쓴다", "It leases one dedicated berth"), _("언제까지 쓰는지 공시에 없다", "The end date isn't disclosed")],
                     [_("일하는 방식", "Way of working"), no, _("빈 배로 돌아오는 비율이 업계와 같다", "It sails empty as often as others do"), ""]]},
        "life": {"stage": 4, "answer": _("다 자란 회사예요. 번 돈으로 낡은 배를 바꾸고 배당을 줘요.", "A mature company. It replaces old ships and pays dividends."), "text": _("2020~2025년에 1조 2,700억 원을 벌어 1,800억 원을 배당했다", "It earned $1.27 billion in 2020 to 2025 and paid $180 million in dividends")},
        "people": {"answer": _("큰 문제는 안 보여요. 다만 좋을 때 배를 너무 많이 산 적이 있어요.", "No major red flags, though it once bought too many ships in good times."), "rows": [
            [A, _("자사주", "Buybacks"), unk, _("최근 6년 동안 산 적이 없다", "None in the last six years")],
            [A, _("인수", "Deals"), part, _("2015년 호황에 비싼 배를 샀고 2016년에 적자가 났다", "It bought ships at high prices in 2015 and lost money in 2016")],
            [I, _("가진 주식", "Shares held"), yes, _("사장이 가진 주식이 한 해 보수의 9배다", "The CEO's shares are worth nine years of pay")],
            [I, _("사고판 기록", "Insider trades"), yes, _("지난 2년 동안 임원 셋이 샀고 판 사람은 없다", "Three executives bought in two years and none sold")],
            [I, _("보수를 받는 조건", "Pay conditions"), part, _("이익 크기로만 정한다. 자본 수익률은 안 본다", "Based on profit alone, not return on capital")],
            [I, _("가족 회사와의 거래", "Family dealings"), yes, _("매출의 0.3%다", "0.3% of sales")],
            [T, _("약속을 지켰나", "Promises kept"), yes, _("2021년에 약속한 빚 줄이기를 1년 먼저 끝냈다", "It met its 2021 debt target a year early")]],
            "events": [[_("2025년 6월", "June 2025"), _("새 배 네 척을 주문했다", "Ordered four new ships"), _("2028년에 받는다", "Delivery in 2028")]]},
        "next": {"ruler": "P/TBV", "why": _("값을 시장이 정하고 배가 돈을 번다", "The market sets the price and ships earn the money")},
        "sources": [[_("회사 숫자", "Company numbers"), "", _("지어낸 예시", "made up")]]}


def report(en):
    d = body(en); autofill.add(d, FIG, None); return d


def body(en):
    _ = lambda k, e: e if en else k
    k = X.gate["keep"]
    ps = [round(v / SH / 1000, 2) if en else round(v / SH) for v in NI]
    po = [round(v / SH / 1000, 2) if en else round(v / SH) for v in OE]
    L = X.lines_en if en else X.lines
    s = lambda **x: x
    return {"name": _("예시해운 (가상)", "Example Shipping (fictional)"), "code": _("가상의 회사", "Fictional company"), "lang": "en" if en else "ko",
        "sub": _("2026-11-27 종가 17,346원 · 시가총액 2조 1,500억 원", "Close $17.35 on 2026-11-27 · market cap $2.15 billion"),
        "headline": _("버는 힘은 보통이지만, 배와 땅을 다 판 값보다 훨씬 싸게 팔린다.", "It earns an average return, but sells for far less than its ships and land are worth."),
        "judge": {"r": .12, "rote": ROTE, **FIG["judge"], "cover": 6.5, "cover_worst": .4, "losses": 1, "loss_years": [2016], "span": [2016, 2025], "borrow": .42, "borrow_worst": .55,
                  "dollar": X.gate["dollar_test"], "inc": X.gate["incremental_roe_3y_avg"], "keep": {**k, "kept": k["kept"] / (10 if en else 1), "mcap": [v / (10 if en else 1) for v in k["mcap"]], "ni": [v / (10 if en else 1) for v in k["ni"]], "unit": _("억 원", "million dollars")},
                  "lines": L, "price": L["price"], "buy_line": L["buy_line"], "industry": {"name": _("가상의 경쟁사 3곳", "three fictional peers"), "ret": .061, "ret_mid": .045, "rev_g5": .07, "borrow": .48, "cover": 5}},
        "sections": {
            "profit": s(summary=_("회사 재산 100원으로 보통 1년에 5원을 번다", "Usually earns about $5 a year on every $100 of tangible book"), answer=_("회사 재산 100원으로 보통 1년에 **5원**쯤 벌어요. 바라는 12원에는 못 미치지만 경쟁사보다는 나아요.", "Every $100 of tangible book usually earns about **$5** a year. That is below the $12 wanted, but better than its peers."), blocks=[]),
            "growth": s(summary=_("한 주당 이익이 10년 동안 해마다 18% 늘었다", "Earnings per share grew 18% a year over ten years"), answer=_("10년 동안 해마다 **18%** 늘었지만, 운임이 좋았던 해에 몰려 있어요.", "Up **18%** a year over ten years, but mostly in the years when freight rates were high."), blocks=[
                {"t": "pair", "years": YS, "eps": ps, "oe": po, "note": _("0 아래 막대는 돈이 모자란 해예요.", "Bars below zero are years short of cash.")}]),
            "safety": s(summary=_("이자의 6.5배를 번다. 10년 중 한 해는 적자였다", "Earns 6.5 times its interest, with one loss year in ten"), answer=_("지금은 이자의 **6.5배**를 벌어요. 다만 2016년 같은 해가 다시 오면 이자를 다 못 내요.", "It now earns **6.5 times** its interest. In a year like 2016, though, it couldn't cover it."), blocks=[]),
            "capital": s(summary=_("남긴 돈은 잘 벌지만 주가에는 아직 안 나타났다", "The money kept earns well, but the share price doesn't show it yet"), answer=_("새로 남긴 돈 100원이 1년에 **14원**을 벌어요. 주가는 그대로라 잠깐 눌린 것일 수 있어요.", "Every new $100 kept earns **$14** a year. The share price hasn't moved, so this may be a rough patch."), blocks=[]),
            "price": s(summary=_("역대 가장 쌌던 때보다도 싸다", "Cheaper than at any point on record"), answer=_("회사 재산의 **0.61배**예요. 지난 10년 중 가장 쌌던 0.65배보다도 싸요.", "It trades at **0.61 times** tangible book, below the ten-year low of 0.65."), blocks=[])},
        "handoff": [[_("어떤 자로 잴까", "Which yardstick?"), "P/TBV"]],
        "unknown": [_("운임이 언제 바닥을 칠지", "When freight rates will bottom"), _("새로 주문한 배가 제값을 할지", "Whether the new ships will pay off")],
        "method": [_("가상의 회사, 지어낸 숫자로 만든 예시", "A fictional company with made-up numbers")],
        "sources": [[_("재무제표", "Financial statements"), *MADE[en]], [_("주가", "Share price"), *MADE[en]], [_("업종 비교", "Industry"), *MADE[en]]]}


for en, tail in ((0, ""), (1, ".en")):
    for name, page in ((f"quality{tail}.html", render_quality.render(quality(en))), (f"report{tail}.html", render_report.render(report(en)))):
        open(os.path.join(X.root, "examples", name), "w", encoding="utf-8").write(page)
