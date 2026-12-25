#!/usr/bin/env python3
"""담은 종목을 묶어 ETF의 PBR 띠를 어림한다. python3 basket.py ETF코드 [작업폴더]
명단 와이즈리포트 · 장부 전자공시 화면(키 없음) · 주가 Yahoo · 대조 네이버. 회사별로 손대지 않는다."""
import sys,re,json,html,os,time,glob,urllib.parse,datetime as d
from concurrent.futures import ThreadPoolExecutor
import dart
ETF=sys.argv[1]; W=sys.argv[2] if len(sys.argv)>2 else f'b_{ETF}'; os.makedirs(W,exist_ok=True)
C=os.environ.get('CACHE','cache'); os.makedirs(C,exist_ok=True)   # 회사별 자료는 ETF끼리 함께 쓴다
COVER=float(os.environ.get('COVER','1'))   # 기본은 전부. 줄이면 PBR이 낮은 작은 종목이 빠져 값이 틀어진다(방산 2.96→3.30배)
def keep(name,days,make):
    f=f'{C}/{name}.json'
    if os.path.exists(f) and time.time()-os.path.getmtime(f)<days*86400: return json.load(open(f))
    v=make()
    if v: json.dump(v,open(f,'w'),ensure_ascii=False)
    return v
sq=lambda s:re.sub(r'\s+','',s)
def js(u): 
    for _ in range(3):
        try: return json.loads(dart.get(u,None,1,True))
        except Exception: time.sleep(1.5)
def holdings():
    t=dart.get(f'https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={ETF}')
    g=json.loads(re.search(r'var CU_data\s*=\s*(\{.*?\});',t,re.S).group(1))['grid_data']; o=[];miss=[]
    for x in g:
        n=x['STK_NM_KOR']
        if '현금' in n or not x['AGMT_STK_CNT']: continue
        c=keep('code_'+re.sub(r'\W','',n),365,lambda:[i for i in (js('https://ac.stock.naver.com/ac?target=stock&q='+urllib.parse.quote(n)) or {}).get('items',[]) if sq(i['name'])==sq(n) and re.fullmatch(r'\w{6}',i['code'])]) or []
        if c: o.append(dict(code=c[0]['code'],name=n,n=x['AGMT_STK_CNT'],mk=c[0].get('typeCode',''),w=x['ETF_WEIGHT']))
        else: miss.append((n,x['ETF_WEIGHT']))
    if COVER<1 and all(h['w'] for h in o):
        o.sort(key=lambda h:-h['w']); t=sum(h['w'] for h in o)+sum(m[1] or 0 for m in miss); k=0
        for i,h in enumerate(o):
            k+=h['w']
            if k>=COVER*t: o=o[:i+1]; break
    return o,miss,g[0]['TRD_DT']
def reports(code,kind,a):
    return keep(f'list_{code}_{kind}_{a}',7,lambda:_reports(code,kind,a)) or {}
def _reports(code,kind,a):
    def f():
        x=dart.get('https://dart.fss.or.kr/corp/searchExistAll.ax',dict(textCrpNm=code),2,True).strip(); return x if re.fullmatch(r'\d{8}',x) else None
    cik=keep(f'cik_{code}',3650,f)
    if not cik: return {}
    q=dict(currentPage=1,maxResults=15,maxLinks=10,sort='date',series='desc',textCrpCik=cik,option='corp',textCrpNm=code,lateKeyword='',keyword='',reportNamePopYn='',textkeyword='',businessCode='all',autoSearch='N',startDate=a,endDate=d.date.today().strftime('%Y%m%d'),finalReport='recent',corporationType='all',closingAccountsMonth='all',publicType=kind)
    for _ in range(3):
        r=dart.get('https://dart.fss.or.kr/dsab007/detailSearch.ax',q); o={}
        if 'rcpNo=' in r: break
        time.sleep(2)
    for n,t in re.findall(r'rcpNo=(\d{14})"[^>]*>(.*?)</a>',r,re.S):
        m=re.search(r'\((\d{4})\.(\d\d)\)',re.sub('<[^>]+>','',t))
        if m: o.setdefault(m.group(1)+m.group(2),n)
    return o
