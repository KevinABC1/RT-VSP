"""Local quasi-static two-dimensional field estimate on a nonuniform finite-volume mesh.
Units are SI except the input geometry (mm). First-order screen, not a design guarantee.
"""
import math
import scipy.sparse as sp,numpy as np
from scipy.sparse.linalg import spsolve
from functools import lru_cache
eps_0=8.8541878128e-12
speed=299792458.
def subdiv(points,delta,scale=1.):
 pts=sorted(set(round(float(p),8)for p in points));ans=[pts[0]]
 for a,b in zip(pts,pts[1:]):
  n=math.ceil((b-a)/max(1e-6,delta((a+b)/2)/scale))
  ans.extend(np.linspace(a,b,max(1,n)+1)[1:])
 return np.asarray(ans)
def field(w,layer='outer',gap=None,h=None,t=None,er=None,coating=.010,er_mask=3.6,scale=1.,far=.55,er_far=4.41):
 outer=layer=='outer'
 if h is None:h=.0994 if outer else .1088
 if t is None:t=.035 if outer else .0152
 if er is None:er=4.1
 xlo=-2.0 if gap is None else 0.
 left=-w/2 if gap is None else gap/2;right=left+w;hi=(t+1.8)if outer else t+far
 mx=.20
 anchors=[xlo,2.0,left-.45,left-.18,left-.05,left-.015,left,left+.015,right-.015,right,right+.015,right+.05,right+.18,right+.45]
 xx=subdiv([q for q in anchors if xlo<=q<=2.0],lambda x:min(.079,.0038+min(abs(x-right),abs(x-left))*.064),scale)
 anchors=[-h,-h*.5,-.022,-.012,0,t*.5,t,t+.025,t+.09,t+.28,hi]
 if outer:anchors+=[coating,t+coating]
 yy=subdiv([r for r in anchors if -h<=r<=hi],lambda y:min(.074,.0033+min(abs(y-t),abs(y))*.08),scale)
 nx=len(xx);ny=len(yy)
 X,Y=np.meshgrid(xx,yy)
 # Air boundary at a finite, large distance. Differential odd symmetry gives a zero-potential midplane.
 signal=(X>=left-1e-9)&(X<=right+1e-9)&(Y>=-1e-9)&(Y<=t+1e-9)
 ref=(abs(X-xx[0])<1e-9)|(abs(X-xx[-1])<1e-9)|(abs(Y-yy[0])<1e-9)|(abs(Y-yy[-1])<1e-9)
 assert not np.any(signal&ref)
 unknown=~(ref|signal)
 Xc,Yc=np.meshgrid((xx[:-1]+xx[1:])*.5,(yy[:-1]+yy[1:])*.5)
 ergrid=np.where(Yc<0,er,1.0 if outer else er_far)
 if outer:ergrid[(Yc>0)&((Yc<coating)|((Xc>=left-coating)&(Xc<=right+coating)&(Yc<t+coating)))]=er_mask
 dx=np.diff(xx)[None,:];dy=np.diff(yy)[:,None]
 nodes=np.arange(nx*ny).reshape(ny,nx)
 h1=np.r_[nodes[:,:-1].ravel(),nodes[:-1,:].ravel()];h2=np.r_[nodes[:,1:].ravel(),nodes[1:,:].ravel()]
 def solve(e):
  ex=e*dy/dx*.5;ey=e*dx/dy*.5
  a=np.r_[(np.pad(ex,((1,0),(0,0)))+np.pad(ex,((0,1),(0,0)))).ravel(),(np.pad(ey,((0,0),(1,0)))+np.pad(ey,((0,0),(0,1)))).ravel()]
  L=sp.coo_matrix((np.r_[a,a,-a,-a],(np.r_[h1,h2,h1,h2],np.r_[h1,h2,h2,h1])),shape=(nx*ny,nx*ny)).tocsr()
  un=unknown.ravel();u=signal.astype(float).ravel()
  u[un]=spsolve(L[un,:][:,un].tocsc(),-(L@u)[un])
  return np.dot(a,(u[h2]-u[h1])**2)*eps_0
 c0=solve(1.0);ca=solve(ergrid)
 v=speed*math.sqrt(c0/ca)
 return dict(effective_er=round(ca/c0,6),delay_ps_mm=round(1e9/v,6),Z_ohms=round((2 if gap else 1)/(ca*v),4),nodes=nx*ny)
