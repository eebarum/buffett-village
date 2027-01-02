#!/usr/bin/env python3
"""여러 종목을 한 장에: 예약이 만든 카드 자료(D)를 매수매도 카드 틀 하나로 그린다. 계산은 하지 않는다.
  python3 render_list.py data.json card.html
  python3 render_list.py --self-test

모양은 assets/card_template.html(render_card.py와 같은 파일)이 정한다. 그래서 틀을 한 번 고치면 직접 물어본 카드와 예약 카드가 같이 바뀐다.

data.json = {"title","date","day","badges":[[글,"gb"초록|"ob"주황|"nb"회색]],"rows":[종목...], "stages"?:{줄 이름: {"stage","yoy","asof"}}}
★ 사이클은 손으로 고르지 않는다. 종목마다 ind만 넣으면 cycle_pick.py가 메인과 보조를 골라 ④를 채운다: "ind":{"land":"KR"|"US","tick":"120110","code":업종 코드(DART induty_code 또는 SEC sic),"export"?,"usd_in"?,"main"?}. 다른 나라는 "ind":{"land":"AU","tick":"GNC","pick":{"main":줄|null,"also":[[줄,"+"|"-",이유]]}}. 한 번 고른 ind는 장부 task='사이클 선택' title='<나라>:<종목>'에 저장해 두고 읽는다. stages에는 사이클 예약이 정해 둔 칸을 넣는다(있으면 그것을 쓴다). 사이클 예약이 찾아 둔 공급·수요 숫자도 "<메인 줄> 공급"·"<메인 줄> 수요": {"yoy","asof","name"}로 넣는다. ind도 cyc도 also도 없으면 사이클 칸이 빠지고 경고가 찍힌다.
종목 하나:
 n 이름, code 또는 codeTxt 티커, icon, unit("원"·"달러"...), mkt 비교 지수, mc 시가총액 글, p 종가, mode("dcf"면 역DCF, 없으면 P/TBV), badges, headSub 한 줄 상황, warns[경고 글]
 ① oneTitle?, gBig, gSub, gNote, cash? 순이익 100 중 남은 돈(계산기가 낸 그대로, 금융사는 뺌), ty·tv 연도와 값, ov?·cmp?·cn?·ttm? (역DCF만), tx? 막대에서 주황으로 칠할 몫(tv와 같은 길이, 없으면 0)·txN? 그 뜻 한마디, tx2? 연한 주황 몫(사업·지분 거래로 는 재산), tm? 연도 밑에 적을 말("인수", 없으면 "")
 ② bg[매수 세 선, 높은 것부터: 쌌던 10% · 10년 최저 · 역대 최저], lowYears? 기록이 10년이 안 될 때 몇 년, eb 실제 매수선(없으면 bg[0]), ebName? 실제 매수선이 세 선과 다를 때 그 이름(기본 "매수선", 금융사 성장 반영선이면 "성장 반영선"), sg[매도 세 선]|null, es 실제 매도선|null, bandNote
    P/TBV: tbv, now, med, rank, pm·pv 월말 배수. 역DCF: req 지금 가격이 요구하는 성장 %, rec 회사 기록 %
    rote? {"mid":0.40,"last":0.29,"years":10} P/TBV만. quantitative-analysis의 rote.py 결과. "지금 사면 1년에 몇 %" 막대가 저절로 나온다(매수선과 판정에는 쓰지 않는다)
 ③ sig[1단계,2단계,3단계], what[켜진 2단계 조건], sigTxt, d60·c60·w60·u60 또는 five, c6·k6
 ④ cyc?(오르막|정상 근처|내리막|골짜기 근처), cycHead, cycMean, sigs[[켜짐 1|0|null, 이름, 값, 이유]], cycLines[], cycNext? 다음 칸 조건, cycC? 대표 숫자 그래프(render_card.cycle_chart 입력과 같은 {"label","rows"}), yoy? 대표 숫자의 1년 전 대비 %(제목 옆에 좋음·나쁨·변화 없음과 함께 나온다), also? 같이 보는 사이클(render_card의 cycle.also와 같은 모양)
 foot[글]
매수선 없는 종목(흑자 해가 5년이 안 돼 매출로 보는 회사): {"n","code"?,"icon"?,"p","unit"?,"mc"?,"nobuy":{"need":[49.2,55.7],"now":87.1,"y3":32.9,"why":"최근 8년 중 흑자 3년"}} 만 넣는다. need·now·y3는 sales_growth.py의 rows.growth 최소·최대와 record.1y·3y(%). 다른 종목 카드 밑에 따로 나온다. 이런 종목만 있으면 render_sales_card.py를 쓴다.
"""
import html, json, pathlib, sys
import time
import render_card as rc
import cycle_pick as cp

