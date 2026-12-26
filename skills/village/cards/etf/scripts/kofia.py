"""금융투자협회 전자공시(dis.kofia.or.kr) '펀드별 보수비용비교'에서 ETF의 총비용을 받는다.
총비용 = 보수 합계(A) + 기타비용(B) + 사고파는 비용(매매·중개수수료, C). 모두 1년 기준 %.
협회 표에는 상장 코드가 없고 법에 적힌 긴 이름만 있어서, 이름을 맞춰 찾는다. 딱 하나로 맞을 때만 쓴다."""
import re,json,os,subprocess,datetime as dt,time,collections
MG=r'^(삼성액티브|삼성|미래에셋|케이비|KB|한국투자밸류|한국투자|신한|키움|한화|NH-Amundi|엔에이치아문디|타임폴리오|교보악사|하나|우리|대신|흥국|마이다스|BNK|IBK|DB|유리|현대|에셋플러스|트러스톤|KCGI|브이아이|VI|마이티|유진|신영|메리츠|파인만|더제이|iM|아이엠|베어링)\s*'
def _fin(x,tail):
    x=x.replace('&amp;','&').upper().replace('TOTALRETURN','TR').replace('TOTAL RETURN','TR'); x=re.sub(r'[\s\-_·\.\(\)\[\]]','',x)
    return x+('합성' if '합성' in tail else '')+('H' if re.search(r'\(H\)|합성 ?H\)|\bH\)',tail) and 'UH' not in tail else '')
def legal(x):   # 협회 이름 → 열쇠
    m=re.search(r'(증권|부동산|특별자산|혼합자산|단기금융)?상장지수(투자신탁|투자회사)',x); base,tail=(x[:m.start()],x[m.end():]) if m else (x,'')
    return _fin(re.sub(MG,'',base.replace('&amp;','&')),tail)
def listed(n):   # 상장 이름 → 열쇠
    m=re.search(r'\((합성 ?H|합성|H|UH)\)\s*$',n); return _fin(n[:m.start()] if m else n,m.group(0) if m else '')
def _get(day):
    x=f'<?xml version="1.0" encoding="utf-8"?><message><proframeHeader><pfmAppName>FS-DIS2</pfmAppName><pfmSvcName>DISFundFeeCmsSO</pfmSvcName><pfmFnName>select</pfmFnName></proframeHeader><systemHeader></systemHeader><DISCondFuncDTO><tmpV30>{day}</tmpV30><tmpV11></tmpV11><tmpV12></tmpV12><tmpV3></tmpV3><tmpV5></tmpV5><tmpV4></tmpV4><tmpV7></tmpV7></DISCondFuncDTO></message>'
    o=subprocess.run(['curl','-s','-m','150','-X','POST','https://dis.kofia.or.kr/proframeWeb/XMLSERVICES/','-H','Content-Type: text/xml; charset=utf-8','-A','Mozilla/5.0','--data-binary',x.encode()],capture_output=True).stdout.decode('utf-8','replace')
    R=[dict(re.findall(r'<(tmpV\d+)>([^<]*)</',r)) for r in re.findall(r'<selectMeta>(.*?)</selectMeta>',o,re.S)]
    return [r for r in R if '상장지수' in r.get('tmpV2','')]
def table(path='kofia.json',days=30):
    if os.path.exists(path) and time.time()-os.path.getmtime(path)<days*86400: return json.load(open(path))
    d=dt.date.today().replace(day=1); E=[]
    for _ in range(5):   # 가장 최근에 올라온 달 말을 찾는다
        d=d-dt.timedelta(1); E=_get(d.strftime('%Y%m%d'))
        if len(E)>300: break
        d=d.replace(day=1); time.sleep(2)
    if len(E)<=300: return json.load(open(path)) if os.path.exists(path) else {}
    K=collections.defaultdict(list); num=lambda v:float(v) if v not in(None,'') else None
    for f in E: K[legal(f['tmpV2'])].append(f)
    T={'asof':d.isoformat(),'rows':{k:[num(v[0].get('tmpV9')),num(v[0].get('tmpV11')),num(v[0].get('tmpV16'))] for k,v in K.items() if len(v)==1}}
    json.dump(T,open(path,'w'),ensure_ascii=False); return T
def fee(name,T):   # (보수, 기타비용, 사고파는 비용) 또는 None
    r=(T.get('rows') or {}).get(listed(name)); return r if r and r[0] is not None else None
if __name__=='__main__':
    import sys; T=table(); print(T.get('asof'),len(T.get('rows',{})))
    for n in sys.argv[1:]: print(n,fee(n,T))
