"""미국 상장 리츠. 미국 리츠는 건물 감정가를 공시하지 않아 '건물 값보다 싼가'를 잴 수 없다. 대신 배당수익률을 그 리츠의 10년 기록에 견준다.
자료: 미국 증권거래위원회(SEC) 공시 숫자(companyfacts), 배당과 주가는 Yahoo, 금리는 연준 FRED. 값을 추정하지 않는다."""
import sys,os,re,json,time,subprocess,datetime as dt
HERE=os.path.dirname(os.path.abspath(__file__))
import ui
UA=os.environ.get('SEC_CONTACT','etf-card contact@example.com')
def _get(u,name,days,sec=False):
    os.makedirs('us',exist_ok=True); p='us/'+name
    if os.path.exists(p) and time.time()-os.path.getmtime(p)<days*86400 and os.path.getsize(p)>50: return open(p,encoding='utf-8').read()
    for i in range(3):
        t=subprocess.run(['curl','-s','--compressed','-m','90','-A',UA if sec else 'Mozilla/5.0',u],capture_output=True).stdout.decode('utf-8','replace')
        if len(t)>50 and not t.lstrip().startswith('<'): open(p,'w',encoding='utf-8').write(t); return t
        time.sleep(2)
    if os.path.exists(p): return open(p,encoding='utf-8').read()
    raise IOError('자료를 받지 못함: '+u.split('/')[2])
def cik(t):
    j=json.loads(_get('https://www.sec.gov/files/company_tickers.json','tickers.json',30,True))
    return next((x['cik_str'] for x in j.values() if x['ticker']==t.upper().replace('.','-')),None)
def info(c): return json.loads(_get(f'https://data.sec.gov/submissions/CIK{c:010d}.json',f'sub_{c}.json',7,True))
def is_reit(t):
    c=cik(t)
    if not c: return None
    return _reit(info(c),c)
def _reit(inf,c):   # 업종 번호 6798(부동산투자신탁), 또는 부동산 업종(65xx)이면서 장부에 임대용 부동산이 있는 회사
    sic=str(inf.get('sic') or '')
    if sic=='6798': return True
    if not sic.startswith('65'): return False
    try: G=facts(c).get('us-gaap',{})
    except Exception: return False
    return any(k in G for k in ('RealEstateInvestmentPropertyNet','RealEstateInvestmentPropertyAtCost'))
