import random, math, json, statistics, time, platform, struct
from pathlib import Path
from collections import deque
P=(2,3,7,11,13)
def encode(v): return math.prod(p**e for p,e in zip(P,v))
def decode(x):
 out=[]
 for p in P:
  n=0
  while x%p==0: x//=p;n+=1
  out.append(n)
 assert x==1
 return tuple(out)
def bench(fn,n=5):
 ts=[]
 for _ in range(n):
  t=time.perf_counter_ns();fn();ts.append((time.perf_counter_ns()-t)/1e6)
 return round(statistics.median(ts),4)
def main():
 rng=random.Random(2026);rows=[]
 for cap in (5,50,500):
  vs=[tuple(rng.randrange(cap+1) for _ in P) for _ in range(2000)]; xs=list(map(encode,vs)); assert list(map(decode,xs))==vs
  sparse=[{p:e for p,e in zip(P,v) if e} for v in vs]; assert [tuple(d.get(p,0) for p in P) for d in sparse]==vs
  rows.append(dict(cap=cap,count=len(vs),prime_bytes=sum((x.bit_length()+7)//8 for x in xs),vector_bytes=sum(len(struct.pack('>5H',*v)) for v in vs),sparse_bytes=sum(1+3*len(d) for d in sparse),prime_encode_ms=bench(lambda:list(map(encode,vs))),prime_decode_ms=bench(lambda:list(map(decode,xs))),vector_encode_ms=bench(lambda:[struct.pack('>5H',*v) for v in vs]),vector_decode_ms=bench(lambda:[struct.unpack('>5H',struct.pack('>5H',*v)) for v in vs])))
 states=[(r,k) for r in (1,2) for k in range(8)]; table={s:(3-s[0],(s[1]+4)%8) for s in states}; inv=lambda s:(3-s[0],(s[1]+4)%8)
 assert all(inv(inv(s))==s and inv(s)==table[s] for s in states)
 seq=[rng.choice(states) for _ in range(100000)]; geometry=dict(cases=len(seq),formula_ms=bench(lambda:list(map(inv,seq))),lookup_ms=bench(lambda:[table[s] for s in seq]))
 graph=[]
 for n in (1000,10000,100000):
  # Independent chains of ten nodes, topologically ordered.
  parents=[() if i%10==0 else (i-1,) for i in range(n)]; children=[[] for _ in range(n)]
  for i,ds in enumerate(parents):
   for d in ds:children[d].append(i)
  local=[True]*n; cache=[True]*n; targets=[rng.randrange(n) for _ in range(100)]
  def full():
   l=[True]*n
   for t in targets:
    l[t]=not l[t];v=[]
    for i,ds in enumerate(parents):v.append(l[i] and all(v[d] for d in ds))
   return v
  def inc(check=False):
   l=local.copy();v=cache.copy();visits=0
   for t in targets:
    l[t]=not l[t];q=deque([t])
    while q:
     i=q.popleft();visits+=1;new=l[i] and all(v[d] for d in parents[i])
     if new!=v[i]:v[i]=new;q.extend(children[i])
    if check:
     ref=[]
     for i,ds in enumerate(parents):ref.append(l[i] and all(ref[d] for d in ds))
     assert ref==v
   return v,visits
  v,visits=inc(True);assert v==full();graph.append(dict(nodes=n,updates=100,full_visits=n*100,incremental_visits=visits,full_ms=bench(full,3),incremental_ms=bench(inc,3)))
 events=[(rng.randrange(5),rng.choice((1,2))) for _ in range(10000)]
 def replay():
  v=[0]*5
  for p,r in events:v[p]+=r
  return tuple(v)
 def prime_replay():
  x=1
  for p,r in events:x*=P[p]**r
  return decode(x)
 assert replay()==prime_replay(); temporal=dict(events=len(events),vector_ms=bench(replay),prime_ms=bench(prime_replay),order_collision=encode((1,1,0,0,0))==2*3==3*2)
 scale=[]
 for n in (1,100,10000):
  v=tuple(2*n*e for e in (1,3,1,1,1));x=encode(v);scale.append(dict(index=n,integer_bytes=(x.bit_length()+7)//8,vector_bytes=len(struct.pack('>5I',*v))))
 out=dict(seed=2026,python=platform.python_version(),representation=rows,geometry=geometry,dependency=graph,temporal=temporal,scale=scale);Path(__file__).with_name('cg_phase4_results.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
