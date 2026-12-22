#!/usr/bin/env python3
"""주당 주주이익 역DCF. 가상/공시입력 검산용; 데이터를 자동 다운로드하지 않습니다."""
from __future__ import annotations
import argparse, json

RATES = (0.10, 0.12, 0.14)
GROWTH_SCENARIOS = (0, 0.05, 0.10, 0.15)

def pv(c0: float, r: float, g: float, terminal: float = 0.0):
    if c0 <= 0 or r <= terminal or g <= -1 or terminal <= -1:
        raise ValueError("Need C0>0, r>terminal, growth rates>-100%.")
    c = float(c0)
    flows = []
    for t in range(1, 11):
        gt = g if t <= 5 else g + (terminal-g)*(t-5)/5
        c *= (1 + gt)
        flows.append(c)
    tv = c * (1 + terminal)/(r - terminal)
    explicit = sum(v/(1+r)**(i+1) for i, v in enumerate(flows))
    terminal_pv = tv/(1+r)**10
    return {"price": explicit + terminal_pv, "explicit_pv": explicit,
            "terminal_pv": terminal_pv,
            "terminal_share": terminal_pv/(explicit+terminal_pv),
            "c10": c, "cagr_10yr": (c/c0)**.1 - 1}

def reverse_growth(c0, market_price, r, terminal=0, lo=-.5, hi=1.0):
    if market_price <= 0: raise ValueError("Market price must be positive.")
    min_v, max_v = pv(c0, r, lo, terminal)["price"], pv(c0, r, hi, terminal)["price"]
    if market_price < min_v: return {"status": "below range", "price_lower_bound": min_v}
    if market_price > max_v: return {"status": "above range", "price_upper_bound": max_v}
    for _ in range(110):
        mid=(lo+hi)/2
        if pv(c0,r,mid,terminal)["price"] < market_price:lo=mid
        else:hi=mid
    g=(lo+hi)/2
    return {"status":"ok", "growth_first_5yr":g, "check":pv(c0,r,g,terminal)}

def analyze(c0, market_price, terminal=0, rates=RATES):
    out={"C0":c0, "market_price":market_price, "terminal_growth":terminal,
         "reverse_growth":{}, "price_scenarios":{}}
    for r in rates:
        key = f"{r:.1%}"
        out["reverse_growth"][key] = reverse_growth(c0,market_price,r,terminal)
    for g in GROWTH_SCENARIOS:
        out["price_scenarios"][f"{g:.0%}"]={f"{r:.1%}":pv(c0,r,g,terminal) for r in rates}
    return out

def self_test():
    for r in RATES:
        assert abs(pv(1,r,0,0)["price"]-1/r)<1e-9
        for g in (-.1,0,.08,.15):
            price = pv(2,r,g,0)["price"]
            result = reverse_growth(2,price,r,0)
            assert result["status"]=="ok"
            assert abs(result["growth_first_5yr"]-g)<1e-8
    return "tests pass"

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--c0",type=float)
    ap.add_argument("--price",type=float)
    ap.add_argument("--terminal",type=float,default=0.0)
    ap.add_argument("--r",type=float,default=0.12,help="요구수익률 (예: 0.12)")
    ap.add_argument("--self-test",action="store_true")
    args=ap.parse_args()
    if args.self_test: print(self_test())
    else:
        if args.c0 is None or args.price is None:ap.error("--c0 and --price required")
        print(json.dumps(analyze(args.c0,args.price,args.terminal,
                         (args.r-0.02,args.r,args.r+0.02)),
                         ensure_ascii=False,indent=2))
