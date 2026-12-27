"""자산주 카드: 팔 수 있는 자산(순현금 + 상장 주식 + 투자부동산)이 시가총액의 몇 %인지를 10년 기록에 견준다.
  DART_KEY=본인키 python3 asset.py 신도리코 003240     # 이름이나 코드, 여러 개면 탭 → asset_work/card.html
  python3 asset.py 경방 --out 카드.html --work 작업폴더 --lang en
순현금 = 현금 + 1년 안에 찾을 수 있는 금융상품 − 빌린 돈과 리스 빚. 상장 주식은 그 달 주가, 투자부동산은 장부 값. 공장·땅·본사 건물은 넣지 않는다.
자료: 전자공시(OpenDART) 사업보고서의 재무상태표·타법인출자 현황·주식 수·배당, 주가 Yahoo. 값을 추정하지 않는다."""
import sys,os,re,json,datetime as dt
os.environ.setdefault('HOLD_WORK',os.environ.get('ASSET_WORK','asset_work')); os.environ.setdefault('HOLD_LANG',os.environ.get('ASSET_LANG','ko'))
import hold as H
from hold import cd,kv,eok,ui,cache,api,corp,chart,smul,find,annual,subcode,num,KEY,LANG,OUT,ARG
ym=lambda m:f'{m[:4]}년 {int(m[5:7])}월'
STF=r'^(단기금융상품|단기금융자산|기타유동금융자산|유동금융자산|기타단기금융자산|단기투자자산|단기투자증권|유동성?당기손익-?공정가치(측정)?금융자산|당기손익-?공정가치(측정)?금융자산|단기당기손익-?공정가치(측정)?금융자산|유동상각후원가(측정)?금융자산|단기예금|정기예금|단기매매금융자산)$'
DEBT=r'차입금|사채|차입부채|유동성장기부채'; NOTD=r'이자|미지급|할인|할증|자산|비용|손익'
def fin(code,year):   # 그해 재무상태표·손익(연결 먼저, 없으면 별도)에서 필요한 줄만
    def g():
        cc=corp(code)
        if not cc: raise IOError('회사 번호를 찾지 못함')
        fs='연결'; F=api('fnlttSinglAcntAll',cc,year,'&fs_div=CFS')
        if not F: fs='별도'; F=api('fnlttSinglAcntAll',cc,year,'&fs_div=OFS')
        if not F: return {'none':1}
        return dict(fs=fs,rows=[[x['sj_div'],x.get('account_id') or '',re.sub(r'\s','',x['account_nm']),num(x['thstrm_amount']) or 0] for x in F if x['sj_div'] in('BS','IS','CIS')])
    raw=cache(f'fsr_{code}_{year}.json',400 if year<dt.date.today().year-1 else 20,g) or {}
    if not raw or raw.get('none'): return raw
    B=[x for x in raw['rows'] if x[0]=='BS']; P=[x for x in raw['rows'] if x[0]!='BS']
    one=lambda rows,ids,names:next((x[3] for x in rows if x[1] in ids),None) or next((x[3] for x in rows if x[2] in names),None)
    ix=lambda nm:next((k for k,x in enumerate(B) if x[2]==nm),None); a,b,t=ix('유동자산'),ix('비유동자산'),ix('자산총계')
    if a is not None and b is not None: cur=set(range(a+1,b)) if a<b else set(range(a+1,t if t is not None and t>a else len(B)))   # 유동자산 칸에 든 줄만 '1년 안에 찾을 수 있는 돈'으로 본다
    else: cur=None
    o=dict(fs=raw['fs'],year=year); o['cash']=one(B,('ifrs-full_CashAndCashEquivalents',),('현금및현금성자산',)) or 0
    st=[(x[2],x[3]) for k,x in enumerate(B) if re.match(STF,x[2]) and x[3] and (k in cur if cur is not None else not re.search('비유동|장기',x[2]))]; o['stfin']=sum(v for _,v in st); o['st']=st
    dd=[]
    for x in B:
        if re.search(DEBT,x[2]) and not re.search(NOTD,x[2]) and x[3] and (x[2],x[3]) not in dd: dd.append((x[2],x[3]))
    agg=[d for d in dd if re.search(r'및|차입부채$',d[0])]; part=[d for d in dd if d not in agg]   # '차입금및사채' 같은 합계 줄과 낱줄이 함께 있으면 낱줄만 더한다
    use=part if part and agg and abs(sum(v for _,v in agg)-sum(v for _,v in part))<sum(v for _,v in part)*.6 else dd
    ls=[(x[2],x[3]) for x in B if '리스부채' in x[2] and x[3]]; parts=[l for l in ls if re.search('유동|장기|단기',l[0])]; ls=parts or ls[:1]   # 유동·비유동으로 나뉘어 있으면 그 둘, 아니면 합계 한 줄
    o['lease']=sum(v for _,v in ls); o['debt']=sum(v for _,v in use)+o['lease']; o['dd']=use+ls
    o['ip']=one(B,('ifrs-full_InvestmentProperty',),('투자부동산',)) or 0; o['ppe']=one(B,('ifrs-full_PropertyPlantAndEquipment',),('유형자산',)) or 0
    o['eq']=one(B,('ifrs-full_EquityAttributableToOwnersOfParent',),('지배기업의소유주에게귀속되는자본','지배기업소유주지분','지배기업의소유지분')) or one(B,('ifrs-full_Equity',),('자본총계',)); o['nci']=one(B,('ifrs-full_NoncontrollingInterests',),('비지배지분',)) or 0
    o['op']=one(P,('dart_OperatingIncomeLoss',),('영업이익','영업이익(손실)','영업손익')); o['ni']=one(P,('ifrs-full_ProfitLossAttributableToOwnersOfParent',),('지배기업의소유주에게귀속되는당기순이익','지배기업소유주지분','지배기업의소유주지분')) or one(P,('ifrs-full_ProfitLoss',),('당기순이익','당기순이익(손실)'))
    o['fin']=any(re.search(r'예수부채|보험계약부채|예수금및|책임준비금|대출채권',x[2]) for x in B)
    return o
