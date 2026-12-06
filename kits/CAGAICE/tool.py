"""CAGAICE offline authoring, review and local integration tests."""
import argparse,json,sys
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from agent_contract import create_card,create_book,validate_card,validate_book,strict_load,MAX_BYTES
from resource_review import audit_bundle,audit_card,simulate_case,launcher_plan
from review_metrics import scorecard
from evidence_review import checklist,evidence_review
from canon_review import review_canon
VERSION=(Path(__file__).resolve().parent / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ',1)[1]
def load(path):
 with path.open('rb') as f:raw=f.read(MAX_BYTES+1)
 if len(raw)>MAX_BYTES:raise ValueError('Input exceeds local 8 MiB limit')
 return strict_load(raw.decode('utf-8-sig'))
def compare(a,b):
 a=validate_card(a);b=validate_card(b)
 keys=set(a['data'])|set(b['data']);return {'same':a==b,'version_changed':a['spec']!=b['spec'],'changed_fields':sorted(k for k in keys if a['data'].get(k)!=b['data'].get(k)),'before':audit_card(a),'after':audit_card(b),'native_verified':False}
def run(argv=None):
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True);sub.add_parser('version');q=sub.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','build-card','build-lorebook','audit-card','audit-lorebook','audit-bundle','plan-launcher','simulate','scorecard','compare','canon-review','evidence-review'):
  q=sub.add_parser(name);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
  if name=='build-card':q.add_argument('--card-version',choices=['v2','v3'],default='v2');q.add_argument('--book',type=Path)
  if name=='plan-launcher':q.add_argument('--launcher',required=True)
  if name=='compare':q.add_argument('other',type=Path)
  if name=='simulate':q.add_argument('cases',type=Path)
 a=p.parse_args(argv)
 try:
  if a.command=='version':r={'version':VERSION,'platform':'Character Agent'}
  elif a.command=='review-checklist':r=checklist(a.kind)
  elif a.command in ('trace-long','trace-long-compare'):
   r=(read_long_trace if a.command=='trace-long' else read_long_comparison)(a.input)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  else:
   data=load(a.input)
   if a.command=='trace-audit':r=audit_trace(data)
   elif a.command=='trace-compare':r=compare_traces(data)
   elif a.command=='build-card':r=create_card(data,a.card_version,load(a.book) if a.book else None)
   elif a.command=='build-lorebook':r=create_book(data)
   elif a.command=='audit-card':r=audit_card(data)
   elif a.command=='audit-lorebook':
    b=validate_book(data);r={'ready':True,'native_verified':False,'entries':len(b['entries']),'constant_entries':sum(e['constant'] for e in b['entries']),'constant_chars':sum(len(e['content']) for e in b['entries'] if e['constant']),'all_chars':sum(len(e['content']) for e in b['entries'])}
   elif a.command=='audit-bundle':r=audit_bundle(data)
   elif a.command=='plan-launcher':r=launcher_plan(data,a.launcher)
   elif a.command=='simulate':
    cases=load(a.cases)
    if type(cases) is not list or not cases:raise ValueError('Expected nonempty cases list')
    results=[simulate_case(data,c) for c in cases];r={'ready':all(x['pass'] for x in results),'cases':results,'native_verified':False}
   elif a.command=='canon-review':r=review_canon(data)
   elif a.command=='evidence-review':r=evidence_review(**data)
   elif a.command=='compare':r=compare(data,load(a.other))
   else:r=scorecard(**data)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return int(r.get('ready') is False)
 except (ValueError,TypeError,OSError,UnicodeError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