def pull(a):
    code,tag,rcp,fin=a; need=[k for k in(['fs','sh'] if fin else ['sh']) if not os.path.exists(f'{C}/{code}_{tag}_{k}.txt')]
    if not need: return
    ns=dart.nodes(rcp)
    if not any('요약재무' in n['text'] for n in ns):   # 첨부만 정정된 보고서 → 본문 보고서로
        m=dart.get(f'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcp}')
        for r2 in dict.fromkeys(re.findall(r'value="rcpNo=(\d{14})"',m)):
            ns=dart.nodes(r2)
            if any('요약재무' in n['text'] for n in ns): break
    for n in ns:
        k='sh' if '주식의 총수' in n['text'] else 'fs' if '요약재무' in n['text'] else None
        if k in need: open(f'{C}/{code}_{tag}_{k}.txt','w').write(dart.view(n)); need.remove(k)
    if ns:
        for k in need: open(f'{C}/{code}_{tag}_{k}.txt','w').write('')   # 이 보고서에는 없는 칸. 다시 찾지 않는다
isn=lambda s:bool(re.fullmatch(r'[\(△▲\-]?\s*[\d,]+(\.\d+)?\s*\)?(\(?원\)?)?',s)) or s in('-','–')
def num(s): 
    s=s.replace(' ','').replace('원','')
    return 0. if s in('-','–') else (-1 if s[0] in '(△▲-' else 1)*float(re.sub(r'[^\d.]','',s))
cells=lambda f:[re.sub(r'\s+',' ',x).strip() for x in open(f).read().split('|')]
def equity(f):
    c=cells(f); m=re.search(r'단위\s*[:：]?\s*(백만원|천원|억원|원)',' '.join(c)); u={'백만원':1e6,'천원':1e3,'억원':1e8,'원':1}[m.group(1)] if m else (1 if re.search(r'\d{1,3}(,\d{3}){3,}',' '.join(c)) else 1e6)
    def row(p,a=0,z=None,bad=r'비지배|법인세|주당|포괄|외부주주'):
        for i in range(a,min(z or len(c),len(c))):
            t=sq(c[i])
            if re.search(p,t) and not re.search(bad,t):
                v=[]
                for x in c[i+1:i+4]:
                    if isn(x): v.append(num(x)*u)
                    else: break
                if v: return i,v
    tot=row(r'자본총계|자본총액|총자본$|^자본계$'); inc=row(r'^\W*(\d+\.)?(매출액|영업수익|매출|수익)',tot[0] if tot else 0); z=inc[0] if inc else None; par=row(r'지배(기업|회사|주주)?.{0,10}(지분|소유|귀속|자본)',0,z)
    if tot is None and par is None: return None
    if par and tot and (par[1][0]>1.6*tot[1][0] or par[1][0]<=0<tot[1][0]): par=None
    if not par:   # 지배 지분 줄이 없으면 총계에서 비지배지분을 뺀다
        nc=row(r'비지배지분|비지배주주지분|외부주주지분',0,z,bad='순|포괄')
        if nc and tot and len(nc[1])==len(tot[1]): return [a-b for a,b in zip(tot[1],nc[1])]
        return tot[1]
    return par[1]
def capital(f):
    """요약재무의 자본금 줄 [이번 분기, 작년 말, ...]. 분기보고서는 주식 수를 안 적는 때가 많아 증자를 이 비율로 안다."""
    c=cells(f)
    for i,x in enumerate(c):
        if re.fullmatch(r'[\Wㆍ]*([ⅠI1]\.?)?(보통주)?자본금',sq(x)):
            v=[]
            for y in c[i+1:i+4]:
                if isn(y): v.append(num(y))
                else: break
            if len(v)>1 and min(v[:2])>0: return v
