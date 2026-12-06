import argparse,json,sys
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import strict_load,validate,create,build_lorebook,audit_lorebook,reconcile_lorebook
from review_metrics import scorecard
from evidence_review import checklist,evidence_review
from canon_review import review_canon
VERSION=(Path(__file__).resolve().parent / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ',1)[1]
PLATFORM='ChatterUI'
PLATFORM_REVIEW=['Review mobile context capacity against the selected local or remote model.', 'Review instruct formatting and sampler configuration separately from the character.', 'Verify JSON/PNG import, greeting selection and TTS independently on the installed version.']
def run():
 p=argparse.ArgumentParser(description=PLATFORM+' offline authoring; not a native runtime')
 s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');q=s.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','scorecard','compare','canon-review','evidence-review','build-lorebook','audit-lorebook','reconcile-lorebook'):
  q=s.add_parser(name);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
  if name=='compare':q.add_argument('other',type=Path)
 a=p.parse_args()
 try:
  if a.cmd=='version':r={'version':VERSION,'platform':PLATFORM}
  elif a.cmd=='review-checklist':r=checklist(a.kind)
  elif a.cmd in ('trace-long','trace-long-compare'):
   r=(read_long_trace if a.cmd=='trace-long' else read_long_comparison)(a.input)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  else:
   if a.cmd in ('trace-audit','trace-compare') and a.input.stat().st_size>8*1024*1024:raise ValueError('Local input limit: 8 MiB')
   data=strict_load(a.input.read_text(encoding='utf-8-sig'))
   if a.cmd=='trace-audit':r=audit_trace(data)
   elif a.cmd=='trace-compare':r=compare_traces(data)
   elif a.cmd=='build':r=create(data)
   elif a.cmd=='build-lorebook':r=build_lorebook(data)
   elif a.cmd=='audit-lorebook':r=audit_lorebook(data)
   elif a.cmd=='reconcile-lorebook':r=reconcile_lorebook(data)
   elif a.cmd=='audit':
    c=validate(data);d=c['data'];fields={k:len(v) for k,v in d.items() if isinstance(v,str)}
    r={'valid':True,'platform':PLATFORM,'native_verified':False,'scope':'bounded text-only V2 structure; no semantic score','characters':fields,'openings':1+len(d['alternate_greetings']),'estimated_core_tokens':(sum(fields[k] for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example'))+3)//4,'platform_review':PLATFORM_REVIEW,'review_required':['canon and agency','prompt placement and macro binding','publication and warnings','runtime context and import']}
   elif a.cmd=='canon-review':r=review_canon(data)
   elif a.cmd=='evidence-review':r=evidence_review(**data)
   elif a.cmd=='compare':
    x=validate(data)['data'];y=validate(strict_load(a.other.read_text(encoding='utf-8-sig')))['data'];r={'same':x==y,'changed_fields':sorted(k for k in x if x[k]!=y[k]),'native_verified':False}
   else:r=scorecard(**data)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 0
 except (ValueError,TypeError,OSError,UnicodeError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
