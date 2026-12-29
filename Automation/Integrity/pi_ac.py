"""Decoupling-only RLC sensitivity. No active regulator, connector or IC models."""
from ci_geo import *
import re
pi=reports/'PI'
# These are hypothetical lumped parameters, not vendor component or field extractions.
foot={'0201':(.32,16),'0402':(.48,10),'0603':(.7,7),'0805':(.9,5),'1206':(1.1,5),'1210':(1.15,4)}
corners=[('optimistic',.80,.7,.01),('intermediate',.50,1.,.05),('stressed',.25,1.6,.12)]
def cap(v):
 x,u=re.match(r'^([\d.]+)\s*([unp])f',v.lower()).groups()
 return float(x)*{'u':1.,'n':.001,'p':.000001}[u]
def run_case():
 data=[];sweep=[];summary=[];miss=[]
 v=list(rows(pi/'dc_results.csv'))
 loads=rows(pi/'dc_loads.csv')
 for k in 'CB':
  g=Geo(k);bc=g.bom;d={}
  for p in g.pads:
   if re.fullmatch(r'C[0-9]+',p['ref']) and bc[p['ref']]['fit']=='1':d.setdefault(p['ref'],[]).append(p)
  rel={}
  for r,z in d.items():
   if len(z)!=2 or len({p['net']for p in z})!=2 or not any(p['net']=='GND'for p in z):continue
   a,b=sorted(z,key=lambda p:p['net']=='GND');n=a['net'];size=re.search('C(0201|0402|0603|0805|1206|1210)',bc[r]['footprint'])[1]
   m=bc[r];L,R=foot[size]
   rel.setdefault(n,[]).append(dict(board=k,net=n,ref=r,C_number=m['C_number'],value=m['value'],part=m['mpn'],size=size,uF=round(cap(m['value']),8),face=m['face'],x=a['xy'][0],y=a['xy'][1],ESL_nH=L,ESR_mohm=R))
  cases=[r for r in v if r['board']==k]+[dict(net='VCC4V0_SYS',I_A='4.0')]
  for r in cases:
   n=r['net'];amp=float(r['I_A'])
   sinks={s['pin'][2:]for s in loads if s['test']==n and s['pin'][0]==k}
   if n=='VCC4V0_SYS':sinks={dots(g.pads[i])for i in g.electrodes[n]if g.pads[i]['ref'].startswith('J'if k=='B'else'U')}
   if n not in rel:
    miss.append(dict(board=k,net=n,comment='no fitted direct shunt to GND in this network segment'));continue
   parts=rel[n];assert sinks,(k,n)
   for c in parts:
    p=(c['x'],c['y'])
    dist,closest=min((math.dist(p,g.pads[g.padidx[s]]['xy']),s)for s in sinks)
    c.update(min_xy_to_load_mm=round(dist,4),nearest=closest);data.append(c)
   spatial=[]
   for s in sorted(sinks):
    p=g.pads[g.padidx[s]]['xy']
    spatial.append((min(math.dist(p,(a['x'],a['y']))for a in parts),s))
   furthest,which=max(spatial)
   for label,derating,scale,extra in corners:
    f=np.geomspace(1e5,1e8,241);w=2*np.pi*f*1j
    Y=np.zeros(len(f),dtype=complex);C=0.
    for a in parts:
     c=a['uF']*derating*1.e-6;C+=c
     z=1/(w*c)+a['ESR_mohm']*.001*scale+w*(a['ESL_nH']*scale+extra*a['min_xy_to_load_mm'])*1.e-9
     Y+=1/z
    mag=1000/np.abs(Y)
    def mag_at(fr):return round(float(np.interp(fr,f,mag)),5)
    peaks=[j for j in range(1,len(f)-1)if mag[j]>mag[j-1]and mag[j]>mag[j+1]]
    peak=max(peaks,key=lambda i:mag[i])if peaks else None
    summary.append(dict(board=k,net=n,corner=label,count=len(parts),C_nom_uF=round(C*1e6/derating,6),C_eff_uF=round(C*1e6,6),
      minimum_mOhm=round(float(min(mag)),6),min_MHz=round(float(f[mag.argmin()])/1.e6,5),Z_100k_mOhm=mag_at(1.e5),Z_1M_mOhm=mag_at(1.e6),Z_10M_mOhm=mag_at(1.e7),Z_100M_mOhm=mag_at(1.e8),
      interior_peak_mOhm=mag_at(f[peak])if peak else None,peak_MHz=round(float(f[peak])/1.e6,5)if peak else None,
      load_step_A=round(.25*amp,5),charge_only_100ns_mV=round(.25*amp*1.e-7/C*1000,5),XY_max_nearest_cap_mm=round(furthest,5),pin=which))
    for x,y in zip(f,mag):sweep.append(dict(board=k,net=n,corner=label,Hz=round(x,2),mOhm=round(y,6)))
 save(pi/'capacitors.csv',data);save(pi/'cap_sensitivity.csv',summary);save(pi/'cap_sweep.csv',sweep);save(pi/'cap_exceptions.csv',miss,['board','net','comment'])
 wr(pi/'ac_assumptions.json',dict(hypothetical=True,ESL_nH_ESR_mohm=foot,scenarios_Cfraction_ESR_ESL_multiplier_extra_nH_per_mm=curr(),mag_range_Hz=[1.e5,1.e8],nearest_load_distance='projected straight line only',load_fraction=.25,charge_interval_ns=100,includes_VRM_IC_connector=False,signoff=False))
 print(len(data),'caps',len(summary)//len(corners),'board/rail pairs',len(sweep),'points',len(miss),'no direct cap',[(x['board'],x['net'])for x in miss])
 print('largest charge changes',[(v['net'],v['charge_only_100ns_mV'])for v in sorted([t for t in summary if t['corner']=='intermediate'],key=lambda a:-a['charge_only_100ns_mV'])[:6]])
def curr():return {n:[x,y,z]for n,x,y,z in corners}
if __name__=='__main__':run_case()
