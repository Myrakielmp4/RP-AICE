import argparse,json
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import new_draft,validate_draft
from json_io import strict_load
from evidence_review import checklist, evidence_review
from canon_review import review_canon
from review_metrics import scorecard
import advanced
DEEP={'audit-character':advanced.audit_character,'audit-lore':advanced.audit_lore,'simulate':advanced.simulate,'test-lore':advanced.test_lore,'compare-lore':advanced.compare_lore,'compare-observed':advanced.compare_observed,'plan-bundle':advanced.plan_bundle,'check-transition':advanced.check_transition,'widget-plan':advanced.widget_plan,'dice-plan':advanced.dice_plan,'dice-select':advanced.dice_select,'shortcut-plan':advanced.shortcut_plan,'context-budget':advanced.context_budget}
TARGET='caveduck'
PLATFORM='Caveduck'
VERSION=(Path(__file__).resolve().parent / 'VERSION.txt').read_text(encoding='utf-8').splitlines()[0].split(' ',1)[1]
def own(d):
 d=validate_draft(d)
 if d['target']!=TARGET:raise ValueError('Wrong platform; use Bridge for conversions')
 return d
def run():
 p=argparse.ArgumentParser(description=PLATFORM+' editorial authoring, no native import');s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');q=s.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','scorecard','compare','canon-review','evidence-review',*DEEP):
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
   elif a.cmd=='canon-review':r=review_canon(data)
   elif a.cmd=='evidence-review':r=evidence_review(**data)
   elif a.cmd in DEEP:
    if a.cmd in ('audit-character','audit-lore','plan-bundle','widget-plan','dice-plan','shortcut-plan'):r=DEEP[a.cmd](data)
    else:r=DEEP[a.cmd](**data)
    if a.cmd=='test-lore' and not r['passed']:
     print(json.dumps(r,ensure_ascii=False,indent=2));return 1
   elif a.cmd=='build':r=own(data)
   elif a.cmd=='audit':
    d=own(data);s=d['sections'];r={'valid':True,'native_verified':False,'scope':'manual editor worksheet only','kind':d['kind'],'section_sizes':{k:len(v) if isinstance(v,str) else sum(len(x['content']) if isinstance(x,dict) and 'content' in x else len(x) for x in v) for k,v in s.items()},'review_only_keys':sorted(d['review_only']),'review_required':['canon and player agency','actual editor mapping and mode','visibility and classification','retrieval or runtime behavior']}
   elif a.cmd=='compare':
    x=own(data);y=own(strict_load(a.other.read_text(encoding='utf-8-sig')))
    if x['kind']!=y['kind']:raise ValueError('Compare the same resource kind')
    r={'same':x==y,'changed_sections':sorted(k for k in set(x['sections'])|set(y['sections']) if x['sections'].get(k)!=y['sections'].get(k)),'review_metadata_changed':x['review_only']!=y['review_only'],'native_verified':False}
   else:r=scorecard(**data)
   if getattr(a,'output',None):
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 0
 except (ValueError,TypeError,OSError,UnicodeError,KeyError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