def ipfv(code,year,fs):   # 회사가 주석에 적은 투자부동산 공정가치(있을 때만). 값을 추정하지 않고 적힌 숫자만 읽는다
    def g():
        import dart
        L,_=dart.search(code,f'{year+1}0101',f'{year+1}1231'); A=[x for x in L if re.match(rf'(\[.*?\])?\s*사업보고서 \({year}\.',x[0])]
        if not A: return {'v':None}
        N=dart.nodes(A[0][1]); key='연결재무제표' if fs=='연결' else '재무제표'
        d=[n for n in N if re.sub(r'\s','',n['text']).endswith(key+'주석')] or [n for n in N if '주석' in n['text']]
        if not d: return {'v':None}
        t=dart.view(d[0] if fs=='연결' else d[-1]); M=list(re.finditer(r'투자부동산\s*공정가치\s*\|\s*([\d,]{5,})((?:\s*\|\s*[\d,]{5,})*)',t))
        if not M: return {'v':None}
        tot=[m for m in M if '합계' in t[max(0,m.start()-500):m.start()]]; m=(tot or M)[0]   # '합계' 표가 있으면 그 표, 없으면 첫 표의 칸을 더한다
        nums=[H.num(x) for x in re.findall(r'[\d,]{5,}',m[0])]; u=re.findall(r'단위\s*:\s*([^)]*)\)',t[max(0,m.start()-1500):m.start()]); unit=1e6 if u and '백만원' in u[-1] else 1e3 if u and '천원' in u[-1] else 1
        return {'v':sum(nums)*unit}
    try: return (cache(f'ipfv_{code}_{year}.json',400,g) or {}).get('v')
    except Exception: return None
