"""Standalone current stress cases. Do not sum currents across independent cases."""
from pi_mesh import *
def plan(k):
 p={}
 def entry(n,src,dst,I=None,tag='sensitivity'):
  p[n]=(src,{dst:I}if I is not None else dst,tag)
 if k=='C':
  for a in rows(K/'Constraints/rail_stress.csv'):
   entry(a['net'],a['terminal'].replace('.','[.]'),r'U8[.].+',float(a['guide_A']),'individual_stress')
  for n,s in [('VDD2_DDR_S3','L3.2'),('VDDQ_DDR','L5.2')]:
   entry(n,s.replace('.','[.]'),r'U(8|9|10)[.].+',1.,'normalized')
  entry('VCC3V3_FLASH','R104[.]2','U11[.].+',.4)
  entry('VCCIO_FLASH','R103[.]2','U11[.].+',.12)
  entry('VCC_3V3_S0','U4[.]1',{'J101[.].+':.1,'R104[.]1':.4,'U8[.].+':.1})
  entry('VCC_3V3_S3','L7[.]2',{'J101[.].+':.2,'U4[.]5':.6,'U8[.].+':.05})
  entry('VCC_1V8_S3','L9[.]2',{'J101[.].+':.12,'U(8|9|10)[.].+':.4,'R103[.]1':.12})
  entry('VCC_1V1_NLDO_S3','L14[.]2','U1[.].+',1.,'normalized')
  for n,pin in [('VDD_0V75_S0',8),('VDDA_0V85_S0',10),('VDD_0V75_S3',14),('VDDA_1V2_S0',57),('VDDA_DDR_PLL_S0',12),('VCCA_3V3_S0',63),('VCC_1V8_S0',58),('VCCA_1V8_S0',60)]:
   entry(n,f'U1[.]{pin}','U8[.].+',.1)
 else:
  entry('B02_F1_Pad1','J5[.]1','F1[.]1',25/12,'25W_input')
  entry('VCC_12V','F1[.]2',{'U2[.]1':1.5,'U1[.]3':.25,'U(17|25|28|31|32|43)[.]3':25/12-1.75},tag='25W_input')
  entry('B02_U2_SW','U2[.]7','L3[.]1',4.,'DC_equivalent')
  entry('VCC5V0_USB_S0','L2[.]2',{'U6[.]5':.9,'U7[.]5':.9,'U48[.]5':.5})
  entry('VCC5V0_USB30_OTG','U7[.]1','J9[.]1',.9)
  entry('VCC5V0_USB20_HOST','U48[.]1','J9[.]10',.5)
  entry('VBUS5V0_TYPEC','U6[.]1','J8[.].+',.9)
  entry('VCC_5V0_S0','L20[.]2',{'U27[.]1':.12,'U39[.]5':.25,'H3[.]8':.1})
  entry('BASE_3V3_S0','L21[.]2',{'L15[.]1':.08,'U18[.]7':.02,'R382[.]2':.12})
  entry('VCC_3V3_S3','J201[.].+','U(33|34|4|40|5)[.].+',.2)
  entry('M2EKEY_3V3','L25[.]2','J13[.].+',1.)
  entry('M2PCIE_3V3','L16[.]2','J19[.].+',1.5)
  entry('VCC3V3_PCIEx4','L17[.]2','J20[.].+',1.)
  entry('VCC12V_PCIEx4','Q30[.]3','J20[.].+',1.)
  entry('SATA_5V0','L26[.]2','J38[.]1',1.)
  entry('VCC3V3_PCIECLK','U27[.]5','U26[.]1',.12)
  entry('1V05_PHY1','L7[.]2',{'R75[.]2':.2,'R76[.]1':.2})
  entry('1V05_DVDD_PHY1','R75[.]1','U3[.].+',.2)
  entry('1V05_AVDD_PHY1','R76[.]2','U3[.].+',.2)
  entry('1V8_DVDD_PHY1','R381[.]1','U3[.].+',.08)
  entry('3V3_DVDD_PHY1','R382[.]1','U3[.].+',.12)
 return p
def cases(k,step):
 g=Geo(k);out=W/'dc_cases';out.mkdir(exist_ok=True)
 errors=[];cnt=0
 for n,(s,i,z) in plan(k).items():
  fn=out/f'{k}_{n}_{step}.json'
  if fn.is_file() and rd(fn)['hash']==g.sha:continue
  try:
   model=simple(g,n,s,i,step)
   res=model.result
   wr(fn,dict(hash=g.sha,case=z,mesh_mm=step,source=s,load=i,results=res,loads=model.loads,feeds=model.feeds,vias=model.viares))
   print(k,n,'mV',res['max_load_drop_mV'],'nodes',res['nodes'],flush=True)
   cnt+=1
  except Exception as exc:
   print(k,n,type(exc).__name__,str(exc)[:135],flush=True);errors.append(n)
 print('completed',cnt,'missing',errors)
def collect():
 cases=[];plates=[];loads=[];comparisons=[]
 for k in 'BC':
  for n,(s,d,z) in plan(k).items():
   detail=[]
   for step in (.16,.08):
    o=rd(W/'dc_cases'/f'{k}_{n}_{step}.json')
    assert o['hash']==sha(q(k,final,'.kicad_pcb'))
    detail.append(o['results']);r=detail[-1]
    if step==.08:
     plates.extend(dict(test=n,**v)for v in o['vias']);loads.extend(dict(test=n,**p)for p in o['loads'])
    cases.append(dict(board=k,case=z,net=n,pitch=step,feed=' '.join(e['pin'] for e in o['feeds']),sinks=len(o['loads']),hottest_mV_at=max(o['loads'],key=lambda a:a['mV'])['pin'],**r))
   r0,r=detail
   comparisons.append(dict(board=k,source=' '.join(e['pin']for e in o['feeds']),net=n,scenario=z,I_A=r['load_A'],drop160_mV=r0['max_load_drop_mV'],drop80_mV=r['max_load_drop_mV'],change_pct=round((r['max_load_drop_mV']/r0['max_load_drop_mV']-1)*100,2),mOhm=round(r['max_load_drop_mV']/r['load_A'],5),peak_via_A=r['max_via_A'],loss_mW=r['loss_mW']))
 save(PI/'dc_results.csv',comparisons);save(PI/'dc_mesh.csv',cases);save(PI/'dc_vias.csv',plates);save(PI/'dc_loads.csv',loads)
 print('DC done',len(comparisons),'worst drop',[(r['net'],r['drop80_mV']) for r in sorted(comparisons,key=lambda r:-r['drop80_mV'])[:7]])
if __name__=='__main__':
 for x in sys.argv[1:] or ['B','C','collect']:
  if x=='collect':collect()
  else:
   for h in (.16,.08):cases(x,h)
