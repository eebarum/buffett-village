"""지주사 카드: 가진 것을 다 더한 값(순자산가치)보다 시가총액이 얼마나 싼지(할인율)를 10년 기록에 견준다.
  python3 hold.py LG 034730            # 이름이나 코드, 여러 개면 탭 → hold_work/card.html
  python3 hold.py 삼성물산 --out 카드.html --work 작업폴더 --lang en
가진 것 = 지주사 혼자의 장부(별도) 자본 + 상장 자회사 지분을 오늘 주가로 다시 매긴 차이. 비상장 자회사는 장부 값 그대로.
자료: 지분과 장부 값은 전자공시(DART) 사업보고서 '타법인출자 현황'과 별도 재무상태표, 주가 Yahoo, 시가총액 네이버."""
import sys,re,json,os,subprocess,time,urllib.parse,datetime as dt
def _opt(k,d=None):
    if k in sys.argv: i=sys.argv.index(k); v=sys.argv[i+1]; del sys.argv[i:i+2]; return v
    return d
LANG=_opt('--lang',os.environ.get('HOLD_LANG','ko')); OUT=_opt('--out'); WORK=os.path.abspath(_opt('--work',os.environ.get('HOLD_WORK','hold_work'))); OUT=os.path.abspath(OUT) if OUT else os.path.join(WORK,'card.html'); ARG=sys.argv[1:]
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); os.makedirs(WORK,exist_ok=True); os.chdir(WORK)
import ui,dart
from ui import cd,kv
ui.LANG=LANG
_g=dart.get; _t=[0]
def _slow(url,data=None,**k):   # 전자공시는 빠르게 여러 번 부르면 한동안 연결을 끊는다: 3초씩 띄우고, 끊기면 쉬었다 다시 받는다. 받은 것은 저장해 둔다
    import hashlib; os.makedirs('dart',exist_ok=True); p='dart/'+hashlib.md5((url+json.dumps(data or {},sort_keys=True)).encode()).hexdigest()+'.txt'; view='viewer.do' in url or 'main.do?rcpNo' in url
    if os.path.exists(p) and (view or time.time()-os.path.getmtime(p)<20*86400): return open(p,encoding='utf-8').read()
    for i in range(5):
        w=3-(time.time()-_t[0])
        if w>0: time.sleep(w)
        v=_g(url,data,n=1); _t[0]=time.time()
        if len(v)>300: open(p,'w',encoding='utf-8').write(v); return v
        time.sleep(25*(i+1))
    raise IOError('전자공시가 답하지 않음')
dart.get=_slow
sh=lambda *a:subprocess.run(['curl','-s','-m','30','-A','Mozilla/5.0',*a],capture_output=True).stdout.decode('utf-8','replace')
def cache(name,days,make):
    if os.path.exists(name) and time.time()-os.path.getmtime(name)<days*86400: return json.load(open(name))
    try: v=make()
    except Exception: v=None
    if v is None: return json.load(open(name)) if os.path.exists(name) else None
    json.dump(v,open(name,'w'),ensure_ascii=False); return v
sq=lambda x:re.sub(r'\s','',x).upper()
BR=[('엘지','LG'),('에스케이','SK'),('씨제이','CJ'),('케이티앤지','KT&G'),('케이티','KT'),('지에스','GS'),('에이치디','HD'),('엘에스','LS'),('에이치엘','HL'),('디엘','DL'),('케이씨씨','KCC'),('엔에이치','NH'),('디비','DB'),('비지에프','BGF'),('에스앤티','SNT'),('오씨아이','OCI'),('에이케이','AK'),('엘엑스','LX'),('에이치에스','HS'),('에스디','SD'),('에스','S'),('씨앤씨','C&C'),('씨엔에스','씨엔에스'),('비엔케이','BNK'),('디지비','DGB'),('제이비','JB'),('케이비','KB'),('아이비케이','IBK'),('에이치엠엠','HMM'),('이엔씨','E&C'),('아이엔씨','INC'),('피앤씨','P&C'),('티앤씨','T&C')]
def clean(n):
    n=re.sub(r'\(주\)|㈜|주식회사|\(유\)|\s','',n); n=re.sub(r'\(.*?\)','',n); n=re.sub(r'[(),*]+|주\d+$','',n); return re.sub(r'보통주$','',n)
def ac(q):
    try: return [i for i in (json.loads(sh('https://ac.stock.naver.com/ac?target=stock&q='+urllib.parse.quote(q))) or {}).get('items',[]) if i.get('nationCode')=='KOR' and re.fullmatch(r'\w{6}',i['code'])]
    except Exception: return []
def find(q):
    it=ac(q); m=[i for i in it if i['code']==q.upper() or sq(i['name'])==sq(q)] or ([] if re.fullmatch(r'[A-Za-z.\-]{1,5}',q) else [i for i in it if i['code'][-1]=='0'])   # 글자만 다섯 자 이하(미국 티커 모양)는 이름이 똑같을 때만 맞춘다('O'가 OCI홀딩스에 걸리던 문제)
    return (m[0]['code'],m[0]['name'],m[0].get('typeCode','')) if m else None
