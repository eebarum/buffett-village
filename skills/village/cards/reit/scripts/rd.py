#!/usr/bin/env python3
"""리츠 카드의 숫자: 건물 값(감정평가)으로 본 순자산보다 주가가 얼마나 싼가, 보고서에 적힌 경고 문장, 다시 빌려야 할 빚.
전자공시 사업보고서를 읽는다. DART_KEY가 있으면 공식 창구로 원문을 통째로 받고, 없으면 누리집을 천천히 읽는다. 값을 추정하지 않는다. 못 읽으면 None."""
import sys,re,json,os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','..','holding','scripts')); sys.path.insert(0,HERE)
import hold as H, dart
import datetime as _dt
_T=_dt.date.today(); END=_T.strftime('%Y%m%d'); A1=(_T-_dt.timedelta(400)).strftime('%Y%m%d'); A0=(_T-_dt.timedelta(3640)).strftime('%Y%m%d')   # 최근 보고서는 400일 안, 기록은 10년(전자공시 검색이 10년까지만 받는다)
c=lambda t:re.sub(r'\s+',' ',re.sub(r'\s*\|\s*',' | ',t))
import od
def report(code,a,b,label=None):
    L,raw=(od.search(code,a,b) if od.KEY and od.cc(code) else dart.search(code,a,b)); A=[x for x in L if '사업보고서' in x[0] and (label is None or label in x[0])]
    A=[x for x in A if '정정' not in x[0]] or A
    if not A: return None
    if od.KEY and od.cc(code):
        S=od.sections(A[0][1])
        def g(pat):
            for k_,v_ in S.items():
                if re.fullmatch(pat,k_): return c(od.plain(v_))
            return ''
    else:
        N=dart.nodes(A[0][1])
        def g(pat):
            for n in N:
                if re.fullmatch(pat,n['text'].strip()): return c(dart.view(n))
            return ''
    T=dict(label=A[0][0],rcp=A[0][1],cfs=g(r'2\. 연결재무제표'),sfs=g(r'4\. 재무제표'),cnt=g(r'3\. 연결재무제표 주석'),snt=g(r'5\. 재무제표 주석'),cap=g(r'3\. 자본금 변동사항'),div=g(r'6\. 배당에 관한 사항'),own=g(r'VII\. 주주에 관한 사항'),stk=g(r'4\. 주식의 총수 등'),biz=g(r'II\. 사업의 내용'))
    return T
def num(f,k,i=0):
    m=re.search(r'(?:^|\| )[\s　IVX\d\.]*(?:'+k+r')\s*(?:\(주[^)]*\))?\s*\|((?:\s*\(?-?[\d,]{3,}\)?\s*\|){1,3})',f)
    if not m: return None
    xs=re.findall(r'\(?-?[\d,]{3,}\)?',m.group(1)); x=xs[min(i,len(xs)-1)]
    return int(re.sub(r'[(),]','',x))*(-1 if x.startswith('(') else 1)
def unit(f):
    u=re.search(r'단위\s*:\s*(백만원|천원|원)',f); return {'백만원':1e6,'천원':1e3,'원':1}[u.group(1)] if u else 1
