"""Reconstruct point-to-point paths. Geometry only, no inference of silicon compliance."""
from ci_geo import *
from shapely.ops import nearest_points
import networkx as nx
def segment(g,n,src,dst,allow_gap=False):
 # Walk only touching copper on the same layer. No virtual arc across disconnected pads.
 graph=nx.Graph();spans=defaultdict(set);pieces=[];joins={}
 def edge(a,b,length,mode,ref):
  if not graph.has_edge(a,b)or graph[a][b]['weight']>length:
   graph.add_edge(a,b,weight=length,mode=mode,ref=ref)
 for i in g.pnet[n]:
  p=g.pads[i]
  for l in p['layers']:
   tag=('p',i,l)
   pieces.append((tag,l,g.inner.get((i,l),g.ps[i]),Point(p['xy'])))
   if dots(p) in (src,dst):
    # End at actual contacted annulus. Through-pin from board surface to terminal is reported separately.
    edge(dots(p),tag,0,'terminal',i)
  for a,b in combinations(p['layers'],2):edge(('p',i,a),('p',i,b),abs(g.depth[a-1]-g.depth[b-1]),'pinbarrel',i)
 for i in g.vnet[n]:
  p=g.vias[i];c=Point(p['xy'])
  for l in p['lands']:pieces.append((('v',i,l),l,c.buffer(p['diam']/2,quad_segs=32),c))
  for a,b in combinations(p['lands'],2):edge(('v',i,a),('v',i,b),abs(g.depth[a-1]-g.depth[b-1]),'via',i)
 for i in g.tnet[n]:
  tr=g.tracks[i];l=tr[1];line=LineString([tr[3:5],tr[5:7]])
  pieces.append((('t',i,l),l,line.buffer(tr[2]*.5,quad_segs=32),line))
 def loc(a,pt):
  if a[0][0]!='t':return a[0]
  i=a[0][1];x=round(a[3].project(pt),8);spans[i].add(x);return ('t',i,x)
 areas=[x[2]for x in pieces]
 for i,j in pairquery(areas,areas,.000002,True):
  a,b=pieces[i],pieces[j]
  if a[1]!=b[1]:continue
  x,y=nearest_points(a[3],b[3])
  if not allow_gap and a[0][0]==b[0][0]=='t' and x.distance(y)>.000005:continue
  z=loc(a,x);v=loc(b,y)
  edge(z,v,x.distance(y),'launch' if 'p'in(a[0][0],b[0][0])else 'join',(a[1],point(x.coords[0]),point(y.coords[0])))
 for i,S in spans.items():
  ss=sorted(S)
  for x,y in zip(ss,ss[1:]):edge(('t',i,x),('t',i,y),y-x,'trace',i)
 try:path=nx.shortest_path(graph,src,dst,weight='weight')
 except (nx.NetworkXNoPath,nx.NodeNotFound) as e:
  if not allow_gap:return segment(g,n,src,dst,True)
  raise RuntimeError((g.k,n,src,dst))from e
 entries=[];count=Counter();by=Counter();via=[];pins=[]
 for x,y in zip(path,path[1:]):
  a=graph[x][y];w=a['weight'];typ=a['mode'];ref=a['ref'];count[typ]+=w
  if typ=='terminal':continue
  if typ=='trace':
   t=g.tracks[ref];l=t[1];by[l]+=w
   line=LineString([t[3:5],t[5:7]]);ends=[point(line.interpolate(r[2]).coords[0])for r in (x,y)]
   entries.append([l,ref,round(w,8),*ends,t[2]])
  elif typ=='via':
   via.append([ref,x[2],y[2],*g.vias[ref]['xy']])
  elif typ in ('join','launch'):
   by[ref[0]]+=w
  elif typ=='pinbarrel':pins.append([ref,x[2],y[2]])
 # Non-path copper at branches, report as residual centerline, not stub length.
 return dict(touch_only=allow_gap,board=g.k,net=n,src=src,dst=dst,len_mm=round(sum(count.values()),7),vertical=round(count['via']+count['pinbarrel'],7),launch=round(count['launch']+count['join'],7),traces=entries,via=via,pins=pins,by_layer={k:round(v,7)for k,v in by.items()},nonpath_mm=round(max(0,sum(math.dist(g.tracks[j][3:5],g.tracks[j][5:7])for j in g.tnet[n])-count['trace']),6))
def endpoint(g,n,refs):
 out=[dots(g.pads[i])for i in g.pnet[n] if g.pads[i]['ref']in refs]
 return sorted(set(out))
