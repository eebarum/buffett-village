"""채권 ETF: 금리가 1%p 움직일 때 실제로 얼마나 움직였나를 기록으로 잰다. 싸다·비싸다는 말하지 않는다.
금리 = 한국은행(국고채 1·3·10·30년, 회사채 AA- 3년, CD 91일) 달 평균, 미국은 연준 FRED(2·10·30년). ETF는 받은 돈을 다시 샀다고 친 값의 달 평균."""
import json,os,time,re,datetime as dt
from ecos import get
import cycle
KR={'국고채 1년':'5030000','국고채 3년':'5020000','국고채 10년':'5050000','국고채 30년':'5070000','회사채(AA-) 3년':'7020000','CD 91일':'2010000'}; US={'미국 국채 2년':'DGS2','미국 국채 10년':'DGS10','미국 국채 30년':'DGS30'}
def rates():
    p='cyc/_rates.json'
    if os.path.exists(p) and time.time()-os.path.getmtime(p)<3*86400: return json.load(open(p))
    R={}
    for n,i in KR.items(): R[n]=get('721Y001',[i],'201501',cycle.NOW)
    for n,s in US.items(): R[n]=cycle.fred(s)
    R['환율']=cycle.fred('DEXKOUS'); json.dump(R,open(p,'w'),ensure_ascii=False); return R
def pick(n):   # 이름으로 견줄 금리를 고른다
    us=bool(re.search('미국|美|달러',n)); m=re.search(r'(\d+)년',n); y=int(m.group(1)) if m else None; q=re.search(r'(\d\d)-(\d\d)',n)
    if q: y=max(0,2000+int(q.group(1))-dt.date.today().year)   # 만기가 정해진 ETF: 남은 햇수
    if us: return ('미국 국채 30년' if (y or 0)>=20 or re.search('장기|울트라',n) else '미국 국채 2년' if (y is not None and y<=3) or re.search('단기|SOFR|머니',n) else '미국 국채 10년'),True
    if re.search('CD|KOFR|머니마켓|MMF|단기자금|파킹|전단채|단기통안|단기채',n): return 'CD 91일',False
    if re.search('회사채|크레딧|은행채|금융채|여전채|특수채|종합채|우량',n) and not (y and y>=10): return '회사채(AA-) 3년',False
    return ('국고채 30년' if (y or 0)>=20 or '장기' in n else '국고채 10년' if (y or 0)>=7 else '국고채 1년' if (y is not None and y<=1) or '통안' in n else '국고채 3년'),False
def measure(T,n):
    """T=[(날짜, 받은 돈 포함 값)] → 금리 이름, 금리 1%p당 %(음수면 금리 오를 때 내림), 상관, 달 수, 지금 금리, 금리 10년"""
    R=rates(); key,us=pick(n); Y=dict(R[key]); M={}
    for t,v,*_ in T: M.setdefault(t[:7],[]).append(v)
    M={m:sum(v)/len(v) for m,v in M.items()}; ms=sorted(m for m in M if m in Y); X=[];Z=[];FX=dict(R['환율']); hedge='(H' in n or not us
    for a,b in zip(ms,ms[1:]):
        if (int(b[:4])-int(a[:4]))*12+int(b[5:])-int(a[5:])!=1: continue
        r=(M[b]/M[a]-1)*100
        if not hedge and a in FX and b in FX: r-=(FX[b]/FX[a]-1)*100   # 환율을 막지 않은 ETF는 환율이 움직인 몫을 뺀다
        X.append(Y[b]-Y[a]); Z.append(r)
    k=len(X)
    if k<12: return dict(key=key,n=k,us=us,hedge=hedge,now=R[key][-1],hist=R[key][-120:])
    mx,mz=sum(X)/k,sum(Z)/k; sxx=sum((x-mx)**2 for x in X); szz=sum((z-mz)**2 for z in Z); sxz=sum((x-mx)*(z-mz) for x,z in zip(X,Z))
    return dict(key=key,n=k,us=us,hedge=hedge,now=R[key][-1],hist=R[key][-120:],b=sxz/sxx if sxx else 0,r=sxz/(sxx*szz)**.5 if sxx*szz>0 else 0,vol=(szz/k)**.5)
