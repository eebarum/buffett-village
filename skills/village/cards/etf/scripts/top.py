import json,re,sys,time,subprocess,collections
import dart
import os
_p='uscache/_tickers.json'
if not os.path.exists(_p) or time.time()-os.path.getmtime(_p)>86400*7:
    for _ in range(4):
        S=subprocess.run(['curl','-s','--compressed','-A',os.environ.get('SEC_CONTACT','etf-card contact@example.com'),'https://www.sec.gov/files/company_tickers.json'],capture_output=True).stdout.decode()
        if S[:1]=='{': open(_p,'w').write(S); break
        time.sleep(3)
S=open(_p).read()
T=json.loads(S).values(); print('SEC',len(T))
W=r'\b(INC|CORP|CORPORATION|CO|COMPANY|COS|COMPANIES|LTD|PLC|NV|SA|AG|SE|THE|HOLDINGS|HOLDING|HLDGS|GROUP|GRP|LP|LLC|CLASS|CL|COM|NEW|DE|MD|ADR|TRUST|REIT|INTERNATIONAL|INTL|TECHNOLOGIES|TECHNOLOGY|TECH|A|B|C|I|SHS|N|V|MN|NY|PA|OH|US|USA)\b'
def nz(s): return re.sub(r'\s+','',re.sub(W,' ',re.sub(r'[^A-Z0-9 ]',' ',s.upper().replace('.COM',' ').replace('&',' ').replace("'",''))))
D={}
for x in T: D.setdefault(nz(x['title']),x['ticker'])
X={'ALPHABET INC-CL A':'GOOGL','ALPHABET INC-CL C':'GOOG','BERKSHIRE HATHAWAY INC-CL B':'BRK-B'}
def tick(n):
    if n in X: return X[n]
    k=nz(re.sub(r'-(CL|CLASS|A|B|C|W/I|ADR|SP|SPON|REG).*$','',n.upper()))
    if k in D: return D[k]
    c=[v for q,v in D.items() if len(k)>=6 and (q.startswith(k) or k.startswith(q) and len(q)>=6)]
    return c[0] if c else None
def spark(L):
    o={}
    for i in range(0,len(L),20):
        r=json.loads(dart.get('https://query1.finance.yahoo.com/v7/finance/spark?range=5d&interval=1d&symbols='+','.join(L[i:i+20]),None,3,True) or '{}')
        for z in r.get('spark',{}).get('result',[]) or []:
            q=[v for v in z['response'][0]['indicators']['quote'][0].get('close',[]) if v]
            if q: o[z['symbol']]=q[-1]
    return o
for c in sys.argv[1:]:
    t=dart.get(f'https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={c}'); G=json.loads(re.search(r'var CU_data\s*=\s*(\{.*?\});',t,re.S).group(1))['grid_data']
    H=[(g['STK_NM_KOR'],g['AGMT_STK_CNT'],tick(g['STK_NM_KOR'])) for g in G if g['AGMT_STK_CNT'] and '현금' not in g['STK_NM_KOR']]
    P=spark(sorted({h[2] for h in H if h[2]})); V=sorted(((h[1]*P[h[2]],h[0],h[2]) for h in H if h[2] in P),reverse=True); s=sum(v[0] for v in V)
    miss=sorted([(h[1],h[0],h[2]) for h in H if h[2] not in P],reverse=True); print(c,len(H),'주가 있음',len(V),'합 달러',round(s),'못 찾은 큰 것',miss[:14]); print([(v[1],v[2],round(v[0]/s*100,2),round(P[v[2]],1)) for v in V[:14]])
    json.dump(s,open(f'usd_{c}.json','w')); json.dump([[v[1],v[2],v[0]/s*100] for v in V],open(f'top_{c}.json','w'))