def connect(g,n,start,target,reverse=False):
 alt=endpoint(g,n,target)
 if alt:return [[segment(g,n,d,start)if reverse else segment(g,n,start,d)]for d in alt]
 ret=[]
 for u in g.pnet[n]:
  p=g.pads[u];r=p['ref']
  if not re.fullmatch(r'[RC]\d+',r) or g.bc[r][2]:continue
  nextpin=r+('.2' if p['pin']=='1'else'.1')
  if nextpin not in g.padidx:continue
  m=g.pads[g.padidx[nextpin]]['net']
  if m=='GND' or re.match('VCC|VDD|BASE_|VREF|[0-9]V[0-9]',m):continue
  for port in endpoint(g,m,target):
   a=dots(p)
   ret.append([segment(g,m,port,nextpin),segment(g,n,a,start)] if reverse else [segment(g,n,start,a),segment(g,m,nextpin,port)])
 assert 1<=len(ret)<=2,(g.k,n,start,target,len(ret))
 return ret
def vc(name,group):
 if name in singles:return ('NC',None,None,None,None)
 if name.startswith('MIPI'):return ('MIPI',100,6,6,4)
 if name.startswith('HDMIRX'):return ('HDMI_RX',100,6,6,2)
 if name.startswith('HDMI_TX')and 'SBD'in name:return ('eARC',None,None,None,None)
 if name.startswith('HDMI_TX'):return ('HDMI_TX',100,6,4,0)
 if name.startswith('PCIE20_0'):return ('SATA',100,6,6,2)
 if name.startswith('PCIE')and 'REF'in name:return ('PCIe_REF',100,12,6,2)
 if name.startswith('PCIE'):return ('PCIe3' if name.startswith('PCIE30')else 'PCIe2',85,6,6,2)
 if 'USB20'in name:return ('USB2',90,20,6,4)
 if 'SBU'in name:return ('DP_AUX',None,None,None,None)
 if 'SS'in name:return ('USB3',90,6,6,2)
 raise ValueError(name)
def via_count(r):
 return len({(z[3],z[4])for z in r['via']})
