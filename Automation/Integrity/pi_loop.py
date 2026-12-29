"""Joint DC load-sharing across 4V and ground. Use one extracted matrix per geometry and pitch."""
from pi_mesh import *
import time
BOARD_CURRENT={'U1':2.2,'U3':.55,'U5':.55,'U6':.55,'U7':.15}
def loads_c(g,n,currents=BOARD_CURRENT):
 return splitload(g,n,{k+'[.].+':v for k,v in currents.items()})
def cache(z):
 N=z.next
 i=np.array([a[0] for a in z.links],int);j=np.array([a[1] for a in z.links],int);w=np.array([a[2] for a in z.links])
 z.parts.append((np.r_[i,i,j,j],np.r_[i,j,i,j],np.r_[w,-w,-w,w]))
 a,b,g=(np.concatenate(s)for s in zip(*z.parts));z.parts=[]
 A=sp.coo_matrix((g,(a,b)),shape=(N,N)).tocsr();A.sum_duplicates();A.eliminate_zeros()
 return A
def dc(A,names,sources,loads,pairs,r_mohm):
 n=A.shape[0];a=np.array([names[x]for x in sources],dtype=int);c=np.array([names[x]for x in loads],int)
 u=np.array([names[x]for x,_ in pairs],int);v=np.array([names[y] for _,y in pairs],int)
 w=np.full(len(pairs),1000/r_mohm)
 M=A+sp.coo_matrix((np.r_[w,-w,-w,w],(np.r_[u,u,v,v],np.r_[u,v,u,v])),shape=A.shape).tocsr()
 _,comp=connected_components(M,directed=False);main=np.isin(comp,comp[a])
 assert main[c].all(),(len(a),len(c),main[c].sum())
 mask=main.copy();mask[a]=False
 y=M[mask,:][:,mask].tocsc()
 rhs=np.zeros(n);np.add.at(rhs,c,list(loads.values()))
 V=np.zeros(n)
 if n>320000:
  try:
   from cvxopt import cholmod,spmatrix,matrix
   low=sp.tril(y,format='coo')
   h=spmatrix(low.data,low.row,low.col,y.shape)
   f=matrix(rhs[mask]);cholmod.linsolve(h,f)
   V[mask]=np.asarray(f).ravel()
  except ImportError:
   V[mask]=splu(y,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=.001).solve(rhs[mask])
 else:V[mask]=splu(y,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=.001).solve(rhs[mask])
 R=M@V-rhs
 assert max(abs(R[mask]))<.00002 and abs(-R[a].sum()-rhs.sum())<.00002
 I=w*(V[v]-V[u])
 return dict(amps=float(rhs.sum()),max_load_mV=round(float(V[c].max()*1000),6),weighted_drop_mV=round(float(np.dot(rhs,V)/rhs.sum()*1000),6),loss_mW=round(float(np.dot(rhs,V)*1000),6),residual_A=float(max(abs(R[mask]))),nodes=n,pins=[(p,round(float(V[x]*1000),6))for p,x in zip(loads,c)],contacts=[(b0,c0,round(float(y0),7))for (b0,c0),y0 in zip(pairs,I)])
