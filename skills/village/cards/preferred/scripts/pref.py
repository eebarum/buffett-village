"""우선주 카드: 우선주가 보통주보다 얼마나 싼지(괴리율)를 10년 기록에 견준다.
  python3 pref.py 삼성전자우 005385          # 이름이나 코드, 여러 개면 탭 → pref_work/card.html
  python3 pref.py 현대차2우B --out 카드.html --work 작업폴더 --lang en
자료: 가격 Yahoo · 배당과 주식 수 전자공시(DART) 사업보고서 · 시가총액과 거래대금 네이버."""
import sys,re,json,os,subprocess,time,urllib.parse,datetime as dt
def _opt(k,d=None):
    if k in sys.argv: i=sys.argv.index(k); v=sys.argv[i+1]; del sys.argv[i:i+2]; return v
    return d
LANG=_opt('--lang',os.environ.get('PREF_LANG','ko')); OUT=_opt('--out'); WORK=os.path.abspath(_opt('--work',os.environ.get('PREF_WORK','pref_work'))); OUT=os.path.abspath(OUT) if OUT else os.path.join(WORK,'card.html'); ARG=sys.argv[1:]
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); os.makedirs(WORK,exist_ok=True); os.chdir(WORK)
import ui,dart
from ui import cd,kv
ui.LANG=LANG
sh=lambda *a:subprocess.run(['curl','-s','-m','30','-A','Mozilla/5.0',*a],capture_output=True).stdout.decode('utf-8','replace')
def cache(name,days,make):
    if os.path.exists(name) and time.time()-os.path.getmtime(name)<days*86400: return json.load(open(name))
    try: v=make()
    except Exception: v=None
    if v is None: return json.load(open(name)) if os.path.exists(name) else None
    json.dump(v,open(name,'w'),ensure_ascii=False); return v
sq=lambda x:re.sub(r'\s','',x).upper()
def find(q):   # 이름이나 코드 → (코드, 이름, 시장)
    it=(json.loads(sh('https://ac.stock.naver.com/ac?target=stock&q='+urllib.parse.quote(q))) or {}).get('items',[]); it=[i for i in it if i.get('nationCode')=='KOR' and re.fullmatch(r'\w{6}',i['code'])]
    m=[i for i in it if i['code']==q.upper() or sq(i['name'])==sq(q)] or [i for i in it if sq(q) in sq(i['name']) and i['code'][-1]!='0']
    return (m[0]['code'],m[0]['name'],m[0].get('typeCode','')) if m else None
def naver(c): return cache(f'nv_{c}.json',.5,lambda:(lambda j:dict(name=j['stockName'],**{i['key']:i['value'] for i in j['totalInfos']}))(json.loads(sh(f'https://m.stock.naver.com/api/stock/{c}/integration'))))
def won(s):   # '126조 2,130억' → 원
    if not s: return None
    v=0
    for n,u in re.findall(r'([\d,.]+)\s*(조|억|백만|만)?',s):
        if n.strip(',.'): v+=float(n.replace(',',''))*{'조':1e12,'억':1e8,'백만':1e6,'만':1e4,'':1}[u]
    return v or None
def chart(c,mk):   # 날마다 종가와 거래량 (Yahoo)
    def g():
        for x in (['.KQ','.KS'] if mk=='KOSDAQ' else ['.KS','.KQ']):
            try:
                r=json.loads(sh(f'https://query1.finance.yahoo.com/v8/finance/chart/{c}{x}?period1={int(time.time())-86400*365*11}&period2={int(time.time())+86400}&interval=1d'))['chart']['result'][0]
                q=r['indicators']['quote'][0]; tz=r['meta'].get('gmtoffset',0); R=[[time.strftime('%Y-%m-%d',time.gmtime(a+tz)),p,v or 0] for a,p,v in zip(r['timestamp'],q['close'],q['volume']) if p]
                if len(R)>200: return R
            except Exception: pass
        return None
    return cache(f'px_{c}.json',.5,g) or []
