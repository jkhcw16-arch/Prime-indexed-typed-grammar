"""Single-writer reference journal; external checkpoint required for rollback detection."""
import hashlib,hmac,json,os,math
from pathlib import Path
from fractions import Fraction
from rdflib import Graph,Namespace,RDF,BNode
from tmo_outcome.evaluator import check
G=Namespace('https://pairwise-memory.dev/ontology/le/governance/0.1/')
O=Namespace('https://pairwise-memory.dev/ontology/le/outcome/0.1/')
PRIMES=(2,3,7,11,13)
ROOT=Path(__file__).parent
SHAPES=Graph()
for f in (ROOT/'tmo_outcome').glob('TMO*.ttl'): SHAPES+=Graph().parse(f)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def mac(key,x):return hmac.new(key,canonical(x),hashlib.sha256).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def graph(text):return Graph().parse(data=text,format='nt')
def snapshot(g):
 require(not any(isinstance(x,BNode) for t in g for x in t),'blank nodes unsupported in journal data')
 return '\n'.join(sorted(g.serialize(format='nt').splitlines()))+'\n'
def one(g,s,p):
 v=list(g.objects(s,p));require(len(v)==1,f'expected one {p}');return v[0]
def cost(r,p,d,k,weight=1):
 require(all(type(x)==int and x>=0 for x in (r,p,d,k,weight)) and k>0,'invalid cost inputs')
 return Fraction(abs(r-p)+weight*d,k)
def accounting(g):
 m={p:[0,0] for p in PRIMES}; pairs=[]
 for d in g.subjects(RDF.type,G.Duty):
  p=int(one(g,d,G.domain));m[p][0]+=int(one(g,d,G.total))
 for a in g.subjects(RDF.type,O.Assessment):
  p=int(one(g,a,O.domain));m[p][1]+=int(one(g,a,O.contribution))
  pairs.append({'assessment':str(a),'origin':str(one(g,a,O.originState)),'result':str(one(g,a,O.resultState)),'cost':str(cost(*(int(one(g,a,x)) for x in (O.riskValue,O.purposeValue,O.distance,O.knowledge))))})
 n=[math.prod(p**m[p][i] for p in PRIMES) for i in (0,1)]
 return {'matrix':{str(p):v for p,v in m.items()},'N1':n[0],'N2':n[1],'weighted':n[0]*n[1]**2,'pairs':sorted(pairs,key=lambda x:x['assessment'])}
class Journal:
 def __init__(self,path,key):
  require(isinstance(key,bytes) and len(key)>=32,'key must be >=32 bytes');self.path=Path(path);self.key=key
 def replay(self,checkpoint=None):
  prev='0'*64; old=Graph(); pending=set(); count=0
  for line in self.path.read_text().splitlines() if self.path.exists() else []:
   row=json.loads(line);tag=row.pop('mac');require(hmac.compare_digest(tag,mac(self.key,row)),'authentication failure');require(row['seq']==count and row['prev']==prev,'chain failure')
   new=graph(row['graph']);require(set(old)<=set(new),'history deletion');require(check(new,SHAPES),'SHACL rejection');require(len(new)>0,'empty submission')
   require(row['accounting']==json.loads(canonical(accounting(new))),'accounting mismatch')
   if row['kind']=='missing':
    from rdflib import URIRef
    s=URIRef(row['state']);require((s,RDF.type,G.State) in new and (s,G.status,G.Executed) in new,'not executed');require(not list(new.subjects(O.executionState,s)),'already assessed');require(str(s) not in pending,'duplicate escalation');pending.add(str(s))
   else:
    require(row['kind']=='snapshot','unknown event');pending-=set(str(s) for s in new.objects(None,O.executionState))
   old=new;prev=tag;count+=1
  if checkpoint is not None:require((count,prev)==tuple(checkpoint),'checkpoint mismatch')
  return old,pending,(count,prev)
 def append(self,g,missing=None,checkpoint=None):
  old,pending,(seq,prev)=self.replay(checkpoint);require(set(old)<=set(g),'history deletion');require(len(g)>0 and check(g,SHAPES),'SHACL rejection');require(missing is not None or set(old)!=set(g),'duplicate snapshot')
  if missing is not None:
   require((missing,RDF.type,G.State) in g and (missing,G.status,G.Executed) in g and not list(g.subjects(O.executionState,missing)) and str(missing) not in pending,'invalid escalation')
  row={'seq':seq,'prev':prev,'kind':'missing' if missing is not None else 'snapshot','state':str(missing) if missing is not None else None,'graph':snapshot(g),'accounting':accounting(g)};tag=mac(self.key,row);row['mac']=tag
  with self.path.open('ab') as f:f.write(canonical(row)+b'\n');f.flush();os.fsync(f.fileno())
  return seq+1,tag
