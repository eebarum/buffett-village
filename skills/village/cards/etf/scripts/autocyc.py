"""cycle.py가 받은 숫자로 사이클 칸을 스스로 채운다. 숫자가 100일(분기는 200일) 넘게 묵으면 칸을 보여 주지 않는다."""
import json,datetime as dt,os
TD=dt.date.today(); F={}
def setup(cy,pr,bn,fxd,wd): F.update(cy=cy,pr=pr,bn=bn,fxd=fxd,wd=wd)
def ensure(n):   # 사흘 넘게 묵었으면 새로 받는다. 못 받으면 있는 것을 쓰고, 그것도 묵었으면 load가 숨긴다
    import time,cycle,contextlib,io
    p=f'cyc/{n}.json'
    if n in cycle.SRC and (not os.path.exists(p) or time.time()-os.path.getmtime(p)>3*86400):
        with contextlib.redirect_stdout(io.StringIO()): cycle.run([n])
def load(n):
    ensure(n); p=f'cyc/{n}.json'
    if not os.path.exists(p): return None
    o=json.load(open(p)); m=o['R'][-1][0]; age=(TD-dt.date(int(m[:4]),int(m[5:]),1)).days; lim=290 if o['how']=='yq' else 100
    return o if age<=lim else None
up=lambda o:o['H'][-1][3]>0
ym=lambda m:f'{m[:4]}년 {int(m[5:])}월'
Q=lambda m:f'{m[:4]}년 {(int(m[5:])+2)//3}분기'
sg=lambda v,n=0:f'{v:+.{n}f}'.replace('-','−')
# 아이콘, 카드 제목, 숫자 이름, 지난번보다 오름/내림을 부르는 말(좋은 쪽, 나쁜 쪽), 보조[(이름, 오를 때 좋음?, 오를 때 말, 내릴 때 말)], 차트 더보기
SP={'미국 기업 이익':('📈','미국 기업 이익 사이클','미국 회사들이 세금 내고 번 돈, 1년 전보다',('늘어나는','줄어드는','폭'),[('미국 신용',1,'회사가 돈을 빌리기 쉬워지는 중','회사가 돈 빌리기 어려워지는 중'),('달러',0,'해외에서 번 돈이 달러로 줄어듦','해외에서 번 돈이 달러로 늘어남')],'fxd'),
'메모리 반도체':('💾','메모리 반도체 사이클','한국이 수출하는 반도체 값 (2020년 = 100)',('오르는','내리는','폭'),[('미국 기업 이익',1,'메모리를 사는 회사들의 투자할 돈이 늘어남','메모리를 사는 회사들의 투자할 돈이 줄어듦'),('원·달러 환율',1,'달러로 판 돈이 원화로 늘어남','달러로 판 돈이 원화로 줄어듦')],'wd'),
'리튬':('🔋','리튬 사이클','리튬이 든 무기화합물 수입값 (2020년 = 100)',('오르는','내리는','폭'),[],''),
'미국 반도체':('🔬','미국 반도체 사이클 (시험 중)','엔비디아 칩을 만드는 TSMC 매출, 1년 전보다',('늘어나는','줄어드는','폭'),[('메모리 반도체',1,'메모리 회사들도 같이 잘 벌고 있음','메모리값이 내려 메모리 회사가 덜 벎'),('달러',0,'해외에서 번 돈이 달러로 줄어듦','해외에서 번 돈이 달러로 늘어남')],'fxd'),
'한국 신용':('🏦','한국 신용 사이클','회사채 이자 − 국고채 이자',('좁아지는','벌어지는','폭'),[],''),
'금':('🪙','금 사이클','국제 금값 (1온스)',('오르는','내리는','폭'),[('달러',0,'달러로 매기는 금값이 눌림','달러가 약해져 금값에 도움이 됨'),('미국 신용',0,'돈 빌리기 쉬워 안전한 곳을 덜 찾음','회사들이 돈 빌리기 어려워져 안전한 곳을 찾는 사람이 늘어남')],'')}
SG=json.load(open('signals.json')); OG=json.load(open('originals.json'))
PX=set(OG)-{'설명'}   # 원래 숫자가 따로 있는 사이클
def orig(n):
    q=OG.get(n); return q if n in PX and (TD-dt.date.fromisoformat(q['asof'])).days<=(200 if q.get('분기') else 75) else None
