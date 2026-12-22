"""가상의 회사로 카드 한 장을 만든다. 모든 숫자는 지어낸 예시다."""
import datetime as dt, json, math, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path += [os.path.join(root, "skills", s, "scripts") for s in ("buy-sell", "quantitative-analysis")]
import capital_allocation, price_lines, render_card, signals

tbv, v = [], 10000
for i in range(16):
    tbv.append({"fy": 2010 + i, "end": f"{2010+i}-12-31", "tbvps": round(v), "dps": round(v * .02), "shares": 1000})
    v *= 1.07 + .02 * math.sin(i)
monthly = []
for k in range(120):
    y, m = 2016 + (k + 11) // 12, (k + 11) % 12 + 1
    fy = y - 1 if m >= 4 else y - 2
    monthly.append([f"{y}-{m:02d}-28", tbv[fy - 2010]["tbvps"] * (1.05 + .4 * math.sin(k / 11))])
days, d = [], dt.date(2025, 12, 1)
while len(days) < 260:
    if d.weekday() < 5: days.append(str(d))
    d += dt.timedelta(1)
daily, market = [], []
for k, s in enumerate(days):
    c = 24500 + 900 * math.sin(k / 9) - (max(0, k - 244) * 660 if k < 256 else 7920 - (k - 255) * 300)
    daily.append([s, c * 1.01, c * .985, c])
    x = 16 + math.sin(k / 5) + (18 if 248 <= k <= 256 else 0)
    market.append([s, x, x, x])
lines = price_lines.ptbv(tbv, monthly, daily[-1][3], cyclical=True)
gate = capital_allocation.analyze({"mcap_start": 21000, "mcap_end": 21500, "years": [
    {"fy": 2020 + i, "net_income": n, "dividends": 300, "net_buyback": 0} for i, n in enumerate((1300, 1400, 1500, 2900, 3100, 2500))]})
card = {"name": "예시해운 (가상)", "currency": "원", "mcap": "2조 1,500억 원", "sample": True, "sources": "지어낸 숫자",
        "steps": [["좋은 회사인가", "남이 못 따라 할 강점은 없어요. 경영진에게 큰 문제는 안 보여요"], ["어떤 자로 잴까", "배가 돈을 벌어 주는 회사라 가진 재산과 비교해요"],
                  ["왜 싼가", f"잠깐 힘든 회사일 수 있어요. 주가는 눌렸지만 새로 남긴 돈 100원이 1년에 {gate['incremental_roe_3y_avg']*100:.0f}원을 벌어요"]],
        "growth": {"label": "한 주당 회사 재산은 얼마나 늘었나", "rows": [[x["fy"], x["tbvps"]] for x in tbv[-11:]]},
        "lines": lines, "signals": signals.analyze(daily, market, "vix", lines["buy_line"], lines["sell_line"]), "daily": daily,
        "cycle": {"stage": "내리막", "why": "운임이 내려오고 새 배가 늘어나는 구간",
                  "signals": [["운임 지수 하락", True, "이익이 바로 줄어요"], ["새 배 인도 증가", True, "공급이 늘어요"], ["오래된 배 해체", False, "해체가 늘면 바닥이 가까워요"]]}}
out = os.path.join(root, "examples", "card.html")
open(out, "w", encoding="utf-8").write(render_card.render(card))
print(json.dumps({"gate": gate, "zone": lines["zone"], "buy": lines["buy_line"], "price": lines["price"], "sig": card["signals"]["buy"]}, ensure_ascii=False))
print(render_card.text(card))