def stakes(A,F,month,last=False):   # 상장 주식 지분의 그 달 값. 연결 장부를 쓸 때는 이미 합쳐진 자회사(지분 50% 이상)를 뺀다
    fy=f"{A['year']}-12-31"; rows=[]
    for name,is_l,shs,pct,bk,*_ in A.get('inv',[]):
        if F['fs']=='연결' and pct>=50: continue
        if is_l is False or not shs or bk<(A.get('equity') or 0)*.002: continue
        sc=subcode(name,shs,pct,fy)
        if not sc: continue
        px=chart(sc[0],sc[2]); p=px['last'][1] if last else px['M'].get(month) if px else None
        if p: rows.append([sc[1],shs*smul(px,fy)*p,pct])
    return rows
def sure(A,F,month,own,pref,last=False):
    p=own['last'][1] if last else own['M'].get(month)
    if not p or not A.get('issued') or not A['issued'][0]: return None
    fy=f"{A['year']}-12-31"; cap=A['issued'][0]*smul(own,fy)*p
    if pref and A['issued'][1]:
        pp=pref['last'][1] if last else pref['M'].get(month)
        if pp: cap+=A['issued'][1]*smul(pref,fy)*pp
    L=stakes(A,F,month,last); net=F['cash']+F['stfin']-F['debt']; lv=sum(r[1] for r in L)
    return dict(cap=cap,net=net,lst=lv,ip=F['ip'],tot=net+lv+F['ip'],L=L)
