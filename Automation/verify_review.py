"""Offline design review. Python 3.9+ stdlib. No edits to delivered KiCad files."""
from pathlib import Path
import argparse,csv,hashlib,json,subprocess,tempfile,shutil,re
from collections import Counter
import xml.etree.ElementTree as ET

def require(ok,msg):
    if not ok:
        raise RuntimeError(str(msg))
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda:f.read(1024*1024),b''):
            h.update(c)
    return h.hexdigest()
def read(p):
    return json.loads(p.read_text('utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def xml(p):
    nets=ET.parse(p).findall('nets/net')
    return {n.get('name'):sorted(z.get('ref')+'.'+z.get('pin') for z in n.findall('node')) for n in nets}

def inspect(base):
    mark=base/'SHA256SUMS.txt'
    if mark.is_file():
        entries=mark.read_text('utf8').splitlines()
        for line in entries:
            h,f=line.split('  ',1)
            p=(base/f).resolve()
            require(base in p.parents and p.is_file() and digest(p)==h,'Manifest mismatch '+f)
        print('SHA256 entries checked',len(entries),flush=True)
    else:
        print('No SHA256SUMS.txt, checking individual snapshots',flush=True)
    v=base/'Verification'
    contacts=rows(v/'assembled400.csv')
    require(len(contacts)==len(set((a['core'],a['pin']) for a in contacts))==400,'Duplicate or missing contact')
    require(len(set((a['carrier'],a['pin']) for a in contacts))==400,'Duplicate carrier pin')
    require(all(abs(float(x['offset_mm']))<0.00001 for x in contacts),'BTB projection')
    require(sum(a['type']=='used' for a in contacts)==376,'active count')
    nets={}
    for k,name in [('C','CoreBoard'),('B','CarrierBoard')]:
        p=base/name/('RTVSP_'+name+'.kicad_pcb')
        a=read(v/(k+'_audit.json'))
        z=read(v/(k+'_connectivity.json'))
        require(digest(p)==z['summary']['sha256']==a['sha'],name+' review mismatch')
        require(not any([a['lost'],a['unclaimed'],a['drc'],a['after'],a['parity']]),'Audit failed')
        n=xml(v/(k+'_test.xml'))
        nc=lambda x:x.startswith('unconnected-(')
        m={t:set(q) for t,q in n.items() if not nc(t)}
        require(m.keys()==z['groups'].keys(),name+' net names')
        for net,g in z['groups'].items():
            require(len(g)==1 and set(g[0])==m[net],name+' terminal mismatch '+net)
        nets[k]=n
        listing=rows(v/(k+'_board_pads.csv'))
        require(Counter((r['net'],r['ref']+'.'+r['pin']) for r in listing if not nc(r['net']))==
                Counter((net,r) for net,g in z['groups'].items() for r in g[0]),name+' pad map')
        require(set((r['net'].replace('{slash}','/'),r['ref']+'.'+r['pin']) for r in listing if nc(r['net']))==
                set((t,i) for t,q in n.items() if nc(t) for i in q),name+' NC set')
        models=re.findall(r'\(model\s+"([^"]+)"',p.read_text('utf8'))
        for model in set(models):
            f=(p.parent/model.replace('$'+'{KIPRJMOD}/','')).resolve()
            require(base in f.parents and f.is_file(),model)
        print(name,len(m),'named nets,',len(n)-len(m),'schematic NCs,',len(models),'3D references',flush=True)
    for row in contacts:
        for k,side in [('C','core'),('B','carrier')]:
            require(row[side]+'.'+row['pin'] in nets[k][row[side+'_net'].replace('{slash}','/')],row)
        require((row['type']=='NC' and all(row[key+'_net'].startswith('unconnected-(') for key in ['core','carrier'])) or
                (row['type']=='used' and row['core_net']==row['carrier_net']) or
                (row['type']=='core_only' and row['carrier_net']=='/BTB/'+row['core_net'] and nets['B'][row['carrier_net']]==[row['carrier']+'.'+row['pin']]),row)
    opens={u['carrier_net']:u['carrier']+'.'+u['pin'] for u in contacts if u['type']=='core_only'}
    require(len(opens)==10 and opens=={r['carrier_local_net']:r['carrier_socket'] for r in rows(v/'reserved_10.csv')},'Reserved contacts')
    require(opens=={n:t[0] for n,t in nets['B'].items() if not nc(n) and len(t)==1},'Unexpected single pin')
    require(sum(u['type']=='NC' for u in contacts)==14,'Both-sides NC count')
    print('BTB contacts checked',len(contacts),'including 10 local intentional opens',flush=True)
    return nets

def run(base,exe,extended,nets):
    # Work with disposable project copies. All tool-created sidecars remain there.
    v=base/'Verification'
    with tempfile.TemporaryDirectory(prefix='rtvsp_verify_') as tmp:
        root=Path(tmp)
        for folder in ('CoreBoard','CarrierBoard','Libraries','Models3D'):
            shutil.copytree(base/folder,root/folder,ignore=shutil.ignore_patterns('*.lck','*.kicad_prl','*backups*'))
        def cli(*args):
            r=subprocess.run([exe,*map(str,args)],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            require(r.returncode==0,r.stdout.decode('utf8','replace')[-2048:])
        for k,name in [('C','CoreBoard'),('B','CarrierBoard')]:
            q=root/name/('RTVSP_'+name)
            pr=q.with_suffix('.kicad_pro')
            st=read(pr)
            ds=st['board']['design_settings']
            require(not ds.get('drc_exclusions'),'Unexpected exclusions')
            if extended:
                for category,table in [('erc',st.setdefault('erc',{})),('drc',ds)]:
                    se=table.setdefault('rule_severities',{})
                    for key in read(v/'AdditionalChecks'/(k+'_'+category+'_summary.json'))['enabled']:
                        se[key]='warning'
                pr.write_text(json.dumps(st,ensure_ascii=False,indent=2),'utf8')
            sch=q.with_suffix('.kicad_sch')
            ex=root/(k+'.xml')
            cli('sch','export','netlist','--format','kicadxml','-o',ex,sch)
            require(xml(ex)==nets[k],name+' changed schematic')
            for category,cmd,end in [('erc',['sch','erc'],sch),('drc',['pcb','drc','--refill-zones','--all-track-errors','--schematic-parity'],q.with_suffix('.kicad_pcb'))]:
                f=root/(k+'_'+category+'.json')
                cli(*cmd,'--severity-all','--format','json','-o',f,end)
                j=read(f)
                warnings=sum([a['violations'] for a in j['sheets']],[]) if category=='erc' else j['violations']
                expected={}
                observed=Counter(t['type'] for t in warnings)
                print(name,category,dict(observed),'open',len(j.get('unconnected_items',[])),'parity',len(j.get('schematic_parity',[])),flush=True)
                require(observed==expected and all(a['severity']=='warning' for a in warnings),name+' changed report')
                if expected:
                    baseline=read(v/'AdditionalChecks'/f.name)
                    def keys(r):
                        return sorted((t['type'],i['uuid']) for pg in r['sheets'] for t in pg['violations'] for i in t['items'])
                    require(keys(j)==keys(baseline),'Carrier warning identity changed')
                require(not j.get('unconnected_items') and not j.get('schematic_parity'),'Connectivity or parity')
                require(not extended or not j.get('ignored_checks'),'Diagnostic still has ignored tests')
            require(digest(q.with_suffix('.kicad_pcb'))==read(v/(k+'_audit.json'))['sha'],'Temporary copy changed')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--cli',help='Path to KiCad 10.0.8 kicad-cli. Omit for file checks only.')
    ap.add_argument('--extended',action='store_true',help='Enable the extra 9 checks on temporary copies.')
    opt=ap.parse_args()
    if opt.extended and not opt.cli:ap.error('--extended requires --cli')
    root=opt.project.resolve()
    from check_paths import check
    n=inspect(root)
    check(root)
    if opt.cli:run(root,shutil.which(opt.cli) or str(Path(opt.cli).resolve()),opt.extended,n)
    print('Matches the saved review results. Fabrication readiness was not tested.')
