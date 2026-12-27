"""ETF 코드나 이름을 넣으면 종류를 스스로 골라 카드를 만든다.
  python3 etf.py 069500 "TIGER 미국S&P500"            → etf_work/card.html (여러 개면 탭)
  python3 etf.py 069500 --out 내카드.html --work 작업폴더
종류는 이름(classify.py) + 네이버의 추적 배수·기초지수로 정하고, 담은 회사 목록으로 한 번 더 확인한다.
싼지 비싼지는 종류마다 다른 자로 재고, 잴 수 없으면 잴 수 없다고 말한다. 받은 자료는 작업 폴더에 저장해 다시 쓴다."""
import sys,re,json,os,subprocess,time,contextlib,io,shutil,urllib.parse,datetime as dt
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(HERE,'..','data'); sys.path.insert(0,HERE)
def _opt(k,d):
    if k in sys.argv: i=sys.argv.index(k); v=sys.argv[i+1]; del sys.argv[i:i+2]; return v
    return d
LANG=_opt('--lang',os.environ.get('ETF_LANG','ko')); OUT=_opt('--out',None); WORK=os.path.abspath(_opt('--work',os.environ.get('ETF_WORK','etf_work'))); OUT=os.path.abspath(OUT) if OUT else os.path.join(WORK,'card.html'); ARG=sys.argv[1:]; sys.argv=['etf.py']
os.makedirs(WORK,exist_ok=True); os.chdir(WORK)
for _f in os.listdir(DATA):   # 함께 주는 자료(거래소 지수 기록, 사람이 읽어 적은 숫자)를 작업 폴더에 둔다. 새 판이 오면 바꾼다
    if not os.path.exists(_f) or os.path.getmtime(_f)<os.path.getmtime(os.path.join(DATA,_f)): shutil.copy(os.path.join(DATA,_f),_f)
for _d in('auto','cyc','uscache','jpx'): os.makedirs(_d,exist_ok=True)
import dart,ui,idx,bond,autocyc as AC
from classify import kind; from div import yahoo,run as divrun; from cc import tr,mdd
I=idx.ensure()   # 지수 숫자가 하루 넘게 묵었으면 새로 받는다
cd,bar,monthly,head=ui.cd,ui.bar,ui.monthly,ui.head
f=lambda v,n=0:f'{v:+,.{n}f}%'.replace('-','−'); d=lambda t:f'{t[:4]}년 {int(t[5:7])}월'
core=lambda n:re.sub(r'\(.*?\)|액티브|TR$|\s','',n.split(' ',1)[-1])
def etflist():   # 국내 상장 ETF 전체(네이버). 한 주에 한 번 새로 받는다
    t=subprocess.run(['curl','-s','-m','30','-A','Mozilla/5.0','https://finance.naver.com/api/sise/etfItemList.nhn'],capture_output=True).stdout.decode('euc-kr','replace')
    return [dict(itemcode=x['itemcode'],itemname=x['itemname'],etfTabCode=x['etfTabCode'],marketSum=x['marketSum']) for x in json.loads(t)['result']['etfItemList']]
def cache(p,age,make):
    if os.path.exists(p) and time.time()-os.path.getmtime(p)<age*86400: return json.load(open(p))
    v=make(); json.dump(v,open(p,'w'),ensure_ascii=False) if v else None; return v
L=cache('etflist.json',7,etflist)
def info(c): return cache(f'auto/a_{c}.json',7,lambda:json.loads(dart.get(f'https://m.stock.naver.com/api/stock/{c}/etfAnalysis',None,1,True)))
KR={x['itemcode'] for x in L}
def px(c): return cache(f'auto/p_{c}.json',.5,lambda:yahoo(c+'.KS' if c in KR else c.replace('.','-'))[:2])
money=lambda c,v:f'{v:,.0f}원' if c in KR else f'{v:,.2f}달러'
def holdings(c):
    def g():
        t=dart.get(f'https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={c}'); m=re.search(r'var CU_data\s*=\s*(\{.*?\});',t,re.S)
        return [[x['STK_NM_KOR'],x['ETF_WEIGHT'] or 0,x['AGMT_STK_CNT']] for x in json.loads(m.group(1))['grid_data']] if m else []
    return cache(f'auto/h_{c}.json',7,g) or []
def decide(c,n):
    k=kind(n); a=info(c) or {}; r=a.get('etfChaseEarningRate') or 1; s=-1 if a.get('etfChaseEarningRateSymbol')=='-' else 1; note=[]
    if (r!=1 or s<0) and k!='레버리지·인버스': note.append(f'이름은 {k}인데 {s*r}배를 따라감'); k='레버리지·인버스'
    b=a.get('etfBaseIndex') or ''
    if k.endswith('묶음') and re.search('커버드콜|Covered|BuyWrite|옵션',b,re.I): k='커버드콜'; note.append('기초지수가 커버드콜')
    if k.endswith('묶음') and re.search('혼합|Balanced|채권',b): k='혼합'; note.append('기초지수가 혼합')
    H=[h for h in holdings(c) if '현금' not in h[0]]
    if k.endswith('묶음') and H and '합성' not in n:   # 합성 ETF는 회사를 직접 담지 않는다. 담은 이름이 한글이면 한국 회사, 영문이면 해외
        w=sum(h[1] for h in H) or len(H); ko=sum((h[1] if sum(x[1] for x in H) else 1) for h in H if re.search('[가-힣]',h[0]) or h[0] in KOEN)/w*100
        k2='한국 묶음' if ko>=80 else k if ko<=20 and k!='한국 묶음' else '해외 묶음'
        if k2!=k: note.append(f'이름은 {k}인데 한국 회사 비중이 {ko:.0f}%'); k=k2
    return k,note
KOEN={'NAVER','POSCO홀딩스','LG','SK','KT','CJ','GS','LS','DB하이텍','KCC','HMM','S-Oil','KT&G','HLB','JYP Ent.','OCI','LX인터내셔널','DL','HL만도','SKC','F&F','ISC','LIG넥스원','NH투자증권','KB금융','BNK금융지주','JB금융지주','iM금융지주','SNT다이내믹스','STX엔진','HPSP','RFHIC','SOOP','CJ CGV','E1','DB손해보험'}
def cost(c,n):
    if c not in KR: return uscost(c)
    global KF
    try: KF
    except NameError:
        try: import kofia; KF=kofia.table(); KF['fee']=kofia.fee
        except Exception: KF={}
    tot=lambda nm:(lambda r:None if not r else (r[0]+(r[1] or 0)+(r[2] or 0),r))(KF['fee'](nm,KF) if KF.get('fee') else None)
    a=info(c); me=a.get('totalFee'); q=[x for x in L if x['itemcode']!=c and core(x['itemname'])==core(n) and kind(x['itemname'])==kind(n)]; q.sort(key=lambda x:-x['marketSum']); T=tot(n)
    if T:   # 총비용: 보수 + 기타비용 + 사고파는 비용 (금융투자협회)
        R=sorted([(n,T[0])]+[(x['itemname'],t[0]) for x in q[:3] if (t:=tot(x['itemname']))],key=lambda r:r[1]); mx=max(r[1] for r in R); A,B,C_=T[1]; me=T[0]
        sub=('이름이 같은 다른 ETF를 찾지 못했습니다' if len(R)<2 else '비교한 것 중 가장 쌈' if R[0][1]>=me else f'같은 종류 중 가장 싼 곳: {R[0][0]} {R[0][1]:.2f}%')
        return cd('1년 총비용',f'{me:.2f}%',f'<div class="s">보수 {A:.2f}% + 그 밖의 비용 {(B or 0):.2f}% + 사고파는 비용 {(C_ or 0):.2f}%<br>{sub}</div>',''.join(f'<div class="cmp"><div class="ct"><span{" class=me" if t==n else ""}>{t}</span><b>{v:.2f}%</b></div><div class="tr"><span style="width:{v/mx*100:.0f}%;background:var(--{"b" if t==n else "g"})"></span></div></div>' for t,v in R)+f'<div class="s" style="margin-top:10px">금융투자협회 공시({KF["asof"][:7].replace("-","년 ")}월 말 기준, 최근 1년에 실제로 든 비용)입니다. 운용사가 내세우는 보수보다 큽니다.</div>','비용 비교')
    R=[(n,me)]+[(x['itemname'],(info(x['itemcode']) or {}).get('totalFee')) for x in q[:3]]; R=sorted([r for r in R if r[1] is not None],key=lambda r:r[1]); mx=max([r[1] for r in R]+[.01])
    if me is None: return cd('1년 보수','확인 못 함','')
    sub=('이름이 같은 다른 ETF를 찾지 못했습니다' if len(R)<2 else '비교한 것 중 가장 쌈' if R[0][1]>=me else f'같은 종류 중 가장 싼 곳: {R[0][0]} {R[0][1]:g}%')
    return cd('1년 보수',f'{me:g}%',f'<div class="s">{sub}</div>',''.join(f'<div class="cmp"><div class="ct"><span{" class=me" if t==n else ""}>{t}</span><b>{v:g}%</b></div><div class="tr"><span style="width:{v/mx*100:.0f}%;background:var(--{"b" if t==n else "g"})"></span></div></div>' for t,v in R)+'<div class="s" style="margin-top:10px">총비용을 협회 공시에서 찾지 못해 운용사가 내세우는 보수만 적었습니다. 사고파는 비용이 빠져 있어 실제로는 더 냅니다.</div>','비용 비교')
SEC={'IT':'정보기술','CONSUMER_DISCRETIONARY':'경기소비재','INDUSTRIALS':'산업재','COMMUNICATION':'통신서비스','FINANCIALS':'금융','HEALTH_CARE':'헬스케어','HEALTHCARE':'헬스케어','MATERIALS':'소재','CONSUMER_STAPLES':'필수소비재','ENERGY':'에너지','UTILITIES':'유틸리티','REAL_ESTATE':'부동산','MISC':'기타'}
def hold(c):
    if c not in KR: return usstocks(c,usinfo(c))
    H=sorted([h for h in holdings(c) if '현금' not in h[0] and h[1]],key=lambda h:-h[1]); 
    if len(H)<2 and kind(next(x['itemname'] for x in L if x['itemcode']==c)) in('미국 지수','미국 묶음','배당','커버드콜') and (u:=usw(c))['w']: return stocks(u['w'],u['n'],' · 담은 주식 수에 주가를 곱해 계산')
    if len(H)<2:   # 회사별 비중 자료가 없는 해외 ETF: 업종 비중만 보여 준다. (네이버의 회사 목록은 주식 수 순서라 많이 담은 순서가 아니다)
        SE=sorted([(SEC.get(x['detailTypeCode'],x['detailTypeCode']),x['weight']) for x in (info(c) or {}).get('sectorPortfolioList') or [] if x.get('weight',0)>=1 and x['detailTypeCode'] not in('UNCLASSIFIED','MISC')],key=lambda x:-x[1])
        if len(SE)<2 or sum(w for _,w in SE)<70: return ''
        b=[bar(n,w/SE[0][1]*100,f'{w:.0f}%') for n,w in SE]
        return cd('담은 업종',f'{SE[0][0]} {SE[0][1]:.0f}%','<div style="margin-top:10px">'+''.join(b[:5])+'</div><div class="s" style="margin-top:8px">회사마다 얼마씩 담았는지는 자료에 없습니다.</div>',''.join(b[5:]),'나머지 업종 보기') if len(b)>5 else cd('담은 업종',f'{SE[0][0]} {SE[0][1]:.0f}%','<div style="margin-top:10px">'+''.join(b)+'</div><div class="s" style="margin-top:8px">회사마다 얼마씩 담았는지는 자료에 없습니다.</div>')
    b=[bar(h[0][:16],h[1]/H[0][1]*100,f'{h[1]:.1f}%') for h in H[:10]]; k=min(5,len(H)); k10=min(10,len(H))
    return cd('담은 것',f'{k10}개가 {sum(h[1] for h in H[:k10]):.0f}%','<div style="margin-top:10px">'+''.join(b[:5])+'</div>',''.join(b[5:])+f'<div class="s" style="margin-top:8px">모두 {len(H)}개</div>' if len(H)>5 else '','6위부터 보기')
