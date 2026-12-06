import argparse,json,sys
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import strict_load,validate,create
from review_metrics import scorecard
from evidence_review import checklist, evidence_review
from canon_review import review_canon
import chub_engine as engine
COMMANDS={'build-book':engine.build_book,'build-card-book':engine.embed,'audit-book':engine.audit_book,'audit-bundle':engine.audit_bundle,'simulate-lore':engine.simulate,'compare-lore':engine.compare,'compare-observed':engine.compare_observed,'plan-prompt':engine.prompt_plan,'plan-stages':engine.stage_plan,'preview-stage-state':engine.stage_restore,'context-budget':engine.context_budget}
VERSION=(Path(__file__).resolve().parent / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ',1)[1]
PLATFORM='CHUB'
def run():
 p=argparse.ArgumentParser(description=PLATFORM+' offline authoring; not a native runtime')
 s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');q=s.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','scorecard','compare','canon-review','evidence-review',*COMMANDS):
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
   elif a.cmd=='canon-review':r=review_canon(data)
   elif a.cmd=='evidence-review':r=evidence_review(**data)
   elif a.cmd=='build':r=create(data)
   elif a.cmd in COMMANDS:r=COMMANDS[a.cmd](data)
   elif a.cmd=='audit':
    c=engine.card_with_book(data);d=c['data'];fields={k:len(v) for k,v in d.items() if isinstance(v,str)}
    r={'valid':True,'platform':PLATFORM,'native_verified':False,'scope':'bounded V2 structure including supported embedded book; no semantic score','characters':fields,'openings':1+len(d['alternate_greetings']),'estimated_core_tokens':(sum(fields[k] for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example'))+3)//4,'review_required':['canon and agency','prompt placement and macro binding','publication and warnings','runtime context and import']}
   elif a.cmd=='compare':
    x=engine.card_with_book(data)['data'];y=engine.card_with_book(strict_load(a.other.read_text(encoding='utf-8-sig')))['data'];r={'same':x==y,'changed_fields':sorted(k for k in x.keys()|y.keys() if x.get(k)!=y.get(k)),'native_verified':False}
   else:r=scorecard(**data)
   if getattr(a,'output',None):
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 0
 except (ValueError,TypeError,OSError,UnicodeError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
