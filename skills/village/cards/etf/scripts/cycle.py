"""사이클 칸을 공식 통계로 스스로 정한다. python3 cycle.py → cyc/*.json
칸 규칙(cycles.md): 최근 3번 변화의 평균이 플러스/마이너스인지, 그 폭이 커지는지. 두 번 이어져야 옮기고, 한 번에 한 칸만, 아주 작은 변화는 그대로."""
import json,subprocess,os,time,datetime as dt,sys,math
from ecos import get
O=['골짜기 근처','오르막','정상 근처','내리막']; os.makedirs('cyc',exist_ok=True); TD=dt.date.today().isoformat(); NOW=TD[:7].replace('-','')
def curl(u):
    for _ in range(3):
        t=subprocess.run(['curl','-sS','-m','40',u],capture_output=True).stdout.decode(errors='replace')
        if len(t)>200: return t
        time.sleep(2)
    return t
def fred(s):   # 달마다 평균. 이번 달은 아직 안 끝났으면 뺀다
    M={}
    for l in curl(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}').splitlines()[1:]:
        a,b=l.split(',')[:2]
        try: M.setdefault(a[:7],[]).append(float(b))
        except ValueError: pass
    if not M: raise RuntimeError('FRED 응답 없음')
    return [[m,sum(v)/len(v)] for m,v in sorted(M.items()) if m<TD[:7] or int(TD[8:])>=28]
def tsmc():
    d=json.loads(curl('https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockMonthRevenue&data_id=2330&start_date=2014-01-01'))['data']
    return sorted([f"{x['revenue_year']}-{x['revenue_month']:02d}",x['revenue']/1e9] for x in d)
def spread():
    c=dict(get('721Y001',['7020000'],'201601',NOW)); g=dict(get('721Y001',['5020000'],'201601',NOW)); return [[m,c[m]-g[m]] for m in sorted(c) if m in g and (m<TD[:7] or int(TD[8:])>=28)]
def gold():
    r=json.loads(curl('https://query1.finance.yahoo.com/v8/finance/chart/GC=F?range=11y&interval=1d') if 0 else subprocess.run(['curl','-s','-m','30','-A','Mozilla/5.0','https://query1.finance.yahoo.com/v8/finance/chart/GC=F?period1=1420070400&period2=1999999999&interval=1d'],capture_output=True).stdout)['chart']['result'][0]; M={}
    for a,b in zip(r['timestamp'],r['indicators']['quote'][0]['close']):
        if b: M.setdefault(time.strftime('%Y-%m',time.gmtime(a)),[]).append(b)
    return [[m,sum(v)/len(v)] for m,v in sorted(M.items()) if m<TD[:7] or int(TD[8:])>=28]
# 이름: 받는 곳, 변화 재는 법(m 지난번 대비 %, y 1년 전 대비 %, d 뺄셈), 방향(-1이면 값이 오를수록 나쁨)
SRC={'메모리 반도체':(lambda:get('402Y014',['30911AA','D'],'201501',NOW),'m',1),'리튬':(lambda:get('401Y015',['305122AA','D'],'201501',NOW),'m',1),'미국 반도체':(tsmc,'y',1),
 '원·달러 환율':(lambda:fred('DEXKOUS'),'m',1),'달러':(lambda:fred('DTWEXBGS'),'m',1),'한국 신용':(spread,'d',-1),'미국 신용':(lambda:fred('BAMLH0A0HYM2'),'d',-1),'금':(gold,'m',1),'미국 기업 이익':(lambda:fred('CP'),'yq',1)}
def stage(R,how,sg):
    v=[x for _,x in R]; k={'m':1,'d':1,'y':12,'yq':4}[how]
    X=[sg*((v[i]-v[i-k]) if how=='d' else (v[i]/v[i-k]-1)*100) for i in range(k,len(v))]; mo=[m for m,_ in R][k:]
    A=[sum(X[i-2:i+1])/3 for i in range(2,len(X))]; mo=mo[2:]; sd=sorted(abs(a) for a in A)[len(A)//2]; H=[]; cur=None; prev=None
    for i in range(1,len(A)):
        a,b=A[i],A[i-1]; tiny=abs(a)<.15*sd
        raw=None if tiny else (O[1] if abs(a)>=abs(b) or b<0 else O[2]) if a>0 else (O[3] if abs(a)>=abs(b) or b>0 else O[0])
        if cur is None: cur=raw
        elif raw and raw==prev and raw!=cur:
            g=(O.index(raw)-O.index(cur))%4; cur=raw if g in(1,3) else O[(O.index(cur)+1)%4]
        if raw: prev=raw
        H.append([mo[i],cur,raw,round(a,2)])
    return H
def run(names=None):
    out={}
    for n,(f,how,sg) in SRC.items():
        if names and n not in names: continue
        try: R=f(); H=stage(R,how,sg); out[n]=dict(R=R[-132:],H=H[-130:],how=how,sg=sg,got=TD); json.dump(out[n],open(f'cyc/{n}.json','w'),ensure_ascii=False)
        except Exception as e: print(n,'못 받음',type(e).__name__,e)
    return out
if __name__=='__main__':
    for n,o in run().items():
        H=o['H']; fl=sum(a[1]!=b[1] for a,b in zip(H[-120:],H[-119:])); print(n,len(o['R']),o['R'][-1],'→',H[-1][1],'| 최근',[(h[0][2:],h[1][:3],(h[2] or '-')[:3],h[3]) for h in H[-6:]],'10년간 바뀜',fl)
