#!/usr/bin/env python3
"""사이클 칸 계산기. references/cycles.md '칸 정하는 법'을 그대로 옮긴 것이다. 자료를 내려받지 않고 계산만 한다.
같은 숫자를 넣으면 언제나 같은 칸이 나오게 하려고 만든다. 손으로 따지지 않는다.

  python3 cycle_stage.py series.json [--yoy | --points | --rate] [--invert] [--side 0.01] [--out stage.json]
  python3 cycle_stage.py --self-test

series.json  [["2016-12", 103.9], ["2017-01", 106.8], ...]  달(YYYY-MM)이나 분기(YYYY-Qn), 오래된 것부터. {"rows": [...]}도 된다.
--yoy        표에 '전년비'라고 적힌 숫자. 전년 같은 때와 견준다. 없으면 바로 앞 달(분기)과 견준다.
--points     값이 금리 차이·마진·지수처럼 그 자체가 %나 0 근처를 오가는 숫자. 몇 % 변했나가 아니라 얼마(포인트) 변했나로 본다.
--rate       값이 이미 전년비 증가율(%)로 발표되는 숫자(갱신 요율 등). 그 값을 그대로 변화로 쓴다. 전월비 %만 있는 숫자는 100에서 시작해 곱해 나간 지수로 만들어 옵션 없이 넣는다.
--invert     낮을수록 좋은 숫자(신용 금리 차이 등). 뒤집어서 본다.
--side       옆걸음 폭을 손으로 정할 때만. 주지 않으면 그 숫자의 평소 흔들림에서 계산한다(아래). 산업마다 폭을 따로 정해 두지 않는다.

옆걸음 폭: "움직인 것처럼 보여도 평소 흔들림 안"이면 옆걸음이다. 폭을 산업마다 사람이 정하지 않는다.
  지난달(지난 분기) 대비·포인트 방식: 넣은 기록에서 잰다. 한 번 변화의 흔들림 크기 s(가운데값에서 벗어난 정도의 가운데값 × 1.4826.
    한두 번 튄 달에 끌려가지 않는다)를 재고, 판정에 쓰는 것이 변화의 석 번 평균이므로 그 평균의 표준오차 s ÷ √3 의 절반을 폭으로 쓴다.
    0.5 는 시험으로 정했다(2026-12-30). 원자재·철강·화학 등 29개 가격의 지난 12년 전환 152번에서 배수를 0.001~1.0 으로 바꿔 봤다.
    폭을 넓힐수록 한 달 만의 번복과 지연이 늘고(1.0: 번복 120번·평균 4.7달), 좁힐수록 줄지만(0.15: 21번·3.7달) 거의 안 움직이는 숫자에
    옛 칸이 남는다(석 달째 조금씩 내리는 종이값이 "오르막"). 0.5 는 손으로 정했던 1%와 성적이 같고(번복 61번·3.9달, 1%는 54번·3.8달)
    제자리인 숫자를 제자리로 읽는다. 한 달 흔들림의 29%쯤이다. 금 1.0%, 유가 2.6%, 가스 3.3%, 달러 0.3%가 나온다.
    변화 기록이 12개가 안 되면 잴 수 없어 기본값 0.01 을 쓰고 notes 에 밝힌다(--points 는 이때 --side 가 있어야 한다).
  전년비(--yoy)·증가율(--rate): 0.03. 물가만큼(3%)은 실제로는 변한 것이 없다고 본다.

규칙(cycles.md 2~4번):
  변화의 최근 3번 평균이 오르는 중이고 폭이 커지거나 그대로면 오르막, 줄면 정상 근처.
  내리는 중이고 폭이 커지거나 그대로면 내리막, 줄면 골짜기 근처. 평균이 옆걸음 폭 안이면 세지 않는다.
  폭이 앞 때의 95% 이상이면 '그대로'로 친다.
  같은 판정이 두 번 이어지면 그 칸으로 간다(옆걸음은 건너뛴다). 예전 칸이 어디였는지는 보지 않는다.
  옆걸음이 3번 넘게 이어진 뒤 처음 나온 판정은 한 번만으로 받는다(옛 칸이 몇 달씩 남아 있지 않게).
  이름 다듬기: 최고보다 30% 넘게 낮으면 '정상 근처' 대신 '오르막(주춤)'. 옆걸음이 3번 넘게 이어지고 값이 5년 범위의 위 3분의 1에 있으면 '정상 근처(높은 데서 옆걸음)'.
               그 사이에서 오르막인데 옆걸음이 3번 넘게 이어지면 '오르막(주춤)'.
               옆걸음이 3번 넘게 이어지고 값이 5년 범위의 아래 3분의 1에 있거나 최고보다 30% 넘게 낮으면 '골짜기 근처(낮은 데서 옆걸음)'.
결과: stage(카드의 cycle.stage에 넣는 네 칸 가운데 하나), label(다듬은 이름), yoy(1년 전 대비 %), 5년 최고·최저 대비 위치, 최근 판정.
"""
import argparse, json, statistics as st, sys