NEED = ("n", "p", "bg")


def new(r):
    """P/TBV 세 선이 새 규칙(쌌던 10% · 10년 최저 · 역대 최저)인가. 장부에 아직 옛 선(최저의 1.1·1.0·0.9배)이 남은 종목은 옛 이름으로 그린다."""
    a, b, c = r["bg"]
    return not (a == b == c or abs(a / b - 1.1) < .006 and abs(c / b - .9) < .006)


def pick(r, eb):
    """매수선에 닿았을 때 지금 어느 선 밑인가. 아직 위면 None이고, 카드는 매수선까지 남은 거리를 크게 보여 준다."""
    if r["p"] > eb:
        return None
    k = sum(r["p"] <= v for v in r["bg"])
    return f"{r['bl']} 아래" if r["adj"] or k == 0 else (["", "쌌던 10% 구간", f"{r['bn'][1]} 아래", "지금이 역대 최저"] if new(r) else ["", "바닥 근처", "지금이 역대 최저", "지금이 역대 최저"])[k]


def cycle(r, given, off=False):
    """ind가 있으면 사이클을 골라 채운다. 종목 자료에 이미 적힌 값은 바꾸지 않는다."""
    i = r.get("ind")
    if not i:
        if not (r.get("cyc") or r.get("also") or r.get("subs")): print(f"경고: {r.get('n')} 사이클 없음. ind를 넣는다", file=sys.stderr)
        return r
    t, key = cp.table(), f"{i['land']}:{i['tick']}"
    p = cp.pick(t, i["land"], i["tick"], i.get("code"), i.get("biz"), i.get("main"), i.get("also"), i.get("export"), i.get("usd_in"), r.get("mode") == "dcf", {key: i["pick"]} if i.get("pick") else None)
    if p["status"] in ("확인 필요", "표에 없음"):
        print(f"경고: {r.get('n')} 사이클 {p['status']} {' · '.join(p['notes'])} {p.get('wide', '')}", file=sys.stderr); return r
    if p["status"] == "사이클 없음": return r
    c = cp.card(t, p, time.strftime("%Y-%m"), given, off)
    for x in c.get("find") or []: print(f"찾을 값: {r.get('n')} · {x['name']} · {x['at']} {x['url']} · {x['take']} → stages[\"{x['key']}\"]", file=sys.stderr)
    return {**{k: c[k] for k in ("cyc", "yoy", "cycHead", "cycC", "also", "cycLines", "four") if c.get(k) not in (None, [])}, **{k: v for k, v in r.items() if v not in (None, [], "")}}


