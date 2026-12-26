"""해외 테마 ETF: 담은 회사를 모두 합쳐 PBR·PER 10년 흐름을 잰다. python3 us_basket.py ETF코드 [폴더]
장부 = 미국 SEC companyfacts(제출일 기준), 주가·주식분할 = Yahoo, 대조 = 네이버 해외주식"""
import json,re,sys,os,time,subprocess,datetime as dt,bisect
from concurrent.futures import ThreadPoolExecutor as TP
import dart
E=sys.argv[1]; OUT=sys.argv[2] if len(sys.argv)>2 else 'b_'+E; os.makedirs(OUT,exist_ok=True)
X={'COCA-COLA CO/THE':'KO','SLB LTD':'SLB','T ROWE PRICE GROUP INC':'TROW','FEDERAL AGRIC MTG CORP-CL C':'AGM','ORRSTOWN FINL SERVICES INC':'ORRF','ARM Holdings PLC':'ARM','ASML HOLDING NV-NY REG SHS':'ASML','ARM HOLDINGS PLC-ADR':'ARM','CREDO TECHNOLOGY GROUP HOLDI':'CRDO','GENERAL AEROSPACE CO':'GE','BERKSHIRE HATHAWAY INC-CL B':'BRK-B','BERKSHIRE HATHWAY CL B ORD.':'BRK-B','Berkshire Hathaway Inc':'BRK-B','WABTEC CORP':'WAB','WR BERKLEY CORP':'WRB','HCA HOLDINGS INC':'HCA'}
ADR={'TSM':5}           # 예탁증서 1장 = 보통주 몇 주
OLD={'AVGO':[1649338,1441634],'MRVL':[1058057]}   # 합병·이전으로 바뀌기 전 회사 번호
CUR={'TSM':'TWD=X','ASML':'EURUSD=X'}
def sh(u,f,age=86400*5):
    p=f'uscache/{f}'
    if not os.path.exists(p) or time.time()-os.path.getmtime(p)>age:
        nv='stock.naver' in u      # 네이버에 없는 회사는 한 번만 묻고 기억한다
        for i in range(1 if nv else 3):
            r=subprocess.run(['curl','-s','--compressed','-m','25','-A',os.environ.get('SEC_CONTACT','etf-card contact@example.com') if 'sec.gov' in u else 'Mozilla/5.0',u],capture_output=True).stdout
            if len(r)>200 or nv: open(p,'wb').write(r or b'{}'); break
            time.sleep(1.5)
    return open(p,errors='replace').read() if os.path.exists(p) else ''
