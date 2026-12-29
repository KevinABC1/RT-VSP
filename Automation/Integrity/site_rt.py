"""Reproducible geometry analysis for the E8CK board pair. Local paths only."""
import sys, os, re, json, shutil, math, csv, hashlib, subprocess, collections, xml.etree.ElementTree as ET, gzip
from pathlib import Path
from collections import Counter, defaultdict
P=Path(__file__).resolve().parent
A=P.parent
K=H=final=A.parent
R=final/'Verification'
ed='E8CK'
W0=W=Path(os.environ.get('RTVSP_REPLAY_DIR',str(Path.cwd()/'.integrity-work'))).resolve()
if (W==R or R in W.parents or W in {K,A}): raise RuntimeError('Choose a separate scratch directory')
W.mkdir(exist_ok=True,parents=True)
reports=W/'Integrity'
for sub in ('SI','PI','DFM'): (reports/sub).mkdir(parents=True,exist_ok=True)
def txt(p):return Path(p).read_text('utf-8-sig')
def rd(p):return json.loads(txt(p))
def put(p,s):
 p=Path(p);p.parent.mkdir(exist_ok=True,parents=True);p.write_text(s,'utf8')
def wr(p,v):put(p,json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
def rows(p):return list(csv.DictReader(txt(p).splitlines()))
def save(p,v,keys=None):
 p.parent.mkdir(parents=True,exist_ok=True)
 if keys is None:keys=list(v[0].keys())
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  c=csv.DictWriter(f,fieldnames=keys);c.writeheader();c.writerows(v)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def q(k,h=H,suffix=''):
 n='CoreBoard' if k=='C' else 'CarrierBoard'
 return (h/n/('RTVSP_'+n)).with_suffix(suffix)
bom=rows(R/'BOM/all_sites.csv')
singles={x['net']:x['carrier_socket'] for x in rows(R/'reserved_10.csv')}
