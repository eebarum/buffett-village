"""ETF 카드의 모양: 칸, 막대, 선 그래프, 사이클 칸. 계산은 하지 않는다."""
import re,os,datetime as dt
HERE=os.path.dirname(os.path.abspath(__file__)); CSS=open(os.path.join(HERE,'..','assets','card.css'),encoding='utf-8').read()
MK={'좋음':'g','나쁨':'r','제자리':'n'}
svg=lambda h:re.search(r'<svg.*?</svg>',h,re.S).group(0)
rest=lambda s,a:s.split(a,1)[1]
cut=lambda s:s[:s.rindex('</div>')]
D=lambda h,t='자세히':f'<details><summary>{t}</summary>{h}</details>'
cd=lambda t,big,body,more='',lab='자세히':f'<div class="cd"><h2>{t}</h2><div class="big">{big}</div>{body}{D(more,lab) if more else ""}</div>'
bar=lambda a,w,b,q='b':f'<div class="hb"><span>{a}</span><div class="tr"><span style="width:{w:.0f}%;background:var(--{q})"></span></div><b style="text-align:right">{b}</b></div>'
kv=lambda a,b:f'<div class="kv"><span>{a}</span><b>{b}</b></div>'
def zones(v,Y,x0,x1,bot,top):
    q=sorted(v); a,b=q[int(len(q)/3)],q[int(len(q)*2/3)]
    return f'<rect x="{x0}" width="{x1-x0}" y="{Y(a):.1f}" height="{bot-Y(a):.1f}" fill="var(--gl)" opacity=".75"/><rect x="{x0}" width="{x1-x0}" y="{top}" height="{Y(b)-top:.1f}" fill="light-dark(#fff1e0,#4a3210)" opacity=".75"/>'