ORDER = ["골짜기 근처", "오르막", "정상 근처", "내리막"]
LOW_THIRD, FAR_BELOW, SIDE_RUN = 1 / 3, .30, 3
SAME = .05  # 폭이 앞 때의 95% 이상이면 '그대로'로 본다
Z = 0.5          # 옆걸음 폭 = 석 번 평균의 표준오차 × Z. 근거는 맨 위 설명
MIN_NOISE = 12   # 흔들림을 재려면 있어야 하는 변화 기록 수(1년치)


def robust_sigma(xs):
    """한두 번 튄 값에 끌려가지 않는 흔들림 크기(MAD × 1.4826). 0이면 보통 표준편차로 잰다."""
    m = st.median(xs)
    s = 1.4826 * st.median(abs(x - m) for x in xs)
    return s or (st.pstdev(xs) if len(xs) > 1 else 0)


def auto_side(ser, mode):
    """지난달 대비·포인트 방식의 옆걸음 폭 = 한 번 변화 흔들림 ÷ √3 (석 번 평균의 표준오차). 기록이 모자라면 None."""
    v = [ser[k] for k in sorted(ser)]
    d = [b - a for a, b in zip(v, v[1:])] if mode == "points" else [b / a - 1 for a, b in zip(v, v[1:]) if a]
    if len(d) < MIN_NOISE:
        return None
    s = robust_sigma(d)
    return s / 3 ** .5 * Z if s > 0 else None


def year_ago(k):
    return f"{int(k[:4]) - 1}{k[4:]}"


def verdicts(ser, yoy, side, mode="ratio"):
    """때마다 (3번 평균, 판정). 판정이 None이면 옆걸음이다. mode: ratio(몇 % 변했나) · points(얼마 변했나) · rate(값이 이미 증가율 %)"""
    ks = sorted(ser)
    ch = {}
    for i, k in enumerate(ks):
        if mode == "rate":
            ch[k] = ser[k] / 100
            continue
        p = year_ago(k) if yoy else (ks[i - 1] if i else None)
        if p in ser and (mode == "points" or ser[p]):
            ch[k] = ser[k] - ser[p] if mode == "points" else ser[k] / ser[p] - 1
    cs = sorted(ch)
    avg = {k: st.mean(ch[x] for x in cs[i - 2:i + 1]) for i, k in enumerate(cs) if i >= 2}
    out, prev = [], None
    for k in sorted(avg):
        a = avg[k]
        if abs(a) <= side:
            v = None
        else:
            grow = prev is None or abs(prev) <= side or (prev > 0) != (a > 0) or abs(a) >= abs(prev) * (1 - SAME)
            v = ("오르막" if grow else "정상 근처") if a > 0 else ("내리막" if grow else "골짜기 근처")
        out.append((k, a, v))
        prev = a
    return out


def walk(vs):
    """같은 판정이 두 번 이어지면 그 칸으로 간다. 옆걸음은 세지 않고 건너뛴다. (때, 칸, 이어진 옆걸음 수)
    지금 칸이 어디였는지는 보지 않는다. 예전 칸에 기대면 값이 급히 방향을 바꿀 때 칸이 뒤처지고,
    거의 같은 숫자에도 몇 달 전 작은 차이 때문에 다른 칸이 나온다(2026-12-30 유가로 확인)."""
    cur, prev, flat, out = None, None, 0, []
    for k, a, v in vs:
        if v is None:
            flat += 1
        else:
            if v == prev or flat >= SIDE_RUN:   # 긴 옆걸음을 깨고 나온 첫 판정은 바로 받는다. 옆걸음 전의 옛 칸은 더 믿을 것이 못 된다
                cur = v
            flat = 0
            prev = v
        out.append((k, cur, flat))
    return out


