"""Local design-for-manufacture checks on KiCad 10 data, with reference to JLC HDI guidance.
Vendor decision bands are screening references only. No client or factory approval implied.
"""
from ci_geo import *
from shapely.ops import nearest_points
def hole_rules(g):
 bores=[];vertical=[];candidates=[];stacked=Counter();near=[];edge=[];rings=[]
 for net,t,i,l,h,a in g.holes:
  x,y,X,Y,d=a
  bores.append(Point(x,y) if (x,y)==(X,Y) else LineString([(x,y),(X,Y)]))
  slot_len=math.hypot(X-x,Y-y)+d
  # Plated slot and drill locations are defined independently of pad anchors.
  if t in ('PTH_PIN','NPTH') and slot_len>d+1e-5:
   candidates.append(dict(id=i,width_mm=d,length_mm=round(slot_len,6),plated=t=='PTH_PIN',fail=d<(.35 if t=='PTH_PIN'else 1)-1.e-6 or t=='PTH_PIN'and slot_len<.7-1.e-6))
  edge.append(bores[-1].distance(g.outline.boundary)-d/2)
  if t in ('PTH_PIN','NPTH'):continue
  v=g.vias[int(i[1:])]
  thick=g.st['dielectrics'][l-1][1] if t=='laser' else 1.6 if t=='PTH' else g.depth[h-1]-g.depth[l-1]+.5*(g.cu[h-1]+g.cu[l-1])
  limit=1 if t=='laser' else 16
  ar=thick/d;ring=(v['diam']-d)/2
  vertical.append(dict(id=i,net=net,xy=ptlabel([x,y]),kind=t,span=f'{l}-{h}',drill_mm=d,diameter=v['diam'],annulus_mm=round(ring,5),filled=v['fill'][0],capped=v['fill'][1],thickness_mm=round(thick,5),aspect=round(ar,6),ratio_limit=limit,passes_ratio=ar<=limit+1.e-7,annulus_min_ok=ring>=(.075 if t!='PTH'else .05)-1.e-7,annulus_lt_preferred=ring<.075-1e-7,at_limit=ar>.95*limit,laser_diameter_ok=(t!='laser'or .075<=d<=.125),xy_group=f'{x:.6f}/{y:.6f}'))
 for i,p in enumerate(g.pads):
  if p['kind']!=0:continue
  bore=stroke(p['hole']);lands=[g.inner.get((i,l),g.ps[i]) for l in p['layers']];ring=min(o.boundary.distance(bore)for o in lands)
  rings.append(dict(pin=dots(p),net=p['net'],xy=ptlabel(p['xy']),minimum_ring_mm=round(ring,5),inside=all(o.covers(bore)for o in lands),below_150um=ring<.149-1.e-6,below_200um=ring<.199-1.e-6,below_7mil=ring<.1778-1.e-6))
 # Pair search by physical bore, limit to intersecting depth ranges. Adjacent stages counted separately.
 radii=np.array([h[-1][-1]/2 for h in g.holes])
 lim=.48
 i1,j1=STRtree(bores).query(bores,predicate='dwithin',distance=radii+lim+radii.max())
 good=i1<j1;i1,j1=i1[good],j1[good];a=np.asarray(bores,dtype=object)
 ds=sh.distance(a[i1],a[j1])-radii[i1]-radii[j1]
 for i,j,d in zip(i1[ds<lim],j1[ds<lim],ds[ds<lim]):
  n,t,r,l,h,u=g.holes[i];m,s,q0,o,z,b=g.holes[j]
  if max(l,o)>min(h,z):continue
  align=(u[:2]==b[:2] and (o==h or l==z) and n==m)
  if align:
   stacked[t+'+'+s]+=1;continue
  pins={'PTH_PIN','NPTH'}
  if {s,t}<=pins:kind='pin_pin';th=.45
  elif s in pins or t in pins:kind='pin_via';th=.2
  elif n!=m:kind='different_net_via';th=.24
  else:kind='same_net_via';th=.2 if s==t=='PTH'else .127
  if d>=.451:continue
  near.append(dict(item1=r,item2=q0,n1=n,n2=m,xy1=ptlabel(u[:2]),xy2=ptlabel(b[:2]),stage1=f'{l}-{h}',stage2=f'{o}-{z}',kind=kind,net_equal=n==m,edge_mm=round(float(d),6),limit_mm=th,below=d<th-1.e-6,slot1=u[:2]!=u[2:4],slot2=b[:2]!=b[2:4]))
 near.sort(key=lambda r:r['edge_mm'])
 g.save(g.d,'hole_neighbors',near);g.save(g.d,'hole_profile',vertical)
 if candidates:g.save(g.d,'slots',candidates)
 if rings:g.save(g.d,'pin_annulus',rings)
 pos=Counter(z['xy_group'] for z in vertical)
 return dict(via_sections=len(vertical),drill_positions=len(pos),stacked_positions=sum(t>1 for t in pos.values()),deepest_stack=max(pos.values()),shared_interfaces=dict(stacked),
  spans=Counter(z['span']for z in vertical),over_aspect_limit=sum(not z['passes_ratio'] for z in vertical),laser_close_to_limit=Counter(z['span']for z in vertical if z['at_limit']),max_ar_by_type={t:max(z['aspect']for z in vertical if z['kind']==t)for t in set(z['kind']for z in vertical)},
  ring_low=sum(not z['annulus_min_ok'] for z in vertical),laser_size_low_or_high=sum(not z['laser_diameter_ok'] for z in vertical),via_ring_lt_75um=sum(z['annulus_lt_preferred'] for z in vertical),
  cap_or_fill_absent=sum(not(z['capped'] and z['filled'])for z in vertical),hole_to_outline=round(min(edge),6),
  pin_slots=len(candidates),slot_fail=sum(z['fail'] for z in candidates),pin_ring_min=min([z['minimum_ring_mm']for z in rings] or [None]),pin_ring_lt150=sum(z['below_150um']or not z['inside'] for z in rings),
  pin_ring_lt200=sum(z['below_200um']for z in rings),pin_ring_lt7mil=sum(z['below_7mil']for z in rings),pair_min={t:min(r['edge_mm']for r in near if r['kind']==t)for t in set(r['kind'] for r in near)},below_edge_limit=dict(Counter(r['kind']for r in near if r['below'])))
