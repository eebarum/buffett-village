"""리츠 배당수익률과 국고채 10년 금리의 차이. 배당은 사업보고서 '주요배당지표'의 주당 현금배당금(보통주)을 기수마다 모아 지난 12달치를 더한다. 금리는 한국은행 달 평균."""
import sys,re,json,os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','..','etf','scripts'))
import rd as reit
from rd import H
def periods(code):
    L,_=(reit.od.search(code,'','') if reit.od.KEY and reit.od.cc(code) else reit.dart.search(code,reit.A0,reit.END)); P={}
    labs=sorted({re.search(r'\((\d{4}\.\d{2})\)',l).group(1) for l,_r in L if '사업보고서' in l and re.search(r'\((\d{4}\.\d{2})\)',l)})
    ym=lambda p:int(p[:4])*12+int(p[5:]); gaps=sorted(ym(b)-ym(a) for a,b in zip(labs,labs[1:])); step=gaps[len(gaps)//2] if gaps else None
    for per in labs:
        try: T=reit.report(code,reit.A0,reit.END,label=f'({per})')
        except Exception: continue
        m=re.search(r'주당 ?현금배당금 ?\(원\) \| 보통주식? \|((?: [\d,\-]+ \|){1,3})',(T or {}).get('div') or '')
        if not m: continue
        v=[None if x=='-' else int(x.replace(',','')) for x in re.findall(r'[\d,]+|-',m.group(1))]
        for k,x in enumerate(v):   # 당기·전기·전전기: 앞 보고서가 빠졌을 때 메운다
            if x is None or not step: continue
            y=ym(per)-k*step; p2=f'{(y-1)//12}.{(y-1)%12+1:02d}'
            if k==0 or p2 not in P: P[p2]=x
    return P,step
def ttm(P,step,ymn):   # ymn 달까지 끝난 기수들의 지난 12달 배당. 빠진 기수가 있으면 None
    if not step: return None
    ym=lambda p:int(p[:4])*12+int(p[5:]); ends=sorted(ym(p) for p in P if ym(p)<=ymn)
    if not ends: return None
    need=[ends[-1]-i*step for i in range(12//step)]; 
    if ymn-ends[-1]>step+3: return None
    inv={ym(p):v for p,v in P.items()}
    return sum(inv[x] for x in need) if all(x in inv for x in need) else None
def series(code):
    import ecos
    P,step=periods(code); ch=H.chart(code); M=ch['M'] if ch else {}
    try: K=dict(ecos.get('721Y001',['5050000'],reit.A0[:6],reit.END[:6]))
    except Exception: K={}
    out=[]
    for m in sorted(M):
        y=int(m[:4])*12+int(m[5:7]); d=ttm(P,step,y-3)   # 결산 뒤 석 달쯤 지나야 배당이 알려진다
        k_=K.get(m) or (sorted(K.items())[-1][1] if K and m>sorted(K)[-1] else None)
        if d and k_: out.append([m,round(d/M[m]*100,2),k_,d])
    return dict(code=code,step=step,P=P,mo=out,ktb=sorted(K.items())[-1] if K else None)
