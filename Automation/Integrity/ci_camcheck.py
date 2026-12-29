"""Cross-check exported RS-274X and Excellon data with KiCad shapes."""
from ci_geo import *
import warnings,zipfile
import gerbonara as gr
from scipy.optimize import linear_sum_assignment
def xy(x,y):return round(x-100.,6),round(-y-55.,6)
def gtype(x):return type(x).__name__
def paths(a,b,d):return (*min(a,b),*max(a,b),round(d,6))
def geom(o):
 kind=gtype(o)
 if kind=='Circle':return Point(xy(o.x,o.y)).buffer(o.r,quad_segs=28)
 if kind=='Line':return stroke([*xy(o.x1,o.y1),*xy(o.x2,o.y2),o.width])
 if kind=='Arc':
  t0=math.atan2(o.y1-o.cy,o.x1-o.cx);t1=math.atan2(o.y2-o.cy,o.x2-o.cx)
  r=math.dist((o.x1,o.y1),(o.cx,o.cy))
  da=-((t0-t1)%(2*math.pi)) if o.clockwise else ((t1-t0)%(2*math.pi))
  if abs(da)<1e-7:da=2*math.pi
  return LineString([xy(o.cx+r*math.cos(t),o.cy+r*math.sin(t))for t in np.linspace(t0,t0+da,1+max(12,int(abs(da)*20)))]).buffer(o.width/2)
 a=o.to_arc_poly()
 if any(a.arc_centers):a=a.approximate_arcs(.0008)
 p=Polygon([xy(*pt) for pt in a.outline])
 return p if p.is_valid else p.buffer(0)
def real(ob):
 return sh.union_all([geom(o)for o in ob.to_primitives()])
def layer_match(g,layer,file):
 pads=Counter(tuple(p['centers'][str(layer)])for p in g.pads if layer in p['layers'])
 vias=Counter(tuple(p['xy'])for p in g.vias if layer in p['lands'])
 objects=file.objects
 flashes=Counter(xy(c.x,c.y) for c in objects if gtype(c)=='Flash')
 lines=Counter(paths(xy(c.x1,c.y1),xy(c.x2,c.y2),c.aperture.diameter)for c in objects if gtype(c)=='Line')
 wanted=Counter(paths(tuple(a[3:5]),tuple(a[5:7]),a[2])for a in g.tracks if a[1]==layer)
 regions=[a for a in objects if gtype(a)=='Region']
 report=dict(layer=layer,tracks=sum(wanted.values()),missing_segments=sum((wanted-lines).values()),surplus_segments=sum((lines-wanted).values()),flash_count=sum(flashes.values()),missing_pad_via_flashes=sum((pads+vias-flashes).values()),extra_flashes=sum((flashes-pads-vias).values()),regions=len(regions))
 diff=[]
 for mode,count in [('missing_flash',pads+vias-flashes),('extra_flash',flashes-pads-vias),('missing_track',wanted-lines),('extra_track',lines-wanted)]:
  for a,n in count.items():diff.append(dict(layer=layer,reason=mode,tuple_mm=' '.join(map(str,a)),count=n))
 centers=defaultdict(list)
 for j,p in enumerate(g.pads):
  if layer in p['layers']:centers[tuple(p['centers'][str(layer)])].append((g.inner.get((j,layer),g.ps[j]).bounds,dots(p)))
 for j,t in enumerate(g.vias):
  if layer not in t['lands']:continue
  x,y=t['xy'];r=t['diam']/2
  centers[x,y].append(((x-r,y-r,x+r,y+r),'V'+str(j)))
 errors=[]
 for flash in (c for c in objects if gtype(c)=='Flash'):
  pos=xy(flash.x,flash.y)
  if not centers[pos]:continue
  bd=real(flash).bounds
  opt=min((max(abs(l-r) for l,r in zip(u,bd)),idx,ref)for idx,(u,ref) in enumerate(centers[pos]))
  e,idx,ref=opt;centers[pos].pop(idx);errors.append(e)
  if e>.001501:diff.append(dict(layer=layer,reason='flash_size_'+ref,tuple_mm=str(bd),count=1))
 report.update(max_flash_bound_error_um=round(max(errors)*1000,4),bounds_gt_1p5um=sum(e>.001501 for e in errors))
 return report,diff
