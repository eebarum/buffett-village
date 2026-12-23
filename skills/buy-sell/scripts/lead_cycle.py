#!/usr/bin/env python3
"""역DCF 회사에 붙일 보조 사이클의 순서를 정한다. 맨 앞이 '영향이 가장 큰 것'이다.
Orders the added cycles of a reverse-DCF company. The first one matters most.

  python3 lead_cycle.py input.json
  python3 lead_cycle.py --self-test

input.json
{"profit": {"2015":1540.7, "2016":1696.5, ...},                      영업이익(금융사가 아닌 회사), 11년이면 가장 좋다
 "cycles": [{"name":"내수 (중국)", "effect":"좋음", "share":0.42,     effect: 그 사이클이 오르막일 때 이 회사에, share: 걸린 매출이나 비용 ÷ 매출
             "growth":{"2016":10.4, ...}}, ...]}                      growth: 대표 숫자의 해마다 증가율(%)

회사 영업이익 증가율이 전년보다 빨라졌는지 느려졌는지를 사이클과 견줘, 같은 쪽으로 움직인 해를 센다.
한 해 차이는 우연일 수 있으므로 1등과 한 해 안쪽이면 걸린 몫(share)이 큰 쪽을 앞에 둔다.
맨 앞의 것이 절반도 못 맞으면 clear=false: '뚜렷하게 같이 움직인 것 없음'이라고 적는다.
해가 열 개도 안 되므로 참고일 뿐 원인을 증명하지 않는다.
"""
import json
import sys


def order(d):
    p = {int(y): v for y, v in d["profit"].items() if v is not None}
    g = {y: p[y] / p[y - 1] - 1 for y in p if y - 1 in p and p[y - 1] > 0}
    out = []
    if not 1 <= len(d["cycles"]) <= 3:
        raise SystemExit("보조 사이클은 1~3개다")
    for c in d["cycles"]:
        if c["effect"] not in ("좋음", "나쁨", "Good", "Bad"):
            raise SystemExit(f'{c["name"]}: effect는 좋음이나 나쁨이다')
        good = c["effect"] in ("좋음", "Good")
        k = {int(y): v for y, v in c["growth"].items() if v is not None}
        ys = [y for y in sorted(g) if y - 1 in g and y in k and y - 1 in k and k[y] != k[y - 1]]
        hit = [y for y in ys if (g[y] > g[y - 1]) == ((k[y] > k[y - 1]) == good)]
        out.append({"name": c["name"], "share": c["share"], "hits": len(hit), "years": len(ys), "matched": hit})
    if any(x["years"] < 5 for x in out):
        return {"order": sorted(out, key=lambda x: -x["share"]), "clear": False, "note": "견줄 해가 5년이 안 돼 걸린 몫으로만 정했다"}
    rate = lambda x: x["hits"] / x["years"]
    top = max(out, key=rate)
    near = [x for x in out if rate(top) - rate(x) <= 1 / top["years"] + 1e-9]
    lead = max(near, key=lambda x: (x["share"], rate(x)))
    rest = sorted((x for x in out if x is not lead), key=lambda x: (-rate(x), -x["share"]))
    return {"order": [lead] + rest, "clear": rate(lead) > .5}


def self_test():
    P = {str(y): v for y, v in zip(range(2015, 2023), (100, 110, 115, 130, 135, 160, 165, 200))}   # 증가율이 해마다 번갈아 빨라졌다 느려진다
    up = {str(y): v for y, v in zip(range(2016, 2023), (5, 1, 5, 1, 5, 1, 5))}
    c = lambda n, e, s, g: {"name": n, "effect": e, "share": s, "growth": g}
    flip = {y: -v for y, v in up.items()}
    r = order({"profit": P, "cycles": [c("반대", "좋음", .9, flip), c("같이", "좋음", .1, up)]})
    assert r["order"][0]["name"] == "같이" and r["order"][0]["hits"] == 6 and r["clear"]
    r = order({"profit": P, "cycles": [c("작은 몫", "좋음", .1, up), c("비용", "나쁨", .3, flip)]})
    assert r["order"][0]["name"] == "비용"                      # 똑같이 맞으면 걸린 몫이 큰 쪽, 나쁨은 뒤집어 센다
    assert not order({"profit": P, "cycles": [c("반대", "좋음", .9, flip)]})["clear"]
    assert not order({"profit": {"2020": 1, "2021": 2}, "cycles": [c("짧음", "좋음", .5, up)]})["clear"]
    print("tests pass")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) == 2:
        print(json.dumps(order(json.load(open(sys.argv[1], encoding="utf-8"))), ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)