def clean(B,anchor,log):
    """가장 최근 값(네이버 주당 순자산이 있으면 그것)에서 시작해 거꾸로 가며 이어진 해와 5배 넘게 튀는 값을 찾는다.
    1천·1백만 배로 딱 어긋나면 단위를 고치고, 아니면 뺀다."""
    o={}; t=anchor
    for k in sorted(B,reverse=True):
        v=B[k]
        if t and not .2<=v/t<=5:
            f=next((f for f in(1e3,1e6,1e8,1e-3,1e-6,1e-8) if 1/3<=v*f/t<=3),None)
            if f is None: log.append(f'{k[:4]}년 {int(k[4:])}월 값 뺌'); continue
            v*=f; log.append(f'{k[:4]}년 {int(k[4:])}월 단위 고침')
        o[k]=t=v
    return o
def shares(f):
    c=cells(f); u=1000 if re.search(r'단위\s*[:：]?\s*천\s*주',' '.join(c)) else 1
    for i,x in enumerate(c):
        if '유통주식' in x:
            v=[num(y)*u for y in c[i+1:i+4] if isn(y) and y not in('-','–')]
            if v and max(v)>0: return max(v)
def price(h):
    now=int(time.time())
    for s in(('.KQ','.KS') if 'KOSDAQ' in h['mk'].upper() else ('.KS','.KQ')):
        try:
            r=js(f"https://query1.finance.yahoo.com/v8/finance/chart/{h['code']}{s}?period1={now-86400*3700}&period2={now}&interval=1mo&events=split")['chart']['result'][0]
            p={str(d.datetime.fromtimestamp(a+43200,d.timezone.utc))[:7]:x for a,x in zip(r['timestamp'],r['indicators']['quote'][0]['close']) if x}
            sp=[(str(d.datetime.fromtimestamp(int(a),d.timezone.utc))[:7],x['numerator']/x['denominator']) for a,x in (r.get('events',{}).get('splits') or {}).items()]
            if p: return p,sp
        except Exception: pass
    return {},[]
