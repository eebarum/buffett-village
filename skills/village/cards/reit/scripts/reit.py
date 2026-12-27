#!/usr/bin/env python3
"""리츠 카드(한국·미국). 한국: 건물 값(감정평가)으로 본 순자산보다 주가가 얼마나 싼지를 지난 기록에 견주고, 빚 만기·약속받은 월세·배당수익률·금리 사이클을 그림으로 보여 준다.
  python3 reit.py 신한알파리츠                      # 이름이나 코드 → reit_work/card.html
  python3 reit.py 293940 --facts facts.json --out 카드.html --work 작업폴더
  python3 reit.py O SPG                             # 미국 리츠 티커. 배당수익률을 10년 기록에 견준다(us.py). 키가 필요 없다
  python3 reit.py 293940 --snips                    # 세입자·임대율·운용사 칸을 채울 때 읽을 보고서 조각
facts.json(보고서 조각에 적힌 것만 옮긴다. 없으면 비운다):
  {"hold":{"count":"건물 12곳","types":[["오피스",85],["상가",15]],"regions":[["서울",70],["경기",30]],"names":"큰 건물 이름 몇 개","basis":"감정가 비중, 2026년 3월"},
   "buildings":[["건물 이름",임대율,""]],"where":"한 줄","tenants":"누가 월세를 내나","manager_rows":[["운용사","…"],["운용 수수료","…"],["최대주주","…"]],"bank":"빚에 붙은 조건 한 줄"}
보고서에 경고 문장이 있으면 싼지 비싼지 말하지 않는다. 안전하다거나 배당이 이어진다고 말하지 않는다.
자료: 전자공시(DART) 사업보고서, 한국은행 ECOS(국고채 10년), 주가 Yahoo, 시가총액 네이버. DART_KEY가 있으면 훨씬 빠르다."""
import sys,os,json,re,time
def _opt(k,d=None,flag=False):
    if k in sys.argv:
        i=sys.argv.index(k)
        if flag: del sys.argv[i]; return True
        v=sys.argv[i+1]; del sys.argv[i:i+2]; return v
    return d
CWD=os.getcwd(); FACTS=_opt('--facts'); SNIPS=_opt('--snips',False,True); OUT=_opt('--out'); OUT=os.path.abspath(OUT) if OUT else None; FACTS=os.path.abspath(FACTS) if FACTS else None
LANG=_opt('--lang',os.environ.get('REIT_LANG','ko')); WORK=os.path.abspath(_opt('--work',os.environ.get('REIT_WORK','reit_work'))); Q=[x for x in sys.argv[1:] if not x.startswith('--')]
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
sys.argv=[sys.argv[0],'--work',WORK,'--lang',LANG]+(['--out',OUT] if OUT else [])
import rd,hist,divy,us
import importlib.util as _il
_sp=_il.spec_from_file_location('lang',os.path.join(HERE,'lang.py')); _lg=_il.module_from_spec(_sp); _sp.loader.exec_module(_lg); sys.modules['lang']=_lg   # 다른 카드의 같은 이름 파일이 아니라 이 폴더의 영어 표를 쓴다
from rd import H
import ui
eok=H.eok
def cached(name,days,make):
    if os.path.exists(name) and time.time()-os.path.getmtime(name)<days*86400: return json.load(open(name,encoding='utf-8'))
    v=make(); json.dump(v,open(name,'w',encoding='utf-8'),ensure_ascii=False); return v
def lab(k):
    k=k.replace(' ',''); m=re.fullmatch(r'(\d+)년초과(\d+)년이내',k); m2=re.fullmatch(r'(\d+)개월초과(\d+)년이내',k)
    if m2: return f'{m2[1]}개월~{m2[2]}년'
    k=re.sub(r'(\d+)개월이내',r'\1개월 안',k)
    return f'{m[1]}~{m[2]}년' if m else re.sub(r'(\d+)년이내',r'\1년 안',re.sub(r'(\d+)년초과',r'\1년 뒤',k))