def naver(c): return cache(f'nv_{c}.json',.5,lambda:(lambda j:dict(name=j['stockName'],**{i['key']:i['value'] for i in j['totalInfos']}))(json.loads(sh(f'https://m.stock.naver.com/api/stock/{c}/integration'))))
def won(s):
    if not s: return None
    v=0
    for n,u in re.findall(r'([\d,.]+)\s*(조|억|백만|만)?',s):
        if n.strip(',.'): v+=float(n.replace(',',''))*{'조':1e12,'억':1e8,'백만':1e6,'만':1e4,'':1}[u]
    return v or None
def chart(c,mk=''):   # 월말 종가(액면분할 반영)와 분할 기록 (Yahoo)
    def g():
        for x in (['.KQ','.KS'] if mk=='KOSDAQ' else ['.KS','.KQ']):
            try:
                r=json.loads(sh(f'https://query1.finance.yahoo.com/v8/finance/chart/{c}{x}?period1={int(time.time())-86400*365*11}&period2={int(time.time())+86400}&interval=1d&events=split'))['chart']['result'][0]
                q=r['indicators']['quote'][0]['close']; tz=r['meta'].get('gmtoffset',0); f=lambda a:time.strftime('%Y-%m-%d',time.gmtime(a+tz)); D=[(f(a),p) for a,p in zip(r['timestamp'],q) if p]
                if len(D)<30: continue
                M={}
                for d,p in D: M[d[:7]]=p
                S=sorted((f(v['date']),v['numerator']/v['denominator']) for v in (r.get('events',{}).get('splits') or {}).values())
                return dict(M=M,last=D[-1],S=S)
            except Exception: pass
        return None
    return cache(f'px_{c}.json',.5,g)
def smul(px,day):   # 그날 뒤에 있었던 분할을 곱한 값: 그때 주식 수 × 이 값 = 오늘 기준 주식 수
    m=1
    for d,r in (px or {}).get('S',[]):
        if d>day: m*=r
    return m
num=lambda x:(lambda y:float(y.replace(',','')) if re.fullmatch(r'-?[\d,]+(\.\d+)?',y) else None)((x or '').strip().rstrip('%').strip())
KEY=os.environ.get('DART_KEY','')   # 전자공시 공식 창구(OpenDART)의 무료 키. 있으면 표로 바로 받고, 없으면 사이트를 천천히 읽는다
def corp(code):   # 종목 코드 → 전자공시 회사 번호
    def g():
        td=dt.date.today(); _,raw=dart.search(code,(td-dt.timedelta(700)).strftime('%Y%m%d'),td.strftime('%Y%m%d')); m=re.search(r"openCorpInfoNew\('(\d{8})'",raw); return m and m[1]
    return cache(f'corp_{code}.json',9999,g)
def api(ep,cc,year,extra=''):
    for i in range(4):
        try:
            j=json.loads(subprocess.run(['curl','-s','-m','60',f'https://opendart.fss.or.kr/api/{ep}.json?crtfc_key={KEY}&corp_code={cc}&bsns_year={year}&reprt_code=11011{extra}'],capture_output=True).stdout)
            if j.get('status') in('000','013'): return j.get('list',[])
            if j.get('status') in('010','011','012','020','100','101'): raise PermissionError('전자공시 키가 맞지 않거나 하루 한도를 넘었습니다: '+str(j.get('message')))
        except PermissionError: raise
        except Exception: pass
        time.sleep(3*(i+1))
    raise IOError('전자공시가 답하지 않음')
def apiannual(code,year):
    cc=corp(code)
    if not cc: raise IOError('회사 번호를 찾지 못함')
    S=api('stockTotqySttus',cc,year)
    if not S: return {'none':1}
    o=dict(report=f'사업보고서 ({year}.12)',year=year); g=lambda se,k:next((num(x[k]) for x in S if x['se'].replace(' ','')==se),None) or next((num(x[k]) for x in S if se[:2] in x['se'] and '비고' not in x['se']),None)
    o['issued']=[g('보통주','istc_totqy'),g('우선주','istc_totqy'),g('합계','istc_totqy')]; o['issued'][0]=o['issued'][0] or ((o['issued'][2] or 0)-(o['issued'][1] or 0)) or None; o['treasury']=[g('보통주','tesstk_co'),g('우선주','tesstk_co'),g('합계','tesstk_co')]
    o['inv']=[[x['inv_prm'].replace('\n',''),None,num(x['trmend_blce_qy']) or 0,num(x['trmend_blce_qota_rt']) or 0,num(x['trmend_blce_acntbk_amount']) or 0,num(x.get('recent_bsns_year_fnnr_sttus_tot_assets') or ''),num(x.get('recent_bsns_year_fnnr_sttus_thstrm_ntpf') or '')] for x in api('otrCprInvstmntSttus',cc,year) if x['inv_prm'].replace(' ','') not in('합계','계','소계') and (num(x['trmend_blce_acntbk_amount']) or num(x['trmend_blce_qy']))]
    F=api('fnlttSinglAcntAll',cc,year,'&fs_div=OFS'); e=next((num(x['thstrm_amount']) for x in F if x['sj_div']=='BS' and x['account_nm'].replace(' ','')=='자본총계'),None) or next((num(x['thstrm_amount']) for x in F if x['sj_div']=='BS' and x.get('account_id')=='ifrs-full_Equity'),None)
    if e: o['equity']=e
    d=next((num(x['thstrm_amount']) for x in F if x['sj_div']=='BS' and x['account_nm'].replace(' ','')=='부채총계'),None) or next((num(x['thstrm_amount']) for x in F if x['sj_div']=='BS' and x.get('account_id')=='ifrs-full_Liabilities'),None)
    if d: o['debt']=d
    D=[x for x in api('alotMatter',cc,year) if '주당 현금배당금' in x['se']]; o['dps']=next((num(x['thstrm']) for x in D if x.get('stock_knd')=='보통주'),None)
    if o['dps'] is None: o['dps']=next((num(x['thstrm']) for x in D if '우선' not in (x.get('stock_knd') or '')),None)   # 주식 종류가 비어 있는 회사
    o['dpsok']=bool(D) or o['dps'] is not None
    return o
