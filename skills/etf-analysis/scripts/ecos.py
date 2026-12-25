"""한국은행 ECOS 달마다 값. 공개 견본 키는 10줄씩이라 나눠 받는다. ECOS_KEY가 있으면 그것을 쓴다."""
import json,subprocess,os,time
from concurrent.futures import ThreadPoolExecutor as T
K=os.environ.get('ECOS_KEY','sample')
def mm(a,k): n=int(a[:4])*12+int(a[4:])-1+k; return f'{n//12}{n%12+1:02d}'
def get(stat,items,a,z):
    step=9 if K=='sample' else 900; J=[]
    while a<=z: J.append((a,min(z,mm(a,step)))); a=mm(a,step+1)
    def g(q):
        for _ in range(4):
            try:
                j=json.loads(subprocess.run(['curl','-s','-m','25',f'https://ecos.bok.or.kr/api/StatisticSearch/{K}/json/kr/1/{step+1}/{stat}/M/{q[0]}/{q[1]}/{"/".join(items)}'],capture_output=True).stdout); return j['StatisticSearch']['row'] if 'StatisticSearch' in j else []
            except Exception: time.sleep(1)
        raise RuntimeError('한국은행 응답 없음')
    with T(4) as p: return [[x['TIME'][:4]+'-'+x['TIME'][4:],float(x['DATA_VALUE'])] for r in p.map(g,J) for x in r]