def card(n):
    o=load(n); ic,ti,tl,(g,b,w),sub,more=SP[n]
    g0=orig(n)
    if not o: return f'<div class="cd"><div class="eye">{ic} {ti}</div><div class="big">확인 못 함</div><div class="s">새 숫자를 받지 못했습니다. 묵은 숫자로는 칸을 말하지 않습니다.</div></div>'
    R,H=o['R'],o['H']; st,a,a0=(g0['칸'] if g0 else H[-1][1]),H[-1][3],H[-2][3]; v=R[-1][1]; m=R[-1][0]; T=[x for x in R][-(40 if o['how']=='yq' else 120):]; k={'y':12,'yq':4}.get(o['how']); when=Q(m) if k==4 else ym(m); z='몇 달' 
    if k:
        Y=[[R[i][0],(R[i][1]/R[i-k][1]-1)*100] for i in range(k,len(R))][-(40 if k==4 else 120):]; big=f'{sg(Y[-1][1])}%'; bs=when; pc=round(sum(x<Y[-1][1] for _,x in Y)/(len(Y)-1)*100); ch=F['bn'](Y,big,Y[0][0][:4]+'년',when,f'10년 중 낮은 쪽에서 {pc}% 자리')
    elif o['how']=='d': big=f'{v:.2f}%p'; bs='높을수록 돈 빌리기 어려움'; pc=round(sum(x<v for _,x in T)/(len(T)-1)*100); ch=F['bn'](T,f'{v:.2f}',T[0][0][:4]+'년',when,f'10년 중 낮은 쪽에서 {pc}% 자리')
    else:
        big=f'{v:,.0f}'+('달러' if n=='금' else ''); y=(v/R[-13][1]-1)*100; bs=f'{when} · 1년 전보다 {sg(y)}%'; ch=F['pr'](T,'','한국은행 '+('수출' if n=='메모리 반도체' else '수입')+'물가지수, 달러 기준' if n!='금' else '달마다 평균',f'{v:,.0f}',T[0][0][:4]+'년',when)
    t2='두 분기' if k==4 else '두 달'
    nx={'오르막':f'{g} {w}이 {t2} 이어서 줄면','정상 근처':f'{t2} 이어서 {b.replace("는","면") if 0 else {"내리는":"내리면","줄어드는":"줄면","벌어지는":"벌어지면"}[b]}','내리막':f'{b} {w}이 {t2} 이어서 줄면','골짜기 근처':f'{t2} 이어서 { {"오르는":"오르면","늘어나는":"늘면","좁아지는":"좁아지면"}[g]}'}[st]
    wd=g if a>0 else b; big_=abs(a)>=abs(a0) or a*a0<0; nw=('오르막' if big_ else '정상 근처') if a>0 else ('내리막' if big_ else '골짜기 근처'); u='%p' if o['how']=='d' else '%'; dg=2 if o['how']=='d' else 1
    f1=lambda x:sg(-x if o['how']=='d' else x,dg)+u; per='세 분기' if k==4 else '석 달'
    s=[(f'{wd} {w}이 '+('커짐' if big_ else '줄어듦'),int(nw==st),'맞음' if nw==st else '엇갈림',f'최근 {per} 평균이 {f1(a0)}에서 {f1(a)}로 바뀌었습니다.'+(' (1년 전과 견준 값)' if k else '')+('' if nw==st else f' 이 달만 보면 {nw}입니다. {t2} 이어져야 칸을 옮깁니다.'))]
    for q in SG.get(n,[]):
        if (TD-dt.date.fromisoformat(q['asof'])).days<=45 and st in q['칸']: s.append((q['t'],int(q['on']),'맞음' if q['on'] else '아직 아님',q['why']))
    L=[]
    if g0:   # 큰 숫자와 칸은 원래 숫자로, 그래프는 비슷하게 움직이는 숫자로
        same='같은 칸' if H[-1][1]==st else f'{H[-1][1]}로 나와 엇갈림'; s[0]=(s[0][0].replace(f'{wd} {w}이',f'비슷한 숫자도 {wd} {w}이'),*s[0][1:3],s[0][3]+f' 이 숫자로 칸을 계산하면 {same}입니다.')
        tl,big,bs=g0['이름'],g0['값'],g0['때']; ch=f'<div class="s" style="margin-top:8px">그래프는 비슷하게 움직이는 숫자: {g0["그래프"]}</div>'+ch
    elif n in PX: tl+=' · 대신 쓴 숫자'
    for nm,gd,x,y in sub:
        q=load(nm)
        if q: d=up(q); L.append((nm,(orig(nm) or {}).get('칸') or q['H'][-1][1],'좋음' if d==bool(gd) else '나쁨',x if d else y))
    return F['cy'](ic,ti,when,st,tl,big,bs,ch,nx,s,L,F.get(more,'') if more else '')

def manual(n,fxmore=''):   # 자동으로 받을 곳이 없어 사람이 적은 사이클(originals.json). 날짜에서 100일이 지나면 보여 주지 않는다
    q=OG.get('손으로 적은 사이클',{}).get(n)
    if not q or (TD-dt.date.fromisoformat(q['asof'])).days>100: return ''
    L=[]
    for b in q.get('보조',[]):
        if '칸' in b: L.append((b['이름'],b['칸'],b['표시'],b['말']))
        else:
            o=load(b['이름'])
            if o: d=up(o); L.append((b['이름'],o['H'][-1][1],'좋음' if d==bool(b['오르면좋음']) else '나쁨',b['오를때'] if d else b['내릴때']))
    S=q['선']; ch=F['pr'](S,'',q['선설명'],q['값'],S[0][0][:4]+'년',q['때'])
    return F['cy'](q['아이콘'],n+' 사이클 (시험 중)',q['때'],q['칸'],q['이름'],q['값'],q['덧말'],ch,q['다음'],[(a,int(o),'맞음' if o else '아직 아님',w) for a,o,w in q['신호']],L,fxmore)