def annual(code,year,scrape=False):   # year 회계연도 사업보고서: 출자 현황, 별도 자본, 주식 수, 배당
    a=None
    if KEY:
        a=cache(f"{'ap3' if year>=dt.date.today().year-2 else 'ap'}_{code}_{year}.json",400 if year<dt.date.today().year-1 else 20,lambda:apiannual(code,year)) or {}
        if (a.get('inv') and not scrape) or a.get('none'): return a   # 공식 창구에 출자 현황 표가 없는 해(옛 보고서)는 보고서를 직접 읽는다
    def g():
        L,raw=dart.search(code,f'{year+1}0101',f'{year+1}1231')
        A=[x for x in L if re.match(rf'(\[.*?\])?\s*사업보고서 \({year}\.',x[0])]
        A=[x for x in A if '정정' not in x[0]] or A
        if not A: return {'none':1}
        N=dart.nodes(A[0][1]); o=dict(report=A[0][0],rcp=A[0][1],year=year)
        if not N: raise IOError('전자공시가 답하지 않음')
        d=([n for n in N if '타법인출자' in n['text']] or [n for n in N if '계열회사' in n['text']] or [None])[-1]
        if d:
            t=dart.view(d); k=next((m.start() for m in re.finditer(r'타법인\s?출자\s?현황',t) if '법인명' in t[m.start():m.start()+400]),-1)
            if k>=0: t=t[k:]   # 옛 보고서는 계열회사 쪽 맨 끝에 이 표가 있다. 앞 표의 단위를 읽지 않게 여기서부터 본다
            u=re.search(r'단위\s*:\s*([^)]*)\)',t); unit=1e6 if u and '백만원' in u[1] else 1e3 if u and '천원' in u[1] else 1 if u and re.search(r'[^백천]원',u[1]) else 1e6
            T=[x.strip() for x in t.split('|')]; R=[]
            for i,x in enumerate(T):   # 최초취득일자 칸을 기준으로 한 줄을 읽는다(옛 보고서에는 상장여부 칸이 없다)
                if re.fullmatch(r'(19|20)\d\d[.\-/]\s?\d{1,2}([.\-/]\s?\d{1,2})?\.?',x) and i>0 and i+11<len(T):
                    st=T[i-1] in('상장','비상장'); nm=T[i-2] if st else T[i-1]; isl=(T[i-1]=='상장') if st else True if re.search(r'\(상장\)',nm) else False if '비상장' in nm else None
                    sh_,pc,bk=num(T[i+9]),num(T[i+10]),num(T[i+11])
                    if (bk is None and sh_ is None) or not nm or nm in('합 계','합계','계'): continue
                    R.append([re.sub(r'\s*\((비)?상장\)','',nm.replace('\n','')).strip(),isl,sh_ or 0,pc or 0,(bk or 0)*unit])
            o['inv']=R
        s=next((n for n in N if re.fullmatch(r'\d+(-\d+)?\.\s*재무상태표',n['text'].strip())),None) or next((n for n in N if re.fullmatch(r'\d+\.\s*재무제표',n['text'].strip())),None)
        if s:
            t=dart.view(s); u=re.search(r'단위\s*:\s*([^)]*)\)',t); unit=1e6 if u and '백만원' in u[1] else 1e3 if u and '천원' in u[1] else 1; T=[x.strip() for x in t.split('|')]
            i=next((k for k,x in enumerate(T) if re.sub(r'\s','',x)=='자본총계'),None)
            if i is not None and num(T[i+1]) is not None: o['equity']=num(T[i+1])*unit
        s=next((n for n in N if '주식의 총수' in n['text']),None)
        if s:
            T=[x.strip() for x in dart.view(s).split('|')]
            for key,pat in (('issued','발행주식의 총수'),('treasury','자기주식수')):
                i=next((k for k,x in enumerate(T) if pat in x and re.match(r'[ⅣⅤⅥIV.\s]*'+pat,x)),None)
                if i is not None: o[key]=[num(T[i+j]) for j in (1,2,3)]
        d=next((n for n in N if '배당에 관한' in n['text']),None)
        if d:
            T=[x.strip() for x in dart.view(d).split('|')]; i=next((k for k,x in enumerate(T) if x.startswith('주당 현금배당금')),None)
            if i is not None and i+2<len(T) and '보통주' in T[i+1]: o['dps']=num(T[i+2])
        if not o.get('equity') or not o.get('issued'): o['retry']=o.get('retry',0)
        return o
    b=cache(f'ar_{code}_{year}.json',400 if year<dt.date.today().year-1 else 20,g) or {}
    if a: return {**b,**{k:v for k,v in a.items() if v and not (scrape and k=='inv' and b.get('inv'))}}
    return b
