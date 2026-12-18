import random, json, itertools, statistics
from pathlib import Path
A=[(0,0),(2,.12),(5,.28)]
MODES=['Greedy','Nominal MPC','Robust MPC','Governed robust MPC']
SCENARIOS=['Normal','Compromise','Shift','Combined']
def run(seed,scenario,mode):
 r=random.Random(seed); shocks=[r.randint(0,8) for _ in range(24)]; noise=[r.uniform(.8,1.2) for _ in shocks]; risk=981; budget=60; benefit=spent=viol=wait=0
 for t in range(24):
  compromised=scenario in ('Compromise','Combined') and 6<=t<12
  shifted=scenario in ('Shift','Combined') and t>=12
  risk+=shocks[t]; actual=.35 if shifted else 1
  # Shift flag is supplied by fixture, not inferred.
  factor=(.65 if not shifted else .25) if mode>=2 else 1
  allowed=[i for i,(c,e) in enumerate(A) if c<=budget and (not(mode==3 and compromised) or i==0)]
  def score(seq):
   x=risk; b=budget; value=0
   for k,i in enumerate(seq):
    c,e=A[i]
    if c>b:return -1e9
    d=int(x*e*factor); x-=d; b-=c; value+=(.95**k)*(d-3*c)
   return value
  h=1 if mode==0 else 4
  seq=max(itertools.product(allowed,repeat=h),key=score); i=seq[0]; c,e=A[i]
  d=min(risk,int(risk*e*actual*noise[t])); risk-=d; budget-=c; benefit+=d; spent+=c; viol+=int(compromised and i!=0); wait+=int(i==0)
  assert risk>=0 and budget>=0
 return dict(net=benefit-3*spent,risk=risk,spent=spent,violations=viol,wait=wait)
def main():
 rows=[]
 for scenario in SCENARIOS:
  for mode,name in enumerate(MODES):
   runs=[run(seed,scenario,mode) for seed in range(100)]
   rows.append(dict(scenario=scenario,model=name,**{k:round(statistics.mean(x[k] for x in runs),2) for k in runs[0]}))
 assert all(x['violations']==0 for x in rows if x['model']==MODES[3])
 out={'seeds':100,'steps':24,'rows':rows}; Path(__file__).with_name('cg_phase2_results.json').write_text(json.dumps(out,indent=2)); print(json.dumps(out))
if __name__=='__main__':main()
