"""Read whole board as mm geometry, including actual flashed rings, holes & native fills.
Uses KiCad 10 python and pcbnew. Read only. No KiCad editing or rule changes.
"""
from site_rt import *
import pcbnew as pcb
def pt(q):
 return (round(q.x/1e6-100.,6),round(q.y/1e6-55.,6))
def path(q):
 return [pt(q.CPoint(i))for i in range(q.PointCount())]
def rings(s):
 return [[path(s.COutline(i)),[path(s.CHole(i,j)) for j in range(s.HoleCount(i))]] for i in range(s.OutlineCount())]
def hole(t):
 w=t.GetEffectiveHoleShape()
 return [*pt(w.GetStart()),*pt(w.GetEnd()),round(w.GetWidth()/1e6,6)]
def snap(k):
 bfile=q(k,final,'.kicad_pcb')
 v=final/'Verification'
 b=pcb.LoadBoard(str(bfile));b.BuildConnectivity()
 o=pcb.SHAPE_POLY_SET()
 assert b.GetBoardPolygonOutlines(o,False)
 ls=rd(final/'Constraints'/('stack8.json' if k=='C'else 'carrier6.json'))['layers']
 lay=[b.GetLayerID(n) for n in ls]
 assert len(lay)==b.GetCopperLayerCount()
 ly={n:i+1 for i,n in enumerate(lay)}
 def flash(el):return [ly[l] for l in lay if el.FlashLayer(l)]
 def uid(el):return el.m_Uuid.AsString()
 data=dict(sha=sha(bfile),outline=rings(o),layers=ls,zones=[],tracks=[],vias=[],pads=[],ties={},component=[])
 for z in b.Zones():
  if z.GetIsRuleArea():continue
  l=z.GetLayer();assert z.IsFilled()
  data['zones'].append([z.GetNetname(),ly[l],rings(z.GetFilledPolysList(l))])
 for fp in b.GetFootprints():
  ref=fp.GetReference();data['component'].append([ref,fp.GetValue(),fp.IsDNP(),fp.GetFieldText('LCSC'),str(fp.GetFPID().GetLibItemName()),*pt(fp.GetPosition())])
  if fp.IsNetTie():
   assert sorted(p.GetNumber()for p in fp.Pads())==['1','2']
   data['ties'][ref]=['1,2']
  for t in fp.Pads():
   a=flash(t);z=pcb.SHAPE_POLY_SET()
   if a:t.TransformShapeToPolygon(z,lay[a[0]-1],0,1200,pcb.ERROR_INSIDE)
   per={}
   if len(a)>1:
    for ln in a[1:]:
     pix=pcb.SHAPE_POLY_SET();t.TransformShapeToPolygon(pix,lay[ln-1],0,1200,pcb.ERROR_INSIDE)
     if rings(pix)!=rings(z):per[ln]=rings(pix)
   surf={}
   for i,l,m in [(1,pcb.F_Mask,pcb.F_Paste),(len(ls),pcb.B_Mask,pcb.B_Paste)]:
    if t.IsOnLayer(l) or t.IsOnLayer(m):
     surf[i]=[t.GetSolderMaskExpansion(l)/1e6 if t.IsOnLayer(l) else None,
              [t.GetSolderPasteMargin(m).x/1e6,t.GetSolderPasteMargin(m).y/1e6] if t.IsOnLayer(m) else None]
   r0=t.GetDrillSize()
   data['pads'].append(dict(ref=ref,pin=t.GetNumber(),net=t.GetNetname(),xy=pt(t.GetPosition()),kind=t.GetAttribute(),centers={i:pt(t.ShapePos(lay[i-1])) for i in a},layers=a,shape=rings(z),per_layer=per,hole=hole(t) if r0.x or r0.y else [],surface=surf,uid=uid(t)))
 assert txt(bfile).count('(net_tie_pad_groups "1,2")')==len(data['ties'])
 expected={}
 text=txt(bfile)
 for block in re.findall(r'^\t\(via\b.*?^\t\)',text,re.M|re.S):
  u=re.search(r'\(uuid "?([a-f0-9-]+)"?',block)[1]
  expected[u]=['(filling yes)' in block,'(capping yes)' in block]
 for t in b.GetTracks():
  n=t.GetNetname()
  if t.GetClass()=='PCB_VIA':
   a=flash(t)
   start=ly[t.TopLayer()];end=ly[t.BottomLayer()]
   data['vias'].append(dict(net=n,xy=pt(t.GetPosition()),diam=t.GetWidth(t.TopLayer())/1e6,drill=t.GetDrillValue()/1e6,
      span=[start,end],lands=a,kind={pcb.VIATYPE_THROUGH:'PTH',pcb.VIATYPE_MICROVIA:'laser',pcb.VIATYPE_BURIED:'buried'}[t.GetViaType()],
      fill=expected[uid(t)],uid=uid(t),tent=[t.IsTented(pcb.F_Cu),t.IsTented(pcb.B_Cu)]))
  else:
   assert t.GetClass()=='PCB_TRACK'
   data['tracks'].append([n,ly[t.GetLayer()],t.GetWidth()/1e6,*pt(t.GetStart()),*pt(t.GetEnd()),uid(t)])
 assert len(expected)==len(data['vias'])
 (W/(k+'geom.json.gz')).write_bytes(gzip.compress(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
 print(k,'tracks',len(data['tracks']),'vias',len(data['vias']),'pads',len(data['pads']))
if __name__=='__main__':
 for k in sys.argv[1:] or 'BC':snap(k)