ZN='<div class="s" style="margin-top:6px">초록 칸 = 10년 중 쌌던 3분의 1 · 주황 칸 = 비쌌던 3분의 1</div>'
def line(R,p,base):
    v=[b for _,b in R]; lo=min(R,key=lambda x:x[1]); hi=max(R,key=lambda x:x[1]); near=lo[1]*1.1; med=sorted(v)[len(v)//2]; pct=round(sum(x<p for x in v)/len(v)*100)
    at=lambda m:(int(m[:4])-int(R[0][0][:4]))*12+int(m[5:])-int(R[0][0][5:]); N=max(at(R[-1][0]),at(__import__('datetime').date.today().strftime('%Y-%m'))); b0=lo[1]*base; top=hi[1]*1.05; X=lambda m:6+306*at(m)/N; Y=lambda x:160-146*(x-b0)/(top-b0)
    f=(lambda x:f'{x:.1f}') if hi[1]>10 else (lambda x:f'{x:.2f}')
    ys=sorted([[Y(near),f(near),'var(--gr)'],[Y(med),f(med),'var(--mut)'],[Y(p),f(p),'var(--b)']])
    for k in(1,2): ys[k][0]=max(ys[k][0],ys[k-1][0]+13)
    lab=''.join(f'<text x="320" y="{y+4:.1f}" style="font-size:12px;font-weight:700;fill:{q}">{t}</text>' for y,t,q in ys)
    yr=''.join(f'<text class="t c" x="{X(a):.0f}" y="178">{a[:4]}</text>' for a,_ in R if a[5:]=='01' and int(a[:4])%2==0); pl=' '.join(f'{X(a):.1f},{Y(b):.1f}' for a,b in R+[[__import__('datetime').date.today().strftime('%Y-%m'),p]])
    ym=lambda m:f"{m[:4]}년 {int(m[5:])}월"
    ch=f'<svg viewBox="0 0 360 184">{zones(v,Y,6,312,160,14)}<line x1="6" x2="312" y1="{Y(med):.1f}" y2="{Y(med):.1f}" stroke="var(--mut)" stroke-dasharray="4 4"/><line x1="6" x2="312" y1="{Y(near):.1f}" y2="{Y(near):.1f}" stroke="var(--gr)" stroke-width="1.5"/><polyline fill="none" stroke="var(--b)" stroke-width="2" points="{pl}"/><circle cx="312" cy="{Y(p):.1f}" r="4.5" fill="var(--b)" stroke="var(--card)" stroke-width="2"/><circle cx="{X(lo[0]):.1f}" cy="{Y(lo[1]):.1f}" r="3.5" fill="var(--gr)"/><circle cx="{X(hi[0]):.1f}" cy="{Y(hi[1]):.1f}" r="3.5" fill="var(--or)"/>{lab}{yr}</svg><div class="ln s" style="margin-top:4px"><span><b style="color:var(--b)">●</b> 지금 {f(p)}배 (어림)</span><span><b style="color:var(--mut)">┅</b> 가운데 값 {f(med)}배</span><span><b style="color:var(--gr)">━</b> 바닥 근처 {f(near)}배</span></div>{ZN}<div class="kvs">{kv('가장 쌌던 때',f"{f(lo[1])}배 ({ym(lo[0])})")}{kv('가장 비쌌던 때',f"{f(hi[1])}배 ({ym(hi[0])})")}</div>'
    return pct,near,ch
def pband(pct,near,p): return ('바닥 근처','gb') if p<=near else ('싼 편','gb') if pct<33 else ('중간','nb') if pct<=67 else ('비싼 편','ob')
def ring(st):
    N=['오르막','정상 근처','내리막','골짜기 근처']; P=[(62,105),(190,26),(318,105),(190,184)]
    s='<ellipse cx="190" cy="105" rx="128" ry="79" fill="none" stroke="var(--line)" stroke-width="2" stroke-dasharray="5 5"/><path d="M-6 -5 L0 0 L-6 5" transform="translate(295 60) rotate(41)" fill="none" stroke="var(--mut)" stroke-width="1.5"/><path d="M-6 -5 L0 0 L-6 5" transform="translate(85 150) rotate(221)" fill="none" stroke="var(--mut)" stroke-width="1.5"/>'
    for t,(x,y) in zip(N,P):
        o=t==st; w,h=(104,34) if o else (92,30); c=' on' if o else ''; s+=f'<rect class="st{c}" x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{h/2}"/><text class="stt{c}" x="{x}" y="{y+5}">{t}</text>'
    return f'<svg viewBox="0 0 380 210" style="margin-top:8px">{s}</svg>'
def band(R,now,a,z,note):   # 달마다 값: 회색 띠 = 흔한 범위(열에 여섯), 점선 = 평균
    v=[x for _,x in R]; n=len(v); q=sorted(v); L,H=q[round(.2*(n-1))],q[round(.8*(n-1))]; av=sum(v)/n; lo,hi=min(v),max(v); p=(hi-lo)*.12; x=lambda k:10+k*276/(n-1); y=lambda w:12+(hi+p-w)/(hi-lo+2*p)*84
    return f'<svg viewBox="0 0 380 118" style="margin-top:4px"><rect x="10" width="276" y="{y(H):.1f}" height="{y(L)-y(H):.1f}" fill="var(--track)"/><line x1="10" x2="286" y1="{y(av):.1f}" y2="{y(av):.1f}" stroke="var(--mut)" stroke-dasharray="2 4"/><polyline fill="none" stroke="var(--b)" stroke-width="2.2" stroke-linejoin="round" points="{" ".join(f"{x(k):.1f},{y(w):.1f}" for k,w in enumerate(v))}"/><text class="t b" x="295" y="{y(v[-1])+4:.1f}">{now}</text><circle cx="286" cy="{y(v[-1]):.1f}" r="4.5" fill="var(--or)"/><text class="t" x="10" y="112">{a}</text><text class="t r" x="286" y="112">{z}</text></svg><div class="s"><b style="color:var(--tx)">{note}</b><br>회색 띠 = 흔한 범위 · 점선 = 평균</div>'
def mini(st): return '<svg viewBox="0 0 44 34" class="mi"><ellipse cx="22" cy="17" rx="17" ry="11" fill="none" stroke="var(--g)" stroke-width="2"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="{5 if t==st else 2.6}" fill="var(--{"or" if t==st else "g"})"/>' for t,x,y in [('오르막',5,17),('정상 근처',22,6),('내리막',39,17),('골짜기 근처',22,28)])+'</svg>'
def cyccard(icon,name,asof,st,ttl,big,bs,ch,nx,sig,subs,more):
    r=ring(st).replace('</svg>','<text x="190" y="101" font-size="11" text-anchor="middle" fill="var(--mut)">시계 방향으로</text><text x="190" y="117" font-size="11" text-anchor="middle" fill="var(--mut)">돌아요</text></svg>')
    li=''.join(f'<details class="rw"><summary><i class="dt{" on" if o else ""}"></i>{a}<span>{v}</span></summary><div class="s">{w}</div></details>' for a,o,v,w in sig)
    sb=''.join(f'<div class="sb">{mini(t)}<div><div class="qh"><b>{n}</b><em class="ck {MK[f]}">{f}</em></div><span>{t} · {w}</span></div></div>' for n,t,f,w in subs)
    return f'<div class="cd"><div class="eye">{icon} {name} · {asof}</div><div class="big" style="font-size:28px">{st}</div>{r}<div class="nxt"><span>이렇게 되면 바뀜</span><b>{nx}</b></div><h2 style="margin-top:20px">{ttl}</h2><div class="big">{big} <small>{bs}</small></div>{ch}<h2 style="margin-top:18px">지금 칸을 받쳐 주는 신호 {sum(x[1] for x in sig)}/{len(sig)}</h2>{li}{"<div class=sbh>같이 보는 사이클</div>"+sb if subs else ""}{D(more,'원·달러 환율 차트') if more else ''}</div>'
