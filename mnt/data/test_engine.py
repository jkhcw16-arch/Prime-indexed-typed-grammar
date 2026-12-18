import unittest,tempfile,json
from pathlib import Path
from rdflib import Graph,URIRef,Literal
from engine import *
F=ROOT/'tmo_outcome'/'fixtures'; EX=Namespace('urn:fixture:')
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.j=Journal(Path(self.tmp.name)/'log',b'x'*32);self.full=Graph().parse(F/'resolved.ttl')
 def test_resolution(self):
  cp=self.j.append(self.full);g,p,_=self.j.replay(cp);self.assertEqual(accounting(g)['N2'],243);self.assertEqual(accounting(g)['weighted'],59049*243);self.assertFalse(p)
 def test_negative_fixtures(self):
  for n,w in json.loads((F.parent/'manifest.json').read_text()).items():
   if not w:
    with self.subTest(n=n),self.assertRaises(ValueError):self.j.append(Graph().parse(F/f'{n}.ttl'))
 def test_missing(self):
  # Executed prefix: retain plan, remove all result-specific records.
  g=Graph(); names={'s3','cOutcome','kOutcome','e1Outcome','e2Outcome','vOutcome','assessment','ca','ka','ea1','ea2','va'}
  for t in self.full:
   if not any(str(x)=='urn:fixture:'+n for x in t for n in names):g.add(t)
  cp=self.j.append(g);cp=self.j.append(g,missing=EX.s2,checkpoint=cp);self.assertEqual(self.j.replay(cp)[1],{str(EX.s2)});self.assertEqual(accounting(g)['N2'],1)
  with self.assertRaises(ValueError):self.j.append(g,missing=EX.s2)
  cp=self.j.append(self.full,checkpoint=cp);self.assertFalse(self.j.replay(cp)[1])
 def test_tamper(self):
  self.j.append(self.full);s=self.j.path.read_text().replace('snapshot','tampered');self.j.path.write_text(s)
  with self.assertRaises(ValueError):self.j.replay()
 def test_rollback(self):
  cp=self.j.append(self.full);self.j.path.write_text('')
  with self.assertRaises(ValueError):self.j.replay(cp)
 def test_wrong_key(self):
  self.j.append(self.full)
  with self.assertRaises(ValueError):Journal(self.j.path,b'y'*32).replay()
 def test_delete(self):
  self.j.append(self.full);self.full.remove((EX.s1,O.plannedMax,None))
  with self.assertRaises(ValueError):self.j.append(self.full)
 def test_duplicate(self):
  self.j.append(self.full)
  with self.assertRaises(ValueError):self.j.append(self.full)
 def test_empty(self):
  with self.assertRaises(ValueError):self.j.append(Graph())
 def test_cost(self):
  self.assertEqual(cost(10,8,3,2),Fraction(5,2))
  with self.assertRaises(ValueError):cost(1,1,0,0)
if __name__=='__main__':unittest.main(verbosity=2)
