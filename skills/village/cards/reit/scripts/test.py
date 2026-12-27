"""고친 뒤 돌린다: tests/list.txt의 회사를 다시 만들어 판정과 할인율이 tests/golden.json과 같은지 본다. --save로 기준을 바꾼다.
가격이 날마다 바뀌므로 할인율은 5%p, 판정은 한 칸 차이까지 같은 것으로 본다."""
import sys,os,re,json,subprocess
H=os.path.dirname(os.path.abspath(__file__)); L=open(os.path.join(H,'..','tests','list.txt'),encoding='utf-8').read().split(); G=os.path.join(H,'..','tests','golden.json')
o=subprocess.run([sys.executable,os.path.join(H,'reit.py'),*L,'--out',os.path.join(os.environ.get('REIT_WORK','reit_work'),'test.html')],capture_output=True,text=True).stdout
R={m[1]:[m[2],(float(m[3]) if m[3]!='-' else -999)] for m in re.finditer(r'^(.+?) \| (.+?) \| (?:할인율|배당수익률) (-?[\d.]+|-)%?',o,re.M)}
if '--save' in sys.argv: json.dump(R,open(G,'w'),ensure_ascii=False,indent=0); print('기준 저장',len(R)); sys.exit()
B=json.load(open(G)); O=['싼 편','바닥 근처','중간','비싼 편','잴 수 없음','확인 못 함','경고 있음']; bad=[]
for n,(z,p) in B.items():
    if n not in R: bad.append((n,'카드가 안 나옴'))
    elif abs(R[n][1]-p)>5 or (z!=R[n][0] and {z,R[n][0]} not in ({'싼 편','바닥 근처'},{'싼 편','중간'},{'중간','비싼 편'})): bad.append((n,f'{z} {p:.0f}% → {R[n][0]} {R[n][1]:.0f}%'))
print(f'{len(B)-len(bad)}/{len(B)} 통과'); [print(' 다름',b) for b in bad]
