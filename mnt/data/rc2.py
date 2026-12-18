"""RC2 reference implementation; trusted caller provisions keys and checkpoint."""
import sys, sqlite3, hmac, hashlib
from pathlib import Path
from contextlib import contextmanager
sys.path.insert(0,str(Path(__file__).parent/'rc1'))
from engine import *
from rdflib import URIRef
EDGES={'Open':{'Authorized','Escalated'},'Escalated':{'Authorized'},'Authorized':{'Executed','Escalated'},'Executed':{'Resolved','Escalated'},'Resolved':set()}
def lifecycle(a,b):return b in EDGES.get(a,set())
def optimize(candidates):
 """Finite candidate search, caller supplies comparable calibrated quantities."""
 valid=[]
 for c in candidates:
  nums=[c[k] for k in ('risk','protection','capacity','total','individual','agency','fixed','execution')]
  require(all(type(x)==int and x>=0 for x in nums),'invalid quantities')
  r,p,a,t,i,j,f,e=nums
  score=cost(c['riskValue'],c['purposeValue'],c['distance'],c['knowledge'])+e
  if all(c[k] is True for k in ('rights','security','compatible','epistemic')) and a>=max(0,r-p) and i+j==t and j>=f:valid.append((score,c['id'],c))
 return min(valid,key=lambda x:(x[0],x[1])) if valid else None
class Store:
 def __init__(self,path,key,identities,checkpoint_key,independent=False):
  require(len(key)>=32 and len(checkpoint_key)>=32 and key!=checkpoint_key,'separate keys required')
  self.key=key;self.ids=dict(identities);self.ck=checkpoint_key;self.independent=independent
  require(all(len(k)>=32 and k not in (key,checkpoint_key) for k in self.ids.values()) and len(set(self.ids.values()))==len(self.ids),'distinct source keys required')
  self.db=sqlite3.connect(path,isolation_level=None,timeout=30);self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL');self.db.execute('CREATE TABLE IF NOT EXISTS journal(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, tag TEXT NOT NULL)')
 def close(self):self.db.close()
 @contextmanager
 def transaction(self):
  self.db.execute('BEGIN IMMEDIATE')
  try:yield;self.db.execute('COMMIT')
  except BaseException:self.db.execute('ROLLBACK');raise
 def validate(self,g):
  require(len(g)>0 and check(g,SHAPES),'SHACL rejection')
  if self.independent:
   from pyshacl import validate
   require(validate(g,shacl_graph=SHAPES,inference='none',meta_shacl=True)[0],'independent SHACL rejection')
 def envelope(self,g,source,head,missing=None):
  return {'graph':snapshot(g),'source':source,'head':list(head),'missing':str(missing) if missing else None}
 def checkpoint(self,head):
  # Demonstration signer; production signer must be outside this process.
  body={'head':list(head)};return {**body,'signature':mac(self.ck,body)}
 def _replay(self,anchor=None):
  old=Graph();pending=set();head=(0,'0'*64)
  for seq,body,tag in self.db.execute('SELECT seq,body,tag FROM journal ORDER BY seq'):
   row=json.loads(body);require(seq==head[0] and hmac.compare_digest(tag,mac(self.key,row)),'journal authentication');env=row['envelope'];require(env['head']==list(head),'chain mismatch');source=env['source'];require(source in self.ids and hmac.compare_digest(row['signature'],mac(self.ids[source],env)),'source authentication');g=graph(env['graph']);self.validate(g);require(set(old)<=set(g),'history deletion');require(row['accounting']==accounting(g),'accounting mismatch');pending=self.advance(old,g,pending,env['missing']);old=g;head=(seq+1,tag)
  if anchor is not None:
   require(hmac.compare_digest(anchor['signature'],mac(self.ck,{'head':anchor['head']})) and anchor['head']==list(head),'external checkpoint mismatch')
  return old,pending,head
 def replay(self,anchor=None):
  with self.transaction():return self._replay(anchor)
 @staticmethod
 def advance(old,g,pending,missing):
  pending=set(pending)
  if missing is not None:
   s=URIRef(missing);require((s,RDF.type,G.State) in g and (s,G.status,G.Executed) in g and not list(g.subjects(O.executionState,s)) and missing not in pending,'invalid escalation');pending.add(missing)
  else:require(set(old)!=set(g),'duplicate snapshot')
  pending-=set(map(str,g.objects(None,O.executionState)))
  return pending
 def append(self,env,signature,anchor):
  require(anchor is not None,'external checkpoint required')
  with self.transaction():
   old,pending,head=self._replay(anchor);require(env['head']==list(head),'stale submission');source=env['source'];require(source in self.ids and hmac.compare_digest(signature,mac(self.ids[source],env)),'source authentication');g=graph(env['graph']);require(snapshot(g)==env['graph'],'noncanonical snapshot');require(set(old)<=set(g),'history deletion');self.validate(g);self.advance(old,g,pending,env['missing']);row={'envelope':env,'signature':signature,'accounting':accounting(g)};tag=mac(self.key,row);self.db.execute('INSERT INTO journal VALUES (?,?,?)',(head[0],canonical(row).decode(),tag));return head[0]+1,tag