def price(rows,unit,note,now,a,z):   # 값을 그대로 그리는 선 그래프
    at=lambda m:int(m[:4])*12+int(m[5:7]); t0,t1=at(rows[0][0]),at(rows[-1][0]); v=[b for _,b in rows]; lo,hi=min(v),max(v); p=(hi-lo)*.12
    x=lambda m:10+(at(m)-t0)*276/(t1-t0); y=lambda q:12+(hi+p-q)/(hi-lo+2*p)*84
    return f'<svg viewBox="0 0 380 118" style="margin-top:4px"><polyline fill="none" stroke="var(--b)" stroke-width="2.2" stroke-linejoin="round" points="{" ".join(f"{x(m):.1f},{y(q):.1f}" for m,q in rows)}"/><text class="t b" x="295" y="{y(v[-1])+4:.1f}">{now}</text><circle cx="286" cy="{y(v[-1]):.1f}" r="4.5" fill="var(--or)"/><text class="t" x="10" y="112">{a}</text><text class="t r" x="286" y="112">{z}</text></svg><div class="s">{note}</div>'
def monthly(R,now,a,z,h=None):   # 달마다 값 선 그래프. h: 가장 높았던 점
    v=[x for _,x in R]; n=len(v)-1; lo,hi=min(v),max(v); p=(hi-lo)*.12; x=lambda k:10+k*276/n; y=lambda w:12+(hi+p-w)/(hi-lo+2*p)*84; ih=v.index(hi)
    return f'<svg viewBox="0 0 380 118" style="margin-top:4px"><polyline fill="none" stroke="var(--b)" stroke-width="2.2" stroke-linejoin="round" points="{" ".join(f"{x(k):.1f},{y(w):.1f}" for k,w in enumerate(v))}"/><circle cx="{x(ih):.1f}" cy="{y(hi):.1f}" r="3.5" fill="var(--or)"/><circle cx="286" cy="{y(v[-1]):.1f}" r="4.5" fill="var(--b)"/><text class="t b" x="295" y="{y(v[-1])+4:.1f}">{now}</text><text class="t" x="10" y="112">{a}</text><text class="t r" x="286" y="112">{z}</text></svg>'
def pos(pct,years):   # 싼 쪽에서 몇 % 자리인지 글로
    return f'지금이 {years:.0f}년 중 가장 쌉니다' if pct<=0 else f'지금이 {years:.0f}년 중 가장 비쌉니다' if pct>=100 else f'지난 {years:.0f}년 가운데 <b>{pct:.0f}%</b>의 달이 지금보다 쌌습니다'
def top(name,z,pct,years=10,warn=''):   # 맨 위 칸: 이름, 판정, 10년 중 자리
    return f'<div class="cd"><h1>{name}</h1><span class="bd {z[1]}">{z[0]}</span>{warn}<div class="ru" style="height:22px;margin-top:14px"><i></i><em style="left:{pct}%;background:var(--b)"></em></div><div class="ln s" style="justify-content:space-between"><span>{years:.0f}년 중 쌌던 때</span><span>비쌌던 때</span></div><div class="m" style="margin-top:10px">{pos(pct,years)}</div></div>'
def head(name,badge,cls,text,warn=''): return f'<div class="cd"><h1>{name}</h1><span class="bd {cls}">{badge}</span>{warn}<div class="m" style="margin-top:10px">{text}</div></div>'
def pbr(v,R,near,under='',more=''):   # 회사 재산의 몇 배 가격인가
    ch=line(R,v,.8)[2]; return cd('회사 재산의 몇 배 가격인가 (PBR)',f'{v:.2f}배',svg(ch)+f'<div class="s">초록 선 {near:.2f}배가 바닥 근처{"<br>"+under if under else ""}</div>',(f'<div class="m">바닥 근처까지 <b>{(1-near/v)*100:.0f}% 더 내려가야</b> 합니다.</div>' if v>near else '<div class="m">이미 바닥 근처입니다.</div>')+more)
LANG='ko'   # etf.py가 --lang en이면 'en'으로 바꾼다
def page(pages,foot,title='ETF 카드'):   # pages=[(탭 이름, 카드 HTML)]
    tabs='' if len(pages)<2 else '<div class="tabs" id="tb">'+''.join(f'<button class="{"" if i else "on"}" data-i="{i}">{n}</button>' for i,(n,_) in enumerate(pages))+'</div>'
    body=''.join(f'<div class="p"{" hidden" if i else ""}>{h}</div>' for i,(_,h) in enumerate(pages))
    js='<script>document.querySelectorAll("#tb button").forEach(b=>b.onclick=()=>{document.querySelectorAll("#tb button").forEach(x=>x.classList.toggle("on",x===b));document.querySelectorAll(".p").forEach((p,i)=>p.hidden=i!=b.dataset.i)})</script>' if tabs else ''
    if LANG=='en':
        import lang; return lang.page(_page(tabs,body,js,foot,title))
    return _page(tabs,body,js,foot,title)
def _page(tabs,body,js,foot,title):
    return f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{CSS}</style></head><body><div class="w">{tabs}{body}<div class="ft">싸다고 사라는 뜻이 아닙니다.{D(foot,"계산 방법과 출처")}<div style="margin-top:10px">숫자가 이상하면 <a href="https://forms.gle/wMiXbCTw6SY4s1C38" target="_blank" rel="noopener">여기로 알려 주세요</a></div></div></div>{js}</body></html>'
