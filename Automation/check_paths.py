"""Independent point-to-point check for the 16 connections on RT-VSP. Reads KiCad 10 native routing.
Uses saved pad positions tied to the same PCB digest. No edits to KiCad files.
This supplements, not replaces, native KiCad DRC and schematic parity checks.
"""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,csv,json,hashlib,math,re,heapq
def req(test,item):
    if not test:raise RuntimeError(str(item))
def js(p):return json.loads(p.read_text('utf-8-sig'))
def table(p):
    with p.open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def read_route(base):
    v=base/'Verification'
    f=base/'CoreBoard/RTVSP_CoreBoard.kicad_pcb'
    raw=f.read_bytes()
    a=js(v/'C_audit.json')
    req(hashlib.sha256(raw).hexdigest()==a['sha'],'Edited PCB, need fresh pad and audit data')
    pads=table(v/'C_board_pads.csv')
    manifest=table(v/'closed_16.csv')
    original=js(v/'C_16_baseline.json')
    req(original['base']=='E8ZY' and original['after']==0 and original['before']==16,'Historical board transition')
    expected={k for k,b,c in original['changed'] if b==1 and c==0}
    req(len(manifest)==len(expected)==16 and {r['net']for r in manifest}==expected,'Transition set')
    stack=js(base/'Constraints/stack8.json')
    origin=js(v/'outline.json')['origin_kicad_mm']
    labels=stack['layers'];z=stack['centres']
    req(len(labels)==len(z)==8,'Layer count')
    net={n:[]for n in expected}
    objects=re.findall(r'\n\t\((segment|via|arc)[^\n]*\n(.*?)\n\t\)',raw.decode('utf8'),re.S)
    req(len(objects)==a['tracks_and_vias'],'KiCad route block count')
    def field(t,name):return re.search(r'\('+name+r' ([^)]+)\)',t).group(1)
    def pos(t,name):return tuple(round(float(w)-o,6)for w,o in zip(field(t,name).split(),origin))
    for kind,txt in objects:
        name=field(txt,'net').strip('"')
        if name not in net:continue
        uuid=field(txt,'uuid').strip('"')
        if kind=='segment':
            k=labels.index(field(txt,'layer').strip('"'))
            p=(k,*pos(txt,'start'));q=(k,*pos(txt,'end'))
            net[name].append((kind,p,q,float(field(txt,'width'))/2,uuid))
        elif kind=='via':
            r,s=sorted(labels.index(x)for x in re.findall(r'"([^"]+)"',field(txt,'layers')))
            at=pos(txt,'at')
            net[name].append((kind,(r,*at),(s,*at),float(field(txt,'size'))/2,uuid))
        else:raise ValueError('Unsupported arc')
    output=[];complete=[]
    for info in manifest:
        n=info['net'];items=net[n]
        edges=defaultdict(list);touch=defaultdict(float);holes={}
        def link(p,q,dist,idx):
            edges[p].append((q,dist,idx));edges[q].append((p,dist,idx))
        for kind,p,q,r,idx in items:
            touch[p]=max(touch[p],r);touch[q]=max(touch[q],r)
            if kind=='segment':link(p,q,math.dist(p[1:],q[1:]),idx)
            else:
                holes[idx]=(z[q[0]]-z[p[0]],p[1:])
                for k in range(p[0],q[0]):
                    link((k,*p[1:]),(k+1,*p[1:]),z[k+1]-z[k],idx)
        padlinks=[]
        for row in [r for r in pads if r['net']==n]:
            at=(float(row['x']),float(row['y']));layer=labels.index(row['side']+'.Cu')
            idx=row['ref']+'.'+row['pin']
            w,h=float(row['width'])/2,float(row['height'])/2
            req(row['type']=='smd'and float(row['deg'])%180==0,n)
            node=(layer-20,*at)
            padlinks.append((layer,idx,node))
            for xy,r in touch.items():
                if xy[0]!=layer:continue
                dist=math.dist(at,xy[1:])
                if row['shape']=='circle':gap=dist-w
                else:
                    req(row['shape']=='rect',idx)
                    gap=math.hypot(max(0,abs(at[0]-xy[1])-w),max(0,abs(at[1]-xy[2])-h))
                if gap<r-1e-7:link(node,xy,dist,idx)
        padlinks.sort()
        req([r[1]for r in padlinks]==[info['device'],info['contact']],n+' pin identity')
        start,stop=[r[2] for r in padlinks]
        best={start:0.};prev={};todo=[(0.,start)]
        while todo:
            cost,p=heapq.heappop(todo)
            if best.get(p)!=cost:continue
            for q,delta,uid in edges[p]:
                if cost+delta<best.get(q,float('inf')):
                    best[q]=cost+delta;prev[q]=(p,delta,uid)
                    heapq.heappush(todo,(cost+delta,q))
        req(stop in best,n+' no physical path')
        u=stop;path=[]
        while u!=start:
            p,d,uid=prev[u]
            path.append((p,u,d,uid));u=p
        path.reverse()
        used=Counter()
        for p,q,dist,uid in path:used[uid]+=dist
        missed=[idx for _,_,_,_,idx in items if idx not in used]
        req(not missed,(n,'unused route object',missed[:2]))
        req(len(holes)==int(info['via_sections'])and len({c for _,c in holes.values()})==int(info['transition_sites']),n+' vias')
        stub=[max(0,d-used[uid])for uid,(d,c) in holes.items()]
        delta=best[stop]-float(info['core_length_mm'])
        # A bend drawn over a filled via can have a longer editor polyline
        # than the pad-to-pad route through its circle. Both readings are kept.
        radii={idx:r for kind,p,q,r,idx in items if kind=='via'}
        deductions={}
        for order in (path,[(q,p,d,uid) for p,q,d,uid in reversed(path)]):
            for j,(start1,end1,dist1,key) in enumerate(order):
                if key not in radii:continue
                length=0.;within=[]
                for p,q,d,uid in order[j+1:]:
                    if p[0]!=q[0] or p[0]!=end1[0]:break
                    chord=math.dist(end1[1:],q[1:])
                    if chord>radii[key]+1e-7:break
                    within.append(uid);length+=d
                    if length-chord>1e-7:deductions[key,end1]=(length-chord,within[:])
        corr=sum(z[0] for z in deductions.values())
        req(abs(delta-corr)<.00001,(n,delta,corr,deductions))
        nc=sum(1 for k in stub if k>1e-6)
        output.append([n,info['device'],info['contact'],len(items)-len(holes),len(holes),len(set(c for d,c in holes.values())),round(best[stop],6),round(delta,7),nc,round(max(stub),6),round(corr,7),round(best[stop]-corr,6)])
        for i,(p,q,dist,uid)in enumerate(path):
            complete.append([n,i+1,uid,'pad' if p[0]<0 or q[0]<0 else ('via' if uid in holes else 'track'),labels[p[0]%20],*p[1:],labels[q[0]%20],*q[1:],round(dist,8)])
    return output,complete
def check(base,write=False):
    out,detail=read_route(base)
    for file,header,rr in [('path_check_16','net source contact tracks via_sections transitions length_mm two_methods_delta_mm partial_barrels largest_unused_depth_mm in_land_bend_mm shortest_copper_mm',out),('path_nodes_16','net sequence uuid_or_pin kind layer1 x1 y1 layer2 x2 y2 length_mm',detail)]:
        p=base/'Verification'/(file+'.csv')
        if write:
            req(not (base/'SHA256SUMS.txt').exists(),'sealed')
            with p.open('w',encoding='utf-8-sig',newline='')as f:
                w=csv.writer(f);w.writerow(header.split());w.writerows(rr)
        req([list(r.values())for r in table(p)]==[list(map(str,r))for r in rr],file+' changed')
    print('16 pad-to-pad paths checked from native tracks,',sum(r[3]for r in out),'track segments,',sum(r[4]for r in out),'vias,',sum(r[8]for r in out),'partially traversed barrels, max unused centre depth',max(r[9]for r in out),'mm.',flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[1])
    opt=ap.parse_args();check(opt.project.resolve())