FLAGS=[('무조건적인 권리를 보유하고 있다고 보기 어렵','장기 빚을 1년 안에 갚을 빚으로 옮겼다'),(r'(Cash ?Trap|현금유보|캐시트랩)[^|]{0,60}(발생하였|발동되었|발동하였|해당되어)','월세·현금이 묶였다'),(r'계속기업으로서의 존속능력에 (유의적|중대한) 의문','계속 운영할 수 있을지 불확실하다고 회사가 밝혔다'),(r'회생절차 ?개시|기한의 이익(을|이)? ?상실(하였|되었)','회생 신청 또는 빚을 바로 갚아야 하는 상태')]
def read(code,a=None,b=None,label=None):
    a=a or (A0 if label else A1); b=b or END
    T=report(code,a,b,label)
    if not T: return dict(code=code,none=1)
    con=len(T['cfs'])>500; f=T['cfs'] if con else T['sfs']; n=T['cnt'] if con else T['snt']; u=unit(f)
    v=lambda k:(lambda x:None if x is None else x*u)(num(f,k))
    o=dict(code=code,report=T['label'],basis='연결' if con else '별도')
    o['assets'],o['liab'],o['eq']=v('자산총계'),v('부채총계'),v('자본총계')
    o['eqp']=v('지배기업의 소유주에게 귀속되는 자본|지배기업의? ?소유주 ?지분') or o['eq']
    o['ip']=v('투자부동산'); o['cash']=(v('현금및현금성자산') or 0)+(v('단기금융상품') or 0); o['cl']=v('유동 ?부채(?: ?합계)?')
    o['mkt']=sum(v(k) or 0 for k in ['전자 ?단기 ?사채','단기 ?사채','유동성 ?사채','기업어음'])
    o['deriv']=abs(v('파생상품부채') or 0) or None
    # 감정평가 값: 산 값으로 적는 리츠는 주석에 따로 공시한다
    U={'백만원':1e6,'천원':1e3,'원':1}; C=[]; I=lambda x:int(x.replace(',',''))
    def pick(v,hd):   # 토지·건물·합계가 나란히 있으면 합계를, 건물마다 세 칸씩이면 합계 칸만
        if not v: return None
        if len(v)%3==1 and len(v)>3 and all(abs(v[i]+v[i+1]-v[i+2])<=2 for i in range(0,len(v)-1,3)) and abs(sum(v[2:-1:3])-v[-1])<=2: return v[-1]
        if len(v)%3==0 and len(v)>=3 and all(abs(v[i]+v[i+1]-v[i+2])<=2 for i in range(0,len(v),3)): return sum(v[2::3])
        if '자산 합계' in hd and len(v)%3==0 and len(v)>3: return sum(v[2::3])
        if len(v)>2 and abs(sum(v[:-1])-v[-1])<=max(2,v[-1]*1e-9): return v[-1]
        if len(v)==2 and '장부' in hd: return v[1] if hd.find('장부')<hd.find('공정가치',hd.find('장부')) or hd.find('공정가치',hd.find('장부'))<0 and False else v[0]
        return v[0] if len(v)==1 else sum(v)
    m=None
    for mm in re.finditer(r'\(단위 ?: ?(백만원|천원|원)\)[^(]{0,400}?공정가치로 측정되지 않았지만 공시된 공정가치([^(]{0,300}?)\| 투자부동산 \|((?: [\d,]+ \|)+)',n):
        t=pick([I(x) for x in re.findall(r'[\d,]+',mm.group(3))],mm.group(2))
        if t: C.append(t*U[mm.group(1)]); m=mm
    for mm in re.finditer(r'\(단위 ?: ?(백만원|천원|원)\) \| 구분 \| 금액 \|[^|]*\|[^|]*\|[^|]*\|[^|]*\| 투자부동산 \| ([\d,]+)',n): C.append(int(mm.group(2).replace(',',''))*U[mm.group(1)])
    for mm in re.finditer(r'\(단위 ?: ?(백만원|천원|원)\) \| 구분 \|[^(]{0,400}?\| 공정가치 \|((?: [\d,]+ \|)+) 평가기준일',n): C.append(sum(int(x.replace(',','')) for x in re.findall(r'[\d,]+',mm.group(2)))*U[mm.group(1)])
    for mm in re.finditer(r'공정가치 정보 공시 \| 당기 \| \(단위 ?: ?(백만원|천원|원)\) \|[^\d(]{0,900}?\| 투자부동산 \|((?: [\d,]+ \|)+)',n):   # 건물마다 토지·건물·합계
        hd=n[mm.start():mm.start(2)]; t=pick([I(x) for x in re.findall(r'[\d,]+',mm.group(2))],hd)
        C.append(t*U[mm.group(1)])
    for mm in re.finditer(r'서열체계 분류, 투자부동산 \| 당기 \| \(단위 ?: ?(백만원|천원|원)\) \|[^\d(]{0,400}?수준 3 \| 투자부동산 \|((?: [\d,]+ \|)+)',n): C.append(I(re.findall(r'[\d,]+',mm.group(2))[-1])*U[mm.group(1)])
    for mm in re.finditer(r'당기 \| \(단위 ?: ?(백만원|천원|원)\) \|[^(]{0,250}?\| 공정가치 \| 투자부동산 \|((?: [\d,]+ \|)+)',n):
        w_=[I(x)*U[mm.group(1)] for x in re.findall(r'[\d,]+',mm.group(2))]
        C.append(w_[1] if len(w_)==2 and o['ip'] and abs(w_[0]-o['ip'])<=0.005*o['ip'] else w_[0])
    D=[(U[a],I(b),I(c)) for a,b,c in re.findall(r'\(단위 ?: ?(백만원|천원|원)\) \| 과 ?목 \| 당기말 \| 전기말 \| 장부[금가]액 \| 공정가치[^|]*\| 장부[금가]액 \| 공정가치[^|]*\|[^(]{0,260}?합 ?계 \| ([\d,]+) \| ([\d,]+)',n)]
    if D: C.append(sum(u_*c_ for u_,b_,c_ in D))   # 건물마다 따로 적은 표를 더한다
    if o['ip']:   # 한 줄에 장부 값과 감정가가 나란히 있는 표: 한쪽이 재무상태표의 투자부동산과 같으면 다른 쪽이 감정가
        for mm in re.finditer(r'\| (?:투자부동산|합 ?계) \| ([\d,]{9,}) \| ([\d,]{9,}) \|',n):
            pre=n[max(0,mm.start()-500):mm.start()]; um=re.findall(r'\(단위 ?: ?(백만원|천원|원)\)',pre)
            if '공정가치' not in pre or not um: continue
            a_,b_=I(mm.group(1))*U[um[-1]],I(mm.group(2))*U[um[-1]]
            if abs(a_-o['ip'])<=0.005*o['ip']: C.append(b_)
            elif abs(b_-o['ip'])<=0.005*o['ip']: C.append(a_)
    if o['ip']:   # 머리줄이 '장부금액 | 공정가치' 순서인 표: 장부 값이 재무상태표와 같은 칸의 바로 옆 칸이 감정가
        for mm in re.finditer(r'\| ([\d,]{9,}) \| (?=([\d,]{9,}) \|)',n):
            pre=n[max(0,mm.start()-400):mm.start()]; um=re.findall(r'\(단위 ?: ?(백만원|천원|원)\)',pre)
            if not um or not re.search(r'장부[금가]액 \| 공정가치',pre): continue
            if abs(I(mm.group(1))*U[um[-1]]-o['ip'])<=0.005*o['ip']: C.append(I(mm.group(2))*U[um[-1]]); break
    if not any(o['ip'] and 0.7*o['ip']<=x<=2*o['ip'] for x in C):   # 주소마다 한 칸씩 적은 표: '공시된 공정가치'부터 '전기' 앞까지의 금액 칸을 모은다
        for mm in re.finditer(r'공시된 공정가치',n):
            pre=n[max(0,mm.start()-400):mm.start()]; um=re.findall(r'\(단위 ?: ?(백만원|천원|원)\)',pre)
            if not um or '투자부동산' not in pre+n[mm.end():mm.end()+300]: continue
            seg=n[mm.end():mm.end()+15000]; cut=min([x for x in (seg.find('| 전기 |'),seg.find('(단위')) if x>0] or [2500]); seg=seg[:cut]
            t=pick([I(x) for x in re.findall(r'\| ([\d,]{9,}) (?=\|)',seg)],'')
            if t: C.append(t*U[um[-1]])
    for mm in re.finditer(r'투자부동산의 공정가치는 ([\d,]{4,}) ?(백만원|천원|원)',n): C.append(I(mm.group(1))*U[mm.group(2)])   # 문장으로 적은 경우
    if o['ip']:   # 건물마다 한 줄씩 '장부 | 공정가치 | 장부 | 공정가치': 장부 칸의 합이 재무상태표와 같을 때만 공정가치 칸을 더한다
        for mm in re.finditer(r'\(단위 ?: ?(백만원|천원|원)\)[^(]{0,60}?당기말 \| 전기말 \| 장부[금가]액 \| 공정가치[^|]*\| 장부[금가]액 \| 공정가치[^|]*\|',n):
            seg=n[mm.end():mm.end()+3000]; cut=seg.find('(단위'); seg=seg[:cut] if cut>0 else seg; z=lambda x:0 if x=='-' else I(x)
            rows=[(z(a_),z(b_)) for a_,b_,c_,d_ in re.findall(r'\| ([\d,]{6,}|-) \| ([\d,]{6,}|-) \| ([\d,]{6,}|-) \| ([\d,]{6,}|-) (?=\|)',seg)]
            if len(rows)>1 and abs(sum(a_ for a_,_ in rows[:-1])-rows[-1][0])<=2: rows=rows[-1:]
            if rows and abs(sum(a_ for a_,_ in rows)*U[mm.group(1)]-o['ip'])<=0.01*o['ip']: C.insert(0,sum(b_ for _,b_ in rows)*U[mm.group(1)])
    if o['ip']:   # 건물마다 소계를 적고 끝에 '합계 | 장부 | 공정가치'
        for mm in re.finditer(r'합 ?계 \| ([\d,]{9,}) \| ([\d,]{9,}) \|',n):
            pre=n[max(0,mm.start()-8000):mm.start()]; k_=pre.rfind('(단위'); hd=pre[k_:k_+160] if k_>=0 else ''; um=re.search(r'\(단위 ?: ?(백만원|천원|원)\)',hd)
            if um and re.search(r'장부[금가]액 \| 공정가치 \|',hd) and abs(I(mm.group(1))*U[um.group(1)]-o['ip'])<=0.01*o['ip']: C.insert(0,I(mm.group(2))*U[um.group(1)]); break
    o['cand']=C[:]
    strong=bool(re.search(r'투자부동산 ?평가 ?(?:이익|손실)|공정가치 조정으로 인한 이익',n))   # 손익에 건물 평가이익·손실이 있으면 시세로 적는 리츠
    fv0=None if strong else next((x for x in C if o['ip'] and 0.7*o['ip']<=x<=2*o['ip']),None)
    fvm=strong or (fv0 is None and '원가모형' not in n and bool(re.search(r'공정가치모형|평가금액과 일치|공정가치로 측정되는 비금융자산',n)))
    if fv0 and o['ip'] and abs(fv0-o['ip'])<=0.001*o['ip']: fv0=None; fvm=True
    same=fv0 is None and not fvm and bool(o['ip']) and bool(re.search(r'투자부동산의 공정가치는 장부[금가]액과 (?:중요한|유의적인) 차이가 없',n))   # 회사가 '감정가와 장부 값이 거의 같다'고 적은 경우
    if same: fv0=o['ip']
    if fv0: o['fv']=fv0; o['model']='산 값(감정가는 주석)' if not same else '산 값(회사가 감정가와 차이 없다고 적음)'
    elif fvm: o['fv']=o['ip']; o['model']='시세로 적음'
    else: o['fv']=None; o['model']='감정가 못 찾음'
    ds=re.findall(r'20\d\d-\d\d-\d\d',' '.join(x[1] for x in re.findall(r'(평가기준일[^|]*\|)((?:\s*20\d\d-\d\d-\d\d\s*\|)+)',n)))
    ds+=[f'{y}-{int(mo):02d}-{int(d):02d}' for y,mo,d in re.findall(r'(20\d\d)년 ?(\d{1,2})월 ?(\d{1,2})일 ?(?:을 )?기준으로 평가',n)]
    ds+=[f'{y}-{int(mo):02d}-{int(d):02d}' for y,mo,d in re.findall(r'평가기준일 ?: ?(20\d\d)년 ?(\d{1,2})월 ?(\d{1,2})일',n)]
    ds+=[f'{y}-{int(mo):02d}-{int(d):02d}' for y,mo,d in re.findall(r'(20\d\d)년 ?(\d{1,2})월 ?(\d{1,2})일 \| (?:㈜|\(주\)|주식회사)?[^|]{0,14}감정평가',n)]
    ds+=[f'{y}-{int(mo):02d}-{int(d):02d}' for y,mo,d in re.findall(r'(20\d\d)년 ?(\d{1,2})월 ?(\d{1,2})일을 평가기준일로',n)]
    ds+=[f'{y}-{int(mo):02d}-28' for y,mo in re.findall(r'(20\d\d)년 ?(\d{1,2})월 ?말 ?기준으로 평가',n)]
    o['fvdates']=[min(ds),max(ds)] if ds else None
    if o['fv'] and o['ip'] and o['eq'] and o['eqp']:
        up=(o['fv']-o['ip'])*(o['eqp']/o['eq'])   # 비지배 몫은 자본 비율대로 뺀다(어림)
        o['nav']=o['eqp']+up
    if not o['ip'] and o['assets'] and o['eqp']:   # 건물을 펀드로 가진 리츠: 펀드 지분을 펀드가 매긴 값(순자산 값)으로 적었으면 장부 자본이 곧 순자산
        F=sum({int(m.group(1).replace(',',''))*u for m in re.finditer(r'(?:^|\| )[^|]*(?:당기손익[- ]?공정가치 ?측정 ?(?:지정 ?)?금융자산|당기손익인식금융자산|비연결종속기업 ?투자|매각예정)[^|]*\| ([\d,]{6,}) \|',f[:(f.find('부채총계')+1 or len(f)+1)-1])})
        if F and F+o['cash']>=0.7*o['assets'] and re.search(r'순자산가치|수익증권|부동산 ?펀드|집합투자',n) and re.search(r'당기손익[- ]?공정가치|당기손익인식',n):
            o['fund']=F; o['nav']=o['eqp']; o['model']='펀드가 매긴 값'
    cm=re.search(r'보통주 \| 발행주식총수 \| ([\d,]+)',T['cap']); pm=re.search(r'(?:우선주|종류주) \| 발행주식총수 \| ([\d,]+)',T['cap'])
    o['sh']=int(cm.group(1).replace(',','')) if cm else None; o['psh']=int(pm.group(1).replace(',','')) if pm else 0
    if not o['sh']:
        sm=re.search(r'발행주식의 총수[^|]*\| ([\d,]+) \| ([\d,\-]+) \| ([\d,]+)',T.get('stk') or '')
        if sm: o['sh']=int(sm.group(3).replace(',','')); o['psh']=0
    o['flags']=[t for k,t in FLAGS if re.search(k,n)]
    o['covenant']=[n[max(0,m.start()-60):m.start()+200] for m in list(re.finditer(r'LTV|Cash ?Trap|현금유보',n))[:1]]
    U2={'백만원':1e6,'천원':1e3,'원':1}
    def buckets(head,rows,skip=None):
        for hm in re.finditer(head+r'[^|]{0,12}\| 당기 \| \(단위 ?: ?(천원|백만원|원)\)',n):
            if skip and re.search(skip,n[max(0,hm.start()-30):hm.end()]): continue
            seg=n[hm.end():hm.end()+1100]; cut=seg.find('| 전기 |'); seg=seg[:cut] if cut>0 else seg; u_=U2[hm.group(1)]
            pr=re.findall(r'\| ([^|]*?\d ?(?:년|개월)[^|]*?(?:이내|초과|미만)[^|]*?) \| ([\d,]{4,}) (?=\|)',seg)   # 이름과 금액이 번갈아 나오는 표
            if len(pr)>=2: return [(k.strip(),int(v.replace(',',''))*u_) for k,v in pr]
            for row in rows:
                j=seg.find(row)
                if j<0: continue
                labs=[x.strip() for x in seg[:j].split('|') if re.search(r'이내|초과|미만',x)]
                if len(labs)!=len(set(labs)): break   # 건물마다 되풀이되는 표는 읽지 않는다
                vals=[int(x.replace(',',''))*u_ for x in re.findall(r'\| ([\d,]+) (?=\|)',seg[j+len(row)-2:j+len(row)+220])][:len(labs)]
                if labs and len(labs)==len(vals): return list(zip(labs,vals))
            labs=[x.strip() for x in seg[:seg.find('미할인현금흐름')].split('|') if re.search(r'이내|초과|미만',x)] if '미할인현금흐름' in seg else []
            if labs and len(labs)==len(set(labs)):   # 합계 줄이 없으면 항목 줄을 더한다
                tot=[0]*len(labs); k=0
                for rm in re.finditer(r'[^|,]+, ?미할인현금흐름 \|((?: [\d,]+ \|)+)',seg):
                    v_=[int(x.replace(',',''))*u_ for x in re.findall(r'[\d,]+',rm.group(1))]
                    if len(v_)>=len(labs): tot=[a_+b_ for a_,b_ in zip(tot,v_)]; k+=1
                if k: return list(zip(labs,tot))
        return None
    o['due']=buckets(r'(?:비파생금융부채의 만기분석에 대한 공시|금융부채의 잔존계약 만기에 따른 만기분석에 대한 공시)',['비파생금융부채, 할인되지 않은 현금흐름 |','| 합계 |'])
    o['rent']=buckets(r'운용리스료의 만기분석 공시',['받게 될 할인되지 않은 운용 리스료 |','최소리스료, 원화 |','| 최소리스료 |'])
    if o['mkt']==0 and v('차입금 ?및 ?사채') is not None: o['mkt']=None; o['mktnote']='대출과 채권을 한 줄로 적어 나눌 수 없음'
    d=re.search(r'현금배당금총액\(백만원\) \| ([\d,]+)',T['div']); o['div']=int(d.group(1).replace(',',''))*1e6 if d else None
    return o

