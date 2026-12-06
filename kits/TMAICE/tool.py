import argparse,json,sys
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import strict_load,validate,create
from review_metrics import scorecard
from evidence_review import checklist,evidence_review
from canon_review import review_canon
from scene import plan_import,audit_scene,evaluate_pins,test_pins,compare_pins,context_budget,compare_observed,audit_import_observation,build_card_book
VERSION=(Path(__file__).resolve().parent / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ',1)[1]
PLATFORM='Talemate'
PLATFORM_REVIEW=['Review detected cast and player selection before scene creation.', 'Review episodes, shared world context and generated attributes against canon.', 'Check imported book metadata separately: it is not an executable activation rule.']
def run():
 p=argparse.ArgumentParser(description=PLATFORM+' offline authoring; not a native runtime')
 s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');q=s.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','scorecard','compare','plan-import','audit-scene','evaluate-pins','test-pins','compare-pins','context-budget','compare-observed','audit-import-observation','build-card-book','canon-review','evidence-review'):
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
   data=strict_load(a.input.read_text(encoding='utf-8-sig'))
   if a.cmd=='trace-audit':r=audit_trace(data)
   elif a.cmd=='trace-compare':r=compare_traces(data)
   elif a.cmd=='build':r=create(data)
   elif a.cmd=='canon-review':r=review_canon(data)
   elif a.cmd=='evidence-review':r=evidence_review(**data)
   elif a.cmd=='build-card-book':r=build_card_book(**data)
   elif a.cmd=='plan-import':r=plan_import(data)
   elif a.cmd=='audit-scene':r=audit_scene(data)
   elif a.cmd=='evaluate-pins':r=evaluate_pins(**data)
   elif a.cmd=='test-pins':r=test_pins(**data)
   elif a.cmd=='compare-pins':r=compare_pins(**data)
   elif a.cmd=='context-budget':r=context_budget(**data)
   elif a.cmd=='compare-observed':r=compare_observed(**data)
   elif a.cmd=='audit-import-observation':r=audit_import_observation(**data)
   elif a.cmd=='audit':
    c=validate(data);d=c['data'];fields={k:len(v) for k,v in d.items() if isinstance(v,str)}
    r={'valid':True,'platform':PLATFORM,'native_verified':False,'scope':'bounded text-only V2 structure; no semantic score','characters':fields,'openings':1+len(d['alternate_greetings']),'estimated_core_tokens':(sum(fields[k] for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example'))+3)//4,'platform_review':PLATFORM_REVIEW,'review_required':['canon and agency','prompt placement and macro binding','publication and warnings','runtime context and import']}
   elif a.cmd=='compare':
    x=validate(data)['data'];y=validate(strict_load(a.other.read_text(encoding='utf-8-sig')))['data'];r={'same':x==y,'changed_fields':sorted(k for k in x if x[k]!=y[k]),'native_verified':False}
   else:r=scorecard(**data)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 2 if a.cmd=='test-pins' and not r['passed'] else 0
 except (ValueError,TypeError,OSError,UnicodeError,KeyError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