O4=['골짜기 근처','오르막','정상 근처','내리막']
NX={'오르막':'금리 내림 폭이 두 달 이어 줄면 정상 근처로','정상 근처':'금리가 두 달 이어 오르면 내리막으로','내리막':'금리 오름 폭이 두 달 이어 줄면 골짜기 근처로','골짜기 근처':'금리가 두 달 이어 내리면 오르막으로'}
SUBT={'오르막':('좋음','채권으로 돈 빌리기가 쉬워지는 중'),'정상 근처':('제자리','쉬워지던 것이 멈추는 중'),'내리막':('나쁨','채권으로 돈 빌리기가 어려워지는 중'),'골짜기 근처':('제자리','어려워지던 것이 멈추는 중')}
def cyc_data():   # 메인 금리(국고채 10년), 보조 신용(회사채 AA- − 국고채 3년). 리츠에 좋아지는 쪽이 오르막
    def make():
        sys.path.insert(0,os.path.join(HERE,'..','..','etf','scripts')); import cycle,ecos
        td=cycle.TD; ok=lambda m:m<td[:7] or int(td[8:])>=28; out={}
        for k,f in [('금리',lambda:[x for x in ecos.get('721Y001',['5050000'],'201601',cycle.NOW) if ok(x[0])]),('신용',cycle.spread)]:
            try: R=f(); Hh=cycle.stage(R,'d',-1); out[k]=dict(st=Hh[-1][1],R=R[-37:])
            except Exception: pass
        return out
    try: return cached('reit_cyc.json',1,make)
    except Exception: return {}
def cycbox():   # 판정에는 넣지 않는다
    C=cyc_data(); m=C.get('금리')
    if not m or not m.get('st') or len(m['R'])<14: return ''
    R=m['R']; v=[x for _,x in R]; st=m['st']; d3=(v[-1]-v[-4])/3; d12=v[-1]-v[-13]; good=st in('오르막','정상 근처')
    sig=[('석 달 흐름',(d3<0)==good,f'{d3*3:+.2f}%p','석 달 전보다 금리가 얼마나 움직였나. 내리면 리츠가 다시 빌릴 때 이자가 줄어듭니다.'),
         ('1년 전과 견주면',(d12<0)==good,f'{d12:+.2f}%p','1년 전보다 낮으면 올해 만기가 온 빚을 더 싼 이자로 바꿀 수 있습니다.')]
    subs=[]; c=C.get('신용')
    if c and c.get('st'): f,w=SUBT[c['st']]; subs=[('신용 사이클',c['st'],f,f'{w} · 회사채와 국고채 차이 {c["R"][-1][1]:.2f}%p. 우량 회사채 기준이라 리츠가 겪는 것보다 늦고 약합니다')]
    ch=ui.price(R[-25:],'%','달 평균. 금리가 내리는 쪽이 오르막',f'{v[-1]:.2f}%',R[-25][0][:7],R[-1][0][:7])
    return ui.cyccard('🏦','리츠 금리 사이클',R[-1][0],st,'국고채 10년 금리',f'{v[-1]:.2f}%',f'한 달 전 {v[-2]:.2f}%',ch,NX[st],sig,subs,'')
NOTE='<div class="wn" style="margin-top:10px">싸다고 사라는 뜻이 아닙니다. 건물 값은 회사가 적은 감정평가 값입니다.</div>'
def divbox(code,px):   # 배당수익률과 그 기록. 금리는 사이클 칸에서 따로 본다
    try: dj=cached(f'reit_div_{code}.json',7,lambda:divy.series(code))
    except Exception: return ''
    if not dj.get('mo') or not px: return ''
    d_=dj['mo'][-1][3]; y_=d_/px*100; sp=[[a,b] for a,b,_,_ in dj['mo']][-120:]; sp[-1][1]=y_; g=''
    if len(sp)>=24:
        vs=[v for _,v in sp]; lo,hi=min(vs),max(vs); W,Hh=340,70; X=lambda i:8+i*(W-16)/(len(sp)-1); Y=lambda v:6+(hi-v)/((hi-lo) or 1)*(Hh-12)
        g=f'<svg viewBox="0 0 {W} {Hh+14}" style="width:100%;margin-top:8px"><polyline fill="none" stroke="#2f7cf6" stroke-width="2" points="'+' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,v in enumerate(vs))+f'"/><circle cx="{X(len(vs)-1):.1f}" cy="{Y(vs[-1]):.1f}" r="3.5" fill="#2f7cf6"/><text x="8" y="{Hh+12}" font-size="10" fill="#8b95a1">{sp[0][0][:4]}</text><text x="{W-8}" y="{Hh+12}" font-size="10" fill="#8b95a1" text-anchor="end">{sp[-1][0][:4]}</text></svg>'
    return f'<div class="cd"><h2>배당수익률</h2><div class="big">{y_:.1f}%</div>{g}<div class="s" style="margin-top:8px">지난 12달 배당 {d_:,}원 ÷ 주가. 건물을 판 돈으로 준 배당이 섞였을 수 있음</div></div>'