def snips(code,width=260,cap=6000):
    """카드의 읽고 채우는 칸(무엇을 어디에 가졌나·임대율·세입자·운용사·수수료·최대주주)을 채울 때 읽을 보고서 조각. 숫자는 여기 적힌 것만 옮긴다."""
    T=report(code,A1,END); out=[]; used=[]
    def add(tag,txt,pat,k=2,w=width):
        for m in list(re.finditer(pat,txt or ''))[:k]:
            a=max(0,m.start()-60)
            if any(abs(a-x)<w for t,x in used if t==tag): continue
            used.append((tag,a)); out.append(f'[{tag}] '+(txt[a:a+w]).replace('\n',' '))
    b=T['biz']
    add('건물',b,r'소재지|위치 \||연면적|주소 \||자산 ?개요|물류센터|보유 ?자산',5,360)
    nn=T['cnt'] if len(T['cfs'])>500 else T['snt']; add('건물값',nn,r'공시된 공정가치|공정가치 정보 공시|투자부동산의 공정가치는',1,700)
    add('임대율',b,r'임대율|공실률|임대 ?현황',4,330); add('세입자',b,r'주요 ?임차인|임차인 구성|책임 ?임대차|마스터리스',3)
    add('운용사',b,r'\| 자산관리 \||자산관리회사는',2,420); add('수수료',b,r'운용보수|자산관리수수료|매입수수료',2,300)
    add('최대주주',T['own'],r'최대주주',1,420)
    return '\n'.join(out)[:cap]

