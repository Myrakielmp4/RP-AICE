import argparse,json,sys
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import strict_load,validate,create
from review_metrics import scorecard
from evidence_review import checklist,evidence_review
from canon_review import review_canon
from scylla_contract import create_card,validate_world,validate_card,MAX_BYTES
from deep import build_embedded_card,audit_card,audit_world,simulate,compare_lore,test_lore,audit_pipeline,context_budget,audit_bundle,compare_card
VERSION='0.23.0.2026.12.06'
PLATFORM='ScyllaChat'
PLATFORM_REVIEW=['Review Lua and JavaScript trigger permissions without running imported scripts.', 'Review lore timing, recursion, context sources and preset order.', 'Verify the target card version, asset references and greeting selection independently.']
def run():
 p=argparse.ArgumentParser(description=PLATFORM+' offline authoring; not a native runtime')
 s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');s.add_parser('review-checklist').add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','scorecard','compare','canon-review','evidence-review','build-card','build-embedded-card','audit-card','build-world','audit-world','simulate-lore','compare-lore','test-lore','audit-pipeline','context-budget','audit-bundle','compare-card'):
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
   with a.input.open('rb') as f:raw=f.read(MAX_BYTES+1)
   if len(raw)>MAX_BYTES:raise ValueError('JSON input exceeds local limit')
   data=strict_load(raw.decode('utf-8-sig'))
   if a.cmd=='trace-audit':r=audit_trace(data)
   elif a.cmd=='trace-compare':r=compare_traces(data)
   elif a.cmd=='canon-review':r=review_canon(data)
   elif a.cmd=='evidence-review':r=evidence_review(**data)
   elif a.cmd=='build':r=create(data)
   elif a.cmd=='audit':
    c=validate(data);d=c['data'];fields={k:len(v) for k,v in d.items() if isinstance(v,str)}
    r={'valid':True,'platform':PLATFORM,'native_verified':False,'scope':'bounded text-only V2 structure; no semantic score','characters':fields,'openings':1+len(d['alternate_greetings']),'estimated_core_tokens':(sum(fields[k] for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example'))+3)//4,'platform_review':PLATFORM_REVIEW,'review_required':['canon and agency','prompt placement and macro binding','publication and warnings','runtime context and import']}
   elif a.cmd=='compare':
    x=validate(data)['data'];y=validate(strict_load(a.other.read_text(encoding='utf-8-sig')))['data'];r={'same':x==y,'changed_fields':sorted(k for k in x if x[k]!=y[k]),'native_verified':False}
   elif a.cmd=='scorecard':r=scorecard(**data)
   elif a.cmd=='build-card':r=create_card(**data)
   elif a.cmd=='build-embedded-card':r=build_embedded_card(data)
   else:r={'audit-card':audit_card,'build-world':validate_world,'audit-world':audit_world,'simulate-lore':simulate,'compare-lore':compare_lore,'test-lore':test_lore,'audit-pipeline':audit_pipeline,'context-budget':context_budget,'audit-bundle':audit_bundle,'compare-card':compare_card}[a.cmd](data)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 2 if a.cmd=='test-lore' and not r['passed'] else 0
 except (ValueError,TypeError,OSError,UnicodeError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
