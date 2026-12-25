"""지수 카드 숫자를 새로 받는다: S&P500·나스닥100의 PER 10년(단주안 공개 자료)과 주가(Yahoo), 코스피200 PBR(거래소 기록 × 그 뒤 주가 변화).
python3 idx.py → idx.json. ensure()는 하루 넘게 묵었으면 새로 받고, 못 받은 채 10일이 넘으면 STALE에 적는다."""
import json,subprocess,time,os,datetime as dt
F='idx.json'; STALE=set()
def curl(u): return subprocess.run(['curl','-s','-m','30','-A','Mozilla/5.0',u],capture_output=True).stdout
def yahoo(s):
    r=json.loads(curl(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1450000000&period2=1999999999&interval=1d'))['chart']['result'][0]
    return [(time.strftime('%Y-%m-%d',time.gmtime(a+r['meta'].get('gmtoffset',0))),b) for a,b in zip(r['timestamp'],r['indicators']['quote'][0]['close']) if b]
def need(pe,r=.10,gT=.03):   # 이 PER이 맞으려면 10년 동안 해마다 몇 %씩 늘어야 하나
    def v(g):
        s=0;e=1
        for t in range(1,11): e*=1+g; s+=e/(1+r)**t
        return s+e*(1+gT)/(r-gT)/(1+r)**10
    lo,hi=-.2,.6
    for _ in range(60):
        m=(lo+hi)/2; lo,hi=(m,hi) if v(m)<pe else (lo,m)
    return lo
def us(k,dj,ys):
    """PER 10년: 단주안 공개 자료(회계 기준 이익, 주마다). 실러 교수 자료의 연말 PER과 맞는 것을 확인했다(2016~2022).
    일회성 손익을 뺀 이익으로 잰 값(originals.json)은 견주는 데만 쓴다."""
    d=json.loads(curl(f'https://danjuanfunds.com/djapi/index_eva/pe_history/{dj}?day=all'))['data']; L=next(v for v in d.values() if isinstance(v,list)); td=dt.date.today()
    W=[(time.strftime('%Y-%m-%d',time.gmtime(x['ts']/1000+28800)),x['pe']) for x in L]; P=yahoo(ys); assert (td-dt.date.fromisoformat(W[-1][0])).days<=10 and (td-dt.date.fromisoformat(P[-1][0])).days<=10 and len(W)>400
    M={};PM={}
    for t,v in W: M[t[:7]]=v
    for t,v in P: PM[t[:7]]=v
    cur=W[-1][1]*P[-1][1]/[p for t,p in P if t<=W[-1][0]][-1]; R=[[m,v] for m,v in sorted(M.items())][-121:-1]
    ys_=[y for y in range(2016,td.year) if f'{y}-12' in M and f'{y}-12' in PM][-10:]; e=[PM[f'{y}-12']/M[f'{y}-12'] for y in ys_]; n=len(e)
    g10=(sum(e[-3:])/sum(e[:3]))**(1/(n-3))-1; g5=(sum(e[-2:])/sum(e[n-7:n-5]))**(1/5)-1; alt=None
    try:
        q=json.load(open('originals.json'))['지수 PER'][k]; O=json.load(open('per_operating_2026-11.json'))[k]['R']
        if (td-dt.date.fromisoformat(q['asof'])).days<=100: a=q['per']*P[-1][1]/[p for t,p in P if t<=q['asof']][-1]; alt=dict(per=a,pct=round(sum(x<a for _,x in O)/len(O)*100))
    except Exception: pass
    return dict(last=P[-1][1],t=P[-1][0],cur=cur,R=R,eps=e+[P[-1][1]/cur],g10=g10,g5=g5,g=min(g10,(g10+g5)/2),need=need(cur),e1=P[-1][1]/cur/e[-1]-1,alt=alt,src='단주안',made=td.isoformat())
def k200():
    K=json.load(open('krx_pbr.json'))['코스피200']; m0=max(K); P=yahoo('069500.KS'); a=m0[:4]+'-'+m0[4:]; p0=[p for t,p in P if t[:7]<=a][-1]
    assert (dt.date.today().year-int(m0[:4]))*12+dt.date.today().month-int(m0[4:])<=5,'거래소 기록이 5달 넘게 묵음'
    return dict(last=P[-1][1],t=P[-1][0],cur=K[m0]*P[-1][1]/p0,R=[[m,v] for m,v in sorted(K.items())][-120:],made=dt.date.today().isoformat())
def refresh():
    I=json.load(open(F)) if os.path.exists(F) else {}; ok=[]
    for k,f in(('spx',lambda:us('spx','SP500','%5EGSPC')),('ndx',lambda:us('ndx','NDX','%5ENDX')),('k200',k200)):
        try: I.setdefault(k,{}).update(f()); ok.append(k)
        except Exception as e: print(k,'새로 못 받음',type(e).__name__,e)
    json.dump(I,open(F,'w')); return ok
def ensure():
    rd=lambda:json.load(open(F)) if os.path.exists(F) else {}; I=rd(); old=lambda k:(dt.date.today()-dt.date.fromisoformat(I[k]['made'])).days if k in I and 'made' in I[k] else 999
    if any(old(k)>=1 for k in('spx','ndx','k200')): refresh(); I=rd()
    STALE.clear(); STALE.update(k for k in('spx','ndx','k200') if old(k)>10); return I
if __name__=='__main__':
    print(refresh()); I=json.load(open(F))
    for k in I: n=I[k]; v=[x for _,x in n['R']]; print(k,n['t'],round(n['cur'],2),'자리',round(sum(x<n['cur'] for x in v)/len(v)*100),n.get('alt'))