def via_in_pad(g):
 records=[]
 for face,l in [('F',1),('B',g.L)]:
  pads=[(i,p)for i,p in enumerate(g.pads)if l in p['layers'] and p['kind']==1]
  vias=[(j,t)for j,t in enumerate(g.vias)if l in t['span']]
  for i,j in pairquery([g.ps[j] for j,_ in pads],[Point(u['xy'])for _,u in vias],.3):
   a,p=pads[i];b,t=vias[j];shape=g.ps[a];vloc=Point(t['xy'])
   loc=shape.distance(vloc);edge=loc-t['drill']/2
   if edge>=.075-1e-6:continue
   records.append(dict(face=face,net=p['net'],ref=p['ref'],pin=p['pin'],via='V'+str(b),type=t['kind'],xy=ptlabel(t['xy']),land_dia=t['diam'],drill=t['drill'],same_net=p['net']==t['net'],under_pad=shape.covers(vloc),bore_hits_pad=edge<-1.e-6,distance_mm=round(edge,6),filled=t['fill'][0],capped=t['fill'][1]))
 g.save(g.d,'via_pad',records)
 actual=[r for r in records if r['bore_hits_pad']]
 return dict(bore_pad_pairs=len(actual),unique_bore_hits=len(set(r['via']for r in actual)),pad_centres_over_via=sum(r['under_pad']for r in actual),by_type=dict(Counter(r['type']for r in actual)),by_ref=dict(Counter(r['ref']for r in actual)),other_net=sum(not r['same_net']for r in actual),missing_treatment=sum(not(r['filled']and r['capped'])for r in actual))