_ok=[0]
def dsearch(q):   # 전자공시 회사 이름 찾기. 없는 이름이면 빈 답이 오므로, 막힌 것인지 아는 이름으로 한 번 확인한다
    import hashlib; os.makedirs('dart',exist_ok=True); p='dart/s_'+hashlib.md5(q.encode()).hexdigest()+'.txt'
    if os.path.exists(p) and time.time()-os.path.getmtime(p)<20*86400: return open(p,encoding='utf-8').read()
    td=dt.date.today()
    def one(x):
        w=3-(time.time()-_t[0])
        if w>0: time.sleep(w)
        v=_g('https://dart.fss.or.kr/dsab007/detailSearch.ax',dict(currentPage=1,maxResults=100,maxLinks=10,sort='date',series='desc',textCrpNm=x,startDate=(td-dt.timedelta(700)).strftime('%Y%m%d'),endDate=td.strftime('%Y%m%d'),publicType='A001'),n=1); _t[0]=time.time(); return v
    v=one(q)
    if not v.strip(): time.sleep(4); v=one(q)   # 빈 답은 한 번 더 묻는다
    if not v.strip():
        if 'openCorpInfoNew' not in one('삼성전자'): raise IOError('전자공시가 답하지 않음')   # 아는 이름도 비면 막힌 것
        v=' '
    open(p,'w',encoding='utf-8').write(v); return v
OWN=['']
def subcode(name,shares,pct,fy):   # 자회사 이름 → 상장 코드. 지분율이 주식 수와 맞을 때만 쓴다(이름만 비슷한 다른 회사를 막는다)
    p='submap.json'; M=json.load(open(p)) if os.path.exists(p) else {}; n=clean(re.sub(r'\(\*?\d+\)|\*\d*|주\d+\)','',name)); k=n
    if k in M and (M[k].get('c') or time.time()-M[k].get('t',0)<(3600 if M[k].get('f') else 86400)): return M[k].get('c')
    if not pct: return None   # 지분율이 비어 있으면 새로 맞추지 않는다(이미 확인된 이름만 쓴다)
    C=[n]
    for a,b in BR:
        if n.startswith(a): C.append(b+n[len(a):])
    for a,b in (('이엔엠','ENM'),('씨지브이','CGV'),('이앤씨','E&C'),('아이앤씨','I&C'),('디앤디','D&D'),('씨앤씨','C&C'),('아이이테크놀로지','아이이테크놀로지')):
        C+=[x.replace(a,b) for x in C if a in x and b not in x]+[x.replace(a,' '+b) for x in C if a in x and b not in x]
    C+=[re.sub(r'(홀딩스|지주)$','',x) for x in C if re.search(r'(홀딩스|지주)$',x)]; out=None; fail=False
    def chk(i,tol):   # 주식 수 ÷ 전체 주식 수가 공시된 지분율과 맞나
        nonlocal fail
        for _ in (0,1):   # 자료를 못 받으면 한 번 더
            nv=naver(i['code']) or {}; cap=won(nv.get('시총')); px=chart(i['code'],i.get('typeCode',''))
            if cap and px: break
            time.sleep(2)
        if not cap or not px: fail=True; return None
        tot=cap/px['last'][1]; mine=shares*smul(px,fy)
        return [i['code'],i['name'],i.get('typeCode','')] if shares and pct and abs(mine/tot*100-pct)<max(3,pct*tol) else None
    for q in dict.fromkeys(C):
        for i in [i for i in ac(q) if i['code'][-1]=='0'][:3]:
            out=chk(i,.5 if i['name'].replace(' ','').upper()==q.replace(' ','').upper() else .15)   # 이름이 똑같으면 결산 뒤 증자·소각으로 달라진 주식 수를 넓게 봐준다
            if out: break
        if out: break
    if not out and pct>=5 and not re.search(r'조합|펀드|사모|유한|Fund|Ltd|Inc|LLC|Corp|Limited|L\.P|GmbH|B\.V|Pte|[A-Za-z]{6,}',n):   # 전자공시의 회사 이름 찾기(옛 이름도 지금 회사로 이어 준다) → 종목 코드
        try:
            td=dt.date.today(); raw=''   # 요즘 보고서에서 찾는다. 옛 이름으로 찾아도 지금 회사로 이어 준다
            for qn in ([n]+[a_+n[len(b_):] for a_,b_ in BR if n.upper().startswith(b_)])[:2]:   # 전자공시는 한글 이름(엘에스…)으로 적는다
                raw=dsearch(qn)
                if 'openCorpInfoNew' in raw: break
            CS=list(dict.fromkeys(re.findall(r"openCorpInfoNew\('(\d{8})'[^>]*>\s*([^<\r\n]{1,40})",raw)))[:2]
            for cc,cn in CS:
                sc=''
                if KEY:
                    jj=json.loads(subprocess.run(['curl','-s','-m','40',f'https://opendart.fss.or.kr/api/company.json?crtfc_key={KEY}&corp_code={cc}'],capture_output=True).stdout or b'{}')
                    if jj.get('status')!='000': fail=True
                    sc=(jj.get('stock_code') or '').strip()
                    if jj.get('status')=='000' and not sc: continue   # 비상장
                for i in [i for i in ac(sc or cn.strip()) if i['code'][-1]=='0' and (not sc or i['code']==sc)][:2]:
                    out=chk(i,.6 if len(CS)==1 or clean(cn)==clean(qn) else .15) if i['code']!=OWN[0] else None   # 이름이 다르면(옛 이름) 지분율이 꼭 맞아야 한다
                    if out: break
                if out: break
        except Exception: fail=True
    M[k]=dict(c=out,t=time.time(),**({'f':1} if fail and not out else {})); json.dump(M,open(p,'w'),ensure_ascii=False)   # 자료를 못 받아 생긴 실패(f)는 한 시간 뒤 다시 찾는다
    return out
