from itertools import product, combinations
from math import prod
import json
P=(2,3,7,11,13)
results={}
def encode(e): return prod(p**n for p,n in zip(P,e))
def decode(x):
 e=[]
 for p in P:
  n=0
  while x%p==0: x//=p;n+=1
  e.append(n)
 assert x==1
 return tuple(e)
n=0
for e in product(range(6),repeat=5):
 assert decode(encode(e))==e
 n+=1
results['encoding_roundtrip']=n
n=0
for r,k in product((1,2),range(8)):
 inv=lambda r,k:(3-r,(k+4)%8)
 assert inv(*inv(r,k))==(r,k);n+=1
results['involution']=n
D=[{0},{0,1},{1,2},{2,3},{3,4}]; h=(1,3,1,1,1)
for mask in product((False,True),repeat=5):
 t=tuple(v if all(mask[j] for j in d) else 0 for v,d in zip(h,D))
 assert encode(h)%encode(t)==0
 assert all(0<=a<=b for a,b in zip(t,h))
results['trust_masks']=32
D=[(),(),(1,),(0,2),(0,1,3),(4,)]
def verify(mask,d):
 a=set()
 for _ in range(6): a|={i for i in range(6) if mask[i] and set(d[i])<=a}
 return a
n=0
for mask in product((False,True),repeat=6):
 a=verify(mask,D);assert (5 in a)==all(mask)
 for i in range(6):
  m=list(mask);m[i]=False;assert verify(m,D)<=a;n+=1
 assert 5 not in verify(mask,[(5,),*D[1:]])
results.update(graph_masks=64,revocations=n,cycles=64)
# immutable state: generation, trust, rights, certificate generation, executions
start=(0,True,True,-1,0);seen={start};front={start};edges=0
for _ in range(8):
 nxt=set()
 for s in front:
  g,t,r,c,n=s
  moves=[('trust',(g+1,not t,r,-1,n)),('rights',(g+1,t,not r,-1,n))]
  if t and r:moves.append(('prepare',(g,t,r,g,n)))
  if t and r and c==g:moves.append(('execute',(g+1,t,r,-1,n+1)))
  for op,z in moves:
   edges+=1;assert z[3] in (-1,z[0]);assert z[4]==n or (op=='execute' and t and r and c==g and z[3]==-1)
   if z not in seen:nxt.add(z)
 seen|=nxt;front=nxt
results.update(reachable_states=len(seen),transitions=edges)
Q=list(map(set,combinations(range(7),5)));n=0
for b in map(set,combinations(range(7),2)):
 for a,c in combinations(Q,2):assert not a&c<=b;n+=1
results['quorum_fault_cases']=n
results['representation']=[dict(index=n,expanded_bits=(encode(h)**(2*n)).bit_length(),vector_json_bytes=len(json.dumps([2*n*v for v in h],separators=(',',':')).encode())) for n in (1,100,10000)]
print(json.dumps(results,indent=2));open('/mnt/data/cg_validity_results.json','w').write(json.dumps(results,indent=2))