def copper(g):
 bucket=[];detail=[];ties={frozenset(v['net']for v in g.pads if v['ref']==r)for r in g.geom['ties']}
 allnets=sorted(set(g.pnet)|set(g.tnet)|set(g.vnet)|set(t for t,_ in g.zones))
 # Independent screening thresholds in mil. No manufacturer software is invoked.
 for l,ly in enumerate(g.layers,1):
  z=[(shape,n,kind,uid) for n in allnets for shape,kind,uid in g.shapes(n,l)]
  sim=[x[0] for x in z]
  # zones are typically the largest objects. Query with prepared distance.
  aa=np.array(sim,dtype=object);names=np.asarray([x[1]for x in z],dtype=object)
  eb=g.outline.boundary;sh.prepare(eb)
  gaps=sh.distance(eb,aa)
  miss=int(np.count_nonzero(~sh.covers(g.outline,aa)))
  j0=int(gaps.argmin());width=min([t[2]for t in g.tracks if t[1]==l]or[None])
  # Split zones to the outside of the spatial index for near-neighbour searches.
  zs=[i for i,x in enumerate(z) if x[2]=='zone'];other=[i for i,x in enumerate(z) if x[2]!='zone']
  remaining=np.asarray(other);tree=STRtree(aa[other])
  i,j=tree.query(aa,predicate='dwithin',distance=.15001);j=remaining[j]
  good=((i<j)|np.isin(i,zs))&(names[i]!=names[j])
  i,j=i[good],j[good]
  if zs:
   extra=[(e,r)for e,r in combinations(zs,2) if z[e][1]!=z[r][1]]
   if extra:
    a,b=zip(*extra);i=np.r_[i,np.array(a)];j=np.r_[j,np.array(b)]
  dg=sh.distance(aa[i],aa[j])
  pairs=[];mins={};bad=Counter();cnt=Counter();col=[];ntie=0
  for h in np.where(dg<=.15+1e-6)[0]:
   m,n=int(i[h]),int(j[h]);d=float(dg[h])
   s1,n1,ty1,x1=z[m];s2,n2,ty2,x2=z[n]
   if frozenset([n1,n2]) in ties and d<.001 and x1.split('.')[0]==x2.split('.')[0] and x1.split('.')[0] in g.geom['ties']:
    ntie+=1;continue
   kind='_'.join(sorted((ty1,ty2)));mins[kind]=min(mins.get(kind,999),round(d,6));cnt[kind]+=1
   lookup={'track_track':'line2line','pad_pad':'pad2pad','pad_track':'pad2line','track_zone':'line2poly','pad_zone':'pad2poly','pad_via':'via2pad'}.get(kind)
   cut=(3 if lookup in ('line2line','pad2line') else 4)*.0254 if lookup else None
   threshold=.0762
   if kind=='pad_track':threshold=.09 if re.match('^U(8|9|10|11)\\.',x1 if ty1=='pad'else x2) and g.k=='C' else .10
   if d<threshold-.00001:bad[kind]+=1
   if d<threshold-.00001 or (cut and d<cut-.00001):
    loc=nearest_points(s1,s2)[0]
    detail.append(dict(layer=l,kind=kind,obj1=x1,obj2=x2,n1=n1,n2=n2,x=round(loc.x,6),y=round(loc.y,6),gap_mm=round(d,6),HDI_screen=threshold,client_first_mm=cut,below_HDI_screen=d<threshold-.00001,below_first=bool(cut and d<cut-.00001)))
   if d<.0762-1.e-5:col.append((n1,n2,d))
  obj=dict(layer=l,copper=ly,thickness=g.cu[l-1],trace_min_mm=width,gap_min_mm=min(mins.values())if mins else None,edge_min_mm=round(float(gaps.min()),6),edge_net=z[j0][1],edge_obj=z[j0][3],outside=miss,close_pairs=sum(cnt.values()),under_3mil=len(col),pad_trace_low=bad['pad_track'],ties=ntie,minimum_by_type=mins)
  bucket.append(obj)
 g.save(g.d,'copper_clearance',bucket);g.save(g.d,'copper_screen',detail,['layer','kind','obj1','obj2','n1','n2','x','y','gap_mm','HDI_screen','client_first_mm','below_HDI_screen','below_first'])
 return dict(layers=bucket,lt_3mil=sum(a['under_3mil']for a in bucket),below_screen=sum(i['below_HDI_screen']for i in detail),below_first=Counter(i['kind']for i in detail if i['below_first']),edge_min_mm=min(a['edge_min_mm']for a in bucket),min_gap_mm=min(a['gap_min_mm'] for a in bucket if a['gap_min_mm']!=None))
def check(k):
 g=Geo(k);z=hole_rules(g);p=via_in_pad(g)
 print(k,'drills',z['below_edge_limit'],z['pair_min'],'SMD bore contacts',p['unique_bore_hits'],'annulus',z['pin_ring_min'])
 data=dict(sha256=g.sha,holes=z,overlap=p,screening='3/4 mil advisory and project HDI limits',client_executed_by_script=False)
 wr(g.d/(k+'_local.json'),data)
 r=copper(g);data['copper']=r
 print(k,'gap',r['min_gap_mm'],'edge',r['edge_min_mm'],'3mil',r['lt_3mil'],r['below_screen'],r['below_first'])
 wr(g.d/(k+'_local.json'),data)
if __name__=='__main__':
 for k in sys.argv[1:] or 'BC':check(k)