ym=lambda m:f"{m[:4]}년 {int(m[5:7])}월"
def hichart(R,p,near,med,unit='%'):
    v=[b for _,b in R]; m=len(v); q=sorted(v); hi=max(R,key=lambda x:x[1]); lo=min(R,key=lambda x:x[1]); sp=max(hi[1]-lo[1],1); b0,t0=lo[1]-sp*.08,hi[1]+sp*.06; X=lambda k:6+306*k/(m-1); Y=lambda x:160-146*(x-b0)/(t0-b0); a1,b1=q[m//3],q[m*2//3]
    ys=sorted([[Y(near),f'{near:.0f}{unit}','var(--gr)'],[Y(med),f'{med:.0f}{unit}','var(--mut)'],[Y(p),f'{p:.0f}{unit}','var(--b)']])
    for k in (1,2): ys[k][0]=max(ys[k][0],ys[k-1][0]+13)
    lab=''.join(f'<text x="318" y="{y+4:.1f}" style="font-size:12px;font-weight:700;fill:{c}">{t}</text>' for y,t,c in ys); yr=''.join(f'<text class="t c" x="{X(k):.0f}" y="178">{mo[:4]}</text>' for k,(mo,_) in enumerate(R) if mo[5:7]=='01' and int(mo[:4])%2==0)
    return f'<svg viewBox="0 0 360 184" role="img" aria-label="할인율"><rect x="6" width="306" y="14" height="{max(0,Y(b1)-14):.1f}" fill="var(--gl)" opacity=".75"/><rect x="6" width="306" y="{Y(a1):.1f}" height="{max(0,160-Y(a1)):.1f}" fill="light-dark(#fff1e0,#4a3210)" opacity=".75"/><line x1="6" x2="312" y1="{Y(med):.1f}" y2="{Y(med):.1f}" stroke="var(--mut)" stroke-dasharray="4 4"/><line x1="6" x2="312" y1="{Y(near):.1f}" y2="{Y(near):.1f}" stroke="var(--gr)" stroke-width="1.5"/><polyline fill="none" stroke="var(--b)" stroke-width="2" points="{" ".join(f"{X(k):.1f},{Y(x):.1f}" for k,x in enumerate(v))}"/><circle cx="312" cy="{Y(p):.1f}" r="4.5" fill="var(--b)" stroke="var(--card)" stroke-width="2"/><circle cx="{X(R.index(hi)):.1f}" cy="{Y(hi[1]):.1f}" r="3.5" fill="var(--gr)"/><circle cx="{X(R.index(lo)):.1f}" cy="{Y(lo[1]):.1f}" r="3.5" fill="var(--or)"/>{lab}{yr}</svg>'
eok=lambda v:f'{v/1e12:,.1f}조 원' if abs(v)>=1e12 else f'{v/1e8:,.0f}억 원'
def nav(code,A,month,own,pref,last=False):   # 그 달의 가진 것과 시가총액. A=그해 보고서
    fy=f"{A['year']}-12-31"; listed=0; rows=[]; miss=0; M_=json.load(open('submap.json')) if os.path.exists('submap.json') else {}
    for name,is_l,shs,pct,bk,*ex in A.get('inv',[]):
        sc=subcode(name,shs,pct,fy) if is_l is not False and shs and (pct>=1 or not pct) and bk>=A.get('equity',0)*.002 else None; v=bk; src='장부 값'
        if sc:
            px=chart(sc[0],sc[2]); p=px['last'][1] if last else px['M'].get(month) if px else None
            if p: v=shs*smul(px,fy)*p; src='오늘 주가' if last else '주가'
            elif px and px.get('M') and month and month<min(px['M']): pass   # 그때는 아직 상장 전: 비상장처럼 장부 값으로 둔다
            else: miss+=bk
        elif is_l or (not last and (M_.get(clean(re.sub(r'\(\*?\d+\)|\*\d*|주\d+\)','',name))) or {}).get('c')): miss+=bk   # 상장 회사인데 그해 주식 수가 지분율과 안 맞음(분할·합병이 낀 해)
        rows.append([sc[1] if sc else clean(re.sub(r'\(\*?\d+\)','',name)),v,bk,pct,bool(sc) and src!='장부 값',is_l]+(ex+[None,None])[:2]); listed+=v-bk
    p=own['last'][1] if last else own['M'].get(month)
    if not p or not A.get('equity') or not A.get('issued'): return None
    cap=A['issued'][0]*smul(own,fy)*p
    if pref and A['issued'][1]:
        pp=pref['last'][1] if last else pref['M'].get(month)
        if pp: cap+=A['issued'][1]*smul(pref,fy)*pp
    return dict(nav=A['equity']+listed,cap=cap,rows=rows,miss=miss,book=sum(r[2] for r in rows),unl=sum(r[1] for r in rows if not r[4])/max(1,sum(r[1] for r in rows)))
def ubox(rows,rep_):   # 비상장 회사의 총자산과 순이익(공시 그대로, 값을 추정하지 않음)
    U=[r for r in rows if not r[4] and (r[6] or r[7])][:5]
    if not U: return ''
    w=lambda v:('순손실 ' if v<0 else '한 해 순이익 ')+eok(abs(v))
    h=''.join(f'<div style="margin-top:12px"><b>{r[0][:16]}</b><div class="s">지분 {r[3]:.0f}% · 장부 값 {eok(r[1])}</div><div class="s">'+' · '.join(([f'총자산 {eok(r[6])}'] if r[6] else [])+([w(r[7])] if r[7] else []))+'</div></div>' for r in U)
    return cd('비상장 회사는 어떤 회사인가',f'{len(U)}곳',h+f'<div class="s" style="margin-top:12px">{rep_}에 회사가 적은 숫자 그대로입니다. 총자산과 순이익은 그 회사 전체의 것이고, 지주사 몫은 지분율만큼입니다. 순이익은 한 해 숫자라 한 번뿐인 이익이나 손실이 섞였을 수 있습니다. 이 숫자로 값을 추정하지 않았습니다.</div>')
def build(q):
    f=find(q)
    if not f: return None,f'{q} → 찾지 못함'
    c,n,mk=f; CODE[n]=c
    if '리츠' in n and ' ' not in n.strip(): return n,ui.head(n,'잴 수 없음','nb','리츠입니다. 건물 값에 견줘 재는 리츠분석으로 보세요.')
    own=chart(c,mk); pref=chart(c[:5]+'5',mk)
    if not own: return n,ui.head(n,'확인 못 함','nb','가격 기록을 받지 못했습니다.')
    y1=dt.date.today().year-1; Y={}
    for y in range(y1,y1-11,-1):
        a=annual(c,y); rt=lambda z:sum(x[4] for x in z.get('inv') or [])/max(z.get('equity') or 1,1)
        if KEY and Y and a.get('inv') and a.get('equity') and rt(Y[max(Y)])>=.3 and rt(a)<rt(Y[max(Y)])*.4:   # 공식 창구의 옛 표에 큰 자회사가 빠진 해: 보고서를 직접 읽는다
            try: a=annual(c,y,scrape=True)
            except Exception: pass
        if a.get('inv') and a.get('equity') and a.get('issued') and a['issued'][0]: Y[y]=a
        if len(Y)==1 and y in Y:   # 지주사가 아닌 회사는 10년치를 읽기 전에 먼저 걸러 낸다
            try:
                n0=nav(c,Y[y],None,own,pref,last=True); i0=sum(r[1] for r in n0['rows']) if n0 else 0
                if n0 and n0['nav']>0 and i0<n0['nav']*.5 and i0<n0['cap']*.5: return n,ui.head(n,'잴 수 없음','nb',f'다른 회사 지분이 가진 것의 {i0/max(n0["nav"],1)*100:.0f}%뿐입니다. 지주사라기보다 직접 사업을 하는 회사라, 이 자로는 잴 수 없습니다. 매수매도분석으로 보세요.')
            except Exception: pass
        elif y==y1 and not a.get('inv'):
            a0=annual(c,y-1)
            if not (a0.get('inv') and a0.get('equity')): break
    if not Y: return n,ui.head(n,'잴 수 없음','nb','사업보고서에서 다른 회사 지분(타법인출자 현황)을 읽지 못했습니다. 지주사가 아니거나 보고서 모양이 다릅니다.')
    OWN[0]=c; ly=max(Y); now=nav(c,Y[ly],None,own,pref,last=True)
    if not now or now['nav']<=0: return n,ui.head(n,'확인 못 함','nb','가진 것의 값을 계산하지 못했습니다.')
    inv=sum(r[1] for r in now['rows']); stake=inv/max(now['nav'],1)
    if inv<now['nav']*.5 and inv<now['cap']*.5: return n,ui.head(n,'잴 수 없음','nb',f'다른 회사 지분이 가진 것의 {stake*100:.0f}%뿐입니다. 지주사라기보다 직접 사업을 하는 회사라, 이 자로는 잴 수 없습니다. 매수매도분석으로 보세요.')
    R=[]
    for m in sorted(own['M']):
        y=int(m[:4])-(1 if int(m[5:7])>=4 else 2); a=Y.get(y) or Y.get(y-1) or (Y.get(min(Y)) if y<min(Y) and int(m[:4])>=min(Y) else None)
        if not a or int(m[:4])<=min(Y): continue
        v=nav(c,a,m,own,pref)
        if v and v['nav']>0 and v['miss']<=v['book']*.03 and v['unl']<=.5: R.append((m,(1-v['cap']/v['nav'])*100))   # 주가를 못 넣은 상장 자회사가 있는 해는 뺀다
    p=(1-now['cap']/now['nav'])*100; R=R[-120:]+[(dt.date.today().strftime('%Y-%m')+'*',p)] if R and R[-1][0]!=dt.date.today().strftime('%Y-%m') else R[-121:]
    if R: R[-1]=(R[-1][0].rstrip('*'),p)
    rows=sorted(now['rows'],key=lambda r:-r[1]); W=[]; unl=sum(r[1] for r in rows if not r[4]); top=rows[0]
    if now['miss']>now['book']*.1: return n,ui.head(n,'확인 못 함','nb',f'상장 자회사 중 주가를 맞춰 넣지 못한 곳이 장부 값으로 {now["miss"]/max(now["book"],1)*100:.0f}%입니다. 틀린 숫자를 내는 대신 비워 둡니다.')
    bigu=unl>inv*.5
    if unl>inv*.3: W.append(f'⚠ 가진 지분의 {unl/inv*100:.0f}%가 비상장이거나 주가를 못 넣은 회사입니다. 장부에 적힌 값이라 실제 값과 다를 수 있습니다.')
    if top[1]>inv*.6: W.append(f'⚠ {top[0]} 한 곳이 가진 지분의 {top[1]/inv*100:.0f}%입니다. 사실상 이 회사를 싸게 사는 셈입니다.')
    warn=''.join(f'<div class="wn">{w}</div>' for w in W); years=len(R)/12
    neg=[v for v in (R.values() if isinstance(R,dict) else [x[1] if isinstance(x,(list,tuple)) else x for x in R]) if v<0] if len(R)>=60 else []
    if len(neg)<=len(R)*.1: neg=[]   # 한두 달 잠깐 넘은 것은 주가가 튄 것으로 본다
    if bigu: B=ui.head(n,'잴 수 없음','nb',f'가진 지분의 {unl/inv*100:.0f}%가 비상장 회사입니다. 비상장 회사는 장부에 적힌 값밖에 알 수 없어, 가진 것의 값을 믿을 만하게 낼 수 없습니다.',warn)
    elif neg:
        B=ui.head(n,'잴 수 없음','nb',f'지난 10년 가운데 {len(neg)}달은 시가총액이 계산한 가진 것보다 컸습니다. 비상장 자회사나 지주사가 직접 하는 사업이 장부 값으로만 들어가 가진 것이 작게 나오는 회사라, 이 자로는 잴 수 없습니다.',warn)
    elif len(R)<60:
        B=ui.head(n,'잴 수 없음','nb',f'기록이 {len(R)}달뿐이라 지금 할인율이 넓은 편인지 견줄 과거가 없습니다.',warn)+cd('가진 것보다 몇 % 싼가 (할인율)',f'{p:.0f}%',f'<div class="s">시가총액 {eok(now["cap"])} · 가진 것 {eok(now["nav"])}</div>')
    else:
        v=[b for _,b in R]; qv=sorted(v); m=len(v); hi=max(R,key=lambda x:x[1]); lo=min(R,key=lambda x:x[1]); med=qv[m//2]; near=hi[1]/1.1; pct=round(sum(x>p for x in v)/(m-1)*100)
        z=('바닥 근처','gb') if p>=near and p>0 else ('싼 편','gb') if pct<33 and p>0 else ('중간','nb') if pct<=67 and p>0 else ('비싼 편','ob')
        more=(f'<div class="m">바닥 근처까지 주가가 <b>{(1-(1-near/100)/(1-p/100))*100:.0f}% 더 내려가야</b> 합니다. (자회사 주가가 그대로일 때)</div>' if p<near else '<div class="m">이미 바닥 근처입니다.</div>')+f'<div class="kvs">{kv("가장 넓었던 때",f"{hi[1]:.0f}% ({ym(hi[0])})")}{kv("가장 좁았던 때",f"{lo[1]:.0f}% ({ym(lo[0])})")}{kv("가운데 값",f"{med:.0f}%")}</div><div class="s" style="margin-top:8px">할인율 = 1 − 시가총액 ÷ 가진 것. 넓을수록 지주사가 가진 것에 비해 쌉니다. 한국 지주사는 오래 싸게 거래돼 왔고, 다시 좁혀진다는 보장은 없습니다.</div>'
        B=ui.top(n,z,pct,years,warn)+cd('가진 것보다 몇 % 싼가 (할인율)',f'{p:.0f}%',hichart(R,p,near,med)+f'<div class="s">시가총액 {eok(now["cap"])} · 가진 것 {eok(now["nav"])}<br>넓을수록 싼 쪽. 초록 선 {near:.0f}%가 바닥 근처</div>',more)
    cant=bigu or bool(neg)
    if cant:
        lv=sum(r[1] for r in rows if r[4]); B+=cd('잴 수 있는 것만 보면',eok(lv),f'<div class="s">상장 자회사 지분을 오늘 주가로 친 값입니다. 이 회사의 시가총액은 {eok(now["cap"])}입니다.'+(f' 지주사 혼자 진 빚은 {eok(Y[ly]["debt"])}입니다.' if Y[ly].get("debt") else '')+'</div><div class="s" style="margin-top:6px">나머지(비상장 회사, 직접 하는 사업, 빚)는 값을 매기지 않았습니다. 아래 숫자를 보고 스스로 판단하세요.</div>')
    # 무엇을 가졌나
    other=now['nav']-inv; mx=max([r[1] for r in rows]+[abs(other),1]); show=rows[:6]; rest=rows[6:]
    bars=''.join(ui.bar(r[0][:9],r[1]/mx*100,eok(r[1]),'b' if r[4] else 'g') for r in show)+(ui.bar(f'그 밖 {len(rest)}곳',sum(r[1] for r in rest)/mx*100,eok(sum(r[1] for r in rest)),'g') if rest else '')
    B+=cd('무엇을 가졌나',f'{len(rows)}곳' if cant else eok(now['nav']),f'<div style="margin-top:10px">{bars}</div><div class="s">파란 막대 = 상장 자회사(오늘 주가) · 회색 = 장부 값</div>',f'<div class="kvs">{"".join(kv(r[0][:14],f"지분 {r[3]:.0f}% · {eok(r[1])}") for r in rows[:12])}{kv("현금·건물 등에서 빚을 뺀 것",eok(other))}</div><div class="s" style="margin-top:8px">{Y[ly]["report"]}의 지분에 오늘 주가를 곱했습니다. 그 뒤에 사고판 지분은 들어 있지 않습니다. 비상장 회사는 장부 값 그대로이고 따로 추정하지 않았습니다. 지주사가 직접 하는 사업과 상표 사용료 수입도 장부 값으로만 들어 있어, 그런 사업이 큰 회사는 가진 것이 작게 나옵니다. 맨 아래 줄 = 지주사 혼자의 자본 − 지분 장부 값.</div>')
    if unl>inv*.1 or cant: B+=ubox(rows,Y[ly]['report'])
    # 주주에게 돌아오나
    A=Y[ly]; px=own['last'][1]; dy=A['dps']/px*100 if A.get('dps') else None; ys=sorted(Y); e,s=Y[ys[0]],Y[ys[-1]]; ch=(s['issued'][0]*smul(own,f"{ys[-1]}-12-31"))/(e['issued'][0]*smul(own,f"{ys[0]}-12-31"))-1 if len(ys)>1 else None; tr=(A.get('treasury') or [None])[0]; trp=tr/A['issued'][0]*100 if tr else 0
    big=f'배당 {dy:.1f}%' if dy else '배당 없음' if A.get('dpsok',True) else '배당 확인 못 함'
    B+=cd('주주에게 돌아오나',big,f'<div class="kvs">{kv("한 주 배당",f"{A['dps']:,.0f}원 ({ly}년)" if A.get("dps") else "확인 못 함")}{kv(f"{ys[0]}년 말보다 주식 수",("거의 그대로" if abs(ch)<.01 else f"{ch*100:+.0f}%") if ch is not None else "확인 못 함")}{kv("회사가 들고 있는 자기 주식",f"{trp:.0f}%")}</div>','<div class="s">가진 것이 많아도 주주에게 돌려주지 않으면 할인은 좁혀지기 어렵습니다. 주식 수가 줄었다면 회사가 자기 주식을 사서 없앤 것이고, 남은 주주의 몫이 커집니다. 들고만 있는 자기 주식은 없앤 것이 아닙니다.</div>')
    B+=f'<div class="cd"><div class="m">이 카드는 가진 것과 견준 값만 봅니다. <b>자회사 자체가 싼지</b>는 매수매도분석으로 따로 보세요.</div></div>'
    return n,B
CODE={}
FOOT='가진 것(순자산가치) = 지주사 혼자의 장부(별도 재무상태표) 자본 + 상장 자회사 지분을 주가로 다시 매긴 차이. 우선주가 있으면 시가총액에 더했습니다. 과거는 월말 값이고, 그해 지분은 바로 앞 해 사업보고서의 것을 썼습니다. 바닥 근처 선 = 10년 중 가장 넓었던 할인율 ÷ 1.1. 세금과 지주사 운영 비용은 빼지 않았습니다.<br>출처: 지분·장부 값·주식 수·배당 전자공시(DART) 사업보고서, 주가 Yahoo, 자회사 시가총액 네이버'
if __name__=='__main__':
    if not os.environ.get('DART_KEY'): print('전자공시 키(DART_KEY)가 없어 사이트를 천천히 읽습니다. 처음 보는 회사는 몇 분에서 십여 분 걸립니다.',file=sys.stderr,flush=True)
    if LANG=='en':
        import lang; lang.RESOLVE=lambda x:f'{x} ({CODE[x]})' if x in CODE else None
    PG=[]
    for q in ARG:
        try: n,B=build(q)
        except Exception as e:
            import traceback; n,B=None,f'{q} → 오류 {type(e).__name__}: {str(e)[:80]} @{traceback.extract_tb(e.__traceback__)[-1].lineno}'
        if n is None: print(B); continue
        bd=re.search(r'class="bd.*?>(.*?)<',B).group(1); big=re.search(r'할인율\).*?class="big">(.*?)<',B,re.S); print(f'{n} | {bd} | 할인율 {big.group(1) if big else "-"}'); PG.append((n,B))
        open(OUT,'w',encoding='utf-8').write(ui.page([(CODE.get(x,x) if LANG=='en' else x[:10],y) for x,y in PG],FOOT,'지주사 카드'))
    print('→',OUT)
