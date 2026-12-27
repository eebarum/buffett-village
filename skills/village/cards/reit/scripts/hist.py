#!/usr/bin/env python3
"""리츠의 지난 사업보고서를 모두 읽어, 달마다 '건물 값으로 본 순자산보다 주가가 몇 % 쌌나'를 만든다.
그 달에 이미 나와 있던 보고서만 쓴다(미리 보기 없음)."""
import sys,json,re,os,statistics as st
import rd as reit
from rd import H,dart
def series(code,a=None,b=None):
    a=a or reit.A0; b=b or reit.END
    L,raw=(reit.od.search(code,a,b) if reit.od.KEY and reit.od.cc(code) else dart.search(code,a,b)); R=[]
    labs=[]
    for lab,rcp in L:
        m=re.search(r'사업보고서 \((\d{4}\.\d{2})\)',lab)
        if m and '첨부' not in lab: labs.append((m.group(1),rcp,'정정' in lab))
    seen={}
    for per,rcp,fix in sorted(labs,key=lambda x:x[1]):   # 같은 결산의 정정본은 나온 날부터 쓴다
        try: o=reit.read(code,a,b,label=f'({per})') if not fix else None
        except (IOError,OSError) as e: R.append(dict(per=per,filed=rcp[:8],skip=1,err=1)); continue   # 받지 못한 것은 못 읽은 것과 구별한다
        except Exception as e: o=None
        if not o or not o.get('nav') or not o.get('sh'): R.append(dict(per=per,filed=rcp[:8],skip=1,model=(o or {}).get('model'))); continue
        R.append(dict(per=per,filed=rcp[:8],navps=o['nav']/(o['sh']+o['psh']),model=o['model'],flags=o['flags'],fvd=o['fvdates']))
    return R
def monthly(code,R):
    ch=H.chart(code); M=ch['M'] if ch else {}; out=[]
    ok=[r for r in R if r.get('navps')]
    for ym in sorted(M):
        use=[r for r in ok if r['filed'][:6]<ym.replace('-','')]   # 그 달 전에 나온 보고서
        if not use: continue
        nv=use[-1]['navps']; out.append([ym,round(1-M[ym]/nv,4)])
    return out