def build(q):
    if not KEY: return None,f'{q} → 전자공시 키(DART_KEY)가 필요합니다. opendart.fss.or.kr에서 무료로 받습니다.'
    f=find(q)
    if not f:   # 이름이 바뀐 회사: 전자공시의 회사 이름 찾기로 지금 종목 코드를 찾는다
        try:
            for cc,cn in list(dict.fromkeys(re.findall(r"openCorpInfoNew\('(\d{8})'[^>]*>\s*([^<\r\n]{1,40})",H.dsearch(q))))[:2]:
                jj=json.loads(H.subprocess.run(['curl','-s','-m','40',f'https://opendart.fss.or.kr/api/company.json?crtfc_key={KEY}&corp_code={cc}'],capture_output=True).stdout or b'{}'); sc=(jj.get('stock_code') or '').strip()
                if sc: f=find(sc); break
        except Exception: pass
    if not f: return None,f'{q} → 찾지 못함'
    c,n,mk=f; H.CODE[n]=c; H.OWN[0]=c
    if '리츠' in n and ' ' not in n.strip(): return n,ui.head(n,'잴 수 없음','nb','리츠입니다. 건물 값에 견줘 재는 리츠분석으로 보세요.')
    own=chart(c,mk); pref=chart(c[:5]+'5',mk)
    if not own: return n,ui.head(n,'확인 못 함','nb','가격 기록을 받지 못했습니다.')
    y1=dt.date.today().year-1; Y={}
    for y in range(y1,y1-11,-1):
        F=fin(c,y)
        if not F or F.get('none'):
            if y==y1: continue
            break
        A=cache(f"{'ap3' if y>=dt.date.today().year-2 else 'ap'}_{c}_{y}.json",400 if y<dt.date.today().year-1 else 20,lambda:H.apiannual(c,y)) or {}   # 주식 수·배당·지분 표(공식 창구). 옛 보고서를 직접 읽지는 않는다
        if A.get('issued') and A['issued'][0]: Y[y]=(A,F)
    if not Y: return n,ui.head(n,'확인 못 함','nb','사업보고서의 재무상태표를 받지 못했습니다.')
    ly=max(Y); A,F=Y[ly]
    if F.get('fin'): return n,ui.head(n,'잴 수 없음','nb','은행·보험·증권 같은 금융회사입니다. 현금과 금융자산이 곧 장사 밑천이라 "팔 수 있는 자산"으로 볼 수 없습니다.')
    invb=sum(x[4] for x in A.get('inv') or [])
    if A.get('equity') and invb>=A['equity']*.5: return n,ui.head(n,'지주사분석으로','nb',f'회사 혼자의 자본 가운데 {invb/A["equity"]*100:.0f}%가 다른 회사 지분입니다. 지주사라 지주사 카드(버핏 빌리지 뒤에 회사 이름)로 보는 것이 맞습니다.')
    now=sure(A,F,None,own,pref,last=True)
    if not now: return n,ui.head(n,'확인 못 함','nb','시가총액을 계산하지 못했습니다.')
    R=[]
    for m in sorted(own['M']):
        y=int(m[:4])-(1 if int(m[5:7])>=4 else 2); t=Y.get(y) or Y.get(y-1)   # 사업보고서는 3월 말에 나온다. 1~3월에는 그 전 해 보고서까지만 알 수 있었다
        if not t: continue
        s=sure(t[0],t[1],m,own,pref)
        if s and s['cap']>0: R.append((m,s['tot']/s['cap']*100))
    p=now['tot']/now['cap']*100; tm=dt.date.today().strftime('%Y-%m'); R=[x for x in R if x[0]!=tm][-120:]+[(tm,p)]
    # 본업과 돌려주기
    ys=sorted(Y); ops=[(y,Y[y][1].get('op')) for y in ys if Y[y][1].get('op') is not None]; loss=sum(1 for _,o in ops if o<0); loss5=sum(1 for _,o in ops[-5:] if o<0)
    roe=F['ni']/F['eq']*100 if F.get('ni') is not None and F.get('eq') else None
    px=own['last'][1]; dy=A['dps']/px*100 if A.get('dps') else None; e,s=Y[ys[0]][0],Y[ys[-1]][0]; ch=(s['issued'][0]*smul(own,f"{ys[-1]}-12-31"))/(e['issued'][0]*smul(own,f"{ys[0]}-12-31"))-1 if len(ys)>1 else None
    tr=(A.get('treasury') or [None])[0]; trp=tr/A['issued'][0]*100 if tr else 0
    W=[]
    if loss5>=3: W.append(f'⚠ 최근 5년 가운데 {loss5}년이 영업적자입니다. 본업이 돈을 잃으면 가진 자산이 줄어듭니다.')
    if not dy and A.get('dpsok') and (ch is None or ch>-.01): W.append('⚠ 배당이 없고 주식 수도 줄지 않았습니다. 자산이 많아도 주주에게 돌아오지 않으면 계속 싼 채로 남을 수 있습니다.')
    if F['fs']=='연결' and F.get('eq') and F['nci']>F['eq']*.2: W.append(f'⚠ 연결 장부의 현금에는 다른 주주 몫이 섞여 있습니다(비지배지분이 자본의 {F["nci"]/(F["eq"]+F["nci"])*100:.0f}%). 이 회사 주주 몫은 더 작습니다.')
    warn=''.join(f'<div class="wn">{w}</div>' for w in W); years=len(R)/12
    line=f'시가총액 {eok(now["cap"])} · 팔 수 있는 자산 {eok(now["tot"])}'
    v=[b for _,b in R]; qv=sorted(v); m=len(v)
    if m<60:
        B=ui.head(n,'잴 수 없음','nb',f'기록이 {m}달뿐이라 지금 자리가 높은 편인지 견줄 과거가 없습니다.',warn)+cd('팔 수 있는 자산이 시가총액의 몇 %인가',f'{p:.0f}%',f'<div class="s">{line}</div>')
    elif p<30 and qv[m//2]<30:
        land=F['ppe']>=now['cap']   # 공장·땅 장부 값이 시가총액보다 큰 회사: 땅 부자일 수 있으나 이 자로는 못 잰다
        B=(ui.head(n,'이 자로는 안 잡힘','nb',f'팔 수 있는 자산은 시가총액의 {p:.0f}%뿐이지만, 공장·땅·건물의 장부 값이 시가총액의 {F["ppe"]/now["cap"]*100:.0f}%입니다. 땅이 많은 회사일 수 있으나 이 카드는 땅값을 추정하지 않아 잴 수 없습니다. 사업보고서의 토지 내역을 직접 확인하세요.',warn) if land else ui.head(n,'자산주 아님','nb',f'팔 수 있는 자산이 시가총액의 {p:.0f}%뿐이고, 지난 {years:.0f}년의 가운데 값도 {qv[m//2]:.0f}%입니다. 가진 자산보다 버는 돈으로 값이 매겨지는 회사라 매수매도분석으로 보는 것이 맞습니다.',warn))+cd('팔 수 있는 자산이 시가총액의 몇 %인가',f'{p:.0f}%',f'<div class="s">{line}</div>')
    else:
        hi=max(R,key=lambda x:x[1]); lo=min(R,key=lambda x:x[1]); med=qv[m//2]; near=hi[1]/1.1; pct=round(sum(x>p for x in v)/(m-1)*100)
        z=('바닥 근처','gb') if p>=near and p>0 else ('싼 편','gb') if pct<33 and p>0 else ('중간','nb') if pct<=67 and p>0 else ('비싼 편','ob')
        more=f'<div class="kvs">{kv("가장 높았던 때",f"{hi[1]:.0f}% ({ym(hi[0])})")}{kv("가장 낮았던 때",f"{lo[1]:.0f}% ({ym(lo[0])})")}{kv("가운데 값",f"{med:.0f}%")}</div><div class="s" style="margin-top:8px">100%를 넘으면 팔 수 있는 자산만으로 회사 값(시가총액)을 넘는다는 뜻입니다. 높다고 사라는 뜻이 아닙니다. 한국에는 10년 넘게 이 상태로 남은 회사가 많습니다.</div>'
        B=ui.top(n,z,pct,years,warn)+cd('팔 수 있는 자산이 시가총액의 몇 %인가',f'{p:.0f}%',H.hichart(R,p,near,med)+f'<div class="s">{line}<br>높을수록 싼 쪽. 초록 선 {near:.0f}%가 바닥 근처</div>',more)
    # 무엇을 가졌나
    parts=[('순현금',now['net']),('상장 주식',now['lst']),('투자부동산',now['ip'])]; mx=max([abs(b) for _,b in parts]+[1])
    bars=''.join(ui.bar(a,abs(b)/mx*100,eok(b),'b' if b>=0 else 'g') for a,b in parts)
    det=kv('현금',eok(F['cash']))+''.join(kv(a[:14],eok(b)) for a,b in F['st'][:5])+''.join(kv('(빚) '+a[:12],'-'+eok(b)) for a,b in F['dd'][:6])+''.join(kv(r[0][:12],f'지분 {r[2]:.0f}% · {eok(r[1])}') for r in sorted(now['L'],key=lambda r:-r[1])[:6])
    fvl=''
    if F['ip']>now['cap']*.05:
        fv=ipfv(c,ly,F['fs'])
        if fv and F['ip']*.5<fv<F['ip']*20: fvl=f'<div class="m" style="margin-top:8px">회사가 주석에 적은 투자부동산 공정가치는 <b>{eok(fv)}</b>입니다(장부 값 {eok(F["ip"])}). 이 값으로 바꾸면 비율은 {(now["tot"]-F["ip"]+fv)/now["cap"]*100:.0f}%입니다. 회사가 스스로 매긴 값이라 판정에는 쓰지 않았습니다.</div>'
    B+=cd('무엇을 가졌나',eok(now['tot']),f'<div style="margin-top:10px">{bars}</div><div class="s">순현금 = 현금과 1년 안에 찾을 수 있는 금융상품 − 빌린 돈과 리스 빚. 투자부동산은 장부 값</div>{fvl}',f'<div class="kvs">{det}</div><div class="s" style="margin-top:8px">사업보고서 ({ly}.12) {F["fs"]} 재무상태표의 숫자 그대로입니다. 상장 주식은 그 보고서의 주식 수에 오늘 주가를 곱했습니다. 빌린 돈에는 차입금·사채와 리스부채(빌려 쓰는 매장·건물에 앞으로 낼 돈)를 넣었습니다. 퇴직금과 충당부채는 빼지 않았습니다. 투자부동산은 회사가 장부에 적은 값이고 실제 값과 다를 수 있습니다.</div>')
    unl=sum(x[4] for x in A.get('inv') or [] if not any(r[0] and x[0] and r[0][:3]==H.clean(x[0])[:3] for r in now['L']))
    B+=cd('합에 넣지 않은 것',eok(F['ppe']),f'<div class="s">공장·땅·본사 건물 같은 유형자산의 장부 값입니다. 팔면 사업이 멈추므로 넣지 않았습니다. 오래전에 산 땅은 장부 값이 실제보다 훨씬 작을 수 있습니다. 값을 따로 추정하지 않았습니다.</div>'+(f'<div class="s" style="margin-top:6px">주가가 없는 다른 회사 지분(장부 값 {eok(unl)})과 재고, 받을 돈도 넣지 않았습니다.</div>' if unl>0 else ''))
    big=f'주주 돈 100원으로 {roe:.0f}원' if roe is not None else '확인 못 함'
    B+=cd('본업은 돈을 버나',big,f'<div class="kvs">{kv(f"영업이익 ({ops[-1][0]}년)",eok(ops[-1][1]) if ops else "확인 못 함")}{kv(f"최근 {len(ops)}년 중 영업적자",f"{loss}번")}</div><div class="s" style="margin-top:8px">자산이 많아도 본업이 계속 돈을 잃으면 그 자산으로 메우게 됩니다. 한 해 번 돈(순이익)을 주주 몫 자본으로 나눈 값입니다.</div>')
    B+=cd('주주에게 돌아오나',f'배당 {dy:.1f}%' if dy else '배당 없음' if A.get('dpsok') else '배당 확인 못 함',f'<div class="kvs">{kv("한 주 배당",f"{A['dps']:,.0f}원 ({ly}년)" if A.get("dps") else "확인 못 함")}{kv(f"{ys[0]}년 말보다 주식 수",("거의 그대로" if abs(ch)<.01 else f"{ch*100:+.0f}%") if ch is not None else "확인 못 함")}{kv("회사가 들고 있는 자기 주식",f"{trp:.0f}%")}</div>','<div class="s">가진 것이 많아도 주주에게 돌려주지 않으면 싼 값은 좁혀지기 어렵습니다. 주식 수가 줄었다면 회사가 자기 주식을 사서 없앤 것이고, 남은 주주의 몫이 커집니다. 들고만 있는 자기 주식은 없앤 것이 아닙니다.</div>')
    B+='<div class="cd"><div class="m">이 카드는 가진 자산과 견준 값만 봅니다. <b>사업 자체가 좋은지</b>는 질적분석·양적분석으로 따로 보세요.</div></div>'
    return n,B
FOOT='팔 수 있는 자산 = 순현금(현금 + 1년 안에 찾을 수 있는 금융상품 − 빌린 돈과 리스 빚) + 상장 주식(그 달 주가) + 투자부동산(장부 값). 연결 재무상태표를 먼저 쓰고, 그때는 이미 합쳐진 자회사(지분 50% 이상) 주식은 넣지 않았습니다. 과거는 월말 값이고 바로 앞 해 사업보고서의 숫자를 썼습니다. 바닥 근처 선 = 기록 중 가장 높았던 값 ÷ 1.1. 세금은 빼지 않았습니다.<br>출처: 재무상태표·지분·주식 수·배당은 전자공시(OpenDART) 사업보고서, 주가 Yahoo, 자회사 시가총액 네이버'
if __name__=='__main__':
    if LANG=='en':
        import lang; lang.RESOLVE=lambda x:f'{x} ({H.CODE[x]})' if x in H.CODE else None
    PG=[]
    for q in ARG:
        try: n,B=build(q)
        except Exception as e:
            import traceback; n,B=None,f'{q} → 오류 {type(e).__name__}: {str(e)[:80]} @{traceback.extract_tb(e.__traceback__)[-1].lineno}'
        if n is None: print(B); continue
        bd=re.search(r'class="bd.*?>(.*?)<',B).group(1); big=re.search(r'몇 %인가.*?class="big">(.*?)<',B,re.S); print(f'{n} | {bd} | 자산 비율 {big.group(1) if big else "-"}'); PG.append((n,B))
        open(OUT,'w',encoding='utf-8').write(ui.page([(H.CODE.get(x,x) if LANG=='en' else x[:10],y) for x,y in PG],FOOT,'자산주 카드'))
    print('→',OUT)
