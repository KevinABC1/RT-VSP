"""Check the delivered generation of contacts, hole centres, BOM and fitted positions."""
from site_rt import *
def audit():
 v=final/'Verification';con=final/'Constraints'
 connectors=[];holes=[]
 M=rows(v/'assembled400.csv');G=rows(v/'assembly_holes.csv')
 for t in M+G:
  for a in 'xy':assert abs(float(t['core_'+a])+float(t['carrier_'+a])-79.)<1.1e-6
 for k,side in [('C','core'),('B','carrier')]:
  name=q(k,final).parent.name
  raw=json.load(gzip.open(W/(k+'geom.json.gz')))
  assert raw['sha']==sha(q(k,final,'.kicad_pcb'))
  pads={p['ref']+'.'+p['pin']:p for p in raw['pads']if p['pin']}
  cp={r[0]:r for r in raw['component']}
  parts={x['ref']:x for x in rows(v/(k+'_board_positions.csv'))}
  nc={a.get('ref'):a for a in ET.parse(v/(k+'_test.xml')).findall('components/comp')}
  stock={a['reference']:a for a in rows(v/'BOM/all_sites.csv')if a['board']==k}
  catalog={a['code']:a for a in rows(v/'BOM/by_part.csv')}
  placed={}
  for f in ['front','back']:
   for a in rows(final/'Manufacturing'/name/(f+'.csv')):
    ref=a['Ref']
    assert ref not in placed
    placed[ref]=a
  assert cp.keys()==parts.keys()==nc.keys()==stock.keys()
  for r,x in stock.items():
   _,value,dnp,code,fp,xx,yy=cp[r];n=nc[r]
   prop={a.get('name'):a.get('value')for a in n.findall('property')}
   assert dnp==('dnp'in prop)
   assert (r in placed)==(x['fit']=='1')==(not dnp and 'exclude_from_bom'not in prop)
   assert x['mpn']==(prop['MPN']or '') and x['C_number']==code==(prop['LCSC']or '')
   assert ('DNP 'if dnp else '')+x['value']==n.findtext('value')==value
   assert x['footprint']==n.findtext('footprint').partition(':')[-1]==fp
   assert (x['face'],x['angle'],x['sheet'])==(parts[r]['side'],parts[r]['angle'],prop['Section'])
   assert max(abs(float(x['x_mm'])-xx),abs(float(x['y_mm'])-yy))<=1.1e-6
   if r in placed:
    a=placed[r]
    assert (a['Side'],a['Package'],a['Val'])==({'F':'top','B':'bottom'}[x['face']],fp,value)
    assert max(abs(float(a['PosX'])-100-xx),abs(float(a['PosY'])+55+yy))<1.1e-6
    assert abs(math.remainder(float(a['Rot'])-float(x['angle']),360.))<.001
    assert catalog[code]['catalog_part'].casefold()==x['mpn'].casefold()
  for s in M:
   p=pads[s[side]+'.'+s['pin']]
   assert p['net']==s[side+'_net'].replace('{slash}','/')
   assert math.dist(p['xy'],[float(s[side+'_'+i])for i in 'xy'])<.000002
  for t in G:
   r=t[side].split('-')[0];xy=[float(t[side+'_'+i])for i in 'xy']
   feat='TXGA locator'if r.startswith('J')else 'mounting'
   opts=[p for p in raw['pads']if p['hole']and p['kind']==3 and math.dist(p['xy'],xy)<.000002]
   if r.startswith('J'):
    assert len(opts)==1 and abs(opts[0]['hole'][-1]-float(t['diameter_mm']))<.000002
   else:
    assert len([p for p in rows(v/(k+'_board_holes.csv')) if p['ref']==r and math.dist([float(p['x']),float(p['y'])],xy)<.000002 and p['diameter']==t['diameter_mm']])==1
   holes.append(dict(board=k,id=t[side],feature=feat,x_mm=str(xy[0]),y_mm=str(xy[1]),diameter_mm=t['diameter_mm']))
  for ref in sorted(set(s[side]for s in M)):
   p=parts[ref]
   a=dict(board=k,ref=ref,face=p['side'],cx_mm=p['x'],cy_mm=p['y'],KiCad_deg=p['angle'])
   for i in ['1','2','99','100']:
    t=pads[ref+'.'+i]
    for lab,u in zip('xy',t['xy']):a['pin'+i+lab]=str(u)
   connectors.append(a)
  if k=='C':
   for r in rows(con/'Kelvin.csv'):
    assert all(pads[a]['net']==r['net']for a in [r['sense_pin'],r['R'],r['C'],r['ref']+'.1'])
    assert pads[r['ref']+'.2']['net']==r['remote_rail']
   for r in rows(con/'LPDDR4X.csv'):
    assert all(pads[r[x+'_pin']]['net']==r[x+'_net']for x in ['soc','dram'])
    assert abs(math.dist(*[pads[r[x+'_pin']]['xy']for x in ['soc','dram']])-float(r['straight_mm_only']))<.000006
   for r in rows(con/'differential.csv'):
    assert all(pads[r['core']+'.'+r[t+'_no']]['net']==r[t]for t in 'PN')
  print(k,'BOM and positions',len(stock),'placed',len(placed))
 for a in catalog.values():
  x=sorted(i['board']+'/'+i['reference']for i in rows(v/'BOM/all_sites.csv') if i['fit']=='1' and i['C_number']==a['code'])
  assert x==sorted(a['sites'].split()) and len(x)==int(a['qty'])
 assert len(holes)==24 and len(connectors)==8 and len(M)==400
 for file,t in [('connectors.csv',connectors),('holes.csv',holes)]:
  assert rows(con/file)==t
 print('400 contacts, 12 pairs of holes, Kelvin sense, memory nets, differential pairs and 173 supplier codes reconciled')
if __name__=='__main__':audit()