PAL=['#2f7cf6','#12a150','#ff8a00','#8b5cf6','#e5484d','#94a3b8']
def _seg(rows):   # [[이름, %]] → 띠 하나와 범례
    rows=[[k,float(v)] for k,v in rows if v][:6]; tot=sum(v for _,v in rows)
    if not rows or tot<=0: return ''
    if tot<99: rows.append(['그 밖',100-tot])
    bar=''.join(f'<div style="width:{v:.1f}%;background:{PAL[i%6]}"></div>' for i,(k,v) in enumerate(rows))
    leg=''.join(f'<span style="display:inline-flex;align-items:center;gap:4px;margin-right:10px"><i style="width:8px;height:8px;border-radius:2px;background:{PAL[i%6]};display:inline-block"></i>{k} {v:.0f}%</span>' for i,(k,v) in enumerate(rows))
    return f'<div style="display:flex;height:22px;border-radius:7px;overflow:hidden;margin:6px 0 4px">{bar}</div><div class="s">{leg}</div>'
def holdbox(f):   # 무엇을 어디에 가졌나: 보고서를 읽고 옮겨 적은 것만
    h=f.get('hold') or {}
    if not (h.get('types') or h.get('regions') or h.get('names') or h.get('count')): return ''
    B='<div class="cd"><h2>무엇을 어디에 가졌나</h2>'+(f'<div class="big">{h["count"]}</div>' if h.get('count') else '')
    if h.get('types'): B+='<div class="s" style="margin-top:8px"><b>무엇을</b></div>'+_seg(h['types'])
    if h.get('regions'): B+='<div class="s" style="margin-top:10px"><b>어디에</b></div>'+_seg(h['regions'])
    if h.get('names'): B+=f'<div class="s" style="margin-top:8px">{h["names"]}</div>'
    if h.get('basis'): B+=f'<div class="s">{h["basis"]}</div>'
    return B+'</div>'
def factbox(f):   # 보고서를 읽고 옮겨 적은 칸
    B=''
    bl=f.get('buildings') or []
    if bl:
        col=lambda v:'gr' if v>=95 else 'or' if v>=85 else 'rd'; full=sum(1 for x in bl if x[1]>=95)
        rows=''.join(ui.bar(x[0][:9],x[1],f'{x[1]:.0f}%',col(x[1])) for x in sorted(bl,key=lambda x:x[1])[:6])
        B+=f'<div class="cd"><h2>건물이 얼마나 차 있나</h2><div class="big">{len(bl)}곳 중 {full}곳이 95% 이상</div>{rows}<div class="s" style="margin-top:8px">{"덜 찬 순서로 6곳만 그렸습니다. " if len(bl)>6 else ""}{f.get("where","")}</div>'+(f'<div class="s">주요 세입자: {f["tenants"]}</div>' if f.get('tenants') else '')+'</div>'
    elif f.get('tenants'): B+=f'<div class="cd"><h2>누가 월세를 내나</h2><div class="m">{f["tenants"]}</div><div class="s">건물별 임대율은 보고서에 표로 적혀 있지 않습니다.</div></div>'
    return B
def mgrbox(f):
    return '<div class="cd"><h2>누가 굴리나</h2>'+''.join(f'<div class="ln" style="justify-content:space-between"><span>{k}</span><b>{v}</b></div>' for k,v in f['manager_rows'])+'</div>' if f.get('manager_rows') else ''
def autofacts(code):   # 보고서가 표로 적은 경우에만 임대율을 스스로 읽는다
    try: biz=(rd.report(code,rd.A1,rd.END) or {}).get('biz','')
    except Exception: return {}
    names=[x.replace(' ','') for x in re.findall(r'구분 \| ([^|]{2,20}) \| 위치 \|',biz)]; occ=re.findall(r'(?:주요 임차인|임차인 구성) \| ([^|]{2,60}) \| 임대율 \| ([\d.]+)%',biz)
    if not names or len(names)!=len(occ): return {}
    return dict(buildings=[[nm,float(oc),tn] for nm,(tn,oc) in zip(names,occ)],tenants=' · '.join(dict.fromkeys(t.split(',')[0].replace(' 등','').strip() for t,_ in occ[:8])))
