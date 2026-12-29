"""Route-length and quasi-static field screens for the full active channel set."""
from ci_fields import *
import statistics
def fnum(a):return None if a==''or a is None else float(a)
def timing():
 ds=rows(si/'paths.csv');table={a['signal']:a for a in ds}
 walks=rd(si/'walks.json')
 gs={k:Geo(k)for k in 'CB'}
 assert all(walks['sha256'][k]==gs[k].sha for k in 'CB')
 sig=walks['signals']
 pair_geom=defaultdict(list)
 for n,paths in sig.items():
  for u in paths:
   for l,i,d,a,b,w in u['traces']:
    if d>1.e-6:pair_geom[n,u['board'],l].append((LineString([a,b]),w))
 tree={key:(STRtree([t[0]for t in el]),np.array([t[1]for t in el])) for key,el in pair_geom.items()}
 @lru_cache(None)
 def base(k,l,w,is_pair):
  cases=[mode(k,l,w,gap)for gap in gaps]if is_pair else [mode(k,l,w)]
  return [np.array([u['Z_ohms']for u in cases]),np.array([u['delay_ps_mm']for u in cases])]
 # Link by SoC ball and memory identity only. AD fields are a hypothesis for package flight time.
 pkg={r['ball']:r for r in rows(K/'Constraints/DDR_package.csv')}
 assert len(pkg)==136
 res=[];stats=[];delay={};profile=defaultdict(list)
 for a in ds:
  n=a['signal'];group=a['group'];other=a['peer'];p=a['protocol'];z=fnum(a['Z'])
  board=0.;coupled=0.;total=0;void=0.;zin=0.;zlo=math.inf;zhi=0;midz=0;vd=0;ideals=0.;off=0.;cv=0;vertical=0.;walk=sig[n]
  for u in walk:
   k=u['board'];g=gs[k];per=Counter();length=0;mean=Counter();ls=Counter()
   for l,i,d,x,y,w in u['traces']:
    if d<1e-6:continue
    length+=d;per[l]+=d;total+=d
    zvals,v=base(k,l,w,bool(other))
    dist=None;num=max(1,math.ceil(d/.12))
    if other:
     if (other,k,l) in tree:
      near,width=tree[other,k,l]
      xy=np.linspace(x,y,num*2+1)[1::2]
      indices,sp=near.query_nearest(sh.points(xy),return_distance=True,all_matches=False)
      dist=np.full(num,1.5);dist[indices[0]]=np.maximum(.085,sp-w*.5-width[indices[1]]*.5)
      coupled+=d*float(np.mean(dist<.4))
     else:dist=np.array([1.5])
     zv=np.interp(dist,gaps,zvals);vel=np.interp(dist,gaps,v)
    else:zv=zvals;vel=v
    dt=d*float(vel.mean());board+=dt;ideals+=d*v[-1]
    mz=float(zv.mean());midz+=d*mz
    zlo=min(zlo,float(zv.min()));zhi=max(zhi,float(zv.max()))
    if z:
     nearz=float(np.mean(np.abs(zv-z)<=.1*z));zin+=d*nearz
    else:nearz=None
    mean[l]+=dt;ls[l]+=d
    stats.append(dict(signal=n,board=k,layer=l,track=i,net=u['net'],width_mm=w,len_mm=d,gap_mean_mm=round(float(np.mean(np.minimum(dist,1.5))),6)if other else None,estimated_Z_ohm=round(mz,4),target=z,on_target_fraction=round(nearz,4)if z else None,delay_ps=round(dt,5)))
    profile[n].append((k,l,d,mz,dt))
   for ls0,dx in u['by_layer'].items():
    ll=int(ls0);adj=max(0,dx-per[ll]);cv+=adj
    vj=mean[ll]/ls[ll] if ls[ll]>1e-6 else math.sqrt(4.1)*1e9/299792458.
    board+=adj*vj;ideals+=adj*vj
   for ref,s,e,x,y in u['via']:
    bot,top=min(s,e),max(s,e)
    for l0 in range(bot-1,top-1):
     d=g.depth[l0+1]-g.depth[l0];er=g.st['dielectrics'][l0][2];tm=d*math.sqrt(er)*1e9/299792458.
     board+=tm;ideals+=tm;vd+=tm;vertical+=d
   assert not u['pins'] or u['vertical']>=0.
   if u['pins']:
    for _,s,e in u['pins']:
     d=abs(g.depth[s-1]-g.depth[e-1]);vt=d*math.sqrt(4.1)*1e9/299792458.
     board+=vt;ideals+=vt;vd+=vt;vertical+=d
   off+=u['nonpath_mm']
  assert abs(total+cv+vertical-float(a['total_mm']))<.0001,(n,total,cv,vertical)
  package=None
  if p=='LPDDR4X':
   val=pkg[a['from_pin'].split('.')[1]]
   assert val['net']==n
   package=float(val['delay_ps'])
  delay[n]=dict(board_ps=board,package_ps=package or 0,total_ps=board+(package or 0),uncoupled_ps=ideals+(package or 0))
  sites=int(a['core_hops'])+int(a['carrier_hops']);limit=fnum(a['length_limit_mm']);maxvia=fnum(a['via_preference'])
  res.append(dict(signal=n,protocol=p,group=group,peer=other,clock=a['clock'],start_pin=a['from_pin'],end_board=a['last_board'],end_pin=a['to_pin'],mm=float(a['total_mm']),max_mm=limit,length_over=(float(a['total_mm'])>=limit)if limit else None,via_sites=sites,via_preference=maxvia,via_advisory=(sites>maxvia)if maxvia!=None else None,USB2_gt6=(sites>6) if p=='USB2'else None,vertical_mm=round(vertical,6),trace_mm=round(total,6),junction_mm=round(cv,6),other_track_mm=round(off,6),Z_target=z,Z_avg=round(midz/total,3),Z_min=round(zlo,3),Z_max=round(zhi,3),in_band_trace_pct=round(zin/total*100,2)if z else None,pair_gap_lt_400um_pct=round(coupled/total*100,2)if other else None,pcb_ps=round(board,5),via_ps=round(vd,4),inferred_package_ps=round(package,5)if package else None,estimated_sum_ps=round(board+(package or 0.),5),approx_isolated_ps=round(ideals+(package or 0.),5)))
 save(si/'signals.csv',res);save(si/'segments.csv',stats)
 checks=[]
 def compare(what,n1,n2,limit,unit='mm',strict=True):
  n1=[n1] if isinstance(n1,str)else n1;n2=[n2]if isinstance(n2,str)else n2
  def t(fn):return abs(statistics.mean(fn(n)for n in n1)-statistics.mean(fn(n)for n in n2))
  mm=t(lambda n:float(table[n]['total_mm']));ps=t(lambda n:delay[n]['total_ps']);pcb=t(lambda n:delay[n]['board_ps']);isol=t(lambda n:delay[n]['uncoupled_ps'])
  value={'mm':mm,'ps':ps}[unit]
  checks.append(dict(protocol=table[n1[0]]['protocol'],case=what,a=' '.join(n1),b=' '.join(n2),delta_mm=round(mm,6),board_only_ps=round(pcb,5),estimated_delta_ps=round(ps,5),uncoupled_delta_ps=round(isol,5),limit=limit,units=unit,outside=(value>=limit if strict else value>limit)if limit else None,margin=round(limit-value,5)if limit else None))
 seen=set()
 for a in ds:
  p=a['protocol'];n=a['signal'];peer=a['peer'];clk=a['clock'];limit=fnum(a['skew_limit_mil'])
  if p in ('LPDDR4X','NC'):continue
  if peer and n not in seen:
   seen.update([peer,n]);compare('intra_pair',n,peer,round(.0254*limit,8)if limit!=None else None)
  if clk:
   compare('data_to_clk',n,clk,.3048 if p=='MIPI' else 12.192 if p=='HDMI_RX'else limit*.0254)
 for code in ('HDMI_TX0','HDMI_TX1'):
  sub=[t for t in ds if t['group']==code and t['protocol']=='HDMI_TX']
  sub.sort(key=lambda t:float(t['total_mm']))
  compare('lane_span',sub[-1]['signal'],sub[0]['signal'],12.192)
 for ch in 'ABCD':
  ca=ch+'_CA';keys=[r['signal']for r in ds if r['group']==ca];clk=[n for n in keys if '_CLK'in n];assert len(clk)==2
  compare('CK_pair',clk[0],clk[1],1.,'ps',False)
  for t in keys:
   if t not in clk:compare('CA_to_CK',t,clk,16.,'ps',False)
  for j in (0,1):
   keys=[r['signal']for r in ds if r['group']==ch+'_D'+str(j)]
   dqs=[n for n in keys if 'DQS'in n];assert len(dqs)==2
   compare('DQS_pair',dqs[0],dqs[1],1.,'ps',False)
   compare('DQS_to_CK',dqs,clk,40.,'ps',False)
   for t in keys:
    if t not in dqs:compare('DQ_DM_to_DQS',t,dqs,16.,'ps',False)
 save(si/'timing.csv',checks)
 save(si/'timing_attention.csv',[t for t in checks if t['outside']],list(checks[0]))
 print('timing',Counter(t['case'] for t in checks),Counter(t['case'] for t in checks if t['outside']))
 print('maxes',[(k,max(round(t['estimated_delta_ps'],3) for t in checks if t['case']==k))for k in ('CK_pair','CA_to_CK','DQS_pair','DQS_to_CK','DQ_DM_to_DQS')])
 print('length',Counter(r['protocol']for r in res if r['length_over']),'via advisory',Counter(r['protocol']for r in res if r['via_advisory']))
 wr(si/'timing_summary.json',dict(board_hash=walks['sha256'],paths=len(res),portions=len(rows(si/'portions.csv')),segments=len(stats),length_outside=sum(bool(t['length_over'])for t in res),via_recommendation=sum(bool(t['via_advisory'])for t in res),timing_rows=len(checks),timing_outside=sum(bool(t['outside']) for t in checks),limits_skipped=sum(t['limit']is None for t in checks),DDR_package_model='Inferred RK3588 pad fields, no DRAM model; model-based flags only',vendor_signoff=False))
if __name__=='__main__':timing()