def drill(g,fn,raw,board):
 # Excellon metric decimals. Match by span, plating, tool diameter and unordered segment ends.
 vals=re.search(r'TF.FileFunction,(\w+),(\d+),(\d+),(\w+)',txt(fn))
 kind='NPTH' if vals[1]=='NonPlated' else 'PLATED'
 start,end=int(vals[2]),int(vals[3])
 src=[(n,s,i,paths(tuple(t[:2]),tuple(t[2:4]),t[-1])) for n,s,i,a,b,t in g.holes if a==start and b==end and (s=='NPTH')==(kind=='NPTH')]
 out=[]
 for o in raw.objects:
  if gtype(o)=='Line':pt=paths(xy(o.x1,o.y1),xy(o.x2,o.y2),o.aperture.diameter)
  else:
   assert gtype(o)=='Flash'
   pt=paths(xy(o.x,o.y),xy(o.x,o.y),o.aperture.diameter)
  out.append(pt)
 assert len(out)==len(src),(fn,len(src),len(out))
 tree=cKDTree(np.array(out))
 dist,ind=tree.query([row[3] for row in src],p=np.inf)
 assert len(set(ind))==len(ind) and dist.max()<=.000501,(fn,dist.max(),len(set(ind)),len(src))
 for (net,t,i,p),j,r in zip(src,ind,dist):
  board.append(dict(file=fn.name,span=f'{start}-{end}',type=t,id=i,net=net,x_mm=p[0],y_mm=p[1],x_end=p[2],y_end=p[3],diameter=p[4],plot_d=out[j][-1],max_abs_delta_um=round(float(r)*1000,4)))
 return len(src),float(dist.max())*1000
def mc(g,fs,l,side):
 mask=[real(o) for o in fs['Mask'].objects]
 paste=[real(o) for o in fs['Paste'].objects]
 pad=[(i,p)for i,p in enumerate(g.pads)if str(l)in p['surface']]
 exposed=[t for t in pad if t[1]['surface'][str(l)][0]!=None]
 pasted=[t for t in pad if t[1]['surface'][str(l)][1]!=None]
 sm=[(Point(p['xy']).buffer(p['hole'][-1]/2) if p['kind']==3 else g.ps[i])for i,p in exposed]
 def mid(t):
  b=t.bounds;return [(b[0]+b[2])/2,(b[1]+b[3])/2]
 def indexing(a,c):
  if len(a)==0:return []
  q=cKDTree([mid(t) for t in a])
  d,j=q.query([mid(x)for x in c])
  return d,j
 mask_err,midx=indexing(mask,sm)
 ids={i:exposed[ii] for ii,i in enumerate(midx)}
 unmatched=len(mask)-len(ids)
 dm,pm=indexing([g.ps[i]for i,p in pasted],paste)
 smweb=[];stencil=[]
 for i,j in pairquery(mask,mask,.201,True):
  if i not in ids or j not in ids:continue
  ni,a=ids[i];nj,b=ids[j]
  if a['kind']==3 or b['kind']==3:continue
  d=mask[i].distance(mask[j]);dg=g.ps[ni].distance(g.ps[nj])
  if d<.13-1.e-6 or dg<.13-1.e-6:smweb.append(dict(face=side,pad1=dots(a),pad2=dots(b),xy1=ptlabel(a['xy']),xy2=ptlabel(b['xy']),mask_mm=round(d,6),pad_mm=round(dg,6),same_net=a['net']==b['net'],aperture_web_lt_4mil=d<.1016-1e-6,pad_gap_lt_100um=dg<.10-1e-6))
 # Match stencil to pads by actual overlap. Differences include vendor paste reductions.
 hits=defaultdict(list)
 for i,j in pairquery(paste,[g.ps[u]for u,_ in pasted],0):
  if paste[i].intersection(g.ps[pasted[j][0]]).area>1e-7:hits[j].append(i)
 for j,(u,p) in enumerate(pasted):
  aps=sh.union_all([paste[o]for o in hits[j]])
  net=g.ps[u]
  area_ratio=aps.area/net.area
  div=aps.area/(aps.length or 1)
  stencil.append(dict(face=side,pad=dots(p),xy=ptlabel(p['xy']),n=len(hits[j]),fit=not g.bc[p['ref']][2],Cu_mm2=round(net.area,6),paste_mm2=round(aps.area,6),paste_to_Cu=round(area_ratio,4),ratio_80um=round(div/.08,4),ratio_100um=round(div/.10,4),ratio_120um=round(div/.12,4)))
 ss=[real(o) for o in fs['Silkscreen'].objects if o.polarity_dark]
 near=[(i,j,ss[i].distance(mask[j]))for i,j in pairquery(ss,mask,.15)]
 ink=[o for o in fs['Silkscreen'].objects if o.polarity_dark]
 silk=[dict(face=side,x=round(ss[i].centroid.x,4),y=round(ss[i].centroid.y,4),near_pad=dots(ids[j][1]) if j in ids else '?',gap_raw_mm=round(d,5))for i,j,d in near if d<.15-1.e-6]
 z=dict(face=side,mask_count=len(mask),stencil_count=len(paste),mask_missing=len(exposed)-len(ids),mask_unmapped=unmatched,mask_center_max_delta=round(max(mask_err),6),paste_holes_without_expected_pad=len(set(range(len(paste)))-{i for ii in hits.values() for i in ii}),sites_without_paste=sum(x['n']==0 for x in stencil),paste_apertures_dnp=sum(x['n'] for x in stencil if not x['fit']),pad_gap_lt100um=sum(x['pad_gap_lt_100um']for x in smweb),opening_web_lt100um=sum(x['mask_mm']<.099999 for x in smweb),opening_web_lt4mil=sum(x['aperture_web_lt_4mil']for x in smweb),min_web_mm=min([x['mask_mm']for x in smweb]+[.13]),openings_lt_066_at_100um=sum(r['ratio_100um']<.66 for r in stencil if r['fit']),openings_lt_066_at_80um=sum(r['ratio_80um']<.66 for r in stencil if r['fit']),ink_items=len(ink),silk_min_width=min(t.aperture.diameter for t in ink),ink_positive_within_150um_pairs=len(silk))
 return z,smweb,stencil,silk
