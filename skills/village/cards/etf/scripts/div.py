"""배당 ETF: 실제로 준 분배금(최근 12달) ÷ 월말 가격의 10년 흐름. python3 div.py 기록심볼 [코드]"""
import json,sys,subprocess,time,datetime as dt
def yahoo(s,iv='1d'):
    r=json.loads(subprocess.run(['curl','-s','-m','30','-A','Mozilla/5.0',f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1388534400&period2={int(time.time())+86400}&interval={iv}&events=div%2Csplit'],capture_output=True).stdout)['chart']['result'][0]
    q=r['indicators']['quote'][0]['close']; tz=r['meta'].get('gmtoffset',0); f=lambda a:time.strftime('%Y-%m-%d',time.gmtime(a+tz))
    return [(f(a),b) for a,b in zip(r['timestamp'],q) if b],sorted((f(v['date']),v['amount']) for v in r.get('events',{}).get('dividends',{}).values()),r.get('events',{}).get('splits')
def pay(Dv,a,d):
    """최근 12달 치 준 돈. 1년에 한 번 주던 ETF가 매달로 바뀐 첫해는 '매달 평균 × 12'로 센다"""
    D_=dt.date.fromisoformat; U=[(t,x) for t,x in Dv if t<=d]; L=[(t,x) for t,x in U if t>a]
    if not U: return []
    k=len(U)
    while k>1 and (D_(U[k-1][0])-D_(U[k-2][0])).days<=45: k-=1
    T=U[k-1:]; back=lambda n:(D_(d)-dt.timedelta(n)).isoformat()
    if len(T)>=2 and k>1 and T[0][0]>a and (D_(d)-D_(T[-1][0])).days<=45:   # 매달 주기 시작한 지 1년이 안 됨
        while len(T)>1 and T[0][1]>3*T[1][1]: T=T[1:]                        # 바뀌기 전 한꺼번에 준 돈은 뺀다
        return [sum(x for _,x in T)/len(T)]*12
    if len(T)<2 and len([1 for t,_ in U if t>back(1096)])<=4:   # 1년에 한 번: 날짜가 며칠 밀려 비거나 겹치지 않게 마지막 것 하나
        y=[(t,x) for t,x in U if t>back(400)]; m=max([x for _,x in y],default=0); y=[x for _,x in y if x>=m*.5]
        if y: return y[-1:]
    G=[(D_(b[0])-D_(a_[0])).days for a_,b in zip(U[-7:],U[-6:])]   # 석 달이나 반년마다 주는 ETF: 날짜가 하루 이틀 밀려도 네 번(두 번)만 센다
    if len(G)>=4:
        g=sorted(G)[len(G)//2]; k=4 if 75<=g<=110 else 2 if 160<=g<=200 else 0
        A_=sorted(x for _,x in U[-8:]); even=A_[-1]<=2.5*A_[len(A_)//2]   # 크기가 고른 때만. 봄에 크게 한 번 주는 ETF는 아래 규칙으로
        if k and even and (D_(d)-D_(U[-1][0])).days<=g+30: return [x for _,x in U[-k:]]
    big=[(t,x) for t,x in U if t>back(400) and x>5*sorted(z for _,z in L)[len(L)//2]] if len(L)>=3 and len(T)<6 else []
    if big: return [big[-1][1]]+[x for t,x in L if x<=big[-1][1]/5]   # 봄에 크게 한 번, 나머지는 조금씩
    if len(L)==2 and L[1][1]*5<L[0][1]: return [L[0][1]]
    return [x for _,x in L]
def run(s):
    P,Dv,sp=yahoo(s); M={}
    for d,p in P: M[d[:7]]=(d,p)
    R=[]
    for m in sorted(M):
        d,p=M[m]; a=(dt.date.fromisoformat(d)-dt.timedelta(365)).isoformat(); L=pay(Dv,a,d)
        if Dv and a>=Dv[0][0][:10] or (Dv and len([1 for t,_ in Dv if t<=d])>=4 and a>=P[0][0]): R.append([m,sum(L)/p*100,p,sum(L),len(L)])
    R=[r for i,r in enumerate(R) if not (0<i<len(R)-3 and r[3]<.5*R[i-1][3] and max(z[3] for z in R[i+1:i+4])>.75*R[i-1][3])]   # 주는 방식이 바뀌는 한두 달
    R=R[-120:]; Y={}
    for t,x in Dv: Y[t[:4]]=Y.get(t[:4],0)+x
    return dict(R=R,year=Y,div=Dv,split=sp)
if __name__=='__main__':
    o=run(sys.argv[1]); json.dump(o,open(f'div_{sys.argv[1]}.json','w')); R=o['R']; v=sorted(x[1] for x in R); c=R[-1]
    print(R[0][0],R[-1][0],len(R),'횟수 이상',[x[0] for x in R if x[4]!=R[-1][4]][:20]); print('지금',round(c[1],2),'가격',c[2],'12달',round(c[3],3),'높은 쪽 자리',round(sum(a<c[1] for a in v)/(len(v)-1)*100),'가운데',round(v[len(v)//2],2),'최고',max(R,key=lambda x:x[1])[:2],'최저',min(R,key=lambda x:x[1])[:2]); print({k:round(a,3) for k,a in o['year'].items()},o['split'])