def build(code,facts=None):
    nv=H.naver(code); n=nv.get('name') or code
    if nv.get('name') and ' ' in n.strip(): return n,ui.head(n,'리츠가 아님','nb','리츠를 담은 ETF로 보입니다. ETF분석으로 보세요.','')
    if nv.get('name') and '리츠' not in n: return n,ui.head(n,'리츠가 아님','nb','이름에 리츠가 없는 종목입니다. 일반 회사 순서로 보세요.','')
    o=rd.read(code); px=int(re.sub(r'[^\d]','',str(nv.get('전일') or '0')) or 0)
    f=dict(autofacts(code)); f.update(facts or {})
    warn=''.join(f'<div class="wn">⚠ 보고서에 적힌 경고: {x}</div>' for x in o.get('flags',[])); tail=lambda:holdbox(f)+factbox(f)+divbox(code,px)+cycbox()+mgrbox(f)
    if o.get('none'): return n,ui.head(n,'확인 못 함','nb','최근 사업보고서를 찾지 못했습니다.','')
    if o.get('sh') and px and not o.get('ip') and not o.get('fund'): return n,ui.head(n,'잴 수 없음','nb','건물을 직접 갖지 않고 펀드나 다른 회사 지분으로 가진 리츠입니다. 그 지분을 시세로 적지 않았거나 읽지 못해 이 방법으로는 잴 수 없습니다.',warn)+tail()
    if not o.get('nav') or not o.get('sh') or not px: return n,ui.head(n,'확인 못 함','nb','보고서에서 건물 값이나 주식 수를 읽지 못했습니다. 틀린 숫자를 내는 대신 비워 둡니다.',warn)+tail()
    sh=o['sh']+o['psh']; mc=re.sub(r'[^\d조억]','',str(nv.get('시총') or '')); mm=re.fullmatch(r'(?:(\d+)조)?(\d+)억',mc); capn=(int(mm[1] or 0)*10000+int(mm[2]))*1e8 if mm else None
    if capn and abs(capn/(px*sh)-1)>0.05: return n,ui.head(n,'확인 못 함','nb',f'보고서를 낸 뒤 주식 수가 바뀌었습니다(보고서 {sh/1e4:,.0f}만 주, 지금 시가총액으로는 {capn/px/1e4:,.0f}만 주쯤). 한 주의 순자산을 다시 계산할 수 없어 비워 둡니다.',warn)+tail()
    hp=f'reit_hist_{code}.json'
    if os.path.exists(hp) and time.time()-os.path.getmtime(hp)<7*86400: hj=json.load(open(hp,encoding='utf-8'))
    else:
        R_=hist.series(code); hj=dict(R=R_,mo=hist.monthly(code,R_),miss=sum(1 for r in R_ if r.get('err')))
        if not hj['miss']: json.dump(hj,open(hp,'w',encoding='utf-8'),ensure_ascii=False)   # 다 받았을 때만 남긴다
    navps=o['nav']/sh; p=(1-px/navps)*100; cap=px*sh; R=[[m,d*100] for m,d in hj.get('mo',[])][-120:]
    if R: R[-1][1]=p
    fd=o.get('fvdates'); fdt=f'감정평가일 {fd[0][:7]} ~ {fd[1][:7]}' if fd and fd[0]!=fd[1] else f'감정평가일 {fd[0][:7]}' if fd else '감정평가일을 읽지 못함'
    sub='' if o.get('fund') else f'<div class="s">한 주의 순자산 {navps:,.0f}원 · 주가 {px:,}원 · 시가총액 {eok(cap)}<br>건물 값 {eok(o["fv"])}{"(회사가 감정가와 장부 값이 거의 같다고 적음)" if "차이 없다" in o["model"] else "(감정평가. 장부에는 산 값 "+eok(o["ip"])+")" if o["model"].startswith("산") else "(장부에 시세로 적음)"} · {fdt}</div>'
    NOTE=globals()['NOTE']; title='건물 값보다 몇 % 싼가'; fund=o.get('fund')
    if fund:
        title='펀드가 매긴 값보다 몇 % 싼가'
        NOTE='<div class="wn" style="margin-top:10px">싸다고 사라는 뜻이 아닙니다. 이 값은 펀드가 매긴 값입니다.</div>'
        sub=f'<div class="s">한 주의 순자산 {navps:,.0f}원 · 주가 {px:,}원 · 시가총액 {eok(cap)}<br>펀드 지분 {eok(fund)}(가진 것의 {fund/o["assets"]*100:.0f}%)</div><div class="s">건물을 펀드로 가진 리츠입니다. 건물 감정가가 아니라 펀드가 매긴 값으로 쟀습니다. 이 값은 건물 시세보다 늦게 바뀔 수 있습니다.</div>'
    res=dict(name=n,code=code,disc=round(p,1),months=len(R))
    if o.get('flags'): B=ui.head(n,'경고 있음','ob','보고서에 아래 경고가 적혀 있어, 싼지 비싼지 말하지 않습니다.',warn)+holdbox(f)+ui.cd(title,f'{p:.0f}%',sub+NOTE); res['verdict']='경고 있음'
    elif hj.get('miss'): B=ui.head(n,'확인 못 함','nb',f'전자공시가 답하지 않아 지난 보고서 {hj["miss"]}건을 받지 못했습니다. 지난 기록과 견줄 수 없어 판정을 비워 둡니다. 잠시 뒤 다시 하거나 DART_KEY를 넣으면 됩니다.',warn)+holdbox(f)+ui.cd(title,f'{p:.0f}%',sub+NOTE); res['verdict']='확인 못 함'
    elif len(R)<60: B=ui.head(n,'잴 수 없음','nb',f'기록이 {len(R)}달뿐이라 지금이 싼 편인지 견줄 과거가 없습니다.',warn)+holdbox(f)+ui.cd(title,f'{p:.0f}%',sub+NOTE); res['verdict']='잴 수 없음'
    else:
        v=[b for _,b in R]; m=len(v); hi=max(v); med=sorted(v)[m//2]; near=hi/1.1; pct=round(sum(x>p for x in v)/(m-1)*100)
        z=('바닥 근처','gb') if p>=near and p>0 else ('싼 편','gb') if pct<33 and p>0 else ('중간','nb') if pct<=67 and p>0 else ('비싼 편','ob'); res['verdict']=z[0]
        B=ui.top(n,z,pct,m/12,warn)+holdbox(f)+ui.cd(title,f'{p:.0f}%',H.hichart(R,p,near,med)+sub+f'<div class="s">넓을수록 싼 쪽. 초록 선 {near:.0f}%가 바닥 근처</div>'+NOTE)
    B+=factbox(f)
    if o.get('liab') and o.get('assets') and ((o.get('fv') and o.get('ip')) or fund):
        d=o['liab']/(o['assets'] if fund else o['assets']-o['ip']+o['fv'])*100
        B+=f'<div class="cd"><h2>가진 것 100 가운데 빚이 얼마인가</h2><div class="big">{d:.0f}</div><div style="display:flex;height:26px;border-radius:8px;overflow:hidden;margin:8px 0"><div style="width:{d:.0f}%;background:var(--or)"></div><div style="flex:1;background:var(--gr)"></div></div><div class="ln s" style="justify-content:space-between"><span>빚 {d:.0f}</span><span>빚을 뺀 몫 {100-d:.0f}</span></div>{'<div class="s">리츠가 직접 진 빚만 셌습니다. 펀드 안에서 빌린 돈은 여기에 보이지 않습니다.</div>' if fund else ''}</div>'
        if o.get('due'): mx=max(v for _,v in o['due']) or 1; bars=''.join(ui.bar(lab(k),v/mx*100,eok(v),'or' if i==0 else 'b') for i,(k,v) in enumerate(o['due'])); ttl='빚을 언제 갚아야 하나'; pre='이자와 보증금 포함. '
        else: mx=max(o.get('cl') or 0,1); bars=''.join(ui.bar(k,(v or 0)/mx*100,eok(v),q) for k,v,q in [('1년 안 갚을 빚',o.get('cl'),'or'),('그중 시장 빚',o.get('mkt'),'rd')] if v); ttl='곧 갚을 빚'; pre=''
        extra=(f' 그중 담보 없이 빌린 시장 빚 {eok(o["mkt"])}.' if o.get('mkt') else '')+(f' 환헤지로 내줄 돈 {eok(o["deriv"])}.' if o.get('deriv') else '')+f' 가진 현금 {eok(o["cash"])}.'+(f' {o["mktnote"]}.' if o.get('mktnote') else '')
        if bars: B+=f'<div class="cd"><h2>{ttl}</h2>{bars}<div class="s" style="margin-top:8px">{pre}{extra.strip()}</div>{"<div class=s>"+f["bank"]+"</div>" if f.get("bank") else ""}</div>'
    if o.get('rent'):
        mx=max(v for _,v in o['rent']) or 1
        B+='<div class="cd"><h2>계약으로 약속받은 월세</h2>'+''.join(ui.bar(lab(k),v/mx*100,eok(v),'gr') for k,v in o['rent'])+'<div class="s" style="margin-top:8px">지금 계약대로 받을 임대료. 연장은 넣지 않음</div></div>'
    B+=divbox(code,px)+cycbox()+mgrbox(f); build.last=res
    return n,B
FOOT='순자산 = 지배주주 자본 + (건물 감정평가 값 − 건물 장부 값) × 지배주주 몫. 건물을 시세로 적는 리츠는 장부 자본 그대로. 과거는 월말 주가와 그 달에 이미 나와 있던 사업보고서로 계산했습니다. 바닥 근처 선 = 기록 중 가장 넓었던 할인율 ÷ 1.1. 배당수익률 = 지난 12달 주당 현금배당금 ÷ 주가. 자료: 금융감독원 전자공시 사업보고서, 한국은행 ECOS, 주가는 네이버·야후. 빚을 다시 빌릴 수 있는지는 이 카드가 판단하지 못합니다. 투자 권유가 아닙니다.'
def code_of(q):
    if re.fullmatch(r'\d{6}|\d{4}[0-9A-Z]{2}',q): return q
    if re.search(r'[가-힣]',q): r=H.find(q); return r[0] if r else None
    return 'US:'+q.upper() if re.fullmatch(r'[A-Za-z][A-Za-z.\-]{0,5}',q) else None
if __name__=='__main__':
    if not Q: sys.exit(__doc__)
    if not os.environ.get('DART_KEY') and any(not re.fullmatch(r'[A-Za-z][A-Za-z.\-]{0,5}',q) for q in Q): print('전자공시 키(DART_KEY)가 없어 사이트를 천천히 읽습니다. 처음 보는 회사는 몇 분에서 십여 분 걸립니다.',file=sys.stderr,flush=True)
    MK=dict(H=H,NX=NX,SUBT=SUBT,holdbox=holdbox); pages=[]; foot=FOOT
    for q in Q:
        c=code_of(q)
        if not c: print(f'{q} | 확인 못 함 | 이 이름의 종목을 찾지 못했습니다'); pages.append((q[:10],ui.head(q,'확인 못 함','nb','이 이름의 종목을 찾지 못했습니다.',''))); continue
        if c.startswith('US:'):
            if SNIPS: print(us.snips(c[3:])); continue
            try: n,B,r=us.build(c[3:],MK,json.load(open(FACTS,encoding='utf-8')) if FACTS and len(Q)==1 else None)
            except Exception as e: n,B,r=q.upper(),ui.head(q.upper(),'확인 못 함','nb',f'자료를 받지 못했습니다: {str(e)[:80]}',''),None
            bd=re.search(r'class="bd.*?>(.*?)<',B); print(f'{n} | {bd.group(1) if bd else "-"} | 배당수익률 {r["yld"] if r else "-"}%'); pages.append((c[3:],B)); usn=locals().get('usn',0)+1; continue
        if SNIPS: print(rd.snips(c)); continue
        build.last=None
        try: n,B=build(c,json.load(open(FACTS,encoding='utf-8')) if FACTS and len(Q)==1 else None)
        except Exception as e: n,B=q,ui.head(q,'확인 못 함','nb',f'자료를 받지 못했습니다: {str(e)[:80]}','')
        r=getattr(build,'last',None) or {}; bd=re.search(r'class="bd.*?>(.*?)<',B); print(f'{n} | {bd.group(1) if bd else "-"} | 할인율 {r.get("disc","-") if r.get("name")==n else "-"}%'); pages.append((n[:10],B))
    if pages:
        usn=locals().get('usn',0); foot=us.FOOT if usn==len(pages) else FOOT if not usn else FOOT+'<br><br>'+us.FOOT
        out=OUT or os.path.join(WORK,'card.html'); open(out,'w',encoding='utf-8').write(ui.page(pages,foot,'리츠 카드')); print(' · '.join(p[0] for p in pages),out)
