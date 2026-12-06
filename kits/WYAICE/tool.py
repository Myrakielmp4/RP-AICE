import argparse,json
from pathlib import Path
from trace_audit import audit_trace,compare_traces,read_long_trace,read_long_comparison
from native import new_draft,validate_draft,structured_scenario
from json_io import strict_load
from evidence_review import checklist, evidence_review
from canon_review import review_canon
from review_metrics import scorecard
TARGET='wyvern'
PLATFORM='Wyvern'
VERSION='0.22.4.2026.12.01'
from engine import validate_engine,simulate,migration,compile_command
from lore import simulate_lore,compare_lore,audit_lore
def own(d):
 d=validate_draft(d)
 if d['target']!=TARGET:raise ValueError('Wrong platform; use Bridge for conversions')
 return d
def text_size(v):
 if isinstance(v,str):return len(v)
 if isinstance(v,dict):return sum(text_size(x) for x in v.values())
 return sum(text_size(x) for x in v)

def run():
 p=argparse.ArgumentParser(description=PLATFORM+' editorial authoring, no native import');s=p.add_subparsers(dest='cmd',required=True);s.add_parser('version');q=s.add_parser('review-checklist');q.add_argument('kind')
 for name in ('trace-audit','trace-compare','trace-long','trace-long-compare','audit','build','scorecard','compare','canon-review','evidence-review'):
  q=s.add_parser(name);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
  if name=='compare':q.add_argument('other',type=Path)
 for name in ('audit-engine','simulate-engine','plan-migration','compile-command','audit-lore','simulate-lore','compare-lore','audit-character'):
  q=s.add_parser(name);q.add_argument('input',type=Path);q.add_argument('--output',type=Path)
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
   elif a.cmd=='audit-engine':
    d=validate_engine(data);r={'native_verified':False,'variables':len(d['variables']),'rules':len(d['rules']),'commands':len(d['commands']),'presets':len(d['presets']),'requires_review':['host API and linked resource access','condition and action coverage','semantic behavior']}
   elif a.cmd=='simulate-engine':r=simulate(**data)
   elif a.cmd=='plan-migration':r=migration(**data)
   elif a.cmd=='compile-command':r=compile_command(**data)
   elif a.cmd=='audit-lore':r=audit_lore(data)
   elif a.cmd=='simulate-lore':r=simulate_lore(**data)
   elif a.cmd=='compare-lore':r=compare_lore(**data)
   elif a.cmd=='audit-character':
    d=own(data);s=d['sections'];r={'native_verified':False,'kind':d['kind'],'findings':[],'review_required':['player agency','canonical continuity','sender assignment and independent openings','private lore visibility']}
    if d['kind']=='storyengine':raise ValueError('Use audit-engine with typed local contract')
    openings=s.get('openings',[])
    structured=d['kind']=='character_scenario' and structured_scenario(s)
    if structured:
     norm=[tuple((m['sender'],' '.join(m['content'].casefold().split())) for m in g['messages']) for g in openings]
     opening_text=[m['content'] for g in openings for m in g['messages']]
    else:
     norm=[' '.join(x.casefold().split()) for x in openings];opening_text=openings
     if d['kind']=='character_scenario':r['findings'].append({'code':'unstructured_greeting_plan','severity':'review','note':'Resolve greeting alternatives, ordered messages and sender slots before delivery; do not infer them from flat text.'})
    if len(set(norm))!=len(norm):r['findings'].append({'code':'duplicate_opening','severity':'review'})
    if any('{{user}}' in x for x in opening_text):r['findings'].append({'code':'player_reference_in_opening','severity':'review','note':'Not necessarily agency violation'})
    if d['kind']=='character_scenario' and not s.get('slots'):r['findings'].append({'code':'missing_slot_plan','severity':'review'})
    r['host_mode']='world' if d['kind']=='world' else 'character';r['has_party_verified']=False
   elif a.cmd=='build':r=own(data)
   elif a.cmd=='audit':
    d=own(data);s=d['sections'];r={'valid':True,'native_verified':False,'scope':'manual editor worksheet only','kind':d['kind'],'section_sizes':{k:text_size(v) for k,v in s.items()},'review_only_keys':sorted(d['review_only']),'review_required':['canon and player agency','actual editor mapping and mode','visibility and classification','retrieval or runtime behavior']}
   elif a.cmd=='compare':
    x=own(data);y=own(strict_load(a.other.read_text(encoding='utf-8-sig')))
    if x['kind']!=y['kind']:raise ValueError('Compare the same resource kind')
    r={'same':x==y,'changed_sections':sorted(k for k in set(x['sections'])|set(y['sections']) if x['sections'].get(k)!=y['sections'].get(k)),'review_metadata_changed':x['review_only']!=y['review_only'],'native_verified':False}
   else:r=scorecard(**data)
   if a.output:
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
  print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False));return 2 if a.cmd=='simulate-engine' and not r['passed'] else 0
 except (ValueError,TypeError,OSError,UnicodeError,KeyError,OverflowError,RecursionError) as e:print(json.dumps({'error':str(e),'native_verified':False}));return 1
if __name__=='__main__':raise SystemExit(run())