def report(common):   # 가장 최근 사업보고서의 배당과 주식 수 (전자공시)
    def g():
        td=dt.date.today(); L,_=dart.search(common,(td-dt.timedelta(500)).strftime('%Y%m%d'),td.strftime('%Y%m%d')); A=[x for x in L if x[0].startswith('사업보고서') and '정정' not in x[0]] or [x for x in L if '사업보고서' in x[0]]
        if not A: return None
        N=dart.nodes(A[0][1]); o=dict(report=A[0][0],rcp=A[0][1]); num=lambda x:float(x.replace(',','')) if re.fullmatch(r'[\d,]+(\.\d+)?',x) else None
        d=next((n for n in N if '배당에 관한' in n['text']),None)
        if d:
            T=[x.strip() for x in dart.view(d).split('|')]
            i=next((k for k,x in enumerate(T) if x.startswith('주당 현금배당금')),None)
            if i is not None:
                rows={}; k=i+1
                while k<len(T) and not re.match(r'주당 주식배당|※|\(',T[k]) and len(rows)<6:
                    lab=T[k]; vals=[num(T[k+j]) if k+j<len(T) else None for j in (1,2,3)]
                    if re.search(r'보통주|우선주|종류주',lab): rows[lab]=vals; k+=4
                    else: k+=1
                o['dps']=rows
        s=next((n for n in N if '주식의 총수' in n['text']),None)
        if s:
            T=[x.strip() for x in dart.view(s).split('|')]
            for key,pat in (('issued','발행주식의 총수'),('treasury','자기주식수'),('float','유통주식수')):
                i=next((k for k,x in enumerate(T) if pat in x and re.match(r'[ⅣⅤⅥIV.\s]*'+pat,x)),None)
                if i is not None: o[key]=[num(T[i+j]) for j in (1,2,3)]   # 보통주, 우선주, 합계
        return o
    return cache(f'rp_{common}.json',20,g) or {}
def classes(c):   # 같은 회사의 다른 우선주(1우, 2우B, 3우B …)가 상장돼 있나
    def g():
        o=[]
        for x in '579KLM':
            if x==c[-1]: continue
            try:
                j=json.loads(sh(f'https://m.stock.naver.com/api/stock/{c[:5]}{x}/integration'))
                if j.get('stockName') and '우' in j['stockName']: o.append(j['stockName'])
            except Exception: pass
        return o
    return cache(f'cls_{c[:5]}_{c[-1]}.json',30,g) or []