def check(k):
 g=Geo(k);folder=g.cam;slug=q(k).parent.name;plots=rows(folder.parent/'plots.csv')
 with zipfile.ZipFile(folder.parent/(slug+'_DFM_REVIEW.zip'))as f:
  assert not f.testzip() and len(plots)==len(f.namelist())
  for r in plots:assert hashlib.sha256(f.read(r['file'])).hexdigest()==r['sha256']==sha(folder/r['file'])
 results=[];drills=[];reports=[];diffs=[];surf={};note=Counter()
 offsets=[dict(terminal=dots(p),layer=l,shape_x=x,shape_y=y,pin_x=p['xy'][0],pin_y=p['xy'][1]) for p in g.pads for l,(x,y) in p['centers'].items() if [x,y]!=p['xy']]
 if offsets:g.save(g.d,'offset_pads',offsets)
 for p in sorted(folder.glob('*')):
  if p.suffix not in ('.drl','.gbr'):continue
  with warnings.catch_warnings(record=True)as issues:
   raw=gr.GerberFile.open(p) if p.suffix=='.gbr' else gr.ExcellonFile.open(p)
  for i in issues:
   msg=str(i.message).split('": ')[-1]
   if 'G90 header' in msg:note['G90 after header (absolute)']+=1
   else:raise ValueError(str(i.message))
  v=Counter(gtype(c) for c in raw.objects)
  nm=p.stem.split('Board-')[-1]
  dlt=None
  if p.suffix=='.drl':
   n,dlt=drill(g,p,raw,drills)
  elif nm.endswith('_Cu'):
   ly=g.layers.index(nm.replace('_','.'))+1
   y,z=layer_match(g,ly,raw);reports.append(y);diffs.extend(z)
  else:surf[nm]=raw
  results.append(dict(name=p.name,commands=sum(v.values()),lines=v['Line'],arcs=v['Arc'],flashes=v['Flash'],regions=v['Region'],drill_max_um=None if dlt is None else round(dlt,5),messages=len(issues)))
 assert len(drills)==len(g.holes) and len(reports)==g.L
 g.save(g.d,'cam_files',results);g.save(g.d,'drill_match',drills);g.save(g.d,'copper_match',reports)
 g.save(g.d,'delta_cam',diffs,['layer','reason','tuple_mm','count'])
 notes=[];webs=[];steel=[];silk=[]
 for side,l in [('F',1),('B',g.L)]:
  z,a,b,c=mc(g,{typ:surf[side+'_'+typ] for typ in ['Mask','Paste','Silkscreen']},l,side)
  notes.append(z);webs+=a;steel+=b;silk+=c
 g.save(g.d,'stencil',steel)
 g.save(g.d,'mask_web',webs,['face','pad1','pad2','xy1','xy2','mask_mm','pad_mm','same_net','aperture_web_lt_4mil','pad_gap_lt_100um'])
 g.save(g.d,'ink_near',silk,['face','x','y','near_pad','gap_raw_mm'])
 out=dict(sha=g.sha,cam_files=len(results),warnings=note,drill_holes_including_slots=len(drills),max_drill_rounding_um=max(r['max_abs_delta_um'] for r in drills),physical_segments=sum(r['tracks']for r in reports),centroid_or_segment_delta=len(diffs),faces=notes,limitations='Silk gaps based on positive ink before mask subtraction. Paste area/perimeter ratios are geometric estimates, not stencil approval.')
 wr(g.d/(k+'_cam.json'),out);print(k,'holes',len(drills),'deltas',len(diffs),'notes',note,[(n['mask_missing'],n['sites_without_paste'],n['opening_web_lt100um']) for n in notes])
if __name__=='__main__':
 for k in sys.argv[1:] or 'BC':check(k)