def facts(c): return json.loads(_get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json',f'facts_{c}.json',7,True))['facts']
def annual(G,keys):   # 해마다 값(10-K, 한 해 전체). 여러 이름 가운데 그 해에 있는 첫 값
    D={}
    for k in keys:
        for u in (G.get(k,{}).get('units') or {}).values():
            for x in u:
                if x.get('form') not in('10-K','10-K/A') or not x.get('start'): continue
                d0,d1=dt.date.fromisoformat(x['start']),dt.date.fromisoformat(x['end'])
                if 350<=(d1-d0).days<=380: D.setdefault(x['end'][:4],{}).setdefault(k,x['val'])
    return {y:next(v[k] for k in keys if k in v) for y,v in D.items()}
def point(G,keys):   # 가장 최근 10-K의 시점 값 → (값, 날짜)
    best=None
    for k in keys:
        for u in (G.get(k,{}).get('units') or {}).values():
            for x in u:
                if x.get('form') in('10-K','10-K/A') and not x.get('start') and (best is None or x['end']>best[1]): best=(x['val'],x['end'])
        if best: break
    return best
def yahoo(t):
    r=json.loads(_get(f'https://query1.finance.yahoo.com/v8/finance/chart/{t.upper().replace(".","-")}?period1={int(time.time())-12*366*86400}&period2=1999999999&interval=1mo&events=div',f'y_{t.upper()}.json',0.5))['chart']['result'][0]
    P=[(time.strftime('%Y-%m',time.gmtime(a)),b) for a,b in zip(r['timestamp'],r['indicators']['quote'][0]['close']) if b]
    D=sorted((int(k),v['amount']) for k,v in (r.get('events',{}).get('dividends') or {}).items())
    return P,D,r['meta'].get('regularMarketPrice') or P[-1][1],r['meta'].get('longName') or r['meta'].get('shortName') or t.upper()
def regular(D):   # 한 번짜리 특별배당(앞뒤 여덟 번 가운데 값의 1.8배 초과)을 뺀 배당
    out=[]
    for i,(ts,x) in enumerate(D):
        nb=sorted(v for _,v in D[max(0,i-4):i+5]); md=nb[len(nb)//2]
        if x<=1.8*md: out.append((ts,x))
    return out
def freq(Dr,end):   # 한 해에 몇 번 주나: 가장 최근 세 번의 간격으로 본다(분기에서 달마다로 바꾼 회사도 따라간다)
    ts=[t for t,_ in Dr if t<=end]; g=sorted((b-a)/86400 for a,b in zip(ts,ts[1:]))[-3:] if len(ts)>1 else []
    g=sorted((b-a)/86400 for a,b in list(zip(ts,ts[1:]))[-3:]); m=g[len(g)//2] if g else 91
    return (12 if m<45 else 4 if m<135 else 2 if m<270 else 1),m
def ttm(Dr,end):   # end까지 준 것 가운데 최근 한 해치. 날짜가 며칠 밀려도 흔들리지 않게 횟수로 센다. 주는 간격을 바꾼 지 한 해가 안 됐으면 새 간격의 평균을 한 해치로 늘린다
    a=[(t,x) for t,x in Dr if t<=end]
    if len(a)<2: return 0
    n,m=freq(Dr,end)
    if (end-a[-1][0])/86400>max(200,1.7*365/n): return 0   # 줄 때가 한참 지났으면 끊긴 것으로 본다
    k=1
    for (t0,_),(t1,_) in reversed(list(zip(a,a[1:]))):
        if 0.5*m<=(t1-t0)/86400<=1.7*m: k+=1
        else: break
    return sum(x for _,x in a[-n:]) if k>=n else sum(x for _,x in a[-k:])/k*n
usd=lambda v:f'{v/1e12:,.2f}조 달러' if abs(v)>=1e12 else f'{v/1e8:,.0f}억 달러' if abs(v)>=1e8 else f'{v/1e4:,.0f}만 달러'
def cyc():
    def make():
        sys.path.insert(0,os.path.join(HERE,'..','..','etf','scripts')); import cycle
        out={}
        for k,s in [('금리','DGS10'),('신용','BAMLH0A0HYM2')]:
            try: R=cycle.fred(s); Hh=cycle.stage(R,'d',-1); out[k]=dict(st=Hh[-1][1],R=R[-37:])
            except Exception: pass
        return out
    p='reit_cyc_us.json'
    if os.path.exists(p) and time.time()-os.path.getmtime(p)<86400: return json.load(open(p))
    v=make(); json.dump(v,open(p,'w'),ensure_ascii=False); return v
def cycbox(mk):
    try: C=cyc()
    except Exception: return ''
    m=C.get('금리')
    if not m or not m.get('st') or len(m['R'])<14: return ''
    R=m['R']; v=[x for _,x in R]; st=m['st']; d3=v[-1]-v[-4]; d12=v[-1]-v[-13]; good=st in('오르막','정상 근처')
    sig=[('석 달 흐름',(d3<0)==good,f'{d3:+.2f}%p','석 달 전보다 금리가 얼마나 움직였나. 내리면 리츠가 다시 빌릴 때 이자가 줄어듭니다.'),('1년 전과 견주면',(d12<0)==good,f'{d12:+.2f}%p','1년 전보다 낮으면 올해 만기가 온 빚을 더 싼 이자로 바꿀 수 있습니다.')]
    subs=[]; c=C.get('신용')
    if c and c.get('st'): f,w=mk['SUBT'][c['st']]; subs=[('신용 사이클',c['st'],f,f'{w} · 낮은 등급 회사채와 국채 차이 {c["R"][-1][1]:.2f}%p')]
    ch=ui.price(R[-25:],'%','달 평균. 금리가 내리는 쪽이 오르막',f'{v[-1]:.2f}%',R[-25][0][:7],R[-1][0][:7])
    return ui.cyccard('🏦','리츠 금리 사이클',R[-1][0],st,'미국 국채 10년 금리',f'{v[-1]:.2f}%',f'한 달 전 {v[-2]:.2f}%',ch,mk['NX'][st],sig,subs,'')
def doubt(c):   # 최근 사업보고서(10-K) 글에 '계속기업 의문' 문구가 있나. 못 받으면 None
    a0=(dt.date.today()-dt.timedelta(420)).isoformat()
    try:
        j=json.loads(_get(f'https://efts.sec.gov/LATEST/search-index?q=%22substantial%20doubt%20about%22%20%22going%20concern%22&forms=10-K&ciks={c:010d}&dateRange=custom&startdt={a0}&enddt={dt.date.today().isoformat()}',f'gc_{c}.json',7,True))
        return (j.get('hits',{}).get('total',{}).get('value') or 0)>0
    except Exception: return None
def doubt_kind(t,c):   # 검색에 걸린 문구가 회사 자신의 이야기인지 보고서 본문에서 가린다 → 'own' | 'tenant' | None
    import glob
    try: snips(t)
    except Exception: return 'own'   # 본문을 못 받으면 조심하는 쪽으로
    ps=sorted(glob.glob(f'us/10k_{c}_*.txt'),key=os.path.getmtime)
    if not ps: return 'own'
    tx=open(ps[-1],encoding='utf-8').read(); kind=None
    for m in re.finditer(r'(?i)substantial doubt',tx):
        pre=tx[max(0,m.start()-160):m.start()].replace('\n',' '); sent=pre[max(pre.rfind('. '),0):]+tx[m.start():m.end()+120].replace('\n',' ')
        if re.search(r'(?i)\b(no|not|could|may|might|would|alleviat\w*|if)\b',pre[-70:]) or re.search(r'(?i)\b(whether|evaluat\w*|assess\w*|responsib\w*|required to|consider\w* whether)\b',pre[max(pre.rfind('. '),0):]): continue   # '의문이 없다', '평가할 책임이 있다' 같은 문장
        if re.search(r'(?i)tenant|lessee|operator|borrower|customer',sent): kind=kind or 'tenant'
        else: return 'own'
    return kind
def snips(t,cap=8000):
    """'무엇을 어디에 가졌나' 칸을 채울 때 읽을 최근 사업보고서(10-K) 조각. 여기 적힌 것만 옮긴다."""
    import html as _h
    c=cik(t); r=info(c)['filings']['recent']; i=next((k for k,f in enumerate(r['form']) if f=='10-K'),None)
    if i is None: return ''
    acc=r['accessionNumber'][i].replace('-',''); doc=r['primaryDocument'][i]
    x=_get(f'https://www.sec.gov/Archives/edgar/data/{c}/{acc}/{doc}',f'10k_{c}_{acc}.txt',400,True) if False else None
    p=f'us/10k_{c}_{acc}.txt'
    if not (os.path.exists(p) and os.path.getsize(p)>5000):
        raw=subprocess.run(['curl','-s','--compressed','-m','180','-A',UA,f'https://www.sec.gov/Archives/edgar/data/{c}/{acc}/{doc}'],capture_output=True).stdout.decode('utf-8','replace')
        tx=re.sub(r'(?is)<(script|style).*?</\1>','',raw); tx=re.sub(r'(?i)</t[dh]>',' | ',tx); tx=re.sub(r'(?i)</tr>|</p>|</div>|<br[^>]*>','\n',tx); tx=_h.unescape(re.sub(r'<[^>]+>','',tx)); tx=re.sub(r'[ \t\xa0]+',' ',tx); tx=re.sub(r'(\| )+',r'| ',tx); tx=re.sub(r'\n\s*\n+','\n',tx)
        os.makedirs('us',exist_ok=True); open(p,'w',encoding='utf-8').write(tx)
    tx=open(p,encoding='utf-8').read(); out=[]; used=[]
    def add(tag,pat,k,w):
        for m in list(re.finditer(pat,tx))[:40]:
            a=max(0,m.start()-80)
            if any(abs(a-b)<w for b in used): continue
            seg=tx[a:a+w].replace('\n',' ')
            if not re.search(r'\d',seg) or (tag in('종류','지역') and '%' not in seg) or (tag=='개요' and not re.search(r'(?i)as of|approximately|\d{2,} ',seg)): continue
            used.append(a); out.append(f'[{tag}] '+seg)
            if sum(1 for o in out if o.startswith(f'[{tag}]'))>=k: break
    add('개요',r'(?i)we (?:are|own|owned)[^.]{0,160}(?:propert|buildings|communities|facilities|towers|data centers)',2,500)
    add('종류',r'(?i)(?:by property type|property type|by industry|by segment|by asset type)[^\n]{0,80}\n',2,700)
    add('지역',r'(?i)(?:geographic diversification|by state|by geograph|by market|by region|geographic (?:concentration|distribution)|by location)[^\n]{0,80}\n',1,3200)
    add('건물수',r'(?i)(?:total|aggregate)[^.\n]{0,80}(?:properties|square feet|units|keys|sites)',2,300)
    return (f'{info(c).get("name")} 10-K {r["reportDate"][i]}\n'+'\n'.join(out))[:cap]
def build(t,mk,fx=None):
    """mk: reit.py가 넘겨 주는 공통 부품(H, lab, NX, SUBT)"""
    H=mk['H']; c=cik(t)
    if not c: return t.upper(),ui.head(t.upper(),'확인 못 함','nb','미국 증권거래위원회 회사 목록에서 이 티커를 찾지 못했습니다. ETF라면 ETF분석으로 보세요.',''),None
    inf=info(c)
    if not _reit(inf,c): return t.upper(),ui.head(inf.get('name') or t.upper(),'리츠가 아님','nb','공시의 업종이 부동산투자신탁이 아닙니다. 일반 회사 순서로 보세요.',''),None
    P,D,px,name=yahoo(t); F=facts(c); G=F.get('us-gaap',{})
    D=regular(D); now=time.time(); d_=ttm(D,now); y_=d_/px*100 if px else 0
    R=[]
    for m,p in P:
        e=time.mktime(time.strptime(m+'-28','%Y-%m-%d')); d=ttm(D,e)
        if d and p: R.append([m,d/p*100])
    R=R[-120:]
    if R: R[-1][1]=y_
    W=[]; cut=None
    a1,a2=ttm(D,now-365*86400),ttm(D,now-730*86400)
    if d_ and ((a1 and d_<0.95*a1) or (a2 and d_<0.95*a2)): cut=max(a1,a2); W.append(f'⚠ 최근 2년 안에 배당을 줄였습니다 ({cut:.2f}달러 → {d_:.2f}달러)')
    ocf=annual(G,['NetCashProvidedByUsedInOperatingActivities']); dv=annual(G,['PaymentsOfDividendsCommonStock','PaymentsOfOrdinaryDividends','PaymentsOfDividends'])
    ys=[y for y in sorted(ocf) if y in dv and ocf[y]>0]; pay=(ys[-1],dv[ys[-1]]/ocf[ys[-1]]*100) if ys and int(ys[-1])>=dt.date.today().year-2 else None
    if pay and pay[1]>100: W.append(f'⚠ 번 현금보다 배당이 많습니다 ({pay[0]}년, 번 현금 100 가운데 {pay[1]:.0f})')
    gc=doubt(c)
    N=[]; gk=doubt_kind(t,c) if gc else None
    if gk=='own': W.append('⚠ 최근 사업보고서에 회사가 "계속 갈 수 있는지 의문"이라고 적었습니다')
    elif gk=='tenant': N.append('⚠ 최근 사업보고서에 세입자가 계속 갈 수 있는지 의문이라는 문구가 있습니다')
    warn=''.join(f'<div class="wn">{w}</div>' for w in W+N)   # N: 판정은 그대로 두고 알리기만 하는 것
    sh=None
    for u in (F.get('dei',{}).get('EntityCommonStockSharesOutstanding',{}).get('units') or {}).values(): sh=sorted(u,key=lambda x:x['end'])[-1]['val']
    for u in (F.get('dei',{}).get('EntityCommonStockSharesOutstanding',{}).get('units') or {}).values():   # 마지막 사업보고서 뒤 주식 수가 크게 바뀌었으면(합병·증자) 장부 칸이 낡았다고 알린다
        k=[x['val'] for x in sorted(u,key=lambda x:x['end']) if x.get('form')=='10-K']
        if sh and k and k[-1] and abs(sh/k[-1]-1)>0.2: N.append(f'⚠ 마지막 사업보고서 뒤 주식 수가 {abs(sh/k[-1]-1)*100:.0f}% 바뀌었습니다(합병이나 증자). 빚·임대료 칸은 그 전 숫자입니다'); warn=''.join(f'<div class="wn">{w}</div>' for w in W+N)
    try:   # 마지막 사업보고서 뒤에 큰 인수·합병을 마쳤다는 공시(8-K 2.01)가 있으면 장부 칸이 낡았다
        r=inf['filings']['recent']; k=max(d for f,d in zip(r['form'],r['filingDate']) if f=='10-K')
        m=sorted(d for f,d,i in zip(r['form'],r['filingDate'],r['items']) if f=='8-K' and '2.01' in (i or '') and d>k)
        if m: N.append(f'⚠ 마지막 사업보고서 뒤 큰 인수·합병을 마쳤다고 공시했습니다({m[-1]}). 시가총액·빚·임대료 칸은 그 전 숫자입니다'); warn=''.join(f'<div class="wn">{w}</div>' for w in W+N); sh=None
    except Exception: pass
    sn=(inf.get('name') or '').strip()
    if sn and name and sn.split()[0].lower().strip(',.')!=name.split()[0].lower().strip(',.'): name=sn   # 이름이 바뀐 회사는 공시의 이름을 쓴다
    sub=f'<div class="s">주가 {px:,.2f}달러'+(f' · 시가총액 {usd(px*sh)}' if sh else '')+f'<br>지난 12달 배당 {d_:.2f}달러 ÷ 주가. 한 번짜리 특별배당은 뺐습니다'+(f'<br>번 현금 100 가운데 배당 {pay[1]:.0f} ({pay[0]}년)' if pay else '')+'</div>'
    note='<div class="wn" style="margin-top:10px">싸다고 사라는 뜻이 아닙니다. 배당은 줄어들 수 있습니다.</div>'; title='배당수익률'; res=dict(name=name,yld=round(y_,2),months=len(R))
    HB=mk['holdbox'](fx or {})
    if not d_: B=ui.head(name,'잴 수 없음','nb','지난 한 해 동안 준 배당이 없습니다. 배당수익률로는 잴 수 없습니다.',''.join(f'<div class="wn">{w}</div>' for w in W+N))+HB; res['verdict']='잴 수 없음'
    elif W: B=ui.head(name,'경고 있음','ob','아래 경고가 있어, 싼지 비싼지 말하지 않습니다.',warn)+HB+ui.cd(title,f'{y_:.1f}%',sub+note); res['verdict']='경고 있음'
    elif len(R)<60: B=ui.head(name,'잴 수 없음','nb',f'배당 기록이 {len(R)}달뿐이라 견줄 과거가 없습니다.',''.join(f'<div class="wn">{w}</div>' for w in N))+HB+ui.cd(title,f'{y_:.1f}%',sub+note); res['verdict']='잴 수 없음'
    else:
        v=[b for _,b in R]; n=len(v); hi=max(v); med=sorted(v)[n//2]; near=hi/1.1; pct=round(sum(x>y_ for x in v)/(n-1)*100)
        z=('바닥 근처','gb') if y_>=near else ('싼 편','gb') if pct<33 else ('중간','nb') if pct<=67 else ('비싼 편','ob'); res['verdict']=z[0]
        B=ui.top(name,z,pct,n/12,''.join(f'<div class="wn">{w}</div>' for w in N))+HB+ui.cd(title,f'{y_:.1f}%',H.hichart(R,y_,near,med)+sub+f'<div class="s">높을수록 싼 쪽. 초록 선 {near:.1f}%가 바닥 근처</div>'+note)
    A=point(G,['Assets']); L=point(G,['Liabilities'])
    if A and L and A[1]==L[1] and A[0]:
        d=L[0]/A[0]*100
        B+=f'<div class="cd"><h2>가진 것 100 가운데 빚이 얼마인가</h2><div class="big">{d:.0f}</div><div style="display:flex;height:26px;border-radius:8px;overflow:hidden;margin:8px 0"><div style="width:{d:.0f}%;background:var(--or)"></div><div style="flex:1;background:var(--gr)"></div></div><div class="ln s" style="justify-content:space-between"><span>빚 {d:.0f}</span><span>빚을 뺀 몫 {100-d:.0f}</span></div><div class="s">장부 값 기준({A[1][:7]}). 미국 리츠는 건물을 산 값으로 적습니다</div></div>'
    def ladder(pre,first,mid,last):
        a=point(G,[pre+first])
        if not a or (A and a[1]!=A[1]): return None
        g=lambda k:next((x[0] for x in [point(G,[pre+k])] if x and x[1]==a[1]),0)
        return [('1년 안',a[0]),('2~5년',sum(g(k) for k in mid)),('5년 뒤',g(last))]
    for ttl,L_,col,tail in [('빚을 언제 갚아야 하나',ladder('LongTermDebtMaturitiesRepaymentsOfPrincipal','InNextTwelveMonths',['InYearTwo','InYearThree','InYearFour','InYearFive'],'AfterYearFive'),'or','원금만. 이자는 넣지 않음'),
                         ('계약으로 약속받은 임대료',ladder('LessorOperatingLeasePaymentsToBeReceived','NextTwelveMonths',['TwoYears','ThreeYears','FourYears','FiveYears'],'Thereafter'),'gr','지금 계약대로 받을 임대료. 연장은 넣지 않음')]:
        if L_ and sum(v for _,v in L_)>0:
            mx=max(v for _,v in L_); B+=f'<div class="cd"><h2>{ttl}</h2>'+''.join(ui.bar(k,v/mx*100,usd(v),col if (i==0 or col=='gr') else 'b') for i,(k,v) in enumerate(L_))+f'<div class="s" style="margin-top:8px">{tail}</div></div>'
    B+=cycbox(mk)
    return name,B,res
FOOT='배당수익률 = 지난 12달 주당 배당(평소의 2배가 넘는 한 번짜리는 뺌) ÷ 주가. 지난 10년 달마다 기록 가운데 지금보다 수익률이 높았던 달이 적을수록 싼 쪽입니다. 바닥 근처 선 = 기록 중 가장 높았던 수익률 ÷ 1.1. 번 현금 = 영업활동 현금흐름. 이 카드가 보지 못하는 것: 건물 값보다 싼지(미국 리츠는 감정가를 공시하지 않음), 임대율과 세입자, FFO. 자료: 미국 증권거래위원회(SEC) 공시, 배당과 주가는 Yahoo, 금리는 연준 FRED. 투자 권유가 아닙니다.'