def fix(r):
    r = dict(r)
    lost = [k for k in NEED if r.get(k) in (None, [], "")]
    if lost:
        raise SystemExit(f"{r.get('n', '이름 없는 종목')}: 빠진 값 {', '.join(lost)}")
    if len(r["bg"]) != 3 or None in r["bg"]:
        raise SystemExit(f"{r['n']}: bg는 세 가격이어야 한다")
    dcf = r.get("mode") == "dcf"
    r["mode"] = "dcf" if dcf else "ptbv"
    r["bg"] = sorted(r["bg"], reverse=True)
    eb = r["eb"] = r.get("eb") or r["bg"][0]
    r.setdefault("es", None); r["sg"] = r.get("sg") or None
    if r["sg"] and (len(r["sg"]) != 3 or None in r["sg"]):  # 매도선이 하나뿐인 종목은 es만 그린다
        r["es"], r["sg"] = r["es"] or r["sg"][0], None
    r["bn"] = [a for a, _e in rc.DCF] if dcf else ["쌌던 10%", f"{r.get('lowYears') or 10}년 최저", "역대 최저"] if new(r) else ["바닥 근처", "역대 최저", "바닥 밑"]
    r["adj"] = abs(eb / r["bg"][0] - 1) >= .003
    r["bl"] = r["adjN"] = r.get("ebName") or ("매수선" if r["adj"] or dcf else r["bn"][0])
    r["codeTxt"] = r.get("codeTxt") or r.get("code") or ""
    if r.get("cash"):  # 순이익 100 중 실제로 남은 돈(tbv.py --card나 owner_earnings.py가 낸 cash 그대로)
        r["gNote"] = " · ".join(x for x in (r.get("gNote"), rc.cash_note(r.pop("cash"), False, not dcf)) if x)
    for k, v in (("icon", "📊"), ("unit", ""), ("mkt", "시장"), ("headSub", ""), ("gBig", "확인 불가"), ("gSub", ""), ("gNote", ""), ("bandNote", ""), ("sigTxt", ""), ("cycMean", ""), ("cycHead", "")):
        r[k] = r.get(k) or v
    if r.get("also") and not r.get("subs"):  # 직접 분석 카드와 같은 입력: [[이름, 칸, 좋음·나쁨·변화 없음, 이유, 값과 날짜, 1년 전 대비 %]]
        r["subs"] = rc.also(r.pop("also"), False, 3 if dcf or not r.get("cyc") else 2)
    if r.get("subs") and not r.get("cyc"):  # 메인 없이 보조만: 틀은 alone일 때 그린다
        r["alone"] = True; r["lead"] = r.get("lead") or []
    if r.get("cyc") and r.get("yoy") is not None:  # 메인 사이클 대표 숫자의 1년 전 대비 %
        r["cycTag"] = rc.main_tag(r["yoy"])
        r["cycOne"] = rc.main_one(r["cyc"], r["cycTag"])
    for k in ("badges", "what", "cycLines", "foot"):
        r[k] = r.get(k) or []
    if r.get("tv"):  # 값이 빈 해는 막대에서 뺀다
        keep = [i for i, v in enumerate(r["tv"]) if v is not None]
        for k in ("ty", "tv", "ov", "tx", "tx2", "tm"):
            if r.get(k):
                r[k] = [r[k][i] for i in keep]
    if dcf:
        r["sub1"] = r.get("sub1") or "앞으로 벌 돈으로 계산"
        r["rec"] = r.get("rec") or 0
        r.setdefault("req", None)
    else:
        r["pos"], r["posOk"] = pick(r, eb), True
        if new(r) and r["bg"][2] >= r["bg"][1] * .999:
            r["bandNote"] = " · ".join(x for x in (r["bandNote"], f"{r['bn'][1]}가 역대 최저와 같음") if x)
        if not new(r) and r["p"] <= r["bg"][1]:
            r["bn"][1] = "이전 최저"
        if r.get("now") is None and r.get("tbv"):
            r["now"] = r["p"] / r["tbv"]
        if r.get("now") is not None and str(r.get("sub1") or "").startswith("순유형자산의"):  # 배수는 틀이 따로 보여 준다
            r["sub1"] = None
        k = {"rote": r.pop("rote", None), "lines": {"mode": "P/TBV", "now_x": r.get("now")}}
        q, r["yl"] = rc.rote_note(k, False), rc.rote_bars(k, False)
        if q:
            r["bandNote"] = " · ".join(x for x in (q.replace(" · ", ", "), r["bandNote"]) if x)
    if not all(r.get(k) for k in ("c60", "w60", "u60", "d60")):
        r["c60"] = None
    if not (r.get("c6") and r.get("k6")):
        r["c6"] = None
    s = [bool(x) for x in (r.get("sig") or [])] or None
    if s:
        s[2] = s[0] and s[2]
    r["sig"] = s
    if r.get("cyc") and r["cyc"] not in rc.STAGES:  # 판정 대기, 옛 이름 등
        r["cycNo"], r["cyc"] = r["cyc"], None
    if r.get("cyc"):
        r["boxes"] = rc.boxes(r.pop("four", None))
        r["sigs"] = [[None if x[0] is None else int(bool(x[0])), x[1], x[2] if len(x) > 2 else "", x[3] if len(x) > 3 else "", rc.cycle_word(None if x[0] is None else bool(x[0]), r["cyc"], False)] for x in r.get("sigs") or []]
        r["cycC"] = rc.cycle_chart(r.get("cycC"))
        if r.get("cycNext"):
            r["cycNextT"] = rc.next_title(r["cyc"], False)
    return r


