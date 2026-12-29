"""Audit exported routing estimates. Checks arithmetic and native hashes only. No EM solver or third-party packages."""
import csv, hashlib, json, math, argparse
from pathlib import Path

def verify(root):
    root=Path(root)
    v=root/'Verification'
    sub=v/'Propagation'
    def table(path):
        with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
    def js(path):return json.loads(path.read_text(encoding="utf-8-sig"))
    def req(ok,what):
        if not ok:raise ValueError(what)
    def close(x,y,eps=0.000022):req(abs(float(x)-float(y))<=eps, (x,y))
    model=js(sub/'layer_model.json')
    req(model["screen_only"] and model["tag"]==js(root/'baseline.json')['label'], 'Revision')
    dp=js(v/'DPHY_copper.json')
    for side,b in [('C','CoreBoard'),('B','CarrierBoard')]:
        raw=(root/b/('RTVSP_'+b+'.kicad_pcb')).read_bytes()
        req(model['pcb_sha256'][side]==dp['sha'][side]==hashlib.sha256(raw).hexdigest(),b+' changed')
    names={n for n in dp['paths']}
    req(len(names)==20,'MIPI legs')
    endpoints={x['net']:x for x in table(v/'path_check_16.csv')}
    req(len(endpoints)==16,'16 repaired traces')
    usb={'TYPEC1_SSRX2P','TYPEC1_SSRX2N'}
    names.update(usb)
    lengths={(r[0],r[1]):r[6]for r in dp['legs']}
    for n in usb:lengths['C',n]=endpoints[n]['length_mm']
    keys=['nominal_ps','isolated_ps','fixed_gap_ps']
    times={}
    data=table(sub/'path_delay.csv')
    req(len(data)==42,'Board-specific legs')
    for r in data:
        k=(r['board'],r['net'])
        req(k in lengths and k not in times,'Path '+str(k))
        d=sum(float(r[q])for q in ['outer_mm','inner_mm','residual_mm','via_mm'])
        close(d,r['pad_to_pad_mm'])
        close(d,lengths[k])
        if k[0]=='C' and k[1] in endpoints:close(d,endpoints[k[1]]['length_mm'])
        t=[float(r[q])for q in keys]
        req(all(math.isfinite(x) and x>0 for x in t),'Delay for '+str(k))
        req(model['delays'][k[1]][k[0]]==t,'Model export '+str(k))
        times[k]=t
    req(set(times)==set(lengths),'Missing route')
    def total(n,i):return sum(times[s,n][i]for s in ('C' if n in usb else 'CB'))
    def delta(n1,n2,i):return total(n1,i)-total(n2,i)
    stems={n[:-1]for n in names}
    pairs=table(sub/'leg_skew.csv')
    req(len(pairs)==len(stems)==11 and {p['pair']for p in pairs}==stems,'Pair list')
    for p in pairs:
        k=p['pair']
        for i,z in enumerate(['P_minus_N_ps','isolated_ps','fixed_gap_ps']):close(p[z],delta(k+'P',k+'N',i))
    rows=table(sub/'clock_skew.csv')
    req(len(rows)==8 and {r['lane']for r in rows}=={k for k in stems if 'CLK'not in k and not k.startswith('TYPEC')},'Lanes')
    for r in rows:
        name=r['lane'];clk=name[:-2]+'CLK'
        for i,z in enumerate(['nominal_mean_ps','isolated_mean_ps','fixed_gap_mean_ps']):
            pn=[delta(name+t,clk+t,i)for t in 'PN']
            close(r[z],sum(pn)*.5)
            if i==0:
                for t,val in zip('PN',pn):close(r[t+'_minus_same_clock_ps'],val)
    print('Checked 42 board legs, 11 pairs and 8 lane-to-clock results against board hashes and length tables. No SI or hardware sign-off.')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[1])
    verify(ap.parse_args().project)
