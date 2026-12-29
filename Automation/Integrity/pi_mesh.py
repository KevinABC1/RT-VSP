"""Thin-copper triangular FE DC model, small-signal linear comparison only. Coordinates in mm.
Each selected electrode is equipotential. One node per physical via contact at a metal layer;
only flashed lands make contact to a sheet. Through/barrel resistance between consecutive contacts.
"""
from ci_geo import *
import triangle
from scipy import sparse as sp
from scipy.sparse.linalg import splu
from scipy.sparse.csgraph import connected_components
from dataclasses import dataclass
PI=reports/'PI'
def terminals(g,n,ref):
 pattern=re.compile(ref)
 return [dots(g.pads[j])for j in g.electrodes[n] if pattern.fullmatch(dots(g.pads[j]))]
def splitload(g,n,spec):
 out={}
 for ref,amps in spec.items():
  pins=terminals(g,n,ref)
  if not pins:raise KeyError((g.k,n,ref))
  for t in pins:
   assert t not in out
   out[t]=amps/len(pins)
 return out
def mesh(poly,contact,pitch):
 # Constrained triangulation of polygons with interior voids. No links between disjoint copper islands.
 precision=.00005
 poly=sh.set_precision(poly,precision)
 poly=sh.set_precision(poly.simplify(min(.0015,pitch*.012),preserve_topology=True),0.)
 p0=poly.area
 assert poly.is_valid and not poly.is_empty
 arcs=sh.get_rings(sh.get_parts(poly));coord,ix=sh.get_coordinates(arcs,return_index=True)
 edge=np.flatnonzero(ix[:-1]==ix[1:])
 holes=[Polygon(r).representative_point().coords[0] for o in sh.get_parts(poly)for r in o.interiors]
 sh.prepare(poly);interior=poly.buffer(-.00007)
 sh.prepare(interior)
 inserts=[];cs=[]
 for name,reg in contact.items():
  if reg.is_empty:continue
  x,y=reg.representative_point().coords[0];cs.append((x,y))
  outer=sh.get_coordinates(reg)
  # Compact electrode footprints, including boundary samples as mesh constraints.
  if len(outer)>0:inserts.extend(outer[:-1:max(1,len(outer)//14)])
 inner=[]
 for part in sh.get_parts(poly):
  if part.area<pitch**2*.25:continue
  x,y,X,Y=part.bounds
  dx=pitch;u=np.arange(x+.36*dx,X,dx);v=np.arange(y+.415*dx,Y,.866*dx)
  if not u.size or not v.size:continue
  xx,yy=np.meshgrid(u,v);xx[1::2]+=.5*dx
  sh.prepare(part);inside=sh.contains_xy(part,xx,yy)
  inner.extend(np.column_stack((xx[inside],yy[inside])))
  if part.area>.005:
   ss=sh.get_coordinates(sh.segmentize(part,max(pitch*1.2,.08)))
   # Avoid near-coincident boundary pairs: use offset samples only when safely inside.
   if len(ss)>0 and len(ss)>part.length/(.90*pitch):
    inner.extend(ss)
 include=np.asarray(inserts+cs+inner,dtype=float).reshape(-1,2)
 coordinate=np.round(coord,7)
 if len(include):
  include=np.round(include,6)
  include=include[sh.contains_xy(interior,*include.T)]
 pp,invidx=np.unique(np.vstack((coordinate,include)),axis=0,return_inverse=True)
 segs=np.column_stack([invidx[edge],invidx[edge+1]])
 segs=segs[segs[:,0]!=segs[:,1]]
 obj=dict(vertices=pp,segments=segs.astype(np.int32))
 if holes:obj['holes']=np.array(holes)
 ans=triangle.triangulate(obj,'pQz')
 pts=ans['vertices'];tri=ans['triangles']
 centers=pts[tri].mean(axis=1);tri=tri[sh.contains_xy(poly,*centers.T)]
 v=pts[tri];a,b,c=v.transpose(1,0,2)
 x=b-a;y=c-a;t=(x[:,0]*y[:,1]-x[:,1]*y[:,0])/2.
 good=t>1.e-12;tri=tri[good];v=v[good];t=t[good]
 assert abs(t.sum()-p0)<1e-6+1e-7*p0,(p0,t.sum())
 # Local stiffness = t_cu/rho * area * gradients. In-plane isotropy assumed.
 diff=np.roll(v,2,axis=1)-np.roll(v,1,axis=1)
 grad=diff[:,:,::-1]*np.array([1.,-1.])/(2*t[:,None,None])
 weights=t[:,None,None]*(grad @ grad.transpose((0,2,1)))
 return pts,tri,weights,p0
class Model:
 def __init__(self,temp=80.,wall=.018):
  self.temp,self.wall=temp,wall
  self.rho=1.7241e-5*(1+.00393*(temp-20))
  self.next=0;self.names={};self.parts=[];self.links=[];self.sheets=[];self.nodes=[]
 def node(self,tag):
  if tag not in self.names:self.names[tag]=self.next;self.next+=1
  return self.names[tag]
 def resist(self,a,b,r,desc):
  i,j=self.node(a),self.node(b)
  if i==j:return
  self.links.append((i,j,1/r,desc))
 def build(self,g,n,term,pitch):
  prefix=g.k+'.'
  contacts=defaultdict(dict)
  for p in term:
   j=g.padidx[p];u=g.pads[j]
   assert n==u['net'] and u['layers'],(n,p,u)
   for l in u['layers']:
    if u['kind']!=0:
     c=g.inner.get((j,l),g.ps[j])
     # The electrode is central and does not command perimeter copper beyond the solder land.
     contacts[l][prefix+p]=sh.affinity.scale(c,.82,.82)
  for j in g.pnet[n]:
   u=g.pads[j]
   if u['kind']!=0:continue
   p=dots(u);v=u['hole'];rt=v[-1]/2
   for l in u['layers']:contacts[l][prefix+p+'#'+str(l)]=stroke(v)
   for l,h in zip(u['layers'],u['layers'][1:]):
    dh=g.depth[h-1]-g.depth[l-1];area1=math.pi*(2*rt-self.wall)*self.wall
    self.resist(prefix+p+'#'+str(l),prefix+p+'#'+str(h),dh*self.rho/area1,('pin',g.k,n,p,l,h,*u['xy']))
  for j in g.vnet[n]:
   u=g.vias[j];x,y=u['xy'];d=u['drill'];area1=math.pi*((d-self.wall)*self.wall if u['kind']!='laser'else d*d/4)
   def label(l):return prefix+f'@{x},{y}/{l}'
   for l in u['lands']:
    key=label(l);reg=Point(x,y).buffer(d/2,quad_segs=8)
    if key not in contacts[l] or contacts[l][key].area<reg.area:contacts[l][key]=reg
   # Plated segment can cross non-flashed layers. Joining all arbitrary planes would create false shorts.
   for a,b in zip(u['lands'],u['lands'][1:]):
    self.resist(label(a),label(b),self.rho*(g.depth[b-1]-g.depth[a-1])/area1,('via',g.k,n,'V'+str(j),a,b,x,y))
  for l in range(1,g.L+1):
   poly=g.netshape(n,l)
   if poly.is_empty or len(contacts[l])<2:continue
   points,T,data,area0=mesh(poly,contacts[l],pitch)
   data*=g.cu[l-1]/self.rho
   mapping=np.full(len(points),-1,dtype=np.int64)
   locs=sh.points(points);sel=STRtree(locs)
   for key,electrode in contacts[l].items():
    ids=sel.query(electrode.buffer(.00001),predicate='intersects')
    if not len(ids):raise ValueError((g.k,n,l,key,'no mesh contact'))
    j=self.node(key)
    # When a pad contains a via, bond them by a finite, small contact rather than disconnecting the barrel.
    occupied=np.unique(mapping[ids]);take=ids[mapping[ids]==-1]
    for other in occupied:
     if other>=0 and other!=j:
      if not hasattr(self,'paired'):self.paired=set()
      symbol=(min(other,j),max(other,j))
      if symbol not in self.paired:self.links.append((j,int(other),1.e6,('bond',g.k,n,key,l,l,0,0)));self.paired.add(symbol)
    mapping[take]=j
   ok=mapping==-1;num=int(ok.sum())
   mapping[ok]=np.arange(self.next,self.next+num);self.next+=num
   tri=mapping[T]
   self.parts.append((np.repeat(tri,3,axis=1).ravel(),np.tile(tri,(1,3)).ravel(),data.ravel()))
   self.sheets.append((g.k,n,l,len(points),len(T),float(area0)))
   self.nodes.append((g.k,n,l,points,mapping))
  for p in term:
   u=g.pads[g.padidx[p]]
   if u['kind']==0:
    self.names[prefix+p]=self.names[prefix+p+'#1']
  return self
 def solve(self,sources,currents):
  assert not set(sources)&set(currents)
  src=np.array([self.names[x]for x in sources],dtype=int)
  ids=np.array([self.names[x]for x in currents],dtype=int)
  N=self.next
  i=np.array([a[0]for a in self.links],int);j=np.array([a[1]for a in self.links],int);w=np.array([a[2]for a in self.links])
  self.parts.append((np.r_[i,i,j,j],np.r_[i,j,i,j],np.r_[w,-w,-w,w]))
  a,b,g=(np.concatenate(s)for s in zip(*self.parts));self.parts=[]
  A=sp.coo_matrix((g,(a,b)),shape=(N,N)).tocsr();A.sum_duplicates();A.eliminate_zeros()
  del a,b,g
  _,component=connected_components(A,directed=False)
  main=np.isin(component,component[src])
  assert main[ids].all(),('mesh open',[(n,self.names[n])for n in currents if not main[self.names[n]]][:5])
  free=main.copy();free[src]=False
  V=np.zeros(N);rhs=np.zeros(N)
  np.add.at(rhs,ids,list(currents.values()))
  opt=A[free,:][:,free].tocsc()
  lu=splu(opt,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=.001)
  V[free]=lu.solve(rhs[free])
  imbalance=A@V-rhs
  loss=np.dot(V,rhs)
  err=float(max(abs(imbalance[free])))
  assert err<2e-5 and abs(imbalance[src].sum()+rhs.sum())<2.e-5,(err,imbalance[src].sum(),rhs.sum())
  self.volts=V;self.imb=imbalance;self.matrix=A
  amps=(V[i]-V[j])*w
  self.result=dict(load_A=round(float(rhs.sum()),6),nodes=N,triangles=sum(s[4]for s in self.sheets),sheets=len(self.sheets),copper_mm2=round(sum(s[5]for s in self.sheets),4),max_load_drop_mV=round(float(max(V[ids])*1000),5),mean_weighted_mV=round(float(loss/rhs.sum()*1000),5),loss_mW=round(float(loss)*1000,6),max_via_A=round(float(max([abs(a)for a,e in zip(amps,self.links)if e[3][0]=='via']or[0.])),6),residual_A=err,unpowered_islands_nodes=int((~main).sum()))
  self.loads=[dict(pin=a,A=round(v,7),mV=round(float(V[self.names[a]])*1000,6))for a,v in currents.items()]
  self.feeds=[dict(pin=a,A=round(-float(imbalance[self.names[a]]),6))for a in sources]
  self.viares=[dict(kind=t[0],board=t[1],rail=t[2],ID=t[3],span=f'{t[4]}-{t[5]}',x=t[6],y=t[7],A=round(float(d),7),R_mOhm=round(1000/r,7))for d,(_,_,r,t)in zip(amps,self.links) if t[0]!='bond']
  return self.result
def simple(g,n,source,dst,pitch=.175,tmp=80):
 pins=terminals(g,n,source)
 assert pins,(n,source)
 loads=splitload(g,n,dst);z=Model(tmp)
 z.build(g,n,sorted(set(pins)|set(loads)),pitch)
 z.solve([g.k+'.'+x for x in pins],{g.k+'.'+x:y for x,y in loads.items()})
 return z
if __name__=='__main__':
 k,net,source,target,amps,pitch=sys.argv[1:]
 t=Geo(k);m=simple(t,net,source,{target:float(amps)},float(pitch))
 print(k,net,m.result)
