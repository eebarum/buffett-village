"""고친 뒤 다른 카드가 망가지지 않았는지 한 번에 본다. python3 test.py        → tests/golden.json과 견줌
python3 test.py --save → 지금 결과를 기준으로 저장 (사람이 눈으로 확인한 뒤에만)"""
import sys,re,json,contextlib,io,time,os
GD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tests')
save='--save' in sys.argv; sys.argv=['x']+[a for a in sys.argv[1:] if a!='--save']
with contextlib.redirect_stdout(io.StringIO()): import etf as A
G=json.load(open(GD+'/golden.json')) if not save else {}
C=open(GD+'/list.txt').read().split()
def look(c):
    n,k,note,why,B=(A.build(c) if c in A.KR else A.usbuild(c)); t=re.sub('<[^>]+>',' ',B); bd=re.search(r'class="bd.*?>(.*?)<',B).group(1)
    m=re.search(r'\((?:PBR|PER)\)\s+([\d.]+)배|배당으로 주나\s+([\d.]+)%|1%p에 약 ([\d.]+)%|([\d.]+)%p (?:덜|더) (?:벌|줍)',t); num=next((float(x) for x in (m.groups() if m else []) if x),None)
    bal=B.count('<div')-B.count('</div>'); junk=[w for w in('nan','None','inf%','Traceback') if re.search(r'(?<![A-Za-z])'+re.escape(w)+r'(?![A-Za-z])',t)]
    return dict(name=n,kind=k,badge=bd,num=num,cards=B.count('class="cd"'),bal=bal,junk=junk)
out={}; bad=[]
for c in C:
    t0=time.time()
    try: r=look(c)
    except Exception as e: r=dict(error=f'{type(e).__name__}: {e}')
    out[c]=r; g=G.get(c)
    if save: continue
    f=[]
    if 'error' in r: f.append(r['error'])
    elif g:
        for k in('kind','badge','cards'):
            if r[k]!=g[k]: f.append(f'{k}: {g[k]} → {r[k]}')
        if (g['num'] is None)!=(r['num'] is None) or (g['num'] and abs(r['num']/g['num']-1)>.05): f.append(f"숫자: {g['num']} → {r['num']}")
        if r['bal'] or r['junk']: f.append(f"모양 깨짐 {r['bal']} {r['junk']}")
    if f: bad.append((c,r.get('name'),f))
if save: json.dump(out,open(GD+'/golden.json','w'),ensure_ascii=False,indent=0); print('기준 저장',len(out))
else:
    print(f'{len(C)-len(bad)}/{len(C)} 통과')
    for b in bad: print(' 다름',b)