TODAY=dt.date.today().isoformat(); PATCH=[]
D=lambda s:dt.date.fromisoformat(s)
def chart(t,iv='1mo'):
    r=json.loads(sh(f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1451606400&period2=1798700000&interval={iv}&events=split',f'y_{t}_{iv}.json',43200))['chart']['result'][0]
    m={}
    for a,b in zip(r['timestamp'],r['indicators']['quote'][0]['close']):
        if b: m[time.strftime('%Y-%m',time.gmtime(a+14400))]=b
    sp=sorted((dt.date.fromtimestamp(v['date']),v['numerator']/v['denominator']) for v in r.get('events',{}).get('splits',{}).values())
    return m,sp
def facts(j,ns,k,units): 
    u=j['facts'].get(ns,{}).get(k,{}).get('units',{})
    for q in units:
        if q in u: return u[q]
    return []
def company(t,cik):
    j=json.loads(sh(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json',f'c_{t}.json')); 
    for c in OLD.get(t,[]):
        k=json.loads(sh(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json',f'c_{t}_{c}.json') or '{}')
        for ns,V in k.get('facts',{}).items():
            for a,v in V.items():
                for u,L in v['units'].items(): j['facts'].setdefault(ns,{}).setdefault(a,{'units':{}})['units'].setdefault(u,[]).extend(L)
    U=['USD'] if t not in CUR else ['TWD','EUR','USD']
    ifrs='us-gaap' not in j['facts'] or t=='TSM'
    def first(rows,dur=False):   # 같은 날짜 자료는 처음 제출한 값(그때 알 수 있던 값)
        o={}
        for x in sorted(rows,key=lambda x:x['filed']):
            k=(x.get('start'),x['end']) if dur else x['end']; o.setdefault(k,(x['val'],x['filed']))
        return o
    eq=first((facts(j,'ifrs-full','EquityAttributableToOwnersOfParent',U)) if ifrs else (facts(j,'us-gaap','StockholdersEquity',U) or facts(j,'us-gaap','StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest',U)))
    if not ifrs:
        for k,v in first(facts(j,'us-gaap','StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest',U)).items(): eq.setdefault(k,v)
    ni=first(facts(j,'ifrs-full','ProfitLossAttributableToOwnersOfParent',U) if ifrs else facts(j,'us-gaap','NetIncomeLoss',U),True)
    if not ifrs:
        for k,v in first(facts(j,'us-gaap','ProfitLoss',U),True).items(): ni.setdefault(k,v)
    s1={}
    for x in facts(j,'dei','EntityCommonStockSharesOutstanding',['shares']): s1.setdefault(x['accn'],[x['filed'],x['end'],0]); s1[x['accn']][2]+=x['val'] if x['val']!=s1[x['accn']][2] else 0
    G={}   # 표지에 주식 수가 없으면(구글처럼 종류가 여럿이라 따로 적는 회사) 재무상태표의 주식 수를 쓴다
    for x in facts(j,'us-gaap','CommonStockSharesOutstanding',['shares']):
        if x['accn'] not in G or x['end']>G[x['accn']][1]: G[x['accn']]=[x['filed'],x['end'],x['val']]
    for a,v in G.items():
        if not s1.get(a,[0,0,0])[2]: s1[a]=v
    sh1=sorted((a,b,c) for a,b,c in s1.values() if c)
    w=[(x['filed'],x['end'],x['val'],x['start']) for k in ('WeightedAverageNumberOfDilutedSharesOutstanding','WeightedAverageNumberOfSharesOutstandingBasic') for x in facts(j,'us-gaap',k,['shares']) if x.get('start') and (D(x['end'])-D(x['start'])).days<380]
    w+=[(x['filed'],x['end'],x['val'],x.get('start','')) for x in facts(j,'ifrs-full','WeightedAverageShares',['shares'])]
    return eq,ni,sh1,sorted(w,key=lambda x:(x[3],x[0]) )
def ttm(ni):
    o={}; by={}
    for (s,e),(v,f) in ni.items():
        if s: by.setdefault(e,[]).append((D(s),v,f))
    yr={e:(s,v,f) for e,L in by.items() for s,v,f in L if 350<=(D(e)-s).days<=380}
    for e,L in by.items():
        if e in yr: o[e]=(yr[e][1],yr[e][2]); continue
        s,v,f=min(L)
        if (D(e)-s).days>290: continue
        p=[q for q in yr if abs((D(q)-s).days)<=8]; q=[(a,b) for z,M in by.items() if abs((D(e)-D(z)).days-364)<=10 for a,b,_ in M if abs((s-a).days-364)<=10]
        if p and q: o[e]=(yr[p[0]][1]+v-q[0][1],f)
    return o
def series(t,cik):
    try: m,sp=chart(t); eq,ni,s1,w=company(t,cik)
    except Exception as x: return t,None,f'자료 없음 {type(x).__name__} {x}'
    adj=lambda d:__import__('math').prod(r for a,r in sp if a>d); T=ttm(ni); fx=chart(CUR[t])[0] if t in CUR else {}
    def shares(end,filed):
        if t=='BRK-B':   # 버크셔는 2015년 뒤로 주식 수를 종류별로만 낸다. A주 기준으로 2015년 값과 지금 값(재산 ÷ 네이버의 A주 한 주당 재산) 사이를 곧게 이어 어림한다. B주는 1,500배
            k=[x for x in w if x[1]<=end][-1:]
            if end<='2015-09-30': return k[0][2]*1500 if k and k[0][2]<5e6 else None
            try:
                bps=float({i['key']:i['value'] for i in json.loads(sh('https://api.stock.naver.com/stock/BRKb/basic','n_BRKb.json',43200))['stockItemTotalInfos']}['BPS'].replace(',','')); e1=max(eq); n1=eq[e1][0]/bps
                assert 1e6<n1<1.7e6; f_=min(1,(D(end)-D('2015-09-30')).days/max(1,(D(e1)-D('2015-09-30')).days)); return (1643316+(n1-1643316)*f_)*1500
            except Exception: return None
        c=[x for x in s1 if abs((D(x[0])-D(filed)).days)<=20] or [x for x in s1 if x[0]<=filed][-1:]
        k=[x for x in w if x[1]==end][-1:]
        if c and abs((D(c[-1][0])-D(filed)).days)<200:
            v=c[-1][2]*adj(D(c[-1][1])); q=k[0][2]*adj(D(k[0][0])) if k else 0
            return q if q>v*1.4 else v      # 주식 종류가 여럿이면 표지 숫자가 한 종류뿐일 때가 있다
        c=[x for x in w if x[1]==end][-1:] or [x for x in w if x[1]<=end][-1:]
        return c[0][2]*adj(D(c[0][0])) if c else None
    ZL=1 if t not in CUR else (lambda z:z if CUR[t][:3]!='TWD' else 1/z)(fx[max(fx)]); B=[]
    for e,(v,f) in eq.items():
        n=shares(e,f)
        if n: B.append([f,e,v/n*ADR.get(t,1),T.get(e,(None,))[0],n/ADR.get(t,1)])
    if not B or (D(TODAY)-D(max(b[1] for b in B))).days>480:   # 공시 묶음이 늦는 회사: 지금 값만 네이버 해외주식으로 채운다
        for x in ('.O','','.N','.K'):
            try: d={i['key']:i['value'].replace(',','').replace('배','') for i in json.loads(sh(f'https://api.stock.naver.com/stock/{t}{x}/basic',f'n_{t}{x}.json',43200))['stockItemTotalInfos']}
            except Exception: continue
            B.append([(D(TODAY)-dt.timedelta(20)).isoformat(),(D(TODAY)-dt.timedelta(80)).isoformat(),*[(m[max(m)]/float(d[k])/ZL if d.get(k,'').replace('.','').replace('-','').isdigit() else None) for k in ('PBR','PER')],1]); PATCH.append(t); break   # 통화가 섞이지 않게 주가÷배수로 되돌린다
    B.sort(key=lambda x:(x[0],x[1])); K=[]
    for b in B:            # 나중에 나온 옛 기간 자료는 버린다
        if not K or b[1]>K[-1][1]: K.append(b)
    r={}; odd=[]
    for i,b in enumerate(K[1:-1],1):   # 앞뒤와 3배 넘게 튀는 장부는 버린다
        p,n=K[i-1][2],K[i+1][2]
        if p and n and p>0 and n>0 and b[2]>0 and (b[2]>3*max(p,n) or b[2]*3<min(p,n)): odd.append(b[1]); b[2]=None
    K=[b for b in K if b[2] is not None]
    if K and m:   # 상장 초기에 장부가 3배 넘게 바뀌면(상장으로 들어온 돈, 자본잠식에서 벗어남) 그 전 기록은 쓰지 않는다
        m0=min(m); sh_=[i for i in range(1,len(K)) if (K[i-1][2]<=0<K[i][2] or K[i-1][2]>0 and not 1/3<K[i][2]/K[i-1][2]<3) and (int(K[i][1][:4])-int(m0[:4]))*12+int(K[i][1][5:7])-int(m0[5:])<36]
        if sh_: K=K[sh_[-1]:]
    F=[b[0] for b in K]
    if not K: return t,None,f'장부 없음 자본 {len(eq)} 주식수 {len(s1)}+{len(w)}'
    lt=None
    for mo in sorted(m):
        ed=(dt.date(int(mo[:4])+(mo[5:]=='12'),int(mo[5:])%12+1,1)-dt.timedelta(1)).isoformat(); i=bisect.bisect_right(F,ed)-1
        if i<0 or (D(ed)-D(K[i][1])).days>500: continue
        z=1 if t not in CUR else (fx.get(mo) if 'USD=X'==CUR[t][3:] else 1/fx[mo] if mo in fx else None)
        if not z: continue
        T0=next((b[3]/b[4] for b in K[i::-1] if b[3] is not None and (D(ed)-D(b[1])).days<500),None)
        r[mo]=[m[mo],K[i][2]*z,None if T0 is None else T0*z]
    return t,r,dict(last=K[-1][1],filed=K[-1][0],odd=odd,sh=K[-1][4])
def main():
    import io,contextlib
    a=sys.argv; sys.argv=['top.py']
    with contextlib.redirect_stdout(io.StringIO()): import top
    sys.argv=a
    if os.path.exists(f'{OUT}/holdings.json'): G=[dict(STK_NM_KOR=n,AGMT_STK_CNT=q,ETF_WEIGHT=w,_t=t) for n,q,t,w in json.load(open(f'{OUT}/holdings.json'))]   # 미국 상장 ETF: SEC에 낸 보유 종목 보고서
    else: h=dart.get(f'https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={E}'); G=json.loads(re.search(r'var CU_data\s*=\s*(\{.*?\});',h,re.S).group(1))['grid_data']
    H=[[g['STK_NM_KOR'],g['AGMT_STK_CNT'],(g['_t'] if '_t' in g else X.get(g['STK_NM_KOR']) or top.tick(g['STK_NM_KOR']))] for g in G if g['AGMT_STK_CNT'] and not re.search(r'현금|예금|포워드|선물|스왑|REPO|\bFUT\b|SWAP|CASH|원화|달러',g['STK_NM_KOR'],re.I)]   # 주식이 아닌 것은 잴 대상이 아니다
    C={x['ticker']:x['cik_str'] for x in top.T}; WT={g['STK_NM_KOR']:g.get('ETF_WEIGHT') for g in G}
    for h_ in H:   # 이름이 다르게 적힌 회사: 첫 낱말이 같은 회사가 하나뿐이면 그 회사
        if h_[2] not in C and not (G and '_t' in G[0]):   # 미국 상장 ETF는 고유번호로 찾은 티커만 쓴다(이름으로 짐작하지 않음)
            w1=h_[0].split()[0].strip(',.').upper(); z={x['cik_str']:x['ticker'] for x in reversed(top.T) if x['title'].upper().replace(',','').split()[0]==w1}
            if len(w1)>=3 and len(z)==1: h_[2]=list(z.values())[0]; continue
            W_=re.sub(r'[,.]','',h_[0].upper()).split()
            for k_ in range(len(W_),1,-1):   # 이름이 잘려 적힌 회사: 앞머리가 같은 회사가 하나뿐이면 그 회사
                pre=' '.join(W_[:k_]); z={x['cik_str']:x['ticker'] for x in reversed(top.T) if re.sub(r'[,.]','',x['title'].upper()).startswith(pre)}
                if len(z)==1: h_[2]=list(z.values())[0]; break
                if z: break
    bad=[x for x in H if x[2] not in C]; H=[x for x in H if x[2] in C]
    with TP(4) as p: S={t:(r,i) for t,r,i in p.map(lambda x:series(x[2],C[x[2]]),H)}
    end=max(max(r) for r,_ in S.values() if r); cur={}
    def nv(t):
        for x in ('.O','','.N','.K'):
            try: return {i['key']:i['value'].replace(',','').replace('배','') for i in json.loads(sh(f'https://api.stock.naver.com/stock/{t}{x}/basic',f'n_{t}{x}.json',43200))['stockItemTotalInfos']}
            except Exception: pass
        return {}
    for n,q,t in H:   # 상장한 지 18달이 안 된 회사: 공시 장부가 상장 전 것일 수 있어 지금 값은 네이버 PBR로 맞춘다
        r=S[t][0]
        if r and end in r:
            m0=min(chart(t)[0]); age=(int(end[:4])-int(m0[:4]))*12+int(end[5:])-int(m0[5:])
            try: p=float(nv(t).get('PBR'))
            except Exception: p=0
            if age<18 and p>0: r[end][1]=r[end][0]/p; PATCH.append(t)
    for n,q,t in H:
        r=S[t][0]
        if r:   # 한 회사 안에서 잘못 읽은 달을 뺀다: 한 주당 재산이 주가의 20배를 넘는 달, 그리고 한 달 새 30배 넘게 튀기 전의 달(지금 쪽은 네이버와 견줘 확인된다)
            for m_ in [m_ for m_ in r if m_!=end and r[m_][1] and abs(r[m_][1])>20*r[m_][0]]: del r[m_]
            M_=sorted(r); cut=None
            for x_,y_ in zip(M_,M_[1:]):
                u_,v_=r[x_][1],r[y_][1]
                if u_ and v_ and (abs(v_)>30*abs(u_)+50 or abs(u_)>30*abs(v_)+50): cut=y_
            for m_ in [m_ for m_ in M_ if cut and m_<cut]: del r[m_]
        if r and end in r and 0<r[end][0]/r[end][1]<.05: r=None; S[t]=(None,'주식 수 이상(종류 여럿)')   # 재산이 주가의 20배 넘으면 잘못 읽은 것
        if not (r and end in r):   # 공시로 못 읽은 회사(주식 종류가 여럿인 버크셔 등): 지금 값만 네이버 PBR로 넣는다. 과거 기록에는 빠진다
            try: p=float(nv(t).get('PBR')); px_=chart(t)[0]; assert p>0 and end in px_; r={end:[px_[end],px_[end]/p,None]}; S[t]=(r,dict(last=end,filed=end,odd=[],sh=0)); PATCH.append(t)
            except Exception: r=None
        if r and end in r: cur[t]=q*r[end][0]
        else: bad.append([n,q,t,S[t][1] if isinstance(S[t][1],str) else ''])
    tot=sum(cur.values()); Q={t:q for n,q,t in H}; R=[]
    for mo in sorted({m for r,_ in S.values() if r for m in r}):
        L=[t for t in cur if mo in S[t][0]]; cov=sum(cur[t] for t in L)/tot
        if cov<.6: continue
        mv=sum(Q[t]*S[t][0][mo][0] for t in L); bv=sum(Q[t]*S[t][0][mo][1] for t in L); Z=[t for t in L if S[t][0][mo][2] is not None]
        e=sum(Q[t]*S[t][0][mo][2] for t in Z); mz=sum(Q[t]*S[t][0][mo][0] for t in Z); R.append([mo,mv/bv,cov,mz/e if e>0 else None])
    R=R[-120:]   # 최근 10년
    json.dump(dict(R=R,w={t:cur[t]/tot*100 for t in cur},info={t:S[t][1] for t in S},S={t:S[t][0] for t in cur},bad=bad,patch=PATCH,n=len(H)),open(OUT+'/us.json','w'))
    ok=0; diff=[]
    for t in cur:
        q=S[t][0][end]; d={}
        for x in ('.O','','.N','.K'):
            try: d={i['key']:i['value'].replace(',','').replace('배','') for i in json.loads(sh(f'https://api.stock.naver.com/stock/{t}{x}/basic',f'n_{t}{x}.json',43200))['stockItemTotalInfos']}; break
            except Exception: pass
        try: p=float(d['PBR'])
        except Exception: diff.append((t,round(cur[t]/tot*100,1),'없음')); continue
        if abs(q[0]/q[1]/p-1)<.1: ok+=cur[t]/tot*100
        else: diff.append((t,round(cur[t]/tot*100,1),round(q[0]/q[1],2),p))
    # 10년 자로 잴 수 있나: 5년 넘는 기록, 적자 회사 비중 절반 밑
    N={}
    for t in cur:
        for x in ('.O','','.N','.K'):
            try: N[t]={i['key']:i['value'].replace(',','').replace('배','') for i in json.loads(sh(f'https://api.stock.naver.com/stock/{t}{x}/basic',f'n_{t}{x}.json',43200))['stockItemTotalInfos']}; break
            except Exception: pass
    neg=[]; unk=[]
    for t in cur:
        e=S[t][0][end][2]
        if e is None:
            try: e=float(N[t]['EPS'])
            except Exception: unk.append(t); continue
        if e<0: neg.append(t)
    P={t:min(chart(t)[0]) for t in cur}; age={t:(int(end[:4])-int(P[t][:4]))*12+int(end[5:])-int(P[t][5:]) for t in cur}
    loss=sum(cur[t] for t in neg)/tot*100; new=sum(cur[t] for t in cur if age[t]<36)/tot*100; fit='잴 수 있음' if len(R)>=60 and loss<50 else '잴 수 없음'
    print(fit,'기록',len(R),'달 적자 비중',round(loss,1),neg,'모름',unk,'상장 3년 안 됨',round(new,1),{t:age[t] for t in cur if age[t]<36})
    jump=[]   # 같은 회사들끼리만 견줘, 한 달 새 60% 넘게 튀면 잘못 읽은 것
    for a,b in zip(R,R[1:]):
        K=[t for t in cur if a[0] in S[t][0] and b[0] in S[t][0]]; f=lambda mo:sum(Q[t]*S[t][0][mo][0] for t in K)/sum(Q[t]*S[t][0][mo][1] for t in K)
        if K and not .6<f(b[0])/f(a[0])<1.6: jump.append(b[0])
    err=sum(w*abs(b/p-1) for t,w,*z in diff if len(z)==2 for b,p in [z] if p)   # 합친 값이 얼마나 틀릴 수 있나(%). 회사 수가 아니라 이것으로 본다
    none=sum(w for t,w,*z in diff if len(z)<2 and t!='BRK-B');   # 버크셔는 네이버의 한 주당 재산으로 맞춘 값이라 따로 견줄 것이 없다
    lost=[b[0] for b in bad]; lw=sum(WT.get(n) or 0 for n in lost); unw=[n for n in lost if WT.get(n) is None]
    why=[a for a,q in ((f'네이버와 견준 합계 오차 {err:.1f}%',err>2 or ok<80 or none>10),(f'못 찾은 회사 {", ".join(lost)}',lw>3 or (unw and len(unw)/len(G)>.03)),('재산이 한 달 새 튐',jump)) if q]; st='확인 못 함' if why else '확인됨'
    print('오차',round(err,2),'못 찾은 비중',lw,unw)
    print(st,'맞은 무게',round(ok,1),'다른 곳',diff,'튄 달',jump); o=json.load(open(OUT+'/us.json')); o.update(why=why,err=err,ok=ok,diff=diff,status=st,fit=fit,loss=loss,neg=neg,unk=unk,new=new,age=age,names={t:n for n,q,t in H}); json.dump(o,open(OUT+'/us.json','w'))
    print('못 쓴 것',bad,'네이버로 채움',PATCH,'첫 달 비중',R[0][2]); print('기간',R[0][0],R[-1][0],len(R))
    for t in sorted(cur,key=lambda t:-cur[t]): r=S[t][0][end]; print(t,f'{cur[t]/tot*100:.1f}% PBR {r[0]/r[1]:.2f} PER {r[0]/r[2] if r[2] else 0:.1f}',S[t][1]['last'],min(S[t][0]),S[t][1]['odd'] or '')
    for i,nm in ((1,'PBR'),(3,'PER')):
        if R[-1][i] is None or not any(x[i] for x in R): print(nm,'계산 안 됨(합치면 적자)'); continue
        v=sorted(x[i] for x in R if x[i]); c=R[-1][i]; lo=min((x for x in R if x[i]),key=lambda x:x[i]); hi=max((x for x in R if x[i]),key=lambda x:x[i]); print(nm,round(c,2),'자리',round(sum(a<c for a in v)/(len(v)-1)*100),'가운데',round(v[len(v)//2],2),'최저',lo[0],round(lo[i],2),'최고',hi[0],round(hi[i],2))
if __name__=='__main__': main()