ym=lambda m:f"{m[:4]}년 {int(m[5:7])}월"
def hichart(R,p,near,med,unit='%'):   # 높을수록 싼 쪽인 숫자의 10년 그래프
    v=[b for _,b in R]; m=len(v); q=sorted(v); hi=max(R,key=lambda x:x[1]); lo=min(R,key=lambda x:x[1]); sp=max(hi[1]-lo[1],1); b0,t0=lo[1]-sp*.08,hi[1]+sp*.06; X=lambda k:6+306*k/(m-1); Y=lambda x:160-146*(x-b0)/(t0-b0); a1,b1=q[m//3],q[m*2//3]
    ys=sorted([[Y(near),f'{near:.0f}{unit}','var(--gr)'],[Y(med),f'{med:.0f}{unit}','var(--mut)'],[Y(p),f'{p:.0f}{unit}','var(--b)']])
    for k in (1,2): ys[k][0]=max(ys[k][0],ys[k-1][0]+13)
    lab=''.join(f'<text x="318" y="{y+4:.1f}" style="font-size:12px;font-weight:700;fill:{c}">{t}</text>' for y,t,c in ys); yr=''.join(f'<text class="t c" x="{X(k):.0f}" y="178">{mo[:4]}</text>' for k,(mo,_) in enumerate(R) if mo[5:7]=='01' and int(mo[:4])%2==0)
    return f'<svg viewBox="0 0 360 184" role="img" aria-label="괴리율"><rect x="6" width="306" y="14" height="{max(0,Y(b1)-14):.1f}" fill="var(--gl)" opacity=".75"/><rect x="6" width="306" y="{Y(a1):.1f}" height="{max(0,160-Y(a1)):.1f}" fill="light-dark(#fff1e0,#4a3210)" opacity=".75"/><line x1="6" x2="312" y1="{Y(med):.1f}" y2="{Y(med):.1f}" stroke="var(--mut)" stroke-dasharray="4 4"/><line x1="6" x2="312" y1="{Y(near):.1f}" y2="{Y(near):.1f}" stroke="var(--gr)" stroke-width="1.5"/><polyline fill="none" stroke="var(--b)" stroke-width="2" points="{" ".join(f"{X(k):.1f},{Y(x):.1f}" for k,x in enumerate(v))}"/><circle cx="312" cy="{Y(p):.1f}" r="4.5" fill="var(--b)" stroke="var(--card)" stroke-width="2"/><circle cx="{X(R.index(hi)):.1f}" cy="{Y(hi[1]):.1f}" r="3.5" fill="var(--gr)"/><circle cx="{X(R.index(lo)):.1f}" cy="{Y(lo[1]):.1f}" r="3.5" fill="var(--or)"/>{lab}{yr}</svg>'
def build(q):
    f=find(q)
    if not f: return None,f'{q} → 찾지 못함'
    c,n,mk=f
    if c[-1]=='0' or '우' not in n: return None,f'{n}({c})은 우선주가 아닙니다'
    cc=c[:5]+'0'; CODE[n]=c; cn=(naver(cc) or {}).get('name') or re.sub(r'\d?우B?(\(전환\))?$','',n); CODE[cn]=cc; P=chart(c,mk); C=chart(cc,mk); nv=naver(c) or {}
    if not P or not C: return n,ui.head(n,'확인 못 함','nb','가격 기록을 받지 못했습니다.')
    cm=dict((d,p) for d,p,_ in C); D=[(d,(1-p/cm[d])*100) for d,p,_ in P if d in cm]; M={}
    for d,x in D: M[d[:7]]=x
    R=sorted(M.items())[-121:]; p=D[-1][1]; R[-1]=(R[-1][0],p); px,cpx=P[-1][1],cm[D[-1][0]]; years=len(R)/12; W=[]
    # 위험 경고
    val=sorted(pp*v for _,pp,v in P[-20:]); mv=val[len(val)//2] if val else 0; rp=report(cc); cap=won(nv.get('시총')); shares=cap/px if cap else None
    if rp.get('issued') and rp['issued'][1] and (not shares or abs(rp['issued'][1]/shares-1)<.1): shares=rp['issued'][1]; ssrc='사업보고서'
    else: ssrc='시가총액 ÷ 주가'
    if mv<1e8: W.append(f'⚠ 하루 거래대금이 {mv/1e4:,.0f}만 원쯤입니다. 사고 싶을 때 못 사고 팔고 싶을 때 못 팔 수 있습니다.')
    if (shares and shares<2e5) or (cap and cap<2e9): W.append(f'⚠ 주식 수 {shares:,.0f}주, 시가총액 {cap/1e8:,.0f}억 원입니다. 주식 수 20만 주나 시가총액 20억 원에 못 미치는 우선주는 거래소가 관리종목으로 지정하고 상장폐지할 수 있습니다.')
    elif shares and shares<5e5: W.append(f'⚠ 주식 수가 {shares:,.0f}주입니다. 50만 주가 안 되는 우선주는 30분마다 한 번씩만 거래가 맺어집니다.')
    if p<=0: W.append(f'⚠ 우선주가 보통주보다 {-p:.0f}% 비쌉니다. 의결권도 없는 주식이 더 비싼 것은 드문 일입니다.')
    if n.endswith('B') or '전환' in n or '상환' in n: W.append('⚠ 조건이 붙은 우선주입니다(이름 끝의 B는 신형). 최저 배당률, 보통주로 바뀌는 조건, 회사가 되사는 조건이 종목마다 다릅니다. 정관과 공시로 확인하세요.')
    warn=''.join(f'<div class="wn">{w}</div>' for w in W)
    if len(R)<60:
        B=ui.head(n,'잴 수 없음','nb',f'기록이 {len(R)}달뿐이라 지금 괴리율이 넓은 편인지 견줄 과거가 없습니다.',warn)+cd('보통주보다 몇 % 싼가 (괴리율)',f'{p:.0f}%',f'<div class="s">우선주 {px:,.0f}원 · {cn} {cpx:,.0f}원</div>')
    else:
        v=[b for _,b in R]; qv=sorted(v); m=len(v); hi=max(R,key=lambda x:x[1]); lo=min(R,key=lambda x:x[1]); med=qv[m//2]; near=hi[1]/1.1; pct=round(sum(x>p for x in v)/(m-1)*100)
        z=('바닥 근처','gb') if p>=near and p>0 else ('싼 편','gb') if pct<33 and p>0 else ('중간','nb') if pct<=67 and p>0 else ('비싼 편','ob')
        tgt=cpx*(1-near/100); more=(f'<div class="m">바닥 근처까지 우선주 가격이 <b>{(1-tgt/px)*100:.0f}% 더 내려가야</b> 합니다. (보통주 가격이 그대로일 때)</div>' if p<near else '<div class="m">이미 바닥 근처입니다.</div>')+f'<div class="kvs">{kv("가장 넓었던 때",f"{hi[1]:.0f}% ({ym(hi[0])})")}{kv("가장 좁았던 때",f"{lo[1]:.0f}% ({ym(lo[0])})")}{kv("가운데 값",f"{med:.0f}%")}</div><div class="s" style="margin-top:8px">괴리율 = 1 − 우선주 가격 ÷ 보통주 가격. 넓을수록 우선주가 보통주에 비해 쌉니다. 다시 좁혀진다는 보장은 없습니다.</div>'
        B=ui.top(n,z,pct,years,warn)+cd('보통주보다 몇 % 싼가 (괴리율)',f'{p:.0f}%',hichart(R,p,near,med)+f'<div class="s">우선주 {px:,.0f}원 · {cn} {cpx:,.0f}원<br>넓을수록 싼 쪽. 초록 선 {near:.0f}%가 바닥 근처</div>',more)
    # 배당
    dps=rp.get('dps') or {}; pk=[k for k in dps if '우선주' in k or '종류주' in k]; ck=[k for k in dps if '보통주' in k]
    sib=classes(c)
    if len(pk)==1 and not sib and ck and dps[pk[0]][0] and dps[ck[0]][0]:
        a,b=dps[pk[0]],dps[ck[0]]; ya,yb=a[0]/px*100,b[0]/cpx*100; fy=re.search(r'\((\d{4})\.(\d+)\)',rp.get('report','')); fyt=f'{fy[1]}년' if fy else '최근 해'; mx=max(ya,yb,.01)
        hist=''.join(kv(f'{int(fy[1])-k}년' if fy else f'{k}년 전',f'우선주 {a[k]:,.0f}원 · 보통주 {b[k]:,.0f}원') for k in (0,1,2) if a[k] is not None and b[k] is not None)
        B+=cd('배당은 얼마나 더 주나',f'{ya-yb:+.1f}%p',f'<div style="margin-top:10px">{ui.bar("우선주",ya/mx*100,f"{ya:.1f}%")}{ui.bar("보통주",yb/mx*100,f"{yb:.1f}%","g")}</div><div class="s">{fyt}에 준 배당 ÷ 지금 가격</div>',f'<div class="kvs">{hist}</div><div class="s" style="margin-top:8px">한 주에 준 현금배당입니다. {rp.get("report","")} 기준.</div>')
    elif nv.get('주당배당금') and nv.get('주당배당금')!='N/A':
        cnv=naver(cc) or {}; pf=lambda x:float(x.rstrip('%')) if x and re.fullmatch(r'[\d.]+%',x) else None; y1,y2=pf(nv.get('배당수익률')),pf(cnv.get('배당수익률')); B+=cd('배당은 얼마나 더 주나',f'{y1-y2:+.1f}%p' if y1 is not None and y2 is not None else '확인 못 함',f'<div class="s">우선주 {nv.get("배당수익률","-")} (한 주에 {nv["주당배당금"]}) · 보통주 {cnv.get("배당수익률","-")} (한 주에 {cnv.get("주당배당금","-")})<br>최근 1년 배당 ÷ 지금 가격 (네이버)</div>',f'<div class="s">'+(f'이 회사는 우선주가 여럿입니다({", ".join(sib)}). 사업보고서에는 우선주 배당이 한 줄로만 나와 이 종목 것을 가려낼 수 없어, 네이버에 나온 최근 1년 배당을 적었습니다.' if sib else '사업보고서에서 우선주 배당을 가려내지 못해, 네이버에 나온 최근 1년 배당을 적었습니다.')+'</div>')
    else: B+=cd('배당은 얼마나 더 주나','확인 못 함','<div class="s">사업보고서와 네이버에서 배당을 찾지 못했습니다. 배당을 주지 않았을 수 있습니다.</div>')
    # 크기
    B+=cd('얼마나 작은 주식인가',f'하루 {mv/1e8:,.1f}억 원' if mv>=1e8 else f'하루 {mv/1e4:,.0f}만 원','<div class="s">최근 20거래일 가운데 값 (거래대금)</div>',f'<div class="kvs">{kv("우선주 주식 수",f"{shares:,.0f}주 ({ssrc})" if shares else "확인 못 함")}{kv("우선주 시가총액",nv.get("시총","확인 못 함")+" 원" if nv.get("시총") else "확인 못 함")}</div><div class="s" style="margin-top:8px">우선주는 주식 수가 적어 값이 크게 튀기 쉽습니다.</div>')
    B+=f'<div class="cd"><div class="m">이 카드는 보통주와 견준 값만 봅니다. <b>{cn} 자체가 싼지</b>는 매수매도분석으로 따로 보세요.</div></div>'
    return n,B
CODE={}
FOOT='괴리율은 날마다 종가로 계산하고 과거는 월말 값입니다. 바닥 근처 선 = 10년 중 가장 넓었던 괴리율 ÷ 1.1. 관리종목·상장폐지 기준(주식 수 20만 주, 시가총액 20억 원)과 단일가 매매 기준(50만 주)은 금융위원회 「우선주 관련 투자자 보호 강화방안」(2020년)의 숫자입니다. 바뀌었을 수 있으니 거래소 규정을 확인하세요.<br>출처: 가격과 거래량 Yahoo, 배당과 주식 수 전자공시(DART) 사업보고서, 시가총액 네이버'
if __name__=='__main__':
    if LANG=='en':
        import lang; lang.RESOLVE=lambda x:f'{x} ({CODE[x]})' if x in CODE else None
    PG=[]
    for q in ARG:
        try: n,B=build(q)
        except Exception as e: n,B=None,f'{q} → 오류 {type(e).__name__}: {str(e)[:80]}'
        if n is None: print(B); continue
        bd=re.search(r'class="bd.*?>(.*?)<',B).group(1); big=re.search(r'class="big">(.*?)<',B).group(1); print(f'{n} | {bd} | 괴리율 {big}'); PG.append((n,B))
        open(OUT,'w',encoding='utf-8').write(ui.page([(CODE.get(x,x) if LANG=='en' else x[:10],y) for x,y in PG],FOOT,'우선주 카드'))
    print('→',OUT)
