"""Modal impedance and delay with actual dielectric layers. Ideal return boundary in the field model only."""
from ci_geo import *
from field2d import field
from functools import lru_cache
REF={'C':{1:2,3:2,4:5,5:4,6:7,7:8,8:7},'B':{1:2,3:2,4:5,6:5}}
gaps=[.085,.1,.115,.13,.15,.18,.22,.27,.36,.5,.75,1.,1.5]
si=reports/'SI'
def param(k,l):
 st=rd(final/'Constraints'/('stack8.json'if k=='C'else 'carrier6.json'))
 surf=l==1 or l==len(st['layers']);a=REF[k][l];ix=min(a,l)-1
 spec=st['dielectrics'];h,er=spec[ix][1:3];far,er_far=(.55,4.41)if surf else spec[ix+1 if a<l else ix-1][1:3]
 return dict(layer='outer'if surf else 'inner',h=h,t=st['copper'][l-1],er=er,far=far,er_far=er_far,coating=.0085 if k=='C'else .010,er_mask=3.8 if k=='C'else 3.6)
@lru_cache(None)
def mode(k,l,w,gap=None,scale=1.,corner=0):
 p=param(k,l)
 if corner:
  p.update(h=p['h']*(1+corner*.05),er=p['er']*(1-corner*.03),er_far=p['er_far']*(1-corner*.03))
  # Scenario only. +/- 10 percent width, etch affects pair spacing at fixed pitch.
  if gap is not None:gap+=corner*.10*w
  w*=1-.10*corner
 a=dict(w=w,gap=gap,scale=scale,**p)
 tmp=W0/'field_cache';tmp.mkdir(exist_ok=True)
 f=tmp/(hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()[:22]+'.json')
 if not f.exists():wr(f,dict(params=a,result=field(**a)))
 o=rd(f);assert o['params']==a;return o['result']
def fields():
 data=rd(si/'walks.json')['signals'];specs={r['signal']:r for r in rows(si/'paths.csv')}
 out=[];cnt=Counter();run=0
 for sig,h in data.items():
  for s in h:
   for l,i,d,x,y,w in s['traces']:
    if d>1e-6:cnt[s['board'],l,w,bool(specs[sig]['peer'])]+=d
 for (k,l,w,is_pair),total in cnt.most_common():
  for gap in (gaps if is_pair else [None]):
   rec=mode(k,l,w,gap);run+=1
   out.append(dict(board=k,layer=l,width=w,gap=gap,path_mm=round(total,5),**rec,**{('section'if a=='layer'else a):x for a,x in param(k,l).items()}))
  if len(out)//160>(len(out)-(len(gaps) if is_pair else 1))//160:print('fields',len(out),flush=True)
 save(si/'cross_sections.csv',out)
 a=[]
 for top in (True,False):
  for (k,l,w,pair),total in cnt.most_common():
   if pair!=top or total<13:continue
   gap=.13 if pair else None
   rec=mode(k,l,w,gap);fine=mode(k,l,w,gap,1.65);lo=mode(k,l,w,gap,corner=-1);hi=mode(k,l,w,gap,corner=1)
   a.append(dict(board=k,layer=l,width=w,gap=gap,total_mm=round(total,4),z0=rec['Z_ohms'],z_fine=fine['Z_ohms'],ps_per_mm=rec['delay_ps_mm'],fine_ps_per_mm=fine['delay_ps_mm'],low_Z=lo['Z_ohms'],high_Z=hi['Z_ohms']))
 save(si/'field_sensitivity.csv',a)
 print('field samples',len(out),'corner sets',len(a))
if __name__=='__main__':fields()
