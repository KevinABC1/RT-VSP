"""Reconcile every positive solder paste object including footprint graphics independent of pad F/B.Paste flags."""
from ci_camcheck import *
def check_paste(k):
 g=Geo(k);out=[];summary=[]
 for l,side in [(1,'F'),(g.L,'B')]:
  a=gr.GerberFile.open(next(g.cam.glob('*-'+side+'_Paste.gbr')))
  assert all(p.polarity_dark for p in a.objects)
  aps=[real(p)for p in a.objects]
  ids=[i for i,p in enumerate(g.pads) if l in p['layers'] and str(l)in p['surface']and p['surface'][str(l)][0]!=None]
  overlap=defaultdict(list);used=set()
  for i,j in pairquery(aps,[g.ps[x]for x in ids],0):
   z=aps[i].intersection(g.ps[ids[j]]).area
   if z>1.e-7:overlap[i].append((ids[j],z));used.add(ids[j])
  cnt=Counter();aux=Counter()
  for i,ap in enumerate(aps):
   hits=overlap[i];d=ap.centroid
   names=[dots(g.pads[j])for j,_ in hits]
   direct=any(g.pads[j]['surface'][str(l)][1] is not None for j,w in hits)
   dnp=any(g.bc[g.pads[j]['ref']][2]for j,w in hits)
   how='DNP' if dnp else 'orphan'if not hits else 'multiple'if len(hits)>1 else 'pad'if direct else 'separate_aperture'
   cnt[how]+=1
   if how=='separate_aperture':aux[g.pads[hits[0][0]]['ref']]+=1
   out.append(dict(face=side,object_index=i,pad=' '.join(names),mapping=how,x_mm=round(d.x,6),y_mm=round(d.y,6),overlap_pct=round(100*sum(z for _,z in hits)/ap.area,3),area_mm2=round(ap.area,6),area_ratio_80um=round(ap.area/ap.length/.080,4),area_ratio_100um=round(ap.area/ap.length/.100,4),area_ratio_120um=round(ap.area/ap.length/.120,4)))
  missing=[dots(g.pads[j]) for j in ids if g.pads[j]['kind']==1 and not g.bc[g.pads[j]['ref']][2] and j not in used]
  q0=[t for t in out if t['face']==side]
  summary.append(dict(face=side,paste_objects=len(aps),classification=dict(cnt),separate_by_ref=dict(aux),fitted_exposed_SMD_without_paste=missing,lowest_aperture_ratio_100um=min(i['area_ratio_100um'] for i in q0),min_overlap_pct=min(i['overlap_pct']for i in q0)))
  print(k,side,len(aps),cnt,aux,len(missing),missing[:6],summary[-1]['lowest_aperture_ratio_100um'],summary[-1]['min_overlap_pct'])
 g.save(g.d,'paste_all',out)
 wr(g.d/(k+'_paste_all.json'),dict(sha256=g.sha,faces=summary,model='positive Gerber aperture vs exposed copper, geometric foil area ratio only'))
if __name__=='__main__':
 for k in 'CB':check_paste(k)
