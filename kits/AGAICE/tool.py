import argparse,json,sys
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import strict_load,validate,create
from review_metrics import scorecard
from evidence_review import checklist,evidence_review
from canon_review import review_canon
from prompt_review import review_prompt
from character_profiles import review_profile,revise_profile
from agnai_deep import simulate_memory,audit_memory,compare_memory,simulate_events,audit_scenario,plan_editor,context_budget,test_memory_cases,audit_character,test_event_cases,build_card_request
from agnai_contract import validate_memory,create_character_book,validate_card_book
DEEP={'inspect-character-profile':review_profile,'revise-character-profile':revise_profile,'review-prompt':review_prompt,'build-memory':validate_memory,'build-card-book':build_card_request,'audit-card-book':lambda c:audit_character({'card':c,'main':validate_card_book(c)['data']['name']}),'audit-character':audit_character,'test-events':test_event_cases,'simulate-memory':simulate_memory,'audit-memory':audit_memory,'compare-memory':compare_memory,'test-memory':test_memory_cases,'simulate-events':simulate_events,'audit-scenario':audit_scenario,'plan-editor':plan_editor,'context-budget':context_budget}
VERSION=(Path(__file__).resolve().parent / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ',1)[1]
PLATFORM='Agnai Chat'
def run():
 p=argparse.ArgumentParser(description=PLATFORM+' offline authoring; not a native runtime')
 s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');q=s.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','scorecard','canon-review','evidence-review','compare',*DEEP):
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
   with a.input.open('rb') as f:raw=f.read(8*1024*1024+1)
   if len(raw)>8*1024*1024:raise ValueError('Local input limit: 8 MiB')
   data=strict_load(raw.decode('utf-8-sig'))
   if a.cmd=='trace-audit':r=audit_trace(data)
   elif a.cmd=='trace-compare':r=compare_traces(data)
   elif a.cmd in DEEP:r=DEEP[a.cmd](data)
   elif a.cmd=='build':r=create(data)
   elif a.cmd=='audit':
    c=validate(data);d=c['data'];fields={k:len(v) for k,v in d.items() if isinstance(v,str)}
    r={'valid':True,'platform':PLATFORM,'native_verified':False,'scope':'bounded text-only V2 structure; no semantic score','characters':fields,'openings':1+len(d['alternate_greetings']),'estimated_core_tokens':(sum(fields[k] for k in ('description','personality','scenario','system_prompt','post_history_instructions','mes_example'))+3)//4,'review_required':['canon and agency','prompt placement and macro binding','publication and warnings','runtime context and import']}
   elif a.cmd=='compare':
    x=validate(data)['data'];y=validate(strict_load(a.other.read_text(encoding='utf-8-sig')))['data'];r={'same':x==y,'changed_fields':sorted(k for k in x if x[k]!=y[k]),'native_verified':False}
   elif a.cmd=='canon-review':r=review_canon(data)
   elif a.cmd=='evidence-review':r=evidence_review(**data)
   else:r=scorecard(**data)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 2 if a.cmd in ('test-memory','test-events') and not r['passed'] else 0
 except (ValueError,TypeError,OSError,UnicodeError,KeyError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