def since(c,warn=True):
    P,D=px(c); T=tr(P,D,P[0][0]); p0,p1=P[0][1],P[-1][1]; m=max(P,key=lambda x:x[1]); w,wt=mdd(T); step=max(1,len(P)//150); y=(len(P))/245
    ld=((info(c) or {}) if c in KR else {}).get('listedDate') or ''; ld=f'{ld[:4]}-{ld[4:6]}' if ld else P[0][0][:7]; late=ld>'2014-01' and P[0][0][:7]>ld and (int(P[0][0][:4])-int(ld[:4]))*12+int(P[0][0][5:7])-int(ld[5:])>1
    g=monthly(P[::step]+[P[-1]],money(c,p1),d(P[0][0]),d(P[-1][0])); got=len([1 for t,_ in D if t>P[0][0]]); tot=(T[-1][1]-1)*100
    return cd((f'{d(P[0][0])}부터' if late else '상장한 뒤' if P[0][0]>'2014-01-10' else '2014년부터')+' 가격',f((p1/p0-1)*100),g+(f'<div class="s">받은 돈까지 다시 샀다면 {f(tot)}</div>' if got else '')+(f'<div class="wn">⚠ 가장 크게 내렸을 때 {f(w*100)} ({d(wt)})</div>' if warn and wt and w<-.01 else '<div class="s">1% 넘게 내린 적이 없습니다.</div>' if warn else '')+('<div class="s">그 전 가격 기록은 받지 못했습니다.</div>' if late else ''),f'<div class="m">가장 비쌌던 {d(m[0])}보다 지금 {abs(p1/m[1]-1)*100:.0f}% 낮습니다.</div><div class="s" style="margin-top:8px">내린 폭은 받은 돈을 다시 샀다고 치고 쟀습니다.</div>'),T,w,y
def fxmore(kr=False):   # 사이클 칸 아래 접어 두는 원·달러 환율 10년
    P=cache('auto/fx.json',1,lambda:yahoo('KRW=X')[0]); M={}
    for t,v in P:
        if 800<v<2500: M[t[:7]]=v
    R=[[m,v] for m,v in sorted(M.items())][-121:]; p=R[-1][1]; pc=round(sum(x<p for _,x in R[:-1])/(len(R)-1)*100); w='싼 편' if pc<33 else '중간' if pc<=67 else '비싼 편'
    t='달러로 값을 받는 회사는 환율이 내리면 원화로 버는 돈이 줄어듭니다.' if kr else '달러가 오르면 원화로 산 사람은 그만큼 더 벌고, 달러가 10% 내리면 이 ETF도 약 10% 내립니다.'
    return f'<div class="big">{p:,.0f}원 · {w}</div>'+monthly(R,f'{p:,.0f}원',R[0][0][:4]+'년',d(R[-1][0]))+f'<div class="m">{t}</div><div class="s">10년 중 낮은 쪽에서 {pc}% 자리</div>'
_cy={}
def cyc(n):   # 사이클 칸. 숫자가 묵었으면 "확인 못 함"이 나온다
    if n not in _cy:
        if not AC.F: AC.setup(ui.cyccard,ui.price,ui.band,fxmore(),fxmore(True))
        _cy[n]=AC.manual(n,fxmore(True)) if n in('조선','방산') else AC.card(n)
    return _cy[n]
CYC=[('반도체','메모리 반도체'),('2차전지|배터리','리튬'),('조선','조선'),('방산','방산')]
KN={'AAPL':'애플','MSFT':'마이크로소프트','NVDA':'엔비디아','AMZN':'아마존','AVGO':'브로드컴','GOOGL':'알파벳(구글)','GOOG':'알파벳(구글)','META':'메타','TSLA':'테슬라','BRK-B':'버크셔 해서웨이','LLY':'일라이 릴리','MU':'마이크론','AMD':'AMD','SPCX':'스페이스X','WMT':'월마트','JPM':'JP모건','MRVL':'마벨','ADI':'아날로그디바이스','TXN':'텍사스인스트루먼트','INTC':'인텔','KLAC':'KLA','QCOM':'퀄컴','ASML':'ASML','MPWR':'모놀리식파워','TSM':'TSMC','LRCX':'램리서치','AMAT':'어플라이드','NXPI':'NXP','VZ':'버라이즌','ABT':'애보트','PG':'P&amp;G','KO':'코카콜라','PEP':'펩시코','XOM':'엑슨모빌','CVX':'셰브론','HD':'홈디포','COST':'코스트코','NFLX':'넷플릭스','PLTR':'팔란티어','V':'비자','MA':'마스터카드','JNJ':'존슨앤드존슨','UNH':'유나이티드헬스','CSCO':'시스코','MRK':'머크','PFE':'화이자','BMY':'BMS','AMGN':'암젠','LMT':'록히드마틴','UPS':'UPS','MO':'알트리아','CRM':'세일즈포스','ORCL':'오라클'}
ui.LANG=LANG
def ename(n):   # 영어 카드용: 한국 ETF·한국 회사의 영어 이름(Yahoo에 등록된 이름). 못 찾으면 None
    p='en_names.json'; M=json.load(open(p)) if os.path.exists(p) else {}
    if n in M: return M[n]
    e=None
    try:
        c=next((x['itemcode'] for x in L if x['itemname']==n),None); sfx=['.KS']
        if c: return f'{n} ({c})'   # ETF는 Yahoo의 영어 이름이 부정확해서, 공식 한국어 이름에 코드를 붙인다
        if not c:
            it=[i for i in json.loads(subprocess.run(['curl','-s','-m','12','https://ac.stock.naver.com/ac?target=stock&q='+urllib.parse.quote(n)],capture_output=True).stdout.decode('utf-8','replace')).get('items',[]) if i['name'].replace(' ','')==n.replace(' ','') and re.fullmatch(r'\w{6}',i['code'])]
            if it: c=it[0]['code']; sfx=['.KQ','.KS'] if it[0].get('typeCode')=='KOSDAQ' else ['.KS','.KQ']
        for x in sfx if c else []:
            q=json.loads(subprocess.run(['curl','-s','-m','12','-A','Mozilla/5.0',f'https://query1.finance.yahoo.com/v1/finance/search?q={c}{x}&quotesCount=1&newsCount=0'],capture_output=True).stdout.decode('utf-8','replace')).get('quotes',[])
            if q and q[0].get('symbol')==c+x: e=re.sub(r',? ?(Co\.?,? ?Ltd\.?|Corporation|Corp\.?|Inc\.?|Ltd\.?|Company Limited)$','',(q[0].get('longname') or q[0].get('shortname') or '').strip()).strip() or None; break
    except Exception: e=None
    M[n]=e; json.dump(M,open(p,'w'),ensure_ascii=False); return e
if LANG=='en':
    import lang, urllib.parse; lang.NAME={v:k for k,v in KN.items()}; lang.RESOLVE=ename
def usw(c):   # 미국 주식을 담은 ETF: 비중 자료가 없으면 담은 주식 수 × 주가로 계산한다. 80% 넘게 찾았을 때만 쓴다
    def g():
        with contextlib.redirect_stdout(io.StringIO()): import top
        H=[(h[0],h[2],top.tick(h[0])) for h in holdings(c) if h[2] and not re.search('현금|예금|포워드|선물|스왑',h[0])]
        if len(H)<3 or sum(1 for h in H if h[2])/len(H)<.8: return {'w':[]}
        P=top.spark(sorted({h[2] for h in H if h[2]})); V={}
        for n_,q,t in H:
            if t in P: t='GOOGL' if t=='GOOG' else t; V[t]=V.get(t,0)+q*P.get(t,P.get('GOOG',0))
        tot=sum(V.values()); return {'w':sorted(([t,v/tot*100] for t,v in V.items()),key=lambda x:-x[1]),'n':len(H)} if tot and len(V)/len(H)>=.8 else {'w':[]}
    return cache(f'auto/w_{c}.json',7,g) or {'w':[]}
def stocks(W,n_,note=''):   # W=[(이름, 비중)]
    b=[bar(KN.get(t,t)[:16],w/W[0][1]*100,f'{w:.1f}%') for t,w in W[:10]]; k=min(10,len(W))
    return cd('담은 회사',f'{k}곳이 {sum(w for _,w in W[:k]):.0f}%','<div style="margin-top:10px">'+''.join(b[:5])+'</div>',''.join(b[5:])+f'<div class="s" style="margin-top:8px">모두 {n_}개 종목{note}</div>','6위부터 보기')
KRX=json.load(open('krx_pbr.json'))   # 거래소 지수 PBR(통계청 국가통계포털), 10년
_nk=lambda x:re.sub(r'\s|지수|TR$|\(.*?\)|＆|&|Index','',x).upper()
SAME={'코스피':'코스피200','코스피100':'코스피200','코스피대형주':'코스피200','코스피50':'코스피200','MSCIKOREA':'코스피200','KOSPI':'코스피200','KOSPI100':'코스피200','KOSPI50':'코스피200'}
def official(c,n):
    if '액티브' in n: return None,''   # 액티브는 지수와 다르게 담는다. 지수 기록을 쓰지 않는다
    b=_nk((info(c) or {}).get('etfBaseIndex') or ''); b=b.replace('KOSDAQ','코스닥').replace('KOSPI','코스피') if b else ''; k={_nk(x).replace('KOSDAQ','코스닥'):x for x in KRX if x not in('대형주','중형주','소형주')}
    if b in k: return k[b],''
    if b in SAME: return SAME[b],'코스피200 기록으로 어림 (담은 회사가 거의 같음)'
    return None,''
def idxcard(c,n,key,ap):
    R=[[m[:4]+'-'+m[4:],v] for m,v in sorted(KRX[key].items())][-120:]; P=px(c)[0]; m0=R[-1][0]; p0=[p for t,p in P if t[:7]<=m0]
    if not p0 or (int(P[-1][0][:4])-int(m0[:4]))*12+int(P[-1][0][5:7])-int(m0[5:])>5: return None
    v=R[-1][1]*P[-1][1]/p0[-1]; near=min(x for _,x in R)*1.1; pct=round(sum(x<v for _,x in R)/len(R)*100); z=ui.pband(pct,near,v); ch=ui.line(R,v,.8)[2]; yr=len(R)/12
    B=f'<div class="cd"><h1>{n}</h1><span class="bd {z[1]}">{z[0]}</span><div class="ru" style="height:22px;margin-top:14px"><i></i><em style="left:{pct}%;background:var(--b)"></em></div><div class="ln s" style="justify-content:space-between"><span>{yr:.0f}년 중 쌌던 때</span><span>비쌌던 때</span></div></div>'
    B+=cd('회사 재산의 몇 배 가격인가 (PBR)',f'{v:.2f}배',ui.svg(ch)+f'<div class="s">초록 선 {near:.2f}배가 바닥 근처'+(f'<br>{ap}' if ap else '')+'</div>',(f'<div class="m">바닥 근처까지 <b>{(1-near/v)*100:.0f}% 더 내려가야</b> 합니다.</div>' if v>near else '<div class="m">이미 바닥 근처입니다.</div>')+f'<div class="s" style="margin-top:8px">한국거래소가 낸 {key} 지수의 PBR입니다. 지금 값은 {int(m0[:4])}년 {int(m0[5:])}월 PBR에 그 뒤 가격 변화를 곱했습니다.</div>')
    return B+next((cyc(C) for k,C in CYC if re.search(k,n+key) and '미국' not in n),cyc('메모리 반도체') if key in('KRX 300','KRX 100','코스피200') else '')
CN=[('CSI ?300','SH000300','중국 CSI300'),('항셍테크|HANG SENG TECH','HKHSTECH','항셍테크'),('HSCEI|항셍중국기업|차이나H','HKHSCEI','항셍중국기업(H주)'),('STAR ?50|과창판','SH000688','중국 STAR50'),('차이넥스트|CHINEXT|심천','SZ399006','중국 차이넥스트'),('CSI ?500','SH000905','중국 CSI500'),('인도.*(Nifty ?50|니프티 ?50)(?!.*(미드|스몰|넥스트))|MSCI ?인도|MSCI India','935600','MSCI 인도'),('독일 ?DAX|DAX','GDAXI','독일 DAX')]
NOTE={'935600':'Nifty50과 담은 회사가 많이 겹치는 MSCI 인도 지수로 어림했습니다. '}
def cnidx(c,n):   # 중국·홍콩 지수 PBR: 설구(雪球) 단주안 공개 자료, 한 주에 한 번 값
    b=n+' '+((info(c) or {}).get('etfBaseIndex') or ''); return next(((k,t) for p,k,t in CN if re.search(p,b,re.I)),None)
def cncard(c,n,k,t):
    def g():
        d=json.loads(dart.get(f'https://danjuanfunds.com/djapi/index_eva/pb_history/{k}?day=all',None,1,True))['data']; return next(v for v in d.values() if isinstance(v,list))
    L=cache(f'auto/cn_{k}.json',1,g); M_={}
    for x in L: M_[time.strftime('%Y-%m',time.gmtime(x['ts']/1000+28800))]=x['pb']
    R=[[m,v] for m,v in sorted(M_.items())][-121:]; last=time.strftime('%Y-%m-%d',time.gmtime(L[-1]['ts']/1000+28800))
    if len(R)<61 or time.time()-L[-1]['ts']/1000>21*86400: return None
    v=R[-1][1]; Z=R[:-1]; near=min(x for _,x in R)*1.1; pct=round(sum(x<v for _,x in Z)/len(Z)*100); z=ui.pband(pct,near,v); ch=ui.line(Z,v,.8)[2]; yr=len(Z)/12
    B=f'<div class="cd"><h1>{n}</h1><span class="bd {z[1]}">{z[0]}</span><div class="ru" style="height:22px;margin-top:14px"><i></i><em style="left:{pct}%;background:var(--b)"></em></div><div class="ln s" style="justify-content:space-between"><span>{yr:.0f}년 중 쌌던 때</span><span>비쌌던 때</span></div></div>'
    return B+cd('회사 재산의 몇 배 가격인가 (PBR)',f'{v:.2f}배',ui.svg(ch)+f'<div class="s">초록 선 {near:.2f}배가 바닥 근처'+('<br>비슷한 지수로 어림' if k in NOTE else '')+'</div>',(f'<div class="m">바닥 근처까지 <b>{(1-near/v)*100:.0f}% 더 내려가야</b> 합니다.</div>' if v>near else '<div class="m">이미 바닥 근처입니다.</div>')+f'<div class="s" style="margin-top:8px">{NOTE.get(k,"")}{t} 지수의 PBR입니다. {last} 값이고, 중국 투자 사이트 단주안(蛋卷)의 공개 자료입니다. '+('환율을 막아 둔 ETF입니다.' if '(H' in n else '한국 돈으로 산 ETF라 그 나라 돈이 오르내린 만큼도 함께 움직입니다.')+'</div>')
def bondcard(c,n):
    a=(info(c) or {}) if c in KR else {'dividend':{'dividendYieldTtm':usinfo(c).get('yld')}}; P,D=px(c); T=tr(P,D,P[0][0]); m=bond.measure(T,n if c in KR else '미국 '+usbondname(n)+' (H)'); key=m['key']; now=m['now']; H=m['hist']; v=[x for _,x in H]; pc=round(sum(x<now[1] for x in v)/(len(v)-1)*100); dy=(a.get('dividend') or {}).get('dividendYieldTtm')
    if m['n']<12: big,body,more,tag='기록이 1년이 안 됨','<div class="s">금리가 움직일 때 얼마나 흔들리는지 아직 잴 수 없습니다.</div>','',''
    elif abs(m['r'])>=.7 and m['b']<-.5:
        k=abs(m['b']); big=f'1%p에 약 {k:.0f}%' if k>=3 else f'1%p에 약 {k:.1f}%'; w=min(100,k*4); z=f'{k:.0f}%' if k>=3 else f'{k:.1f}%'
        body='<div style="margin-top:10px">'+bar('이자 1%p 오르면',w,'−'+z)+bar('이자 1%p 내리면',w,'+'+z)+'</div>'+('<div class="wn">⚠ 채권이라도 주식만큼 내릴 수 있습니다.</div>' if k>=10 else '')
        more=f'<div class="m">새로 나오는 채권이 이자를 더 주면, 이자를 적게 주는 옛 채권은 값이 내려갑니다. 만기가 길수록 더 크게 움직입니다.</div><div class="s" style="margin-top:8px">{m["n"]}달 동안 {key} 이자와 이 ETF가 같이 움직인 폭으로 쟀습니다.'+('' if m['hedge'] else ' 환율이 움직인 몫은 빼고 쟀습니다.')+'</div>'
    elif m['vol']<.2: big='거의 흔들리지 않음'; body='<div class="s">금리가 움직여도 값이 거의 그대로였습니다. 예금처럼 조금씩 쌓이는 ETF입니다.</div>'; more=''
    else: big='뚜렷하지 않음'; body=f'<div class="s">{key} 이자와 같이 움직이지 않았습니다. 회사가 돈을 못 갚을 걱정처럼 다른 것에 더 흔들립니다.</div>'; more=''
    t='채권은 싸다·비싸다 대신, 얼마나 흔들리고 얼마를 주는지를 봅니다.'
    B=head(n,'재지 않음','nb',t)+cd('이자가 바뀌면 얼마나 움직이나',big,body,more)
    B+=cd(f'{key} 이자',f'{now[1]:.2f}%',monthly(H,f'{now[1]:.1f}%',H[0][0][:4]+'년',d(now[0]))+f'<div class="s">10년 중 낮은 쪽에서 {pc}% 자리</div>','<div class="m">이자가 높을 때 사면 앞으로 받을 이자가 많습니다. 하지만 여기서 더 오르면 값은 또 내려갑니다. 이자가 어디까지 오를지는 알 수 없습니다.</div>')
    s=since(c)[0]
    if dy: s=s.replace('</div><details>',f'</div><div class="s">최근 1년에 가격의 {dy:.1f}%를 나눠 줬습니다.</div><details>',1)
    if m['us'] and c in KR: s+=cd('환율','막아 둠' if m['hedge'] else '그대로 받음','<div class="s">'+('달러 값이 바뀌어도 영향을 거의 받지 않습니다. 대신 막는 비용이 듭니다.' if m['hedge'] else '달러가 오르면 그만큼 더 벌고, 내리면 그만큼 잃습니다.')+'</div>')
    return B+s+(cost(c,n) if c in KR else uscost(c))
PROXY={'DOWJONESU.S.DIVIDEND100':('SCHD','슈왑 미국 배당 ETF(SCHD)'),'S&P500DIVIDENDARISTOCRATS':('NOBL','NOBL'),'DOWJONESU.S.SELECTDIVIDEND':('DVY','DVY'),'WISDOMTREEU.S.QUALITYDIVIDENDGROWTH':('DGRW','DGRW')}
def proxy(c):
    b=re.sub(r'\s|\(.*?\)|PRICERETURN|INDEX|지수','',((info(c) or {}).get('etfBaseIndex') or '').upper()); return next((v for k,v in PROXY.items() if b.startswith(k)),None)
def jpx():   # 일본거래소가 달마다 내는 프라임 시장 PBR(시가총액 가중). 소수 첫째 자리까지만 나온다
    import openpyxl; os.makedirs('jpx',exist_ok=True); p='jpx/_list.html'
    if not os.path.exists(p) or time.time()-os.path.getmtime(p)>5*86400: open(p,'w').write(dart.get('https://www.jpx.co.jp/markets/statistics-equities/misc/04.html'))
    R={}
    for u in sorted(set(re.findall(r'href="([^"]*perpbr(\d{6})\.xlsx)"',open(p).read()))):
        f=f'jpx/{u[1]}.xlsx'
        if not os.path.exists(f): subprocess.run(['curl','-sL','-m','40','-A','Mozilla/5.0','-o',f,'https://www.jpx.co.jp'+u[0]])
        try:
            num=lambda x:float(str(x).lstrip('=')) if x not in(None,'','-') else None
            for r in openpyxl.load_workbook(f,read_only=True,data_only=False).worksheets[0].iter_rows(values_only=True):
                if r[2] in('Prime','1st Section') and r[4]=='Composite':
                    k,l,m_,n_=[num(x) for x in r[10:14]]; v=k*m_/n_ if k and m_ and n_ and m_>0 else l   # 가중 PER × 순이익 합 ÷ 순자산 합 = 소수 둘째 자리까지의 PBR
                    if v and (not l or abs(v/l-1)<.06): R[u[1][:4]+'-'+u[1][4:]]=round(v,3)
                    elif l: R[u[1][:4]+'-'+u[1][4:]]=l
                    break
        except Exception: os.remove(f)
    return [[m,v] for m,v in sorted(R.items())]
def jpcard(c,n):
    R=cache('jpx/_series.json',5,jpx) or []; P=cache('jpx/_n225.json',.5,lambda:yahoo('^N225')[0])
    if len(R)<60 or (int(P[-1][0][:4])-int(R[-1][0][:4]))*12+int(P[-1][0][5:7])-int(R[-1][0][5:])>4: return None
    p0=[p for t,p in P if t[:7]<=R[-1][0]][-1]; v=R[-1][1]*P[-1][1]/p0; near=min(x for _,x in R)*1.1; pct=round(sum(x<v for _,x in R)/len(R)*100); z=ui.pband(pct,near,v); ch=ui.line(R,v,.8)[2]; yr=len(R)/12
    B=f'<div class="cd"><h1>{n}</h1><span class="bd {z[1]}">{z[0]}</span><div class="ru" style="height:22px;margin-top:14px"><i></i><em style="left:{pct}%;background:var(--b)"></em></div><div class="ln s" style="justify-content:space-between"><span>{yr:.0f}년 중 쌌던 때</span><span>비쌌던 때</span></div></div>'
    return B+cd('회사 재산의 몇 배 가격인가 (PBR)',f'{v:.2f}배',ui.svg(ch)+f'<div class="s">초록 선 {near:.2f}배가 바닥 근처<br>도쿄 시장 전체 값으로 어림</div>',(f'<div class="m">바닥 근처까지 <b>{(1-near/v)*100:.0f}% 더 내려가야</b> 합니다.</div>' if v>near else '<div class="m">이미 바닥 근처입니다.</div>')+f'<div class="s" style="margin-top:8px">일본거래소가 달마다 내는 프라임 시장(큰 회사 약 1,500곳) 전체의 PBR입니다. 이 ETF가 따르는 지수와 담은 회사가 조금 다릅니다. 지금 값은 {int(R[-1][0][:4])}년 {int(R[-1][0][5:])}월 값에 그 뒤 닛케이225 변화를 곱했습니다. '+('환율을 막아 둔 ETF입니다.' if '(H' in n else '엔화가 오르내린 만큼도 함께 움직입니다.')+'</div>')
def basket(c,n):   # 한국 회사 묶음: PBR
    p=f'b_{c}/out.json'
    if not os.path.exists(p) or time.time()-os.path.getmtime(p)>5*86400 :
        try: subprocess.run([sys.executable,os.path.join(HERE,'basket.py'),c],capture_output=True,timeout=900)
        except subprocess.TimeoutExpired: return None,'시간이 너무 오래 걸림'
    if not os.path.exists(p): return None,'담은 회사 목록을 읽지 못함'
    o=json.load(open(p)); r=o['res']; R=[x for x in o['R'][-120:] if x[2]>=.6]   # 너무 많은 회사가 빠진 달은 견주지 않는다
    if r['status']!='정상': return None,', '.join(r['why'])
    if len(R)<60: return None,f'10년 기록이 없음 ({len(R)}달)'
    v=r['pbr']; near=min(x[1] for x in R)*1.1; pct=round(sum(x[1]<v for x in R)/(len(R)-1)*100); z=ui.pband(pct,near,v); _,_n,ch=ui.line([[x[0],x[1]] for x in R[:-1]],v,.3)
    B=f'<div class="cd"><h1>{n}</h1><span class="bd {z[1]}">{z[0]}</span><div class="ru" style="height:22px;margin-top:14px"><i></i><em style="left:{pct}%;background:var(--b)"></em></div><div class="ln s" style="justify-content:space-between"><span>10년 중 쌌던 때</span><span>비쌌던 때</span></div></div>'
    B+=cd('회사 재산의 몇 배 가격인가 (PBR)',f'{v:.2f}배',ui.svg(ch)+f'<div class="s">초록 선 {near:.2f}배가 바닥 근처<br>지금 담은 회사로 과거를 계산한 어림</div>',(f'<div class="m">바닥 근처까지 <b>{(1-near/v)*100:.0f}% 더 내려가야</b> 합니다.</div>' if v>near else '<div class="m">이미 바닥 근처입니다.</div>')+f'<div class="kvs">{ui.kv("네이버 숫자와 맞은 비중",str(r["ok_weight"])+"%")}{ui.kv("지금 담은 회사로 과거를 계산","어림")}</div>')
    B+=next((cyc(C) for k,C in CYC if re.search(k,n) and '미국' not in n),''); return B,''
def own(c):   # 담은 한국 회사들이 실제로 주는 배당(네이버 배당수익률을 비중대로). 90% 넘게 확인될 때만
    H=[h for h in holdings(c) if '현금' not in h[0] and h[1]]; t=sum(h[1] for h in H); s=k=0
    if not H or len(H)>60: return None
    for n,w,_ in H:
        try:
            q=cache(f"auto/c_{re.sub(chr(92)+'W','',n)}.json",365,lambda:[i['code'] for i in json.loads(dart.get('https://ac.stock.naver.com/ac?target=stock&q='+urllib.parse.quote(n),None,1,True))['items'] if re.sub(r'\s','',i['name'])==re.sub(r'\s','',n)])
            z=cache(f'auto/s_{q[0]}.json',7,lambda:{x['key']:x['value'] for x in json.loads(dart.get(f'https://m.stock.naver.com/api/stock/{q[0]}/integration',None,1,True))['totalInfos']})
            v=z.get('배당수익률'); s+=w*(float(v.replace('%','')) if v and v[0].isdigit() else 0); k+=w
        except Exception: pass
    return s/k if k/t>=.9 else None
def paycard(c,mine):
    o=own(c)
    if o is None: return cd('주는 돈과 받는 돈','견주지 못함','<div class="s">담은 회사들의 배당을 다 확인하지 못했습니다. 배당률이 높다고 바로 좋다고 볼 수 없습니다.</div>'),None
    m=max(mine,o); over=mine-o>1
    return cd('주는 돈과 받는 돈',f'{mine-o:.1f}%p 더 줍니다' if over else '받은 만큼만 줍니다','<div style="margin-top:10px">'+bar('이 ETF가 준 돈',mine/m*100,f'{mine:.1f}%')+bar('담은 회사 배당',o/m*100,f'{o:.1f}%','g')+'</div>'+('<div class="wn">⚠ 받은 것보다 많이 주면 원금을 돌려주는 것일 수 있습니다.</div>' if over else '')),over
def generic(c,n,b,why,cls='nb'):
    s,T,w,y=since(c); p=''
    if kind(n)=='리츠':
        R=divrun(c+'.KS')['R']; p=paycard(c,R[-1][1])[0] if R else ''
    return head(n,b,cls,why)+s+p+hold(c)+cost(c,n)
def usidx(c,n):   # S&P500·나스닥100: PER 10년과 역DCF
    k='ndx' if '나스닥' in n else 'spx'; o=I[k]; v=o['cur']; pct,near,ch=ui.line(o['R'],v,.75); z=ui.pband(pct,near,v); zz=lambda p:'싼 편' if p<33 else '중간' if p<=67 else '비싼 편'; al=o.get('alt'); g=round(o['e1']*100)
    w=f'<div class="wn">⚠ 한 번뿐인 손익을 뺀 이익으로 재면 {al["per"]:.1f}배, {zz(al["pct"])}으로 나옵니다.</div>' if al and zz(al['pct'])!=zz(pct) else ''
    B=ui.top(n,z,pct)+cd('이익의 몇 배 가격인가 (PER)',f'{v:.1f}배',ui.svg(ch)+f'<div class="s">초록 선 {near:.1f}배가 바닥 근처</div>'+w,(f'<div class="m">바닥 근처까지 <b>{(1-near/v)*100:.0f}% 더 내려가야</b> 합니다.</div>' if v>near else '<div class="m">이미 바닥 근처입니다.</div>')+ui.rest(ch,'</svg>').replace(' (어림)','')+'<div class="s" style="margin-top:8px">회계 기준 이익(한 번뿐인 손익 포함)으로 잰 PER입니다.</div>')
    B+=cd('주가가 바라는 이익 성장 (역DCF)',f"해마다 {o['need']*100:.0f}% 넘게",'<div style="margin-top:10px">'+''.join(bar(a,max(o[x],0)*500,f'{o[x]*100:.0f}%',q) for a,x,q in [('주가가 바라는','need','b'),('지난 10년','g10','g'),('최근 5년','g5','g')])+f'</div><div class="wn">⚠ 올해 이익이 {g}% 늘었습니다(회계 기준). 꺾이면 비싼 값이 됩니다.</div>' if g>=o['g10']*150 else '<div style="margin-top:10px">'+''.join(bar(a,max(o[x],0)*500,f'{o[x]*100:.0f}%',q) for a,x,q in [('주가가 바라는','need','b'),('지난 10년','g10','g'),('최근 5년','g5','g')])+'</div>','<div class="m">이 가격에 사서 1년에 10%를 벌려면 이익이 10년 동안 이만큼은 늘어야 합니다. 이익이 꺾이면 지금 PER은 싸 보인 것일 수 있습니다.</div><div class="s" style="margin-top:8px">10년 뒤로는 해마다 3%씩 는다고 가정했습니다. "넘게"라고 쓴 이유는 회사가 크는 데 드는 돈을 빼지 않고 계산해서입니다. 그 돈까지 넣으면 더 빨리 늘어야 합니다.</div>')
    B+=cyc('미국 기업 이익')
    if '(H' in n: B=B.replace('달러가 오르면 원화로 산 사람은 그만큼 더 벌고, 달러가 10% 내리면 이 ETF도 약 10% 내립니다.','(H)가 붙은 ETF라 환율이 바뀌어도 영향을 거의 받지 않습니다. 대신 막는 비용이 듭니다.')
    return B+hold(c)+cost(c,n)
def k200card(c,n):   # 코스피200: 거래소가 낸 PBR 10년
    o=I['k200']; R=[[a[:4]+'-'+a[4:],b] if '-' not in a else [a,b] for a,b in o['R']]; v=o['cur']; pct,near,ch=ui.line(R,v,.6); z=ui.pband(pct,near,v)
    return ui.top(n,z,pct)+ui.pbr(v,R,near,'',ui.rest(ch,'</svg>').replace(' (어림)','')+f'<div class="s" style="margin-top:8px">한국은 반도체처럼 업황을 타는 회사가 많아 이익 대신 재산으로 잽니다. 한국거래소가 낸 코스피200의 PBR이고, 지금 값은 {int(R[-1][0][:4])}년 {int(R[-1][0][5:])}월 PBR에 그 뒤 가격 변화를 곱했습니다.</div>')+cyc('메모리 반도체')+hold(c)+cost(c,n)
def usbasket(c,n,o):   # 미국 회사 묶음: us_basket.py가 회사를 하나씩 더한 결과
    W=sorted(o['w'].items(),key=lambda a:-a[1]); nm=lambda t:KN.get(t,t); st=stocks(W,o['n'])
    if o.get('fit')=='잴 수 없음':
        young=[t for t in o['age'] if o['age'][t]<36]
        return head(n,'잴 수 없음','nb','싼지 비싼지 말할 기록이 없습니다.')+cd('왜 잴 수 없나',f"{o['loss']:.0f}%가 적자 회사",'<div style="margin-top:10px">'+bar('적자 회사',o['loss'],f"{o['loss']:.0f}%")+bar('상장 3년 안 됨',o['new'],f"{o['new']:.0f}%")+'</div>',f'<div class="m">이익이 없으면 PER을 잴 수 없고, 기록이 짧으면 지금이 싼 편인지 견줄 과거가 없습니다. 그래서 바닥 근처 선도 만들지 않았습니다.</div><div class="s" style="margin-top:8px">적자: {", ".join(nm(t) for t in o["neg"])}<br>상장 3년 안 됨: {", ".join(nm(t) for t in young)}</div>')+since(c)[0]+st
    R=[[x[0],x[1]] for x in o['R']]; p=R[-1][1]; E=[x[3] for x in o['R'] if x[3]]; ep=round(sum(x<E[-1] for x in E)/(len(E)-1)*100) if len(E)>1 else None
    _,near,ch=ui.line(R[:-1],p,.6); pct=round(sum(x<p for _,x in R)/(len(R)-1)*100); z=ui.pband(pct,near,p); chip='반도체' in n
    more=ui.cut(ui.rest(ch,'</svg>')+'</div>').replace(' (어림)','')+'<div class="kvs">'+(ui.kv('1년 이익의 몇 배 (PER)',f'{E[-1]:.1f}배 · 싼 쪽에서 {ep}%') if ep is not None else '')+ui.kv('네이버 숫자와 맞은 비중',f'{o["ok"]:.0f}%')+ui.kv('지금 담은 회사로 과거를 계산','어림')+f'</div><div class="s" style="margin-top:8px">{R[0][0][:4]}년에는 그때 상장돼 있던 회사만으로 계산해 지금 비중의 {100-o["R"][0][2]*100:.0f}%가 빠져 있습니다.</div>'
    return ui.top(n,z,pct,len(R)/12)+ui.pbr(p,R[:-1],near,'지금 담은 회사로 과거를 계산한 어림'+('</div><div class="wn">⚠ 호황이라 이익이 커서 PER로는 싸 보입니다.' if chip else ''),more).replace('<br></div>','</div>')+cyc('미국 반도체' if chip else '미국 기업 이익')+st
def divcard(n,o,pay,why,cur,bond_,years):   # 배당 ETF: 실제로 준 돈 ÷ 가격. 높을수록 싼 쪽
    R=[(x[0],x[1]) for x in o['R']]; v=[b for _,b in R]; p=v[-1]; q=sorted(v); m=len(v); hi=max(R,key=lambda x:x[1]); lo=min(R,key=lambda x:x[1]); med=q[m//2]; near=hi[1]/1.1; pct=round(sum(x>p for x in v)/(m-1)*100); z=('바닥 근처','gb') if p>=near else ('싼 편','gb') if pct<33 else ('중간','nb') if pct<=67 else ('비싼 편','ob')
    b0,t0=lo[1]*.92,hi[1]*1.04; X_=lambda k:6+306*k/(m-1); Y=lambda x:160-146*(x-b0)/(t0-b0); a1,b1=q[m//3],q[m*2//3]
    ys=sorted([[Y(near),f'{near:.1f}%','var(--gr)'],[Y(med),f'{med:.1f}%','var(--mut)'],[Y(p),f'{p:.1f}%','var(--b)']])
    for k in (1,2): ys[k][0]=max(ys[k][0],ys[k-1][0]+13)
    lab=''.join(f'<text x="318" y="{y+4:.1f}" style="font-size:12px;font-weight:700;fill:{c_}">{t}</text>' for y,t,c_ in ys); yr=''.join(f'<text class="t c" x="{X_(k):.0f}" y="178">{mo[:4]}</text>' for k,(mo,_) in enumerate(R) if mo[5:]=='01' and int(mo[:4])%2==0)
    ih,il=R.index(hi),R.index(lo); ym=lambda mo:f"{mo[:4]}년 {int(mo[5:])}월"
    ch=f'<svg viewBox="0 0 360 184" role="img" aria-label="배당수익률"><rect x="6" width="306" y="14" height="{Y(b1)-14:.1f}" fill="var(--gl)" opacity=".75"/><rect x="6" width="306" y="{Y(a1):.1f}" height="{160-Y(a1):.1f}" fill="light-dark(#fff1e0,#4a3210)" opacity=".75"/><line x1="6" x2="312" y1="{Y(med):.1f}" y2="{Y(med):.1f}" stroke="var(--mut)" stroke-dasharray="4 4"/><line x1="6" x2="312" y1="{Y(near):.1f}" y2="{Y(near):.1f}" stroke="var(--gr)" stroke-width="1.5"/><polyline fill="none" stroke="var(--b)" stroke-width="2" points="{" ".join(f"{X_(k):.1f},{Y(x):.1f}" for k,x in enumerate(v))}"/><circle cx="312" cy="{Y(p):.1f}" r="4.5" fill="var(--b)" stroke="var(--card)" stroke-width="2"/><circle cx="{X_(ih):.1f}" cy="{Y(hi[1]):.1f}" r="3.5" fill="var(--gr)"/><circle cx="{X_(il):.1f}" cy="{Y(lo[1]):.1f}" r="3.5" fill="var(--or)"/>{lab}{yr}</svg>'
    B=ui.top(n,z,pct,years)+cd('가격의 몇 %를 배당으로 주나',f'{p:.1f}%',ch+f'<div class="s">높을수록 싼 쪽. 초록 선 {near:.1f}%가 바닥 근처</div>',f'<div class="m">바닥 근처까지 가격이 <b>{(1-p/near)*100:.0f}% 더 내려가야</b> 합니다.</div><div class="kvs">{ui.kv("배당이 가장 후했던 때",f"{hi[1]:.1f}% ({ym(hi[0])})")}{ui.kv("가장 박했던 때",f"{lo[1]:.1f}% ({ym(lo[0])})")}{pay}</div><div class="s" style="margin-top:8px">{why}</div>')
    E=sorted((y,a) for y,a in o['year'].items() if int(y)>=2016); mx=max(a for _,a in E)
    if len(E)>=3:
        g=(E[-1][1]/E[0][1])**(1/(len(E)-1))-1; g1=E[-1][1]/E[-2][1]-1
        bs=''.join(f'<rect x="{8+k*33}" y="{110-a/mx*95:.1f}" width="25" height="{a/mx*95:.1f}" rx="5" fill="var(--{"b" if k==len(E)-1 else "bl"})"/><text class="t c" x="{20.5+k*33}" y="126">{y[2:]}</text>' for k,(y,a) in enumerate(E))
        w=f'<div class="wn">⚠ 올해는 {f"{abs(g1)*100:.0f}% 줄었습니다" if g1<0 else f"{g1*100:+.0f}%에 그쳤습니다"}.</div>' if g1<g/2 else ''
        B+=cd('배당이 해마다 늘었나',f'{len(E)-1}년 동안 해마다 {g*100:+.0f}%'.replace('-','−'),f'<svg viewBox="0 0 372 132" style="margin-top:8px">{bs}</svg>{w}',f'<div class="m">한 주가 1년에 준 배당입니다. {E[0][0]}년 {cur(E[0][1])}에서 {E[-1][0]}년 {cur(E[-1][1])}이 됐습니다.</div><div class="s" style="margin-top:8px">{bond_}</div>')
    return B
def build(c):
    n=next(x['itemname'] for x in L if x['itemcode']==c); k,note=decide(c,n); why=''
    stale=lambda key:head(n,'확인 못 함','nb','지수의 새 숫자를 받지 못했습니다. 묵은 숫자로는 싼지 말하지 않습니다.')+since(c)[0]+hold(c)+cost(c,n)
    if k=='미국 지수' and ('ndx' if '나스닥' in n else 'spx') in idx.STALE: B=stale(0)
    elif k=='한국 지수' and re.search(r'\s200(\s|TR|$)',n) and 'k200' in idx.STALE: B=stale(0)
    elif k=='미국 지수': B=usidx(c,n)
    elif k=='한국 지수' and re.search(r'\s200(\s|TR|$)',n) and '동일' not in n and '액티브' not in n: B=k200card(c,n)
    elif k in('한국 묶음','한국 지수') and official(c,n)[0] and idxcard(c,n,*official(c,n)):
        B=idxcard(c,n,*official(c,n))+hold(c)+cost(c,n)
    elif k=='해외 묶음' and cnidx(c,n) and (h:=cncard(c,n,*cnidx(c,n))): B=h+hold(c)+cost(c,n)
    elif k=='해외 묶음' and re.search(r'일본 ?(니케이|Nikkei|TOPIX)|니케이 ?225|TOPIX',n,re.I) and not re.search('반도체|리츠|테크|고배당|엔화',n) and (h:=jpcard(c,n)): B=h+hold(c)+cost(c,n)
    elif k in('한국 묶음','한국 지수'):
        B,why=basket(c,n) if len(holdings(c))<=70 else (None,'지수와 다르게 담는 액티브이고 담은 회사가 많음' if '액티브' in n else '담은 회사가 많아 지수 회사의 PBR 기록이 필요함')
        B=B+hold(c)+cost(c,n) if B else generic(c,n,'잴 수 없음',f'싼지 비싼지 말할 수 없습니다. ({why})')
    elif k=='미국 묶음':
        p=f'b_{c}/us.json'
        if not os.path.exists(p) or time.time()-os.path.getmtime(p)>5*86400:
            try: subprocess.run([sys.executable,os.path.join(HERE,'us_basket.py'),c],capture_output=True,timeout=900)
            except subprocess.TimeoutExpired: pass
        try:
            u=json.load(open(p)); assert u.get('status')
            if u['status']!='확인됨' and u.get('fit')!='잴 수 없음': raise ValueError(', '.join(u.get('why') or ['회사 재산 숫자가 다른 자료와 맞지 않음']))
            u['R']=[x for x in u['R'] if x[2]>=.6]; assert len(u['R'])>=60 or u.get('fit')=='잴 수 없음'; B=usbasket(c,n,u)+cost(c,n)
        except Exception as e: why=str(e)[:80] or type(e).__name__; B=generic(c,n,'확인 못 함','싼지 비싼지 말할 수 없습니다. (담은 회사 숫자를 다 맞춰 보지 못함)')
    elif k=='배당':
        o=divrun(c+'.KS'); R=o['R']; pr=proxy(c) if len(R)<60 else None; R0=R
        if pr: o=divrun(pr[0]); R=o['R']
        jumps=sum(1 for x,y in zip(R,R[1:]) if not .67<y[3]/x[3]<1.5)
        if len(R)>=60 and jumps>=5: why=f'배당 기록이 {jumps}번 튐'; B=generic(c,n,'잴 수 없음','해마다 주는 돈이 크게 들쭉날쭉해서, 배당률로는 싼지 말할 수 없습니다.')
        elif len(R)>=60:
            pc,over=paycard(c,R[-1][1]) if not pr else ('',False)
            if over: B=generic(c,n,'잴 수 없음','담은 회사의 배당보다 더 많이 주고 있어, 배당률로는 싼지 말할 수 없습니다.').replace('<div class="cd"><h2>담은',pc+'<div class="cd"><h2>담은',1)
            else: B=divcard(n,o,ui.kv('이 ETF가 최근 1년에 준 돈',(f'한 주에 {R0[-1][3]:,.0f}원 ({R0[-1][1]:.1f}%)' if R0 else '아직 1년이 안 됨')) if pr else ui.kv('최근 1년에 준 돈',f'한 주에 {R[-1][3]:,.0f}원'),(f'이 ETF는 기록이 짧아, 같은 지수를 따르는 {pr[1]}가 실제로 준 배당 기록으로 쟀습니다. ' if pr else '')+'받은 돈에서 세금 15.4%를 뗍니다(일반 계좌).',(lambda a:f'{a:.2f}달러') if pr else (lambda a:f'{a:,.0f}원'),'담은 회사들이 배당을 줄이면 이 돈도 줄 수 있습니다.',len(R)/12)+pc+hold(c)+cost(c,n)
        else: why=f'배당 기록 {len(R)}달'; B=generic(c,n,'잴 수 없음',f'배당 기록이 {len(R)}달뿐이라 싼 편인지 견줄 과거가 없습니다.' if R else '1년 치 배당 기록이 아직 없습니다.')
    elif k in('커버드콜','레버리지·인버스'):
        ix=next((v for p,v in [('나스닥100|나스닥',('133690','TIGER 미국나스닥100')),('S&P500',('360750','TIGER 미국S&P500')),('배당다우존스',('458730','TIGER 미국배당다우존스')),('코스닥150',('229200','KODEX 코스닥150')),('필라델피아반도체',('381180','TIGER 미국필라델피아반도체나스닥')),(r'30년국채',('453850','ACE 미국30년국채액티브(H)')),(r'2차전지',('305720','KODEX 2차전지산업')),(r'반도체',('091160','KODEX 반도체')),(r'\s200|KODEX (레버리지|인버스)|TIGER (레버리지|인버스)',('069500','KODEX 200'))] if re.search(p,n)),None)
        a=info(c); r=a.get('etfChaseEarningRate') or 1; r=-r if a.get('etfChaseEarningRateSymbol')=='-' else r
        t='주가가 오를 몫을 미리 팔아서 돈을 나눠 줍니다.' if k=='커버드콜' else f'하루 움직임의 {r:g}배를 따라갑니다. 오래 들고 있으면 {abs(r):g}배가 되지 않습니다.' if r>0 else f'지수가 내리면 오르는 ETF입니다. 하루 움직임의 {r:g}배를 따라갑니다.'.replace('-','−')
        B=head(n,'배당 ETF 아님' if k=='커버드콜' else '오래 들고 갈 것 아님','ob',t); s,T,w,y=since(c)
        if ix:
            P,D=px(ix[0]); P1,D1=px(c); a0=max(P[0][0],P1[0][0]); X_,Y_=tr(P1,D1,a0),tr(P,D,a0); A,B0=(X_[-1][1]-1)*100,(Y_[-1][1]-1)*100; mm=max(abs(A),abs(B0),1); WX,WY=mdd(X_)[0]*100,mdd(Y_)[0]*100; mw=max(abs(WX),abs(WY),1)
            big=f'{abs(B0-A):.0f}%p {"덜" if A<B0 else "더"} 벌었습니다' if k=='커버드콜' else f'지수 {f(B0)}일 때 {f(A)}'; x2='' if k=='커버드콜' else f'<div class="m">지수 ETF가 {f(B0)}일 때 {abs(r):g}배라면 {f(B0*r)}라고 생각하기 쉽지만, 실제로는 {f(A)}입니다. 날마다 배수를 다시 맞추기 때문에 오르내림이 심하면 깎입니다.</div>'
            B+=cd('받은 돈까지 합치면 누가 더 벌었나' if k=='커버드콜' else '오래 들고 있었다면',big,'<div style="margin-top:10px">'+bar('이 ETF',abs(A)/mm*100,f(A))+bar(ix[1],abs(B0)/mm*100,f(B0),'g')+f'</div><div class="m" style="margin-top:12px"><b>가장 크게 내렸을 때</b></div>'+bar('이 ETF',abs(WX)/mw*100,f(WX))+bar(ix[1],abs(WY)/mw*100,f(WY),'g')+f'<div class="s">{d(a0)}부터 견줌</div>',x2)
        else: why='견줄 지수 ETF를 못 정함'
        B+=s+('' if k!='커버드콜' else hold(c))+cost(c,n)
    elif k=='채권': B=bondcard(c,n)
    else:
        t={'해외 묶음':('잴 수 없음','여러 나라 회사가 들어 있어, 회사 재산을 한 기준으로 모으지 못했습니다.'),'혼합':('재지 않음','주식과 채권을 섞은 ETF입니다. 싼지 재려면 주식 쪽만 따로 봐야 합니다.'),'채권':('재지 않음','채권은 싸다·비싸다 대신, 얼마나 흔들리고 얼마를 주는지를 봅니다.'),'리츠':('재지 않음','건물에서 나오는 돈을 나눠 줍니다. 주는 돈이 번 돈보다 많으면 원금을 돌려주는 것입니다.'),'금·원자재':('재지 않음','이익도 배당도 없어 싼지 잴 자가 없습니다.'),'통화':('재지 않음','환율을 따라갑니다. 싼지 잴 자가 없습니다.')}[k]
        B=generic(c,n,*t)
    if k=='한국 묶음' and '10년 중 쌌던 때' in B and os.path.exists(f'b_{c}/out.json') and '한국거래소가 낸' not in B:
        nn=len([x for x in json.load(open(f'b_{c}/out.json'))['R'][-120:] if x[2]>=.6])
        if nn<114: B=B.replace('10년 중 쌌던 때',f'{nn/12:.0f}년 중 쌌던 때')
    ms=next(x['marketSum'] for x in L if x['itemcode']==c)
    if ms<50: i=B.index('</div>',B.index('class="bd'))+0; B=B.replace('</span>',f'</span><div class="wn">⚠ 모인 돈이 {ms}억 원뿐입니다. 50억 원이 안 되면 거래소가 없앨 수 있습니다.</div>',1)
    return n,k,note,why,B
# ───────── 미국에 상장된 ETF ─────────
def uslist():   # 미국 거래소에 상장된 ETF 전체(나스닥이 날마다 내는 목록)
    t=subprocess.run(['curl','-s','-m','40','https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt'],capture_output=True).stdout.decode('utf-8','replace'); o={}
    for l in t.splitlines()[1:]:
        p=l.split('|')
        if len(p)>7 and p[5]=='Y' and p[7]=='N': o[p[1]]=p[2]
    return o if len(o)>1000 else None
USL=cache('uslist.json',7,uslist) or {}
def usweb(t):   # 공식 자료(SEC)에 없을 때만 쓰는 공개 페이지(stockanalysis.com). 쓰면 카드에 그렇다고 적는다
    def g():
        h=subprocess.run(['curl','-sL','-m','30','-A','Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36',f'https://stockanalysis.com/etf/{t.lower().replace(".","-")}/'],capture_output=True).stdout.decode('utf-8','replace')
        if 'Expense Ratio' not in h: return None
        td=lambda k:(re.search(re.escape(k)+r'</td><td[^>]*>([^<]*)',h) or [0,''])[1].strip(); sp=lambda k:(re.search(r'>'+re.escape(k)+r'</span>\s*<span[^>]*>([^<]*)',h) or [0,''])[1].strip(); num=lambda x:float(re.sub(r'[^\d.\-]','',x)) if re.search(r'\d',x or '') else None
        au=td('Assets'); aum=num(au)*({'T':1e6,'B':1e3,'M':1,'K':1e-3}.get(au[-1:],1e-6)) if num(au) is not None else None   # 백만 달러
        top=[(html_un(n_),s_.lstrip('$'),float(w)) for n_,s_,w in re.findall(r'\{n:"([^"]*)",s:"([^"]*)",as:"([\d.]+)%"\}',h)]
        nm=re.search(r'<h1[^>]*>([^<]*?)\s*\(',h)
        return dict(name=html_un(nm.group(1)).strip() if nm else '',fee=num(td('Expense Ratio')),aum=aum,index=sp('Index Tracked'),cls=sp('Asset Class'),cat=sp('Category'),region=sp('Region'),provider=sp('Provider'),yld=num(td('Dividend Yield')),pe=num(td('PE Ratio')),n=num(td('Holdings')),top=top)
    return cache(f'auto/us2_{t}.json',7,g) or {}
html_un=lambda x:x.replace('\\u0026','&').replace('&amp;','&').replace('&#x27;',"'").replace('&#39;',"'")
USLEV=re.compile(r'\b-?\d(\.\d+)?X\b|UltraPro|Ultra(?![- ]?Short (Term|Dur|Bond|Income|Treasury|Muni|Municipal|Maturity|Corporate|Investment))|\bInverse\b|\bBear\b|\bBull\b|ProShares Short(?! ?Term)|Leveraged|Daily Target|T-REX|Tradr',re.I)
USOPT=re.compile(r'Covered Call|Buy-?Write|Premium Income|Premium Yield|Option Income|Options? Strategy|YieldMax|0DTE|Buffer|Defined Outcome|Target Income|Autocallable|Hedged Equity|Collar|Put ?Write|Income Strategy|Enhanced Income|High Income|Weekly ?Pay|YieldBOOST|Tail Risk|Downside Convexity|Structured Outcome|Defined (Protection|Income|Wealth)|Barrier|Floor\d*\b|Accelerat',re.I)
def uskind(t,n,a):
    cls,cat,ix=a.get('cls',''),a.get('cat',''),a.get('index','')
    if cls=='Currency' and not USLEV.search(n) and not re.search('Leveraged|Inverse',cat) and not re.search(r'Bitcoin|\bEther(eum)?\b|Crypto|Solana|XRP|Digital Asset',n+' '+cat,re.I): return '통화'   # 달러 지수 ETF는 분류가 'Trading--'이라 레버리지로 잘못 잡혔다
    if USLEV.search(n) or re.search('Leveraged|Inverse|Trading--',cat): return '레버리지·인버스'
    if USOPT.search(n) or re.search('Derivative Income|Defined Outcome|Options|Equity Hedged',cat): return '커버드콜'
    if re.search('Long-Short|Market Neutral|Event Driven|Multistrategy|Managed Futures',cat) or re.search(r'Managed Futures|Long[-/ ]Short|Market Neutral|Absolute Return|Merger Arbitrage',n): return '혼합'
    if re.search(r'Bitcoin|\bEther(eum)?\b|Crypto|Solana|XRP|Blockchain Asset|Digital Asset',n+' '+cat,re.I) and cls!='Equity': return '금·원자재'
    if cls=='Commodity' or cls!='Equity' and re.search(r'\bGold\b(?! Miners)|Silver(?! Miners)|Oil Fund|Commodit|Platinum|Palladium|\bCopper\b(?! Miners)|(Electricity|Carbon|Natural Gas|\bOil\b|Wheat|Corn|Soybean|Sugar|Uranium|Agriculture)[\w ]*(Futures|Strategy|Fund)',n): return '금·원자재'
    nb=re.search(r'\bBonds?\b|Treasury|Treasuries|T-Bill|Municipal|Tax-Free|Aggregate|Corporate|Floating Rate|TIPS\b|Mortgage-Backed|\bMBS\b|Loan|CLO\b|Money Market|Fixed Income|High Yield|Credit\b|Core Plus|Ultra-Short Income|Duration',n) and not re.search(r'Mortgage Real Estate|REIT',n)
    if cls!='Equity' and re.search(r'S&P 500|Nasdaq[- ]100',n,re.I) and not nb: return '혼합'   # 지수 이름을 달았지만 주식을 직접 담지 않은 것(선물·옵션으로 흉내)
    if cls=='Fixed Income' or nb and cls!='Fixed Income' and not re.search(r'Dividend|Equity',n): return '채권'   # 채권 ETF를 담은 ETF는 보고서에 주식으로 나오므로 이름을 따른다
    if cls=='Currency': return '통화'
    if cls=='Mixed' and any(re.search(p,n,re.I) for p,_,_ in USIDX): return '해외 묶음'
    if cls in('Asset Allocation','Multi-Asset','Alternatives','Mixed') or re.search('Allocation|Target Date|Multi-Asset',n+cat): return '혼합'
    if re.search(r'Real Estate',cat) or (not cat and re.search(r'Real Estate|REIT',n)): return '리츠'
    if re.fullmatch(r'S&P 500( Index)?',ix.strip()) or t in('SPY','IVV','VOO','SPLG','SPYM') or re.fullmatch(r'(?:[\w.&\-]+ ){1,3}(?:Core |Portfolio )?S&P 500(?: Index)?(?: ETF)?(?: Trust)?',n.replace('&amp;','&')): return '미국 지수'
    if re.fullmatch(r'NASDAQ[- ]100( Index)?',ix.strip(),re.I) or t in('QQQ','QQQM') or re.fullmatch(r'(?:[\w.&\-]+ ){1,3}Nasdaq[- ]100(?: Index)?(?: ETF)?',n,re.I): return '미국 지수'
    if re.search(r'Dividend|\bDiv\b|Equity Income|Shareholder Yield',n): return '배당'   # 'Vanguard Div Appreciation'처럼 줄여 쓴 이름
    reg=a.get('region','')
    if reg and reg not in('North America','United States'): return '해외 묶음'
    if re.search(r'Japan|China|India|Korea|Germany|Europe|Emerging|International|Intl|EAFE|Global|World|ex[- ]U\.?S|Developed|Asia|Latin|Brazil|Taiwan|Mexico|Canada|\bU\.?K\.?\b|Vietnam|Frontier|ACWI|Foreign',re.sub(r'^Global X ','',n)) or re.search('Foreign|World|Global|Emerging|Europe|Japan|China|India|Pacific|Latin',cat): return '해외 묶음'
    return '미국 묶음' if cls in('Equity','') else '혼합'
USIDX=[(r'Nikkei 225|TOPIX|MSCI Japan(?! Small)|JPX-Nikkei','jp','일본'),(r'CSI 300','SH000300','중국 CSI300'),(r'MSCI China(?! A\b| Small| All)','CSI716567','MSCI 중국'),(r'CSI Overseas China Internet|CSI China Internet','CSIH11136','중국 인터넷'),(r'CSI 500\b','SH000905','중국 CSI500'),(r'STAR (Market )?50|Science and Technology Innovation Board 50','SH000688','중국 과창판50'),(r'ChiNext','SZ399006','중국 창업판'),(r'Hang Seng TECH','HKHSTECH','항셍테크'),(r'Hang Seng China Enterprises|FTSE China 50|China Large-Cap','HKHSCEI','항셍중국기업(H주)'),(r'MSCI India(?! Small)|Nifty 50','935600','MSCI 인도'),(r'\bDAX\b','GDAXI','독일 DAX'),(r'MSCI (South )?Korea','k200','코스피200')]
def usnport(t):   # SEC에 분기마다 내는 보유 종목 보고서(N-PORT). 이름, 수량, 비중, 주식·채권 구분, 나라
    def g():
        ua=os.environ.get('SEC_CONTACT','buffett-village contact@example.com'); get=lambda u:subprocess.run(['curl','-s','-m','90','--compressed','-A',ua,u],capture_output=True).stdout.decode('utf-8','replace')
        mf=cache('uscache/_mf.json',30,lambda:json.loads(get('https://www.sec.gov/files/company_tickers_mf.json'))); row=next((x for x in mf['data'] if x[3]==t),None)
        if not row: return None
        a0=(dt.date.today()-dt.timedelta(330)).isoformat(); u_=f'https://efts.sec.gov/LATEST/search-index?q=%22{row[1]}%22&forms=NPORT-P&dateRange=custom&startdt={a0}&enddt={dt.date.today().isoformat()}'; H=[]
        for _ in range(3):
            try: H=json.loads(get(u_))['hits']['hits']; break
            except Exception: time.sleep(3)
        if not H: return None
        h=max(H,key=lambda h:h['_source'].get('period_ending') or ''); x=get(f"https://www.sec.gov/Archives/edgar/data/{int(h['_source']['ciks'][0])}/{h['_id'].split(':')[0].replace('-','')}/primary_doc.xml")
        if f'<seriesId>{row[1]}' not in x: return None
        v=lambda b,k:(re.search(f'<{k}>([^<]*)',b) or [0,None])[1]; R=[]
        for b in re.findall(r'<invstOrSec>(.*?)</invstOrSec>',x,re.S):
            try: R.append([html_un(v(b,'name') or ''),float(v(b,'balance') or 0),float(v(b,'pctVal') or 0),v(b,'assetCat') or ('DRV' if '<derivativeInfo>' in b else ''),v(b,'invCountry'),v(b,'units'),(re.search(r'<isin value="([A-Z0-9]{12})"',b) or [0,None])[1] or v(b,'cusip')])
            except ValueError: pass
        return dict(asof=h['_source'].get('period_ending'),name=html_un(v(x,'seriesName') or ''),net=float(v(x,'netAssets') or 0),H=sorted(R,key=lambda r:-r[2]))
    return cache(f'auto/np4_{t}.json',20,g) or {}
def secfee(t):   # 1년 보수: 운용사가 SEC에 낸 투자설명서(485BPOS·497)의 숫자. 깎아 준 뒤의 값을 먼저 쓴다
    ua=os.environ.get('SEC_CONTACT','buffett-village contact@example.com'); get=lambda u:subprocess.run(['curl','-s','-m','90','--compressed','-A',ua,u],capture_output=True).stdout.decode('utf-8','replace')
    mf=cache('uscache/_mf.json',30,lambda:json.loads(get('https://www.sec.gov/files/company_tickers_mf.json'))); row=next((x for x in mf['data'] if x[3]==t),None)
    if not row: return None
    cik,cls=row[0],row[2]; p=f'uscache/fee_{cik}.json'; os.makedirs('uscache',exist_ok=True); M=json.load(open(p)) if os.path.exists(p) else {'seen':[],'fee':{},'t':0}
    if cls in M['fee'] or time.time()-M.get('t',0)<20*86400 and M.get('done'): return M['fee'].get(cls)
    try: s_=json.loads(get(f'https://data.sec.gov/submissions/CIK{cik:010d}.json'))['filings']['recent']
    except Exception: return M['fee'].get(cls)
    old=(dt.date.today()-dt.timedelta(500)).isoformat(); L_=[(d_,a_) for f_,d_,a_ in zip(s_['form'],s_['filingDate'],s_['accessionNumber']) if f_ in('485BPOS','497') and d_>=old and a_ not in M['seen']]
    for d_,a_ in L_[:60]:
        base=f'https://www.sec.gov/Archives/edgar/data/{cik}/{a_.replace("-","")}'
        try:
            X=[f_['name'] for f_ in json.loads(get(base+'/index.json'))['directory']['item'] if f_['name'].endswith('_htm.xml')]; x=get(base+'/'+X[0]) if X else ''
        except Exception: continue
        C={}
        for i_,b_ in re.findall(r'<(?:xbrli:)?context id="([^"]+)">(.*?)</(?:xbrli:)?context>',x,re.S):
            m_=re.search(r'(C\d{9})Member',b_)
            if m_: C[i_]=m_.group(1)
        for tag,k in (('ExpensesOverAssets',1),('NetExpensesOverAssets',0)):
            for c_,v_ in re.findall(r'<(?:rr|oef):'+tag+r'\b[^>]*contextRef="([^"]+)"[^>]*>([\d.]+)<',x):
                if c_ in C and C[c_] not in M['fee'].get('_lock',{}): e=M['fee'].setdefault(C[c_],[None,None,d_]); e[k]=round(float(v_)*100,4) if e[2]==d_ else e[k]
        M['seen'].append(a_); time.sleep(.15)
        if cls in M['fee']: break
    else: M['done']=True
    M['t']=time.time(); json.dump(M,open(p,'w')); return M['fee'].get(cls)
def usinfo(t):   # 공식 자료 먼저: 이름·규모·담은 종목은 SEC 보유 종목 보고서, 보수는 SEC 투자설명서. 없을 때만 공개 페이지
    def g():
        np_=usnport(t)
        if not np_ or not np_.get('H'):
            a=usweb(t); a and a.update(src='web'); return a or None
        H=np_['H']; tw=sum(h[2] for h in H if h[2]>0 and h[3]!='STIV') or 1; eq=sum(h[2] for h in H if h[3]=='EC' and h[2]>0)/tw; db=sum(h[2] for h in H if h[3] in('DBT','ABS-MBS','ABS-CBDO','ABS-O','LON') and h[2]>0)/tw   # STIV(빌려준 주식의 담보 현금 등)는 뺀다
        us=sum(h[2] for h in H if h[3]=='EC' and h[4]=='US' and h[2]>0)/max(1e-9,sum(h[2] for h in H if h[3]=='EC' and h[2]>0))
        top=[h for h in H if h[3]=='EC' and h[5]=='NS'][:10]; tk=figi([h[6] for h in top]) if top else {}; f_=secfee(t); fee=None if not f_ else f_[0] if f_[0] is not None else f_[1]; fs='SEC'
        if fee is None: fee=(usweb(t) or {}).get('fee'); fs='web'
        P,D=px(t); y0=(dt.date.today()-dt.timedelta(365)).isoformat(); yl=sum(v for d_,v in D if d_>=y0)/P[-1][1]*100 if P else None
        nq=USL.get(t,''); sn=np_.get('name') or ''; nm=nq if (not sn or ('ETF' not in sn and 'ETF' in nq)) and len(nq)>14 else sn or nq
        return dict(src='SEC',feesrc=fs,asof=np_['asof'],name=nm,fee=fee,aum=np_['net']/1e6,index='',cls='' if eq+db<.2 else 'Equity' if eq>=.8 else 'Fixed Income' if db>=.8 else 'Mixed',cat='',region='' if eq+db<.2 else 'North America' if eq<.5 or us>=.8 else 'Global',yld=yl,n=len([h for h in H if h[2]>0]),top=[(h[0].title() if h[0].isupper() else h[0],tk.get(h[6]) or '',h[2]) for h in top] if eq>=.5 else [])
    return cache(f'auto/us3_{t}.json',7,g) or {}
def figi(C):   # 증권 고유번호(ISIN, 없으면 CUSIP) → 미국에서 거래되는 티커. OpenFIGI 공개 창구(열쇠 없이 1분 25번, 한 번에 10개)
    p='uscache/_figi.json'; os.makedirs('uscache',exist_ok=True); M=json.load(open(p)) if os.path.exists(p) else {}; todo=[c for c in dict.fromkeys(C) if c and c not in M and c!='N/A']
    for i in range(0,len(todo),10):
        q=todo[i:i+10]
        for _ in range(3):
            o=subprocess.run(['curl','-s','-m','30','-X','POST','https://api.openfigi.com/v3/mapping','-H','Content-Type: application/json','-d',json.dumps([{'idType':'ID_ISIN' if len(c)==12 else 'ID_CUSIP','idValue':c,'exchCode':'US'} for c in q])],capture_output=True).stdout.decode('utf-8','replace')
            try: J=json.loads(o); assert isinstance(J,list) and len(J)==len(q); break
            except Exception: J=None; time.sleep(8)
        if J is None: break
        for c,x in zip(q,J): M[c]=next((d['ticker'].replace('/','-') for d in x.get('data',[]) if d.get('securityType2')=='Common Stock' or d.get('marketSector')=='Equity'),None)
        json.dump(M,open(p,'w')); time.sleep(2.6)
    return M
def usstocks(t,a):   # 담은 회사: 공개 페이지의 상위 종목(비중 포함)
    W=[(n_[:26] if (not s_ or s_.startswith('!') or '/' in s_) else s_,w) for n_,s_,w in a.get('top',[]) if (s_ or n_) and w]
    return stocks(W,int(a.get('n') or len(W))) if len(W)>=3 else ''
def uscost(t):
    a=usinfo(t); fee=a.get('fee')
    return cd('1년 보수',f'{fee:g}%' if fee is not None else '확인 못 함','<div class="s">'+('운용사가 미국 증권거래위원회(SEC)에 낸 투자설명서의 숫자입니다. ' if a.get('feesrc')=='SEC' else '공식 자료에서 찾지 못해 공개 사이트(stockanalysis.com) 값을 적었습니다. ' if fee is not None else '')+'그 밖의 운영 비용까지 넣은 숫자입니다. ETF가 주식을 사고파는 비용은 미국에 같은 기준의 공시가 없어 빠져 있습니다. 한국에서 사면 환전 비용과 세금(배당 15%, 매매차익 22%)이 따로 듭니다.</div>')
def usbondname(n):   # 영어 이름에서 만기를 읽어 한국어 규칙(bond.pick)이 알아듣게 바꾼다
    if re.search(r'20\+|25\+|Long[- ]Term|Long Treasury|Extended Duration|30 Year|STRIPS',n,re.I): return '국채 30년'
    if re.search(r'0-1|0-3 Month|1-3 Month|T-Bill|Ultra[- ]?Short|Floating|Money Market|1-3 Year|Short[- ]Term|Short Treasury|Short Duration|0-5',n,re.I): return '단기 2년'
    return '10년'
def usgeneric(t,n,b,why,cls='nb'): return head(n,b,cls,why)+since(t)[0]+usstocks(t,usinfo(t))+uscost(t)
def usbuild(t):
    a=usinfo(t); full=re.sub(r'\s*\((R|TM)\)|®|™','',a.get('name') or USL[t]); n=re.sub(r' (ETF|Fund|Trust|Shares)( Trust)?(, Series \d+)?$','',full) if len(full)>34 else full; k=uskind(t,full,a); why=''; ix=a.get('index','')
    if k=='미국 지수':
        key='ndx' if re.search('NASDAQ',ix+full,re.I) or t in('QQQ','QQQM') else 'spx'
        if key in idx.STALE: B=usgeneric(t,n,'확인 못 함','지수의 새 숫자를 받지 못했습니다. 묵은 숫자로는 싼지 말하지 않습니다.')
        else: B=usidx(t,n+(' 나스닥' if key=='ndx' and '나스닥' not in n else '')).replace(n+' 나스닥',n)
    elif k=='해외 묶음' and (m:=next(((key,nm) for p,key,nm in USIDX if re.search(p,ix+' '+full,re.I)),None)):
        if m[0]=='jp': h=jpcard(t,n)
        elif m[0]=='k200': o=I['k200']; R=[[x[:4]+'-'+x[4:],y] if '-' not in x else [x,y] for x,y in o['R']]; v=o['cur']; pct,near,ch=ui.line(R,v,.6); h=ui.top(n,ui.pband(pct,near,v),pct)+ui.pbr(v,R,near,'비슷한 지수로 어림','<div class="s" style="margin-top:8px">담은 회사가 많이 겹치는 코스피200의 PBR(한국거래소)로 어림했습니다.</div>') if 'k200' not in idx.STALE else None
        else: h=cncard(t,n,*m)
        B=(h.replace('환율을 막아 둔 ETF입니다.','').replace('한국 돈으로 산 ETF라 그 나라 돈이 오르내린 만큼도 함께 움직입니다.','달러로 산 ETF라 그 나라 돈이 달러에 견줘 오르내린 만큼도 함께 움직입니다.').replace('엔화가 오르내린 만큼도 함께 움직입니다.','엔화가 달러에 견줘 오르내린 만큼도 함께 움직입니다.')+usstocks(t,a)+uscost(t)) if h else usgeneric(t,n,'확인 못 함','지수의 새 숫자를 받지 못했습니다.')
        if h and re.search('Hedged',full): B=re.sub(r'<div class="s"[^>]*>[^<]*오르내린 만큼도 함께 움직입니다\.</div>','<div class="s">환율을 막아 둔 ETF입니다.</div>',B)
        if h and not re.search(r'Nikkei 225|TOPIX|CSI 300|Hang Seng|MSCI India|\bDAX\b|MSCI China|CSI Overseas|CSI China Internet|CSI 500|STAR|ChiNext',ix+' '+full): B=B.replace('</span>',f'</span><div class="s">따르는 지수와 많이 겹치는 {m[1]} 지수의 기록으로 어림했습니다.</div>',1)
    elif k=='미국 묶음':
        np_=usnport(t); H=[h for h in np_.get('H',[]) if h[3]=='EC' and h[5]=='NS']; tw=sum(h[2] for h in H); us=sum(h[2] for h in H if h[4]=='US')
        if not H or tw<90: why='SEC 보유 종목 보고서를 못 읽음' if not H else f'주식이 {tw:.0f}%뿐'; B=usgeneric(t,n,'잴 수 없음',f'싼지 비싼지 말할 수 없습니다. ({why})')
        elif us/tw<.8: why=f'미국 회사가 {us/tw*100:.0f}%'; B=usgeneric(t,n,'잴 수 없음','여러 나라 회사가 들어 있어, 회사 재산을 한 기준으로 모으지 못했습니다.')
        else:
            Hc=H[:320]; cv=sum(h[2] for h in Hc)/tw
            if cv<.85 and len(H)<=520: Hc=H; cv=1   # 고르게 나눠 담은 묶음(동일비중)은 520곳까지 모두 더한다
            if cv<.85: why=f'회사가 {len(H)}곳'; B=usgeneric(t,n,'잴 수 없음',f'담은 회사가 {len(H):,}곳이라 하나씩 더하지 못했습니다. 큰 320곳을 더해도 {cv*100:.0f}%뿐입니다.')
            else:
                p=f'b_{t}/us.json'; os.makedirs(f'b_{t}',exist_ok=True)
                if not os.path.exists(p) or time.time()-os.path.getmtime(p)>5*86400:
                    tk=figi([h[6] for h in Hc]); json.dump([[h[0],h[1],tk.get(h[6]),h[2]] for h in Hc],open(f'b_{t}/holdings.json','w'))
                    print(f'{t}: 담은 회사 {len(Hc)}곳의 장부를 하나씩 받습니다. 처음에는 몇 분에서 수십 분 걸립니다.',file=sys.stderr,flush=True)
                    try: subprocess.run([sys.executable,os.path.join(HERE,'us_basket.py'),t],capture_output=True,timeout=2400)
                    except subprocess.TimeoutExpired: pass
                try:
                    if not os.path.exists(p): raise ValueError('회사 숫자를 시간 안에 다 받지 못함')
                    u=json.load(open(p)); assert u.get('status')
                    if u['status']!='확인됨' and u.get('fit')!='잴 수 없음': raise ValueError(', '.join(u.get('why') or ['숫자가 다른 자료와 맞지 않음']))
                    u['R']=[x for x in u['R'] if x[2]>=.6]; assert len(u['R'])>=60 or u.get('fit')=='잴 수 없음'; B=usbasket(t,n,u).replace('모두 ',f"{np_['asof'][:7].replace('-','년 ')}월 말 보고서 · 큰 ",1)+uscost(t)
                except Exception as e: why=str(e)[:80] or type(e).__name__; B=usgeneric(t,n,'확인 못 함','싼지 비싼지 말할 수 없습니다. (담은 회사 숫자를 다 맞춰 보지 못함)')
    elif k=='배당':
        o=divrun(t); R=o['R']; jumps=sum(1 for x,y in zip(R,R[1:]) if not .67<y[3]/x[3]<1.5)
        if len(R)>=60 and jumps<5: B=divcard(n,o,ui.kv('최근 1년에 준 돈',f'한 주에 {R[-1][3]:.2f}달러'),'한국에서 사면 받은 돈에서 세금 15%를 뗍니다.',lambda x:f'{x:.2f}달러','담은 회사들이 배당을 줄이면 이 돈도 줄 수 있습니다.',len(R)/12).replace('달러이 됐습니다','달러가 됐습니다')+usstocks(t,a)+uscost(t)
        else: why=f'배당 기록 {len(R)}달, 튐 {jumps}'; B=usgeneric(t,n,'잴 수 없음',f'배당 기록이 {len(R)}달뿐이라 싼 편인지 견줄 과거가 없습니다.' if len(R)<60 else '해마다 주는 돈이 크게 들쭉날쭉해서, 배당률로는 싼지 말할 수 없습니다.')
    elif k in('커버드콜','레버리지·인버스'):
        ux=next((v for p,v in [(r'QQQ|Nasdaq[- ]?100|NDX|Nasdaq.*Premium','QQQ'),(r'S&P ?500|SPX|\bSPY\b|^JPMorgan Equity Premium Income|U\.S\. (Large Cap|Equity) ','SPY'),(r'Russell 2000','IWM'),(r'Dow Jones Industrial|Dow 30','DIA'),(r'Semiconductor','SOXX'),(r'20\+ Year Treasury','TLT')] if re.search(p,full+' '+ix,re.I)),None)
        if not ux and (m1:=re.search(r'Daily ([A-Za-z]{1,5}) (?:Bull|Bear)|(?:Long|Short) ([A-Za-z]{1,5}) Daily|\b([A-Za-z]{2,5}) (?:Option Income|WeeklyPay|2x Daily)|YieldBOOST ([A-Za-z]{2,5})\b|\(([A-Z]{1,5})\)',full)):
            cand=next(x for x in m1.groups() if x).upper()
            if cand not in('MSCI','FTSE','NYSE','ETF','USD','VIX','FANG','AI','EV','US','ADR'):
                try: px(cand); ux=cand
                except Exception: pass
        B=head(n,'배당 ETF 아님' if k=='커버드콜' else '오래 들고 갈 것 아님','ob','주가가 오를 몫을 미리 팔거나 옵션을 써서 돈을 나눠 줍니다.' if k=='커버드콜' else '하루 움직임의 몇 배를 따라가거나 거꾸로 움직입니다. 오래 들고 있으면 그 배수가 되지 않습니다.'); s_=since(t)[0]
        if ux and ux!=t:
            P,D=px(ux); P1,D1=px(t); a0=max(P[0][0],P1[0][0]); X_,Y_=tr(P1,D1,a0),tr(P,D,a0); A,B0=(X_[-1][1]-1)*100,(Y_[-1][1]-1)*100; mm=max(abs(A),abs(B0),1); WX,WY=mdd(X_)[0]*100,mdd(Y_)[0]*100; mw=max(abs(WX),abs(WY),1)
            fb=lambda x:f'{x/100+1:,.0f}배로' if x>=1000 else f(x); B+=cd('받은 돈까지 합치면 누가 더 벌었나' if k=='커버드콜' else '오래 들고 있었다면',f'{abs(B0-A):.0f}%p {"덜" if A<B0 else "더"} 벌었습니다' if k=='커버드콜' else f'{ux} {fb(B0)}일 때 {fb(A)}','<div style="margin-top:10px">'+bar('이 ETF',abs(A)/mm*100,fb(A))+bar(ux,abs(B0)/mm*100,fb(B0),'g')+'</div><div class="m" style="margin-top:12px"><b>가장 크게 내렸을 때</b></div>'+bar('이 ETF',abs(WX)/mw*100,f(WX))+bar(ux,abs(WY)/mw*100,f(WY),'g')+f'<div class="s">{d(a0)}부터 견줌</div>')
        else: why='견줄 지수 ETF를 못 정함'
        B+=s_+uscost(t)
    elif k=='채권': B=bondcard(t,n)
    else:
        tx={'해외 묶음':('잴 수 없음','미국 밖 회사를 담았습니다. 이 지수의 10년 기록을 받을 곳을 찾지 못했습니다.'),'혼합':('재지 않음','주식과 채권 등을 섞은 ETF입니다. 싼지 재려면 주식 쪽만 따로 봐야 합니다.'),'리츠':('재지 않음','건물에서 나오는 돈을 나눠 줍니다.'),'금·원자재':('재지 않음','이익도 배당도 없어 싼지 잴 자가 없습니다.'),'통화':('재지 않음','환율을 따라갑니다. 싼지 잴 자가 없습니다.')}[k]
        B=usgeneric(t,n,*tx)
    au=a.get('aum')
    if au is not None and au<50: B=B.replace('</span>',f'</span><div class="wn">⚠ 모인 돈이 {au:,.0f}백만 달러뿐입니다. 작은 ETF는 운용사가 없앨 수 있습니다.</div>',1)
    return n,k,[],why,B
FOOT='지수: 바라는 수익률 10%, 10년 뒤 성장 3%로 계산. 바닥 근처 선 = 10년 중 가장 낮았던 값 × 1.1(배당은 가장 높았던 수익률 ÷ 1.1). 과거 값은 월말 기준. 사이클은 언제가 싼지 보는 참고이고 바닥 근처 선을 바꾸지 않습니다.<br>출처: 미국 지수 PER 단주안(회계 기준 이익, 실러 교수 자료와 연말 값 대조), 한국 지수 PBR 한국거래소(국가통계포털), 중국·인도 지수 PBR 단주안, 일본 PBR 일본거래소, 재무제표 전자공시(DART)·미국 증권거래위원회(SEC), 담은 종목 와이즈리포트, 보수·기초지수·배당 네이버, 주가와 환율 Yahoo, 금리와 물가 한국은행·미국 연준(FRED), TSMC 월 매출 FinMind. 사람이 읽어 적은 숫자(D램값, 탄산리튬값, S&amp;P500 이익, 조선·방산)는 originals.json에 날짜와 출처가 있습니다.'
def one(q):
    tick=bool(re.fullmatch(r'[A-Za-z.]{1,5}',q))   # 글자만 다섯 자 이하는 미국 티커로 본다. 한국 ETF 이름의 일부로 맞추지 않는다('O'가 'WON 200'에 걸리던 문제)
    c=q if q in KR else None if tick else next((x['itemcode'] for x in sorted(L,key=lambda x:len(x['itemname'])) if q.replace(' ','') in x['itemname'].replace(' ','')),None)
    if q.upper() in USL and q not in KR and re.fullmatch(r'[A-Za-z.]{1,5}',q): c=None   # 미국 티커를 그대로 쳤으면 그쪽이 먼저
    us=None if c else q.upper() if q.upper() in USL else next((t_ for t_,n_ in sorted(USL.items(),key=lambda x:len(x[1])) if len(q)>=5 and q.lower() in n_.lower()),None)
    if not c and not us: print(q,'→ 없는 ETF (한국과 미국 상장 목록에 없음)'); return None
    t=time.time(); n,k,note,why,B=build(c) if c else usbuild(us); c=c or us; TAB[n]=c if c in KR else None; bd=re.search(r'class="bd.*?>(.*?)<',B).group(1); print(f'{c} {n} | {k} | {bd} | {time.time()-t:.0f}초',note or '',why); return n,B
TAB={}
if __name__=='__main__':
    PG=[]
    for q in ARG:
        try:
            x=one(q)
            if x: PG.append(x); open(OUT,'w',encoding='utf-8').write(ui.page([(TAB.get(n) if LANG=='en' and TAB.get(n) else re.sub(r'^\S+ ','',n)[:10],B) for n,B in PG],I.get('spx',{}).get('t','')+' 종가 기준<br>'+FOOT))   # 하나 끝날 때마다 저장한다
        except Exception as e: import traceback; print(q,'오류',type(e).__name__,e,traceback.format_exc()[-400:])
    if PG: print('→',OUT)
