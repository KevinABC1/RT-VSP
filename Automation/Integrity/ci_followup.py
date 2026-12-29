"""Identify the actual copper below each sampled return gap and locate off-target PCIe sections."""
from ci_fields import *
def dec(x):return round(float(x),6)
def one(k):
 g=Geo(k);paths=rd(si/'walks.json')
 assert g.sha==paths['sha256'][k]
 flags=rows(si/(k+'_reference_flags.csv'))
 counters=defaultdict(float);total=Counter()
 masks={};allnets={p[0]for p in g.geom['zones']}|set(g.pnet)|set(g.tnet)|set(g.vnet)
 fields={}
 def lookup(l):
  if l not in masks:
   plane=g.netshape('GND',l,True);sh.prepare(plane)
   components=sorted([(n,x,style)for n in allnets if n!='GND'for x,style,uid in g.shapes(n,l)],key=lambda t: t[2] not in ('zone','pad'))
   masks[l]=(plane,STRtree([s for _,s,_ in components]),components)
  return masks[l]
 rows1=[]
 for obj in flags:
  if float(obj['gnd_gap_mm'])<=0:continue
  sig=obj['signal'];i=int(obj['track']);l=int(obj['layer']);r=int(obj['ref_layer'])
  assert REF[k][l]==r
  if sig not in fields:
   launch=[];items={}
   for u in paths['signals'][sig]:
    if u['board']!=k:continue
    launch.extend(g.pads[p]['xy']for p in g.pnet[u['net']])
    launch.extend((x,y)for j,p,t,x,y in u['via'])
    for layer,j,length,a,b,width in u['traces']:items[j]=(a,b,length)
   fields[sig]=(cKDTree(launch),items)
  tree,items=fields[sig];a,b,length=items[i];p,t,cmp=lookup(r)
  samples=math.ceil(length/.05);w=length/samples
  xy=np.asarray(a)+(np.asarray(b)-a)*((np.arange(samples)+.5)/samples)[:,None]
  mask=(tree.query(xy)[0]>.45)&~sh.contains_xy(p,*xy.T)
  assert abs(w*mask.sum()-float(obj['gnd_gap_mm']))<.000002
  idx=np.where(mask)[0];uu=xy[idx]
  hits=list(zip(*t.query(sh.points(uu),predicate='intersects')))
  which={x:(cmp[y][0],cmp[y][2])for x,y in hits}
  count=Counter(which.get(x,('no_copper','clearance'))for x in range(len(uu)))
  for (n,kind),number in sorted(count.items()):
   key=(sig,l,r,n,kind);counters[key]+=w*number
   rows1.append(dict(signal=sig,layer=l,reference=r,track=i,net=obj['net'],ref_copper=n,feature=kind,weight_mm=dec(w*number),x1=dec(a[0]),y1=dec(a[1]),x2=dec(b[0]),y2=dec(b[1]),uid=g.tracks[i][-1]))
  total[sig]+=w*len(uu)
 out=[dict(signal=n,layer=l,reference=r,ref_copper=a,feature=b,weight_mm=dec(v),all_ex_launch_mm=dec(total[n])) for (n,l,r,a,b),v in sorted(counters.items(),key=lambda j:-j[1])]
 for a in rows(si/(k+'_reference.csv')):
  assert abs(total[a['signal']]-float(a['unreferenced_ex_launch_mm']))<.00002,a['signal']
 g.save(si,'return_detail',rows1);g.save(si,'return_copper',out)
 print(k,'reference lines',len(out),'tracks',len(rows1))
 signals={s['signal'] for s in rows(si/'signals.csv')if s['protocol']=='PCIe3'}
 out=[]
 for a in rows(si/'segments.csv'):
  if a['board']!=k or a['signal']not in signals:continue
  loss=float(a['len_mm'])*(1.-float(a['on_target_fraction']))
  if loss<=1e-7:continue
  n,l,w,x,y,X,Y,uid=g.tracks[int(a['track'])]
  assert str(l)==a['layer'] and n==a['net']
  out.append(dict(**a,off_target_mm=dec(loss),x1=x,y1=y,x2=X,y2=Y,uid=uid))
 out.sort(key=lambda t:-t['off_target_mm']);g.save(si,'pcie_residual',out)
 print(k,'PCIe flagged segments',len(out),'weighted mm',round(sum(x['off_target_mm']for x in out),4))
if __name__=='__main__':
 for k in 'CB':one(k)
