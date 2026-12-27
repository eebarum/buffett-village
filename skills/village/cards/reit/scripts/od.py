"""전자공시 공식 창구(OpenDART)로 사업보고서 원문을 통째로 받아, 누리집 화면을 읽을 때와 같은 꼴의 글로 바꾼다. 키는 환경변수 DART_KEY로만 받고 어디에도 적지 않는다. 받은 원문은 작업 폴더의 od/에 둔다."""
import os,re,json,html,subprocess,zipfile,io,time
KEY=os.environ.get('DART_KEY',''); D='od'; _C={}
def cc(code):
    import hold
    if code not in _C:
        try: _C[code]=hold.corp(code)
        except Exception: _C[code]=None
    return _C[code]
def _get(url,path,m=300):
    os.makedirs(D,exist_ok=True)
    if os.path.exists(path) and os.path.getsize(path)>200: return path
    for i in range(3):
        subprocess.run(['curl','-s','-m',str(m),'-o',path+'.tmp',url+f'&crtfc_key={KEY}'])
        if os.path.exists(path+'.tmp') and os.path.getsize(path+'.tmp')>200:
            if path.endswith('.zip'):
                try: zipfile.ZipFile(path+'.tmp').testzip()
                except Exception: continue
            os.replace(path+'.tmp',path); return path
        time.sleep(3)
    return None
def search(code,a,b):
    os.makedirs(D,exist_ok=True); p=f'{D}/list_{code}.json'
    if os.path.exists(p) and time.time()-os.path.getmtime(p)>86400: os.remove(p)
    import rd
    if not _get(f'https://opendart.fss.or.kr/api/list.json?corp_code={cc(code)}&bgn_de={rd.A0}&end_de={rd.END}&pblntf_ty=A&page_count=100',p,60): raise IOError('보고서 목록을 받지 못함')
    j=json.load(open(p)); return [(re.sub(r'\s+',' ',x['report_nm']).replace('[기재정정]','[정정]').strip(),x['rcept_no']) for x in j.get('list',[])],''
def text(rcp):
    p=f'{D}/doc_{rcp}.zip'
    if not _get(f'https://opendart.fss.or.kr/api/document.xml?rcept_no={rcp}',p): raise IOError('보고서 원문을 받지 못함')
    z=zipfile.ZipFile(p); nm=max(z.namelist(),key=lambda n:z.getinfo(n).file_size) if rcp+'.xml' not in z.namelist() else rcp+'.xml'; b=z.read(nm)
    try: return b.decode('utf-8')
    except UnicodeDecodeError: return b.decode('euc-kr','replace')
def plain(t):
    t=t.replace('&cr;','\n'); t=re.sub(r'(?i)</T[DHEU]>',' | ',t); t=re.sub(r'(?i)</TR>|</P>|<BR[^>]*>','\n',t)
    t=html.unescape(re.sub(r'<[^>]+>','',t)); return re.sub(r'\n\s*\n+','\n',re.sub(r'[ \t\r\xa0]+',' ',t))
def sections(rcp):
    x=text(rcp); T=[(m.start(),m.end(),bool(re.search(r'AASSOCNOTE="D-',m.group(1))) or bool(re.match(r'\s*(?:<[^>]+>\s*)*[IVX]+\. ',m.group(2))),re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',m.group(2)))).strip()) for m in re.finditer(r'<TITLE([^>]*)>(.*?)</TITLE>',x,re.S)]
    newfmt=any('AASSOCNOTE="D-' in m for m in re.findall(r'<TITLE([^>]*)>',x)); S={}
    MAJ=r'(?:[IVX]+\.|\d+\.) '
    for i,(a,e,maj,name) in enumerate(T):
        if not (maj if newfmt else re.match(MAJ,name)): continue
        if name in S: continue
        nxt=next((T[k][0] for k in range(i+1,len(T)) if (T[k][2] if newfmt else re.match(MAJ,T[k][3]))),len(x))
        S[name]=x[e:nxt]
    return S
