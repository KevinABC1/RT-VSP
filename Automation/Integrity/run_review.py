"""Re-run the secondary engineering checks with local KiCad and Python, without touching any saved results."""
import os,sys,subprocess,argparse,hashlib,tempfile
from pathlib import Path
def digest(path):
 return hashlib.sha256(path.read_bytes()).hexdigest()
if __name__=='__main__':
 root=Path(__file__).resolve().parent
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--kicad-python',required=True,help='Python with import pcbnew, KiCad 10')
 p.add_argument('--work',type=Path,help='New, empty output directory outside the project')
 args=p.parse_args()
 scratch=args.work.resolve() if args.work else Path(tempfile.mkdtemp(prefix='rtvsp_replay_'))
 if root.parents[1]in scratch.parents or scratch==root.parents[1]:p.error('Use a scratch folder outside this checkout.')
 scratch.mkdir(parents=True,exist_ok=True)
 if any(scratch.iterdir()):p.error('Please provide a fresh scratch directory.')
 env={**os.environ,'PYTHONUTF8':'1','PYTHONDONTWRITEBYTECODE':'1','RTVSP_REPLAY_DIR':str(scratch),'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','PYTHONHASHSEED':'0'}
 print('Local output',scratch,flush=True)
 for check in 'take_native pair_audit ci_paths ci_fields ci_timing ci_return ci_followup ci_dfm ci_camcheck ci_paste pi_loads pi_loop pi_ac'.split():
  print('Checking',check,flush=True)
  exe=args.kicad_python if check=='take_native' else sys.executable
  subprocess.run([exe,'-B','-X','utf8','-u',str(root/(check+'.py'))],check=True,cwd=scratch,env=env)
 source=root.parents[1]/'Verification/Integrity';dest=scratch/'Integrity'
 expected={p.relative_to(source) for p in source.rglob('*')if p.is_file()and p.suffix in ('.csv','.json')}
 different=sorted([p for p in expected if not (dest/p).is_file() or digest(source/p)!=digest(dest/p)])
 print('Identical outputs',len(expected)-len(different),'of',len(expected))
 for p in different:print('Review numeric and geometric differences in',p)
 if different:raise SystemExit(2)
