"""Shared board geometry. mm. Vector polygons are derived from actual KiCad flashes and copper."""
from site_rt import *
import shapely as sh, numpy as np
from shapely import Point,LineString,Polygon,STRtree,box
from functools import lru_cache
from itertools import combinations
from scipy.spatial import cKDTree
import math
def area(v):
 a=[Polygon(b,h) for b,h in v if len(b)>2]
 return sh.union_all([x if x.is_valid else x.buffer(0) for x in a])
def stroke(v):
 x,y,X,Y,d=v
 return (Point(x,y) if x==X and y==Y else LineString([(x,y),(X,Y)])).buffer(d/2,quad_segs=24)
def point(s):return tuple(round(a,6) for a in s)
def dots(ph):return ph['ref']+'.'+ph['pin']
def ptlabel(v):return ','.join(f'{a:.5f}'for a in v)
def pairquery(a,b,d,same=False):
 if not len(a) or not len(b):return []
 i,j=STRtree(b).query(a,predicate='dwithin',distance=d)
 if same:m=i<j;i,j=i[m],j[m]
 return zip(i.tolist(),j.tolist())
class Geo:
 def __init__(self,k):
  self.k=k;self.v=final/'Verification';self.z=reports;self.z.mkdir(parents=True,exist_ok=True)
  self.d=self.z/'DFM';self.d.mkdir(exist_ok=True)
  self.s=self.z/'SI';self.s.mkdir(exist_ok=True)
  self.p=self.z/'PI';self.p.mkdir(exist_ok=True)
  self.cam=final/'Manufacturing'/q(k).parent.name/'DFM'
  self.st=rd(final/'Constraints'/('stack8.json'if k=='C' else 'carrier6.json'))
  self.layers=self.st['layers'];self.L=len(self.layers);self.depth=self.st['centres'];self.cu=self.st['copper']
  self.geom=json.load(gzip.open(W/(k+'geom.json.gz')))
  self.sha=sha(q(k,final,'.kicad_pcb'))
  assert self.geom['sha']==self.sha
  self.outline=area(self.geom['outline']);self.pads=self.geom['pads'];self.vias=self.geom['vias'];self.tracks=self.geom['tracks']
  self.padidx={};self.pnet=defaultdict(list); self.vnet=defaultdict(list); self.tnet=defaultdict(list)
  self.ps=[area(p['shape']) for p in self.pads]
  self.inner={(j,int(l)):area(p)for j,y in enumerate(self.pads) for l,p in y.get('per_layer',{}).items()}
  self.bc={x[0]:x for x in self.geom['component']}
  self.bom={x['reference']:x for x in bom if x['board']==k}
  self.zones=defaultdict(list)
  for n,l,parts in self.geom['zones']:
   if parts:self.zones[n,l].append(area(parts))
  self.electrodes=defaultdict(list)
  for j,p in enumerate(self.pads):
   self.padidx[dots(p)]=j;self.pnet[p['net']].append(j)
   if not self.bc[p['ref']][2]:self.electrodes[p['net']].append(j)
  for j,p in enumerate(self.vias):self.vnet[p['net']].append(j)
  for j,p in enumerate(self.tracks):self.tnet[p[0]].append(j)
  self.plane={};self.holes=[]
  for j,p in enumerate(self.pads):
   if not p['hole']:continue
   self.holes.append((p['net'],'NPTH' if p['kind']==3 else 'PTH_PIN',dots(p),1,self.L,p['hole']))
  for j,p in enumerate(self.vias):
   self.holes.append((p['net'],p['kind'],'V'+str(j),*p['span'],[*p['xy'],*p['xy'],p['drill']]))
 def save(self,folder,file,items,keys=None):
  save(folder/(self.k+'_'+file+'.csv'),items,keys)
 def plane_net(self,n,l):
  if (n,l) not in self.plane:
   self.plane[n,l]=sh.union_all(self.zones[n,l])
  return self.plane[n,l]
 def shapes(self,n,l,with_zones=True):
  ps=[(self.inner.get((i,l),self.ps[i]),'pad',dots(self.pads[i])) for i in self.pnet.get(n,[]) if l in self.pads[i]['layers']]
  ts=[(LineString([a[3:5],a[5:7]]).buffer(a[2]/2,quad_segs=8),'track','T'+str(i))for i in self.tnet.get(n,[]) for a in [self.tracks[i]]if a[1]==l]
  vs=[(Point(v['xy']).buffer(v['diam']/2,quad_segs=16),'via','V'+str(i)) for i in self.vnet.get(n,[]) for v in [self.vias[i]] if l in v['lands']]
  zs=[(z,'zone','Z'+str(i))for i,z in enumerate(self.zones.get((n,l),[]))] if with_zones else []
  return ps+ts+vs+zs
 def netshape(self,n,l,subtract=False):
  shapes=self.shapes(n,l)
  if not shapes:return Polygon()
  part=sh.union_all([x[0] for x in shapes])
  if subtract:
   holes=[stroke(h)for net,kind,_,a,b,h in self.holes if net==n and a<=l<=b and kind!='laser']
   if holes:part=part.difference(sh.union_all(holes))
  return part
 def via(self,p):return math.fabs(self.depth[p['span'][1]-1]-self.depth[p['span'][0]-1])
