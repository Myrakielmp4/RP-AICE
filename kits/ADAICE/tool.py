import argparse,json
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import strict_load,validate_cards,validate_scenario
from review_metrics import scorecard
from evidence_review import checklist,evidence_review
from canon_review import review_canon
from advanced import audit_cards,audit_scenario,context_budget,simulate,compare_activation,test_cases,plan_merge,build_merge
from script_template import build_counter
from scenarios import placeholder_inventory,preview_scenario,plan_branches
VERSION=(Path(__file__).resolve().parent / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ',1)[1]
ADVANCED={'audit-cards':audit_cards,'audit-scenario-deep':audit_scenario,'context-budget':context_budget,'simulate':simulate,'compare-activation':compare_activation,'test-cards':test_cases,'plan-merge':plan_merge,'build-merge':build_merge,'build-counter':build_counter,'placeholder-inventory':placeholder_inventory,'preview-scenario':preview_scenario,'plan-branches':plan_branches}
def run():
 p=argparse.ArgumentParser(description='ADAICE offline authoring; not a native runtime');s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');q=s.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','audit-scenario','scorecard','canon-review','evidence-review','compare',*ADVANCED):
  q=s.add_parser(name);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
  if name=='compare':q.add_argument('other',type=Path)
 a=p.parse_args()
 try:
  if a.cmd=='version':r={'version':VERSION,'platform':'AI Dungeon'}
  elif a.cmd=='review-checklist':r=checklist(a.kind)
  elif a.cmd in ('trace-long','trace-long-compare'):
   r=(read_long_trace if a.cmd=='trace-long' else read_long_comparison)(a.input)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  else:
   if a.cmd in ('trace-audit','trace-compare') and a.input.stat().st_size>8*1024*1024:raise ValueError('Local input limit: 8 MiB')
   d=strict_load(a.input.read_text(encoding='utf-8-sig'))
   if a.cmd=='trace-audit':r=audit_trace(d)
   elif a.cmd=='trace-compare':r=compare_traces(d)
   elif a.cmd=='build':r=validate_cards(d)
   elif a.cmd=='audit':
    cards=validate_cards(d);r={'valid':True,'native_verified':False,'cards':len(cards),'entry_characters':sum(len(c['value']) for c in cards),'warnings':['Import replaces all existing cards; back up first.','Review triggers, title not model-facing, notes visibility and context.']}
   elif a.cmd=='audit-scenario':
    validate_scenario(d);r={'valid':True,'native_verified':False,'scope':'Local editorial form only; enter fields manually','story_cards':len(d['story_cards'])}
   elif a.cmd=='compare':
    x=validate_cards(d);y=validate_cards(strict_load(a.other.read_text(encoding='utf-8-sig')));r={'same':x==y,'before_count':len(x),'after_count':len(y),'native_verified':False}
   elif a.cmd in ADVANCED:
    if not isinstance(d,dict):raise ValueError('Expected request object')
    r=ADVANCED[a.cmd](**d)
   elif a.cmd=='canon-review':r=review_canon(d)
   elif a.cmd=='evidence-review':r=evidence_review(**d)
   else:r=scorecard(**d)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:
     if a.cmd=='build-counter':f.write(r)
     else:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 2 if a.cmd=='test-cards' and not r['passed'] else 0
 except (ValueError,TypeError,OSError,UnicodeError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