def nobuy(r):
    """매수선 대신 '이 가격이 맞으려면 매출이 해마다 몇 % 커야 하나'만 보여 주는 칸"""
    q, E, n = r["nobuy"], html.escape, lambda v: f"{v:.0f}%"
    lo, hi = min(q["need"]), max(q["need"]); need = n(lo) if n(lo) == n(hi) else f"{lo:.0f}~{hi:.0f}%"
    top = max(hi, q.get("now") or 0, q.get("y3") or 0, 1)
    bar = lambda t, v, c: "" if v is None else f'<div class="hb"><span>{t}</span><span class="tr"><span style="width:{max(2, v / top * 80):.0f}%;background:var({c})"></span></span><span>{n(v)}</span></div>'
    p = f'{r["p"]:,.2f}'.rstrip("0").rstrip(".") + E(r.get("unit") or "")
    return (f'<div class="cd"><h1>{E(r.get("icon") or "📊")} {E(r["n"])}{" (" + E(r["code"]) + ")" if r.get("code") else ""}</h1><div><span class="bd nb">매수선 없음</span><span class="bd ob">{E(q.get("why") or "흑자 해가 5년이 안 됨")}</span></div>'
            f'<div class="s" style="margin-top:12px">지금 {p}에 사서 해마다 12%를 벌려면 매출이 10년 동안</div><div class="big" style="font-size:28px;margin:2px 0 4px">해마다 {need}</div>'
            + bar("필요한 속도", (lo + hi) / 2, "--b") + bar("최근 1년", q.get("now"), "--g") + bar("최근 3년", q.get("y3"), "--g")
            + f'<div class="s" style="margin-top:8px">흑자인 해가 5년이 되면 매수선이 생겨요{" · 시가총액 " + E(str(r["mc"])) if r.get("mc") else ""}</div></div>')


def render(d):
    no = [r for r in d["rows"] if r.get("nobuy")]; d = {**d, "rows": [r for r in d["rows"] if not r.get("nobuy")]}
    if not d["rows"]: raise SystemExit("매수선 없는 종목뿐이다. render_sales_card.py로 그린다")
    data = {"lang": "ko", "title": d["title"], "date": d.get("date", ""), "day": d.get("day", ""), "badges": d.get("badges") or [], "rows": [fix(cycle(r, d.get("stages") or {})) for r in d["rows"]]}
    t = rc.TEMPLATE.read_text(encoding="utf-8"); slot = '<div class="ft" id="ft"></div>'; assert t.count(slot) == 1
    return t.replace(slot, "".join(map(nobuy, no)) + slot).replace("__TITLE__", html.escape(d["title"])).replace("__LANG__", "ko").replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


def self_test():
    a = {"n": "가", "p": 95, "bg": [110, 100, 90], "sg": [200, 220, 240], "es": 200, "tbv": 50, "rote": {"mid": .4, "last": .2, "years": 10}, "sig": [1, 1, 0], "cyc": "내리막", "sigs": [[1, "이름", "값", "이유"], [None, "이름"]]}
    x = fix(a)
    z = cycle({"n": "가", "p": 1, "bg": [3, 2, 1], "ind": {"land": "US", "tick": "HCI", "code": "6331"}}, {"재보험": {"stage": "내리막", "yoy": -12, "asof": "2026-12"}}, True)
    assert "cyc" not in z and z["also"][0][1:3] == ["내리막", "좋음"] and cycle({**a, "ind": {"land": "KR", "tick": "1", "code": "241"}}, {}, True)["cyc"] == "내리막"
    assert x["pos"] == "지금이 역대 최저" and x["bn"][1] == "이전 최저" and not x["adj"] and x["yl"][0][1] == 21.1 and "40.0%" in x["bandNote"] and x["sigs"][1][0] is None and "rote" in a
    b = {**a, "bg": [120, 100, 60], "p": 95}; y = fix(b)
    assert y["pos"] == "10년 최저 아래" and y["bn"] == ["쌌던 10%", "10년 최저", "역대 최저"] and fix({**b, "bg": [120, 100, 100]})["bandNote"].endswith("역대 최저와 같음") and fix({**b, "p": 110})["pos"] == "쌌던 10% 구간"
    y = fix({**a, "eb": 130, "p": 125, "ebName": "성장 반영선"})
    assert y["adj"] and y["pos"] == "성장 반영선 아래" and fix({**a, "p": 300})["pos"] is None and fix({**a, "eb": 90, "p": 105})["pos"] is None
    assert fix({**a, "mode": "dcf", "bn": ["", "a", "b"]})["bn"][0] == "지금까지 속도" and fix({**a, "cyc": "판정 대기"})["cycNo"] == "판정 대기"
    assert fix({**a, "sg": [200, None, None], "es": None})["es"] == 200
    assert "__DATA__" not in render({"title": "<b>", "rows": [a]})
    h = render({"title": "x", "rows": [a, {"n": "팔란<", "p": 212.92, "unit": "달러", "nobuy": {"need": [49.2, 55.7], "now": 87.1, "y3": 32.9}}]})
    assert "해마다 49~56%" in h and "팔란&lt;" in h and "212.92달러" in h and h.count("매수선 없음") == 1
    print("tests pass")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) != 3:
        raise SystemExit(__doc__)
    else:
        pathlib.Path(sys.argv[2]).write_text(render(json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))), encoding="utf-8")
        print(sys.argv[2])
