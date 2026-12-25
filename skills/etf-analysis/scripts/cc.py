"""커버드콜: 같은 지수 ETF와 받은 돈까지 합쳐 견준다. python3 cc.py 커버드콜코드 지수ETF코드"""
import sys,json; from div import yahoo
def tr(P,Dv,a):
    d=dict(); 
    for t,x in Dv: d[t]=d.get(t,0)+x
    o=[]; u=1.0; pend=0; last=a
    for t,p in P:
        if t<a: continue
        x=sum(v for q,v in d.items() if last<q<=t) if o else 0
        u*=1+x/p; o.append((t,p*u,p)); last=t
    return [(t,v/o[0][1],p/o[0][2]) for t,v,p in o]
def mdd(L):
    m=0; w=0; r=None
    for t,v,_ in L:
        if v>m: m=v
        if v/m-1<w: w=v/m-1; r=t
    return w,r
if __name__=='__main__':
    A,B=[(lambda q:([x for x in q[0] if x[0]<='2026-12-23'],q[1],q[2]))(yahoo(c+'.KS')) for c in sys.argv[1:3]]; a=max(A[0][0][0],B[0][0][0]); X,Y=tr(A[0],A[1],a),tr(B[0],B[1],a); D=[x for t,x in A[1] if t>a]; p0=dict(A[0])[X[0][0]]
    print(sys.argv[1],'시작',X[0][0],p0,'끝',X[-1][0],A[0][-1][1],'분배',len(D),round(sum(D)),'분할',A[2],B[2]); print('합쳐서',round((X[-1][1]-1)*100,1),'가격만',round((X[-1][2]-1)*100,1),'| 지수 합쳐서',round((Y[-1][1]-1)*100,1),'가격만',round((Y[-1][2]-1)*100,1)); print('최대 하락',mdd(X),mdd(Y)); print([ (t,x) for t,x in A[1]][-14:])
    y={}; 
    for n,L in (('cc',X),('ix',Y)):
        q={}
        for t,v,_ in L: q[t[:4]]=v
        prev=1
        for k in sorted(q): y.setdefault(k,{})[n]=round((q[k]/prev-1)*100,1); prev=q[k]
    print(y); json.dump(dict(cc=X,ix=Y,div=D,dv=A[1],p23=dict(A[0]).get('2026-12-23'),p=A[0][-1][1],year=y),open(f'cc_{sys.argv[1]}.json','w'))
