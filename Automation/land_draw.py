"""Draw RT-VSP footprints from project numeric layout data (mm)."""
import json,uuid
from pathlib import Path
def num(x):
 s=f'{float(x):.6f}'.rstrip('0').rstrip('.')
 return '0'if s=='-0' else s
def at(x):return ' '.join(num(a)for a in x)
def graphics(a,side='F',id0=None):
 def uid(i):return f' (uuid "{uuid.uuid5(uuid.NAMESPACE_URL,"RTVSP/"+id0+"/"+str(i))}")' if id0 else ''
 x,y,X,Y=a['body'];dx=min(.36,(X-x)*.16);h=Y-y
 v=[(x,y),(X,y),(X,Y),(x,Y),(x,y)]
 strokes=list(zip(v,v[1:]))
 marker=x+dx if a['marker']=='left'else X-dx
 strokes.append(((marker,y+.18*h),(marker,Y-.18*h)))
 return [f'(fp_line (start {at(start)}) (end {at(end)}) (stroke (width 0.08) (type solid)) (layer "{side}.Fab"){uid(i)})'for i,(start,end) in enumerate(strokes)]
def desc(a):return 'RT-VSP project land pattern. Board dimensions in mm. Assembly outline only. '+a['name']
def draw(a):
 name=a['name'];out=[f'(footprint "{name}"','(version 20240108) (generator "RTVSP") (layer "F.Cu")',f'(descr "{desc(a)}")']
 for k,t,y in [('Reference','REF**',-1.5),('Value',name,1.5)]:
  out.append(f'(property "{k}" "{t}" (at 0 {y}) (layer "F.Fab") (hide yes) (effects (font (size 0.6 0.6) (thickness 0.1))))')
 out.append('(attr '+('through_hole' if any(p['type']=='thru_hole' for p in a['pads']) else 'smd')+')')
 out+=graphics(a)
 x,y,X,Y,w=a['court']
 out.append(f'(fp_rect (start {at([x,y])}) (end {at([X,Y])}) (stroke (width {num(w)}) (type solid)) (fill none) (layer "F.CrtYd"))')
 for p in a['pads']:
  opts=[]
  if 'hole'in p:opts.append('(drill '+('oval 'if len(p['hole'])==2 else '')+at(p['hole'])+')')
  opts.append('(layers '+' '.join('"'+x+'"'for x in p['layers'])+')')
  if 'expansion'in p:opts.append('(solder_mask_margin '+num(p['expansion'])+')')
  out.append('(pad "{pin}" {type} {shape} (at {loc}) (size {size}) {opts})'.format(pin=p['pin'],type=p['type'],shape=p['shape'],loc=at(p['pos']),size=at(p['wh']),opts=' '.join(opts)))
 for x,y,X,Y,c in a.get('stencil',[]):
  points=[(x+c,y),(X-c,y),(X,y+c),(X,Y-c),(X-c,Y),(x+c,Y),(x,Y-c),(x,y+c),(x+c,y)]
  xy=' '.join('(xy '+at(p)+')'for p in points)
  out.append(f'(fp_poly (pts {xy}) (stroke (width 0) (type solid)) (fill yes) (layer "F.Paste"))')
 out.append('(model "$'+'{KIPRJMOD}/../Models3D/'+a['model']+'" '+' '.join('('+key+' (xyz '+at(v)+'))'for key,v in a['transform'].items())+')')
 return '\n  '.join(out)+')\n'
def write(base):
 f=base/'Automation/pad_dimensions.json'
 for filename,a in json.loads(f.read_text('utf8')).items():
  p=(base/filename).resolve();assert p.is_relative_to((base/'Libraries').resolve()) and p.suffix=='.kicad_mod'
  p.parent.mkdir(parents=True,exist_ok=True)
  p.write_bytes(draw(a).encode('utf8'))
if __name__=='__main__':write(Path(__file__).resolve().parent.parent)
