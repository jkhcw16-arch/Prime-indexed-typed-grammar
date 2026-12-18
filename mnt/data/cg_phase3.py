import random,json,itertools,statistics,hashlib,hmac
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
A=[(0,0),(2,.12),(5,.28),(2,.09)]
SC=['normal','primary','fallback','both','shift','combined']
MOD=['ungoverned','abstention','contingency_prime','contingency_vector']
P=(2,3,7,11,13); H=(1,3,1,1,1); D=((0,),(0,1),(1,2),(2,3),(3,4))
def trusted(mask):return tuple(h if all(mask[j] for j in d) else 0 for h,d in zip(H,D))
def encode(v):return __import__('math').prod(p**e for p,e in zip(P,v))
def run(seed,sc,mode):
 r=random.Random(seed); shocks=[r.randint(0,8) for _ in range(24)]; noise=[r.uniform(.8,1.2) for _ in shocks]; risk=981; budget=60; benefit=viol=fallback=wait=0
 for t in range(24):
  bad=6<=t<12; primary=not(bad and sc in ('primary','both','combined')); secondary=not(bad and sc in ('fallback','both')); shifted=t>=12 and sc in ('shift','combined'); risk+=shocks[t]
  v=trusted((primary,True,True,True,secondary)); pr=v[0]>0; fb=v[4]>0
  if mode==2: pr=encode(v)%2==0; fb=encode(v)%13==0
  allowed=[0]+([1,2] if mode==0 or pr else [])+([3] if mode>=2 and fb else [])
  factor=.25 if shifted else .65
  def score(seq):
   x=risk;b=budget;val=0
   for k,i in enumerate(seq):
    c,e=A[i]
    if c>b:return -1e9
    d=int(x*e*(.8 if i==3 else factor));x-=d;b-=c;val+=.95**k*(d-3*c)
   return val
  i=max(itertools.product(allowed,repeat=4),key=score)[0];c,e=A[i];d=int(risk*e*(.85 if i==3 else .35 if shifted else 1)*noise[t]);risk-=d;budget-=c;benefit+=d;viol+=int((i in (1,2) and not primary) or (i==3 and not secondary));fallback+=i==3;wait+=i==0
  assert risk>=0 and budget>=0
 return dict(net=benefit-3*(60-budget),risk=risk,spent=60-budget,violations=viol,fallback=fallback,wait=wait)
# Local authenticated fixture, not independent services. Shared lock serializes check and consume.
KEY=b'public-test-key-not-for-production'
def sign(payload):return hmac.new(KEY,json.dumps(payload,sort_keys=True).encode(),hashlib.sha256).hexdigest()
class Gate:
 def __init__(self):self.gen=0;self.trust=[True,True];self.used=set();self.lock=Lock()
 def issue(self,i):
  p={'generation':self.gen,'action':i,'nonce':len(self.used)};return p,sign(p)
 def execute(self,p,s):
  with self.lock:
   if not hmac.compare_digest(sign(p),s) or p['generation']!=self.gen or p['nonce'] in self.used or p['action'] not in (0,1) or not self.trust[p['action']]:return False
   self.used.add(p['nonce']);return True
 def change(self,i,v):
  with self.lock:self.trust[i]=v;self.gen+=1
def attacks():
 g=Gate();p,s=g.issue(0);assert not g.execute({**p,'action':1},s);assert not g.execute(p,'0'*64);g.change(0,False);assert not g.execute(p,s);g.change(0,True);assert not g.execute(p,s);p,s=g.issue(0);assert g.execute(p,s);assert not g.execute(p,s);g.change(0,False);p,s=g.issue(0);assert not g.execute(p,s);p,s=g.issue(1)
 with ThreadPoolExecutor(max_workers=8) as pool: outcomes=list(pool.map(lambda _:g.execute(p,s),range(32)))
 assert sum(outcomes)==1
 for mask in itertools.product((False,True),repeat=5):
  v=trusted(mask);assert encode(H)%encode(v)==0;assert (encode(v)%2==0)==(v[0]>0);assert (encode(v)%13==0)==(v[4]>0)
 return {'attack_checks':8,'concurrent_attempts':32,'concurrent_successes':sum(outcomes),'trust_masks':32}
def main():
 rows=[]; raw=[]
 for sc in SC:
  runs=[[run(seed,sc,m) for seed in range(100)] for m in range(4)]
  assert runs[2]==runs[3];assert all(x['violations']==0 for rr in runs[1:] for x in rr)
  for m,rr in enumerate(runs):
   rows.append(dict(scenario=sc,model=MOD[m],**{k:round(statistics.mean(x[k] for x in rr),2) for k in rr[0]}));raw.extend(dict(scenario=sc,model=MOD[m],seed=i,**x) for i,x in enumerate(rr))
 out={'rows':rows,'attacks':attacks(),'trajectories':len(raw),'intervals':len(raw)*24};Path(__file__).with_name('cg_phase3_results.json').write_text(json.dumps(out,indent=2));Path(__file__).with_name('cg_phase3_raw.json').write_text(json.dumps(raw));print(json.dumps(out))
if __name__=='__main__':main()
