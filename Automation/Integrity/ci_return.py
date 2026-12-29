"""Screen ground reference, return switching and nearby signal copper, from native fills."""
from ci_fields import *
from scipy.spatial import cKDTree
def stitch(g):
 loc=defaultdict(list)
 for j in g.vnet['GND']:
  p=g.vias[j];loc[tuple(p['xy'])].append(p)
 out=defaultdict(list)
 for xy,vs in loc.items():
  sets=[]
  for v in sorted(vs,key=lambda x:x['span']):
   a=set(v['lands'])
   if sets and a&sets[-1]:sets[-1]|=a
   else:sets.append(a)
  for l in sets:
   for a,b in combinations(sorted(l),2):out[a,b].append(xy)
 return {k:(cKDTree(v),v)for k,v in out.items()}
def one(k):
 g=Geo(k);q0=rd(si/'walks.json')
 assert g.sha==q0['sha256'][k]
 rows0={r['signal']:r for r in rows(si/'paths.csv')}
 names=q0['signals'];ref=REF[k];ground={}
 for l in set(ref.values()):
  # Actual flashed lands and poured GND, with mechanical holes subtracted.
  m=g.netshape('GND',l,True);sh.prepare(m);ground[l]=m
 lines=[];dest=[];vias=[];diagnostic=[];tiers=stitch(g);unref=[];touched=set()
 def space(protocol):
  return {'MIPI':3,'PCIe2':4,'PCIe3':5,'HDMI_RX':5,'HDMI_TX':7,'USB3':4,'SATA':4,'LPDDR4X':2,'eMMC':2,'SDMMC':2,'RGMII':2}.get(protocol,0)
 for name,legs in names.items():
  r=rows0[name];other=r['peer']
  power=[u for u in legs if u['board']==k]
  if not power:continue
  netset={a['net']for a in power}
  peers={a['net']for a in names[other]if a['board']==k}if other else set()
  launches=[]
  for u in power:
   n=u['net'];sites=defaultdict(list)
   for p in g.pnet[n]:launches.append(g.pads[p]['xy'])
   for i,a,b,x,y in u['via']:
    sites[x,y].append((i,a,b));launches.append((x,y))
   for (x,y),group in sites.items():
    edges=Counter(a for _,s,e in group for a in [s,e])
    levels=sorted(l for l,deg in edges.items() if deg%2)
    if len(levels)!=2:levels=sorted(edges)
    lo,hi=levels[0],levels[-1];v1,v2=ref.get(lo),ref.get(hi)
    d=pos=None;choice=None
    if v1==v2 and v1!=None:choice='same_reference'
    elif v1==None or v2==None:choice='reference_uncertain'
    else:
     key=tuple(sorted((v1,v2)))
     if key in tiers:
      tree,pts=tiers[key];d0,j=tree.query([x,y]);d=round(float(d0),6);pos=ptlabel(pts[j]);choice='nearest_ground_span'
     else:choice='no_ground_span'
    stub=0.
    for j,s,e in group:
     a,b=g.vias[j]['span']
     stub=max(stub,g.depth[min(s,e)-1]-g.depth[a-1],g.depth[b-1]-g.depth[max(s,e)-1])
    vias.append(dict(signal=name,net=n,protocol=r['protocol'],x=x,y=y,route_layers=f'{lo}-{hi}',GND_refs=f'{v1}-{v2}',sections=len(group),nearest_ground=pos,via_pitch_mm=d,condition=choice,gt_30mil=(d>.762 if d is not None else None),unused_barrel_mm=round(stub,6)))
  launch=cKDTree(launches)
  for u in power:
   n=u['net']
   for l,i,length,a,b,w in u['traces']:
    if length<.00001:continue
    touched.add(i)
    dest.append((name,r['protocol'],n,netset|peers,l,i,a,b,w,length,launch,space(r['protocol'])))
 for l in range(1,g.L+1):
  sub=[r for r in dest if r[4]==l]
  if not sub:continue
  assert l in ref
  # Sample actual track center every 0.05 mm or finer. Unsupported intervals are measured, not erased.
  size=np.array([max(1,math.ceil(t[9]/.05))for t in sub],int);idx=np.repeat(np.arange(len(sub)),size)
  starts=np.r_[0,np.cumsum(size)[:-1]]
  fr=((np.arange(len(idx))-starts[idx]+.5)/size[idx])[:,None]
  v0=np.asarray([q[6]for q in sub])[idx];v1=np.asarray([q[7]for q in sub])[idx]
  xy=v0+(v1-v0)*fr
  m=ground[ref[l]];normal=sh.contains_xy(m,*xy.T)
  # Signal-only inter-trace distance on this layer, excluding same path and intentional differential companion.
  select=[(j,v)for j,v in enumerate(g.tracks)if v[1]==l and not re.match(r'GND$|VCC|VDD|VDDA|BASE_|AVDD|^[0-9]V[0-9]|.*_GND$',v[0])]
  u0=[LineString([p[3:5],p[5:7]])for _,p in select];width=np.array([t[2]for _,t in select])
  near=np.full(len(idx),1000.);whom=np.full(len(idx),-1,int)
  if len(u0):
   pts=sh.points(xy);tr=STRtree(u0)
   ds=np.asarray([t[8]*(t[11]+.5) for t in sub])[idx]+width.max()/2
   for i0 in range(0,len(idx),16000):
    ii,jj=tr.query(pts[i0:i0+16000],predicate='dwithin',distance=ds[i0:i0+16000]);ii+=i0
    good=np.fromiter((select[j][1][0] not in sub[idx[i]][3] for i,j in zip(ii,jj)),dtype=bool,count=len(ii))
    i,j=ii[good],jj[good]
    if not len(i):continue
    distance=sh.distance(pts[i],np.array(u0,dtype=object)[j])-.5*(width[j]+np.asarray([t[8]for t in sub])[idx[i]])
    which=np.lexsort((distance,i));unique=which[np.r_[True,np.diff(i[which])!=0]]
    near[i[unique]]=distance[unique];whom[i[unique]]=j[unique]
  for j,(name,protocol,n,exclude,_,i,a,b,w,length,launch,factor)in enumerate(sub):
   ids=slice(starts[j],starts[j]+size[j]);dx=length/size[j]
   loc=xy[ids];bad=~normal[ids];outside=launch.query(loc)[0]>.45
   under=bad&outside
   if factor:mask=(near[ids]<factor*w-.00001)&outside
   else:mask=np.full(len(loc),False)
   nbad=int(under.sum());nnear=int(mask.sum())
   lines.append([name,protocol,n,length,dx*bad.sum(),dx*nbad,dx*nnear,factor])
   if nbad or nnear:
    pos=int(np.argmin(near[ids]+np.where(mask,0,5000))) if nnear else int(np.flatnonzero(under)[0])
    other=select[whom[ids][pos]][1][0] if nnear else ''
    diagnostic.append(dict(signal=name,net=n,layer=l,track=i,ref_layer=ref[l],width_mm=w,trace_mm=round(length,6),gnd_gap_mm=round(dx*nbad,6),near_len_mm=round(dx*nnear,6),target_W=factor,nearest_net=other,shortest_sampled_gap_mm=round(float(near[ids][pos]),6)if nnear else None,x=round(float(loc[pos][0]),5),y=round(float(loc[pos][1]),5)))
 out=[]
 for name in sorted({t[0] for t in lines}):
  q1=[r for r in lines if r[0]==name];d,h,u,z=np.array([x[3:7]for x in q1]).sum(axis=0)
  ret=[v['via_pitch_mm'] for v in vias if v['signal']==name and v['via_pitch_mm']!=None]
  out.append(dict(signal=name,protocol=q1[0][1],trace_mm=round(d,6),unreferenced_raw_mm=round(h,5),unreferenced_ex_launch_mm=round(u,5),unreferenced_ex_launch_pct=round(100*u/d,3),spacing_target_W=q1[0][7],near_signal_mm=round(z,5)if q1[0][7]else None,reference_changes=len(ret),ground_span_max_mm=max(ret)if ret else None,spans_gt_30mil=sum(a>.762 for a in ret)))
 g.save(g.s,'reference',out);g.save(g.s,'reference_flags',diagnostic);g.save(g.s,'return_vias',vias)
 print(k,len(out),len(touched),len(vias),'sections','gap>1mm',Counter(r['protocol']for r in out if r['unreferenced_ex_launch_mm']>1.),'max',[(r['signal'],r['unreferenced_ex_launch_mm']) for r in sorted(out,key=lambda x:-x['unreferenced_ex_launch_mm'])[:4]])
if __name__=='__main__':
 for k in sys.argv[1:] or 'CB':one(k)