def run(rows, yoy=False, side=None, mode="ratio", invert=False):
    ser = {str(k): float(v) for k, v in rows if v is not None}
    if len(ser) < 5:
        raise SystemExit("기록이 5개도 안 된다. 칸을 정하지 않는다")
    if invert:
        ser = {k: (1 / v if mode == "ratio" else -v) for k, v in ser.items()}
    per = 4 if "Q" in next(iter(ser)) else 12
    side_from = "지정"
    if side is None and (yoy or mode == "rate"):
        side, side_from = .03, "물가만큼(3%)"
    elif side is None:
        side, side_from = auto_side(ser, mode), "평소 흔들림"
        if side is None:
            if mode == "points":
                raise SystemExit("기록이 짧아 옆걸음 폭을 잴 수 없다. --points 는 이때 --side 를 줘야 한다")
            side, side_from = .01, "기본값(기록이 짧아 못 잼)"
    vs = verdicts(ser, yoy, side, mode)
    hist = walk(vs)
    ks = sorted(ser)
    last, now = ks[-1], ser[ks[-1]]
    win = [ser[k] for k in ks[-per * 5:]]
    hi, lo = max(win), min(win)
    stage, flat = hist[-1][1], hist[-1][2]
    rng = (now - lo) / (hi - lo) if hi > lo else .5
    label = stage
    pct = mode == "ratio"   # 최고·최저 대비 %는 값이 가격일 때만 뜻이 있다
    far = pct and now / hi - 1 < -FAR_BELOW
    if stage and flat >= SIDE_RUN and (rng <= LOW_THIRD or far):
        stage, label = "골짜기 근처", "골짜기 근처(낮은 데서 옆걸음)"
    elif stage == "정상 근처" and far:
        stage, label = "오르막", "오르막(주춤)"
    elif stage and flat >= SIDE_RUN and rng >= 1 - LOW_THIRD:
        stage, label = "정상 근처", "정상 근처(높은 데서 옆걸음)"
    elif stage == "오르막" and flat >= SIDE_RUN:
        label = "오르막(주춤)"
    notes = []
    if len(ser) < per * 2:
        label = (label or "") + " (임시)"
        notes.append(f"기록이 {len(ser)}개라 2년이 안 된다. 칸은 임시다")
    elif len(ser) < per * 10:
        notes.append(f"기록이 {ks[0]}부터라 10년이 안 된다")
    if stage is None:
        notes.append("한 번도 옆걸음 폭을 벗어나지 않아 칸을 정하지 못했다")
    if side_from.startswith("기본값"):
        notes.append("변화 기록이 12개가 안 돼 옆걸음 폭을 기본값으로 썼다")
    ya = year_ago(last)
    sg = -1 if invert and not pct else 1
    raw = (1 / now if invert else now) if pct else sg * now
    k100 = 1 if mode == "points" else 100
    if mode == "rate":
        yo = raw
    elif ya in ser and (ser[ya] or not pct):
        yo = round(((1 / now) / (1 / ser[ya]) - 1 if invert else now / ser[ya] - 1) * 100, 1) if pct else round(sg * (now - ser[ya]), 3)
    else:
        yo = None
    return {"asof": last, "value": raw, "stage": stage, "label": label, "yoy": yo, "unit": "%" if pct else ("%p" if mode == "rate" else "포인트"), "inverted": invert,
            "vs_high": round((now / hi - 1) * 100, 1) if pct else round(now - hi, 3), "vs_low": round((now / lo - 1) * 100, 1) if pct else round(now - lo, 3), "range_pos": round(rng, 2), "window_years": min(5, len(ser) // per),
            "avg3": round(vs[-1][1] * k100, 3) if vs else None, "side": round(side, 5), "side_from": side_from, "sideways_run": flat, "method": {"points": "앞 때와 차이(포인트)", "rate": "값이 이미 증가율"}.get(mode, "전년비" if yoy else "앞 때와 비교"),
            "recent": [[k, s, round(a * k100, 3), v or "옆걸음"] for (k, a, v), (_, s, _f) in list(zip(vs, hist))[-6:]], "notes": notes}


def self_test():
    def mk(vals):
        return [[f"{2015 + i // 12}-{i % 12 + 1:02d}", v] for i, v in enumerate(vals)]
    up = [100 * 1.03 ** i for i in range(40)]
    r = run(mk(up)); assert r["stage"] == "오르막", r
    v = up[-1]; seq = list(up)
    for j in range(1, 7):
        v *= 1 + .03 * .6 ** j if .03 * .6 ** j > .012 else 1.012; seq.append(v)
    r = run(mk(seq)); assert r["stage"] in ("정상 근처", "오르막"), r
    vv = up[:30] + [up[29] * .96 ** j for j in range(1, 5)] + [up[29] * .96 ** 4 * 1.05 ** j for j in range(1, 6)]   # 내리다 급히 오르면 뒤처지지 않고 오르막
    r = run(mk(vv)); assert r["stage"] == "오르막", r
    r2 = run(mk([x * 1.0007 for x in vv])); assert r2["stage"] == r["stage"]
    down = seq + [seq[-1] * .95 ** j for j in range(1, 12)]
    r = run(mk(down)); assert r["stage"] == "내리막", r
    flat = down + [down[-1]] * 8
    r = run(mk(flat)); assert r["label"] == "골짜기 근처(낮은 데서 옆걸음)" and r["stage"] == "골짜기 근처", r
    a, b = run(mk(flat)), run(mk(flat)); assert a == b
    r = run(mk([100, 101, 102, 103, 104, 106])); assert "임시" in r["label"], r
    y = run(mk([100 + i for i in range(40)]), yoy=True); assert y["method"] == "전년비" and y["yoy"] is not None
    import random
    rnd = random.Random(7); w = [100.0]
    for i in range(120):
        w.append(w[-1] * (1 + rnd.gauss(0, .04)))
    r = run(mk(w)); assert r["side_from"] == "평소 흔들림" and abs(r["side"] / (robust_sigma([b / a - 1 for a, b in zip(w, w[1:])]) / 3 ** .5 * Z) - 1) < 1e-2, r
    r5 = run(mk([x * 5 for x in w])); assert r5["stage"] == r["stage"] and abs(r5["side"] - r["side"]) < 1e-9   # 단위를 바꿔도 같다
    ry = run(mk(w), yoy=True); assert ry["side"] == .03 and ry["side_from"].startswith("물가"), ry
    sp = mk([3.0 + .02 * i for i in range(30)]); r = run(sp, mode="points", side=.01); assert r["stage"] == "오르막" and r["unit"] == "포인트", r
    r = run(sp, mode="points", side=.01, invert=True); assert r["stage"] == "내리막" and abs(r["value"] - sp[-1][1]) < 1e-9, r
    rt = mk([5, 5, 4, 3, 2, 1, .5, -1, -3, -6, -9, -12, -16]); r = run(rt, mode="rate"); assert r["stage"] == "내리막" and r["yoy"] == -16, r
    rz = mk([.4, .5, .6, .4, .5, .3, .5, .4, .5, .6, .4, .5]); r = run(rz, mode="rate", side=.005); assert r["sideways_run"] >= 3, r
    print("tests pass")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("series", nargs="?"); ap.add_argument("--yoy", action="store_true"); ap.add_argument("--side", type=float)
    ap.add_argument("--points", action="store_true"); ap.add_argument("--rate", action="store_true"); ap.add_argument("--invert", action="store_true")
    ap.add_argument("--out"); ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test(); sys.exit()
    if not a.series:
        ap.error("series.json이 필요하다")
    d = json.load(open(a.series, encoding="utf-8"))
    res = run(d["rows"] if isinstance(d, dict) else d, a.yoy, a.side, "points" if a.points else "rate" if a.rate else "ratio", a.invert)
    if a.out:
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
