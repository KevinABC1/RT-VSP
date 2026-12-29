"""Approximate board-to-board plug and socket for visualization. Units mm.
Constructed from two rows at y = +/-2, 0.5 pitch and 26.4 guide spacing.
The housing and electrical contact intersection are illustrative only.
"""
import cadquery as cq
from pathlib import Path
import re
def solid(x,y,z,dx,dy,dz):
 return cq.Solid.makeBox(dx,dy,dz,(x-dx/2,y-dy/2,z))
def create(out):
 out=Path(out);out.mkdir(exist_ok=True,parents=True)
 for sex in ('plug','socket'):
  label='BTB_100_'+sex
  a=cq.Assembly(name=label)
  ins=cq.Color(.12,.14,.14)if sex=='plug'else cq.Color(.83,.81,.72)
  gold=cq.Color(.91,.65,.24)
  case=[solid(0,0,.10,27.9,3.36,.46)]
  metal=[]
  for side in (-1,1):
   case.extend([solid(13.31*side,0,.56,1.24,3.36,.25),cq.Solid.makeCylinder(.216,.47,(-side*13.20,-1.25,-.37))])
  if sex=='plug':
   case.append(solid(0,0,.56,25.23,1.25,2.30))
  else:
   case.extend(solid(0,1.245*q,.56,25.44,.87,2.36)for q in (1,-1))
  for j in range(50):
   x=.5*(j-24.5)
   for side in (1,-1):
    metal.append(solid(x,side*2.025,0,.20,1.12,.10))
    metal.append(solid(x,side*(.66 if sex=='plug'else .774),.52,.19,.069,2.14))
  a.add(cq.Compound.makeCompound(case),color=ins,name='housing_envelope')
  a.add(cq.Compound.makeCompound(metal),color=gold,name='illustrative_contacts')
  dest=out/(label+'.step')
  a.export(str(dest),exportType='STEP')
  b=dest.read_bytes()
  b=re.sub(rb"FILE_NAME\s*\(.*?\);",b"FILE_NAME('RT-VSP','2026-12-29T00:00:00',('RT-VSP'),('RT-VSP'),'CadQuery','Open CASCADE','');",b,count=1,flags=re.S)
  dest.write_bytes(b)
  body=cq.importers.importStep(str(dest)).val().BoundingBox()
  assert abs(body.xlen-27.9)<.0001 and abs(body.ylen-5.17)<.0001
  print(label,round(body.zmax,4),round(body.zmin,4),dest.stat().st_size)
if __name__=='__main__':create(Path(__file__).resolve().parent.parent/'Models3D/Envelope')