def main():
    t0=time.time(); H,miss,day=holdings(); jobs=[]; A={}; Y=d.date.today().year
    def lists(h):
        c=h['code']; return c,reports(c,'A001',f'{Y-9}0101'),reports(c,'A003',f'{Y}0901') or reports(c,'A002',f'{Y}0701')
    with ThreadPoolExecutor(4) as ex: L={c:(a,q) for c,a,q in ex.map(lists,H)}
    for h in H:
        a,q=L[h['code']]; ks=sorted(a,reverse=True); h['rep']=len(ks); A[h['code']]=(a,ks)
        for i,k in enumerate(ks):
            if i%3==0 or i==len(ks)-1: jobs.append((h['code'],k,a[k],True))
        if q: k=max(q); jobs.append((h['code'],'Q'+k,q[k],True))
    with ThreadPoolExecutor(4) as ex: list(ex.map(pull,jobs))
    # 주식 수가 3년 사이 2% 넘게 달라진 회사만 그 사이 해를 마저 연다
    PR={}
    with ThreadPoolExecutor(4) as ex:
        for h,x in zip(H,ex.map(price,H)): PR[h['code']]=x
    def adj(c,k,s):
        for a,r in PR[c][1]:
            if k[:4]+'-'+k[4:]<a: s*=r
        return s
    more=[]; same={}
    for h in H:
        c=h['code']; a,ks=A[c]; got=[k for i,k in enumerate(ks) if i%3==0 or i==len(ks)-1]
        for n,o in zip(got,got[1:]):
            x,y=[shares(f'{C}/{c}_{k}_sh.txt') if os.path.exists(f'{C}/{c}_{k}_sh.txt') else None for k in(n,o)]; mid=[k for k in ks if o<k<n]
            if x and y and abs(adj(c,n,x)/adj(c,o,y)-1)<=.02:
                for k in mid: same[c,k]=adj(c,n,x)
            else: more+=[(c,k,a[k],False) for k in mid]
    with ThreadPoolExecutor(4) as ex: list(ex.map(pull,more))
    print(f'받은 보고서 {len(jobs)}+{len(more)}개, {time.time()-t0:.0f}초')
    out=[]
    for h in H:
        c=h['code']; P,sp=PR[c]; B={}; E={}; S={}
        for f in glob.glob(f'{C}/{c}_*_sh.txt'): S[f.split('_')[-2]]=shares(f)
        for f in sorted(glob.glob(f'{C}/{c}_*_fs.txt')):
            k=f.split('_')[-2]; e=equity(f)
            if not e: continue
            if k[0]=='Q': E[k[1:]]=e[0]
            else:
                for j,v in enumerate(e[:3]): E[str(int(k[:4])-j)+k[4:]]=v
        ls=max((k for k in S if S[k] and k[0]!='Q'),default=None)
        for k,v in E.items():
            s=S.get(k) or S.get('Q'+k)
            if not s and ls and k>ls:   # 분기보고서에 주식 수가 없으면 작년 말 주식 수 × 자본금이 는 비율
                s=S[ls]; m=capital(f'{C}/{c}_Q{k}_fs.txt') if os.path.exists(f'{C}/{c}_Q{k}_fs.txt') else None
                g=m[0]/m[1] if m else 1; g=g if .3<=g<=10 else 1; z=1
                for a,x in sp:
                    if ls[:4]+'-'+ls[4:]<a<=k[:4]+'-'+k[4:]: z*=x
                s*=g if abs(g/z-1)<.05 else g*z
            if not S.get(k) and (c,k) in same: s=None; B[k]=v/same[c,k] if v>0 else 0
            if B.get(k)==0: B.pop(k)
            if not s or v<=0: continue
            for a,r in sp:
                if k[:4]+'-'+k[4:]<a: s*=r
            B[k]=v/s
        nv=js(f'https://m.stock.naver.com/api/stock/{c}/integration') or {}; t={x['key']:x['value'] for x in nv.get('totalInfos',[])}
        g=lambda k:float(re.sub(r'[^\d.\-]','',t.get(k,'') or '') or 0) if t.get(k) not in(None,'N/A','-') else None
        h.update(P=P,B=B,nb=g('BPS'),ne=g('EPS'),sp=sp)
        L0=B.get(max(B)) if B else None; h['log']=[]; h['B']=B=clean(B,h['nb'] if h['nb'] and h['nb']>0 else L0,h['log'])
        L=B.get(max(B)) if B else None; h['ok']=bool(L and h['nb'] and abs(L/h['nb']-1)<.05)
        print(f"{h['name'][:12]:<13}{h['w'] or 0:6.2f}% 보고서{h['rep']:>3} 장부{len(B):>3} BPS {L and round(L)} / 네이버 {h['nb']}", '일치' if h['ok'] else '확인필요', sp or '', ' · '.join(h['log']))
    def bps(h,m):
        y,mo=int(m[:4]),int(m[5:]); lim=lambda k:(int(k[:4])*12+int(k[4:]))+(3 if k[4:]=='12' else 2)
        k=[k for k in h['B'] if lim(k)<y*12+mo+(1 if k[4:]!='12' else 0)]
        if not k: return None
        k=max(k); return h['B'][k] if (y*12+mo)-(int(k[:4])*12+int(k[4:]))<=16 else None
    T=max(max(h['P']) for h in H if h['P']); U=[h for h in H if h['P'].get(T) and h['B']]; tot=sum(h['n']*h['P'][T] for h in H if h['P'].get(T)); R=[]
    for m in sorted({m for h in U for m in h['P']}):
        o=[h for h in U if m in h['P'] and bps(h,m)]; cov=sum(h['n']*h['P'][T] for h in o)/tot
        if cov>=float(os.environ.get('COV','.6')): R.append((m,sum(h['n']*h['P'][m] for h in o)/sum(h['n']*bps(h,m) for h in o),round(cov,2)))
    x=R[-1][1]; v=[r[1] for r in R]; lo=min(R,key=lambda r:r[1]); hi=max(R,key=lambda r:r[1]); e=[h for h in U if h['ne'] is not None]
    res=dict(etf=ETF,day=day,n=len(H),miss=miss,ok_weight=round(sum(h['n']*h['P'][T] for h in U if h['ok'])/tot*100,1),months=len(R),start=R[0][0],pbr=round(x,2),pct=round(sum(z<x for z in v)/len(v)*100),low=lo,high=hi,median=round(sorted(v)[len(v)//2],2),near=round(1.1*lo[1],2),dist=round((1.1*lo[1]/x-1)*100),per=round(sum(h['n']*h['P'][T] for h in e)/sum(h['n']*h['ne'] for h in e),1),
        parts=[(h['name'],round(h['n']*h['P'][T]/tot*100,1),round(h['P'][T]/h['nb'],2) if h['nb'] else None) for h in U])
    print('빠진 회사',{m:[h['name'] for h in U if h not in [k for k in U if m in k['P'] and bps(k,m)] and h['n']*h['P'][T]/tot>.04] for m in (R[0][0],lo[0],'2019-12','2020-03','2020-10') if any(r[0]==m for r in R)}); print('70%이상만 최저',min((r for r in R if r[2]>=.7),key=lambda r:r[1]))
    # 묶은 재산이 한 달 사이 1.5배 넘게 움직이면(담은 회사가 같을 때) 어딘가 잘못 읽은 것이다
    eq={m:{h['code']:h['n']*bps(h,m) for h in U if m in h['P'] and bps(h,m)} for m in [z[0] for z in R]}; odd=[]
    for a,b in zip(R,R[1:]):
        k=set(eq[a[0]])&set(eq[b[0]]); g=sum(eq[b[0]][c] for c in k)/sum(eq[a[0]][c] for c in k)
        if not 2/3<=g<=1.5: odd.append(b[0])
    drop=sum(h['n']*h['P'][T] for h in U if any('뺌' in x and x[:4]+'-'+re.search(r'년 (\d+)월',x).group(1).zfill(2)>=min(h['P']) for x in h['log']))/tot*100; why=[]   # 상장 전 장부는 쓰지 않으니 못 읽어도 된다
    err=sum(h['n']*h['P'][T]*abs(h['B'][max(h['B'])]/h['nb']-1) for h in U if h['nb'] and h['nb']>0)/tot*100; none=sum(h['n']*h['P'][T] for h in U if not h['nb'] or h['nb']<=0)/tot*100; mw=sum(m[1] or 0 for m in miss); res['err']=round(err,2)   # 합친 값이 얼마나 틀릴 수 있나(%)
    if res['ok_weight']<80 or err>2 or none>5: why.append(f'네이버와 견준 합계 오차 {err:.1f}%')
    if mw>3: why.append('못 찾은 회사가 있음')
    if drop>=5: why.append('큰 회사의 옛 기록을 못 읽음')
    if odd: why.append('재산이 한 달 새 튐')
    if len(R)<36: why.append('기록이 3년 미만')
    res.update(why=why,odd=odd,fixed={h['name']:h['log'] for h in H if h['log']},status='확인 못 함' if why else '정상')
    res['cover']=round(sum(h['w'] or 0 for h in H)); print(f'모두 {time.time()-t0:.0f}초')
    json.dump(dict(res=res,R=R),open(f'{W}/out.json','w'),ensure_ascii=False); print(json.dumps(res,ensure_ascii=False)); print([(r[0],round(r[1],2)) for r in R if r[0][5:] in('06','12')])
main()
