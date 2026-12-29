"""KiCad 10 local CAM regeneration, isolated and compared to the E8CK review snapshot."""
from pathlib import Path
import argparse,os,subprocess,re,json,tempfile,shutil,zipfile,hashlib
def clean(file):
 return '\n'.join(x for x in file.read_text('utf-8-sig').splitlines() if not re.search(r'CreationDate|^G04 Created|^;.*(?:Created|KiCad)|^%TF\.ProjectId',x))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def run():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--cli',default='kicad-cli')
 parser.add_argument('--work',type=Path)
 args=parser.parse_args()
 base=Path(__file__).resolve().parents[1]
 temp=args.work.resolve() if args.work else Path(tempfile.mkdtemp(prefix='rtvsp_cam_'))
 if base in temp.parents or temp==base:parser.error('Output must be outside this project.')
 temp.mkdir(parents=True,exist_ok=True)
 if any(temp.iterdir()):parser.error('Select an empty or new directory.')
 print('Review files',temp,flush=True)
 def export(*a):subprocess.run([args.cli,'pcb','export',*a],check=True,cwd=temp,stdout=subprocess.DEVNULL)
 changed=[]
 for name,config in [('CoreBoard','stack8'),('CarrierBoard','carrier6')]:
  ref=base/'Manufacturing'/name
  loc=temp/name
  shutil.copytree(base/name,temp/'input'/name,ignore=shutil.ignore_patterns('*.lck','*.kicad_prl','*backups*','*.bak'))
  src=temp/'input'/name/('RTVSP_'+name+'.kicad_pcb')
  out=loc/'DFM';out.mkdir(parents=True)
  layers=json.loads((base/'Constraints'/(config+'.json')).read_text('utf8'))['layers']
  layers+=['F.Silkscreen','B.Silkscreen','F.Mask','B.Mask','F.Paste','B.Paste','Edge.Cuts']
  export('gerbers','--layers',','.join(layers),'--no-netlist','--no-protel-ext','--precision','6','--subtract-soldermask','--check-zones','-o',str(out)+os.sep,src)
  export('drill','--format','excellon','--excellon-units','mm','--excellon-separate-th','--excellon-oval-format','route','-o',str(out)+os.sep,src)
  for side in ('front','back'):
   p=loc/(side+'.csv')
   export('pos','--side',side,'--format','csv','--units','mm','--exclude-dnp','-o',p,src)
   if clean(p)!=clean(ref/p.name):changed.append(name+'/'+p.name)
  def items(folder):return sorted([p.name for p in folder.iterdir() if p.suffix in ('.gbr','.drl')])
  files=items(out)
  if not files or items(ref/'DFM')!=files:raise RuntimeError(name+' CAM file set changed')
  with zipfile.ZipFile(loc/(name+'_DFM_REVIEW.zip'),'x',compression=zipfile.ZIP_DEFLATED)as z:
   for n in files:
    if clean(out/n)!=clean(ref/'DFM'/n):changed.append(name+'/'+n)
    z.write(out/n,n)
  print(name,len(files),'CAM layers and 2 position tables exported',flush=True)
 print('Changes, ignoring generation comments and plot IDs',changed)
 if changed:raise SystemExit(2)
if __name__=='__main__':run()
