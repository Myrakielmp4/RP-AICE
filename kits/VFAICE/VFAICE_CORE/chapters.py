"""Offline editor design validation. Internal names are not vFlip wire keys."""
from collections import Counter, defaultdict
import math
from .editor import issue

MODES={'all','not_all','none'}
OPS={'<','<=','=','>=','>','!='}
TEXT={'visitor_says','character_says','story_moment'}
MATCH={'current_room':'rooms','active_chapter':'chapters','relationship_chapter':'relationship_chapters'}
BOOL={'cast_present':'cast','scar':'scars','flag':'flags'}
NUM={'relationship':None,'variable':'variables','event_occurred':'events','turns_since_event':'events','messages_so_far':None}
EFFECT={'activate_flag':'flags','modify_variable':'variables','set_variable':'variables','record_event':'events','unlock_room':'rooms','lock_room':'rooms','bring_character':'cast','remove_character':'cast'}

def number(v):return type(v) is int or (type(v) is float and math.isfinite(v))
def nonempty(v):return isinstance(v,str) and bool(v.strip())

def audit_chapter_plan(data):
    findings=[]
    def add(code,path,msg,severity='blocking'):findings.append(issue(code,path,severity,msg))
    def result(count=0,endings=0):return {'status':'blocked' if any(f['severity']=='blocking' for f in findings) else 'reviewable','native_validated':False,'chapter_count':count,'ending_count':endings,'findings':findings}
    if not isinstance(data,dict) or 'schema' in data:
        add('plan_type','root','Expected internal chapter plan, not native or foreign JSON.');return result()
    inventory={}
    for key in ('rooms','cast','flags','variables','events','scars','relationship_chapters','endings'):
        vals=data.get(key)
        if not isinstance(vals,list) or not all(nonempty(v) for v in vals):
            add('inventory',key,'Expected array of nonempty working identifiers.');inventory[key]=set();continue
        inventory[key]=set(vals)
        if len(vals)!=len(inventory[key]):add('duplicate_id',key,'Duplicate working identifier.')
    rows=data.get('chapters')
    if not isinstance(rows,list):add('inventory','chapters','Expected chapter array.');return result()
    ends=data.get('endings');nend=len(ends) if isinstance(ends,list) else 0
    if len(rows)+nend>40:add('story_limit','chapters','Maximum 40 chapters and endings combined.')
    for key,cap in [('rooms',6),('cast',12)]:
        if len(inventory[key])>cap:add('inventory_limit',key,'Exceeds reported World editor capacity.')
    ids=[r.get('id') for r in rows if isinstance(r,dict) and nonempty(r.get('id'))]
    inventory['chapters']=set(ids)
    if len(ids)!=len(set(ids)):add('duplicate_id','chapters','Duplicate chapter working identifier.')
    if inventory['chapters'] & inventory['endings']:add('duplicate_id','endings','Chapter and ending labels overlap; review identity.')
    def ref(row,key,scope,path):
        v=row.get(key)
        if not nonempty(v):add('reference',path+'.'+key,'Expected nonempty working identifier.')
        elif v not in inventory[scope]:add('unknown_reference',path+'.'+key,'Target not declared in this plan.')
    def conditions(row,path,depth=0):
        if depth>16:add('group_depth',path,'Offline audit depth exceeded; not a native limit.');return
        mode=row.get('mode')
        if not isinstance(mode,str) or mode not in MODES:add('mode',path+'.mode','Use all, not_all or none; not_all follows supplied wording, not any.')
        cond=row.get('conditions')
        if not isinstance(cond,list):add('conditions_type',path+'.conditions','Expected condition array.');return
        if not cond:add('empty_conditions',path+'.conditions','Empty condition behavior unknown; verify explicitly.','warning')
        for i,c in enumerate(cond):
            p=f'{path}.conditions.{i}'
            if not isinstance(c,dict):add('condition_kind',p,'Expected condition object.');continue
            k=c.get('kind')
            if not isinstance(k,str):add('condition_kind',p,'Expected known condition label.');continue
            if k=='group':conditions(c,p,depth+1)
            elif k in TEXT:
                if not nonempty(c.get('text')):add('text',p+'.text','Enter cue text.')
            elif k in MATCH:
                ref(c,'target',MATCH[k],p)
                if c.get('op') not in ('is','is_not'):add('operator',p+'.op','Expected is or is_not.')
            elif k in BOOL:
                ref(c,'target',BOOL[k],p)
                if type(c.get('value')) is not bool:add('value',p+'.value','Expected boolean.')
            elif k in NUM:
                if NUM[k]:ref(c,'target',NUM[k],p)
                if not isinstance(c.get('op'),str) or c['op'] not in OPS:add('operator',p+'.op','Expected numeric comparison.')
                if not number(c.get('value')):add('value',p+'.value','Expected finite number, not boolean.')
                elif k in ('event_occurred','turns_since_event','messages_so_far') and (c['value']<0 or int(c['value'])!=c['value']):add('count_value',p+'.value','Review nonnegative whole count.','warning')
            else:add('condition_kind',p,'Unknown condition type.')
            # Character selection/scope is not verified for all relation/utterance controls.
            if 'character' in c:ref(c,'character','cast',p)
    priorities=Counter()
    for i,c in enumerate(rows):
        p=f'chapters.{i}'
        if not isinstance(c,dict):add('chapter_type',p,'Expected chapter object.');continue
        for key in ('id','name'):
            if not nonempty(c.get(key)):add(key,p+'.'+key,'Expected nonempty text.')
        if not nonempty(c.get('description')):add('description',p+'.description','Describe facts true while this chapter is active.','warning')
        if not number(c.get('priority')):add('priority',p+'.priority','Expected finite numeric priority.')
        else:priorities[c['priority']]+=1
        for key in ('ask','once'):
            if type(c.get(key)) is not bool:add('value',p+'.'+key,'Expected explicit boolean.')
        conditions(c,p)
        effects=c.get('effects')
        if not isinstance(effects,list):add('effects_type',p+'.effects','Expected effects array.');continue
        by_target=defaultdict(set)
        for j,e in enumerate(effects):
            q=f'{p}.effects.{j}'
            if not isinstance(e,dict) or not isinstance(e.get('kind'),str) or e['kind'] not in EFFECT:
                add('effect_kind',q,'Unknown effect type.');continue
            k=e['kind'];scope=EFFECT[k];ref(e,'target',scope,q)
            if nonempty(e.get('target')):by_target[(scope,e['target'])].add(k)
            if k in ('modify_variable','set_variable') and not number(e.get('value')):add('value',q+'.value','Expected finite numeric value.')
            if c.get('once') is False and k in ('modify_variable','record_event'):add('repeat_effect',q,'Repeatable chapter can apply this effect again; test re-entry and regeneration.','warning')
        for kinds in by_target.values():
            if any(pair<=kinds for pair in ({'unlock_room','lock_room'},{'bring_character','remove_character'},{'modify_variable','set_variable'})):add('effect_conflict',p+'.effects','Opposing or order-sensitive effects on one target; verify intended order.','warning')
    if any(v>1 for v in priorities.values()):add('priority_tie','chapters','Shared priority; verify simultaneous eligibility and tie handling.','warning')
    return result(len(rows),nend)