def joined(n,pitch):
 start=time.time();z=Model();c=Geo('C');b=Geo('B')
 link=[('B.'+t['carrier']+'.'+t['pin'],'C.'+t['core']+'.'+t['pin'])for t in rows(final/'Verification/assembled400.csv') if t['core_net']==n]
 assert len(link)==(146 if n=='GND'else 18)
 dst=loads_c(c,n)
 feed=['L3.2'] if n!='GND'else ['U2.10','U2.2']
 c_term=set(dst);b_term=set(feed)
 c_term.update([t[2:]for _,t in link]);b_term.update([t[2:]for t,_ in link])
 if n=='GND':
  b_term.update(['J5.2','J5.3','U1.1','U31.1','U32.1','U17.1','U25.1','U28.1','U43.1','J9.4','J9.7','J9.13','J8.A1','J8.A12','J8.B1','J8.B12'])
  c_term.update(terminals(c,n,'U(8|9|10|11)[.].+'))
 for g,ts in ((b,b_term),(c,c_term)):
  term=sorted(ts)
  assert not set(term)-{dots(g.pads[i]) for i in g.pnet[n]},(g.k,ts-{dots(g.pads[i]) for i in g.pnet[n]})
  z.build(g,n,term,pitch);print(g.k,n,'nodes',z.next,'mesh time',round(time.time()-start,1),flush=True)
  z.nodes=[]
 A=cache(z)
 folder=W/'loop';folder.mkdir(exist_ok=True)
 ret={}
 def case(name,src,loads,r):
  res=dc(A,z.names,src,loads,link,r)
  peak=max(abs(t[2])for t in res['contacts']);total=sum(t[2] for t in res['contacts'])
  if name.startswith('cross'):assert abs(total-res['amps'])<.0001
  res.update(r_mohm=r,contact_peak_A=peak,contact_sum_A=round(total,6))
  ret[name]=res;print(name,res['max_load_mV'],peak,round(time.time()-start,1),flush=True)
  wr(folder/(n+f'_{pitch}.json'),dict(C=c.sha,B=b.sha,cases=ret))
 for rc in ([5,15,40] if n!='GND' or pitch>.4 else [40]):
  case('cross_'+str(rc),['B.'+t for t in feed],{'C.'+x:y for x,y in dst.items()},rc)
 if n=='GND' and pitch>.4:
  case('input',['B.J5.2','B.J5.3'],{'B.'+k:v for k,v in splitload(b,n,{'U2[.](10|2)':1.50,'U1[.]1':.25,'U(17|25|28|31|32|43)[.]1':25/12-1.75}).items()},40)
  case('usb',['B.U1.1'],{'B.'+k:v for k,v in splitload(b,n,{'J8[.](A|B)(12|1)':.9,'J9[.](4|7)':.90,'J9[.]13':.5}).items()},40)
  # Linear superposition: PMIC ground at U1.69 common to five domains. Other rails at U3/U5/U6 GND.
  for ref in ['U1','U3','U5','U6']:
   case(ref,['C.'+t for t in terminals(c,n,ref+'[.].+')],{'C.'+k:v for k,v in splitload(c,n,{'U8[.].+':1.0}).items()},40)
def collect():
 allrows=[];pins=[];loads=[];resd={}
 for n,steps in [('VCC4V0_SYS',[.20,.10]),('GND',[.55,.37])]:
  for pitch in steps:
   t=rd(W/'loop'/(n+f'_{pitch}.json'))
   assert all(sha(q(k,final,'.kicad_pcb'))==t[k]for k in 'CB')
   for test,row in t['cases'].items():
    val=dict(net=n,mesh=pitch,case=test,**{k:v for k,v in row.items()if k not in ('pins','contacts')});allrows.append(val)
    resd[n,pitch,test]=row
    loads.extend(dict(net=n,mesh=pitch,case=test,pin=k,mV=x)for k,x in row['pins'])
    pins.extend(dict(net=n,mesh=pitch,case=test,carrier=b,core=c,I_from_B_A=a,abs_A=abs(a),over_500mA=abs(a)>.5)for b,c,a in row['contacts'])
 save(PI/'loop_mesh.csv',allrows);save(PI/'loop_contact.csv',pins);save(PI/'loop_terminals.csv',loads)
 ret=[]
 for r in rows(PI/'dc_results.csv'):
  if r['scenario']!='individual_stress':continue
  gnd={'VDD_CPU_BIG0_S0':'U3','VDD_CPU_BIG1_S0':'U5','VDD_NPU_S0':'U6'}.get(r['net'],'U1')
  p=resd['GND',.55,gnd]
  ret.append(dict(rail=r['net'],reg=gnd,A=r['I_A'],forward_mV=r['drop80_mV'],ground_model_mV=round(float(r['I_A'])*p['max_load_mV'],6),sum_of_maxima_mV=round(float(r['drop80_mV'])+float(r['I_A'])*p['max_load_mV'],6)))
 save(PI/'core_loop.csv',ret)
 for rc in (5,15,40):
  f=resd['VCC4V0_SYS',.10,'cross_'+str(rc)];r=resd['GND',.37 if rc==40 else .55,'cross_'+str(rc)]
  print('4V loop,',rc,'mOhm peak A',f['contact_peak_A'],'fwd mV',f['max_load_mV'],'GND mV',r['max_load_mV'])
if __name__=='__main__':
 for k in sys.argv[1:] or ['v4','ref','collect']:
  if k=='v4':
   for t in [.20,.10]:joined('VCC4V0_SYS',t)
  if k=='ref':
   for t in [.55,.37]:joined('GND',t)
  if k=='collect':collect()