def allpaths():
 c,b=Geo('C'),Geo('B');worlds={'C':c,'B':b};out={};ds=[];lines=[]
 def place(label,proto,portions,peer=None,ref=None,z=None,group=None,limit=None,maxlen=None,maxvia=None,sub=''):
  assert label not in out
  series=[]
  for g,h in zip(portions,portions[1:]):
   a,q=g['dst'].split('.');r,s=h['src'].split('.')
   if g['board']==h['board']:
    assert a==r and q!=s
    u=worlds[g['board']];assert u.bom[a]['fit']=='1',(a,label)
    series.append(f"{u.k}.{a} {u.bom[a]['value']}")
   else:assert a[2:]==r[2:] and q==s and a.startswith('J1')and r.startswith('J2')
  le,lb=[sum(r['len_mm']for r in portions if r['board']==k)for k in 'CB'];mm=le+lb
  v1,v2=[sum(via_count(r)for r in portions if r['board']==k)for k in 'CB']
  for r in portions:
   u=worlds[r['board']]
   lines.append(dict(signal=label,group=group,board=u.k,net=r['net'],start=r['src'],end=r['dst'],path_mm=r['len_mm'],vertical_mm=r['vertical'],launch_mm=r['launch'],off_path_mm=r['nonpath_mm'],sections=len(r['via']),via_sites=via_count(r)))
  p=dict(signal=label,protocol=proto,group=group,peer=peer,clock=ref,Z=z,skew_limit_mil=limit,length_limit_mm=round(maxlen*25.4,6)if maxlen else None,via_preference=maxvia,
   core_mm=round(le,6),carrier_mm=round(lb,6),total_mm=round(mm,6),core_hops=v1,carrier_hops=v2,from_pin=portions[0]['src'],last_board=portions[-1]['board'],to_pin=portions[-1]['dst'],series=' | '.join(series),other=sub)
  ds.append(p);out[label]=portions
 specs=rows(H/'Constraints/differential.csv')
 specs.append(dict(P='TYPEC0_SBU1',N='TYPEC0_SBU2',bus='DP_AUX'))
 for spec in specs:
  for f,h in [('P','N'),('N','P')]:
   n=spec[f];peer=spec[h];tag=spec['bus'];proto,z,sk,lenmax,vmax=vc(n,tag)
   j,=endpoint(c,n,{'J101','J102','J103','J104'});l=j.replace('J1','J2',1)
   src,=endpoint(c,n,{'U8'});core=segment(c,n,src,j)
   if n in singles:
    assert [l]==endpoint(b,'/BTB/'+n,{l.split('.')[0]})
    place(n,proto,[core],peer=peer,group='OPEN',sub='Core to open carrier socket only');continue
   target={'MIPI':{'J1','J14'},'HDMI_RX':{'J601'},'HDMI_TX':{'J16','J17'},'eARC':{'J16','J17'},'SATA':{'J39'},'PCIe2':{'J13'},'PCIe3':{'J19','J20'},'PCIe_REF':{'U26'} if 'PCIE30' in n else {'J13'},'USB2':{'J8','J9','J13'},'USB3':{'J8','J9'},'DP_AUX':{'J8'}}[proto]
   opts=connect(b,n,l,target)
   for opt in opts:
    extra='_'+opt[-1]['dst'].split('.')[1][0] if len(opts)>1 else ''
    clk=re.sub('D[0-3][PN]$','CLK'+f,n) if proto in ('HDMI_RX','MIPI')and 'CLK'not in n else None
    place(n+extra,proto,[core]+opt,peer+extra,clk,z,tag,sk,lenmax,vmax)
 for pre,jname in [('B09_M2PCIE_REF_CLK','J19'),('B09_PCIEx4_REF_CLK','J20')]:
  for pol,peer in [('P','N'),('N','P')]:
   n=pre+pol;j,=endpoint(b,n,{jname});p,=connect(b,n,j,{'U26'})
   place(n,'PCIe_REF',p,pre+peer,None,100,jname,12,6,2)
 for ch in range(4):
  for pol,peer in [('P','N'),('N','P')]:
   name=lambda x:'B04_MDI'+x+str(ch)+'_PHY1'
   n=name(pol);p0,=endpoint(b,n,{'U3'});p,=connect(b,n,p0,{'J7'})
   place(n,'MDI',p,name(peer),None,100,'MDI',None,None,None)
 for group,names in [('TX','TXCLK TXD0 TXD1 TXD2 TXD3 TXEN'),('RX','RXCLK RXD0 RXD1 RXD2 RXD3 RXDV_CRS'),('REF','MCLKINOUT'),('SD','CLK CMD D0 D1 D2 D3')]:
  for i,code in enumerate(names.split()):
   start='SDMMC_'if group=='SD' else 'GMAC0_';n=start+code;target='J24' if group=='SD'else 'U3'
   j,=endpoint(c,n,{'J104','J103'});l=j.replace('J1','J2',1)
   co,=connect(c,n,j,{'U8'},True);ba,=connect(b,n,l,{target})
   place(n,'SDMMC' if group=='SD'else'RGMII',co+ba,ref=(start+names.split()[0])if i else None,z=50,group=group,limit=120,maxlen=4 if group=='SD'else 5)
 for code,n in zip('CLK CMD DS D0 D1 D2 D3 D4 D5 D6 D7'.split(),('EMMC_CLKOUT FSPI_CLK_M0 NetR118_2 FSPI_D0_M0 FSPI_D1_M0 FSPI_D2_M0 FSPI_D3_M0 EMMC_D4 EMMC_D5 FSPI_CS0N_M0 EMMC_D7').split()):
  j,=endpoint(c,n,{'U11'});co,=connect(c,n,j,{'U8'},True)
  place('eMMC_'+code,'eMMC',co,ref=None if code=='CLK'else 'eMMC_CLK',z=50,group='eMMC',limit=120,maxlen=3.5,maxvia=2)
 for u in rows(H/'Constraints/LPDDR4X.csv'):
  n=u['soc_net'];m=u['dram_net'];r=u['series'];f=u['soc_pin'];j=u['dram_pin'];group=u['group'];cat=u['dram_fn']
  if r:
   s,=endpoint(c,n,{r});t,=endpoint(c,m,{r})
   path=[segment(c,n,f,s),segment(c,m,t,j)]
  else:path=[segment(c,n,f,j)]
  peer=None
  if 'diff'in u['Z_ohm']:peer=n[:-3]+('P' if n[-3]=='N'else'N')+n[-2:]
  place(n,'LPDDR4X',path,peer,z=int(u['Z_ohm'].split('-')[0]),group=group,sub=cat)
 lookup={r['signal']:r for r in ds}
 for r in ds:
  if r['peer']:assert lookup[r['peer']]['peer']==r['signal']
  if r['clock']:assert r['clock']in lookup
 save(c.s/'paths.csv',ds);save(c.s/'portions.csv',lines)
 wr(c.s/'walks.json',dict(sha256={k:t.sha for k,t in worlds.items()},signals=out))
 print('Signals',len(ds),'parts',len(lines),Counter(t['protocol']for t in ds))
 before=rows(final/'Verification/Propagation/path_delay.csv');errs=[]
 for r in before:
  new=sum(t['len_mm']for t in out[r['net']] if t['board']==r['board'])
  errs.append((abs(new-float(r['pad_to_pad_mm'])),r['net'],r['board']))
 print('Max saved path delta',sorted(errs,reverse=True)[:3])
if __name__=='__main__':allpaths()
