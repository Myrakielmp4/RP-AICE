import argparse,json,sys
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import strict_load,validate,create
from review_metrics import scorecard
from evidence_review import checklist,evidence_review
from canon_review import review_canon
from deep import build_lore,build_module,audit_module,simulate,audit_bundle,compare,test_cases,audit_character
VERSION=(Path(__file__).resolve().parent / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ',1)[1]
PLATFORM='RisuAI'
PLATFORM_REVIEW=['Review RisuAI module and script permissions without executing imported code.', 'Check V2/V3 and asset requirements; preserve richer original cards.', 'Verify prompt formatting, greetings and lore activation in a private test chat.']
def run():
 p=argparse.ArgumentParser(description=PLATFORM+' offline authoring; not a native runtime')
 s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');q=s.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','scorecard','canon-review','evidence-review','compare','build-lore','build-module','audit-module','simulate-lore','audit-bundle','compare-lore','test-lore','audit-character'):
  q=s.add_parser(name);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
  if name in ('compare','compare-lore'):q.add_argument('other',type=Path)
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
   elif a.cmd=='audit':
    c=validate(data);d=c['data'];fields={k:len(v) for k,v in d.items() if isinstance(v,str)}
    r={'valid':True,'platform':PLATFORM,'native_verified':False,'scope':'bounded text-only V2 structure; no semantic score','characters':fields,'openings':1+len(d['alternate_greetings']),'estimated_core_tokens':(sum(fields[k] for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example'))+3)//4,'platform_review':PLATFORM_REVIEW,'review_required':['canon and agency','prompt placement and macro binding','publication and warnings','runtime context and import']}
   elif a.cmd=='compare':
    x=validate(data)['data'];y=validate(strict_load(a.other.read_text(encoding='utf-8-sig')))['data'];r={'same':x==y,'changed_fields':sorted(k for k in x if x[k]!=y[k]),'native_verified':False}
   elif a.cmd=='compare-lore':r=compare(data,strict_load(a.other.read_text(encoding='utf-8-sig')))
   elif a.cmd in ('build-lore','build-module','audit-module','simulate-lore','audit-bundle','test-lore','audit-character'):
    r={'build-lore':build_lore,'build-module':build_module,'audit-module':audit_module,'simulate-lore':simulate,'audit-bundle':audit_bundle,'test-lore':test_cases,'audit-character':audit_character}[a.cmd](data)
   elif a.cmd=='canon-review':r=review_canon(data)
   elif a.cmd=='evidence-review':r=evidence_review(**data)
   else:r=scorecard(**data)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 1 if r.get('passed') is False else 0
 except (ValueError,TypeError,OSError,UnicodeError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
