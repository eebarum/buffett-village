import re,html,subprocess,sys,time,json,os
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126 Safari/537.36'
def get(url,data=None,n=3,short=False):
    """short=True: 짧은 답(회사 번호, 시세)도 정상으로 본다"""
    for i in range(n):
        c=['curl','-sL','--compressed','-m','40','-A',UA,'-e','https://dart.fss.or.kr/dsab007/main.do',url]
        if data:
            for k,v in data.items(): c+=['--data-urlencode',f'{k}={v}']
        r=subprocess.run(c,capture_output=True).stdout.decode('utf-8','replace')
        if len(r)>300 or (short and r.strip()): return r
        if i<n-1: time.sleep(2)
    return r
def search(code,a,b):
    r=get('https://dart.fss.or.kr/dsab007/detailSearch.ax',dict(currentPage=1,maxResults=100,maxLinks=10,sort='date',series='desc',textCrpNm=code,startDate=a,endDate=b,publicType='A001'))
    return [(re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',t))).strip(),n) for n,t in re.findall(r'rcpNo=(\d{14})"[^>]*>(.*?)</a>',r,re.S)], r
def nodes(rcp):
    r=get(f'https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcp}'); o=[]
    for b in re.split(r'var node\d+\s*=\s*\{\}|node\d+\s*=\s*\{\}',r)[1:]:
        f=dict(re.findall(r"\['(\w+)'\]\s*=\s*\"([^\"]*)\"",b))
        if 'eleId' in f: o.append(f)
    return o
def view(f):
    u='https://dart.fss.or.kr/report/viewer.do?'+'&'.join(f'{k}={f.get(k,"")}' for k in('rcpNo','dcmNo','eleId','offset','length'))+f"&dtd={f.get('dtd','dart3.xsd')}"
    t=get(u); t=re.sub(r'(?i)</t[dh]>',' | ',t); t=re.sub(r'(?i)</tr>|<br[^>]*>|</p>','\n',t)
    t=html.unescape(re.sub(r'<[^>]+>','',t)); return re.sub(r'\n\s*\n+','\n',re.sub(r'[ \t\r\xa0]+',' ',t))
