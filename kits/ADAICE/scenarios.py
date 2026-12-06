"""Local preview for AI Dungeon placeholders and multiple-choice scenario trees."""
import re
from copy import deepcopy
from native import validate_scenario
from advanced import audit_scenario
PATTERN=re.compile(r'\$\{([^{}\r\n]+)\}')

def fields(s):
    for key in ('opening','ai_instructions','plot_essentials','authors_note'):
        yield s,key,key,True
    for key in ('title','public_description'):
        yield s,key,key,False
    for i,c in enumerate(s['story_cards']):
        for key in ('keys','value','title','description','type'):
            if key in c:yield c,key,f'story_cards/{i}/{key}',key!='type'

def placeholder_inventory(scenario):
    s=validate_scenario(scenario); questions={};findings=[]
    for owner,key,path,supported in fields(s):
        text=owner[key];matches=list(PATTERN.finditer(text))
        if '${' in PATTERN.sub('',text) or any(not m[1].strip() for m in matches):findings.append({'code':'malformed_placeholder','path':path})
        for m in matches:
            if not supported:findings.append({'code':'unsupported_field','path':path});continue
            questions.setdefault(m[1],[]).append({'path':path,'offset':m.start()})
    return {'native_verified':False,'questions':questions,'findings':findings}

def preview_scenario(scenario,answers):
    s=validate_scenario(scenario);inv=placeholder_inventory(s)
    if inv['findings']:raise ValueError('Resolve malformed or unsupported placeholders first')
    if not isinstance(answers,dict) or set(answers)!=set(inv['questions']) or any(not isinstance(a,str) or not a.strip() for a in answers.values()):raise ValueError('Supply exactly one nonblank answer per case-sensitive question')
    for owner,key,path,supported in fields(s):
        if supported:owner[key]=PATTERN.sub(lambda m:answers[m[1]],owner[key])
    validate_scenario(s)
    return {'native_verified':False,'editorial_only':True,'preview':s,'questions':list(inv['questions']),'warning':'One-pass literal substitution for review; do not overwrite source or publish player answers.'}

def plan_branches(tree):
    """Authoring representation, not a native import; text never inherited implicitly."""
    seen=set();leaves=[];menus=[]
    def walk(node,ancestry,inherited,origin):
        if len(ancestry)>=64 or len(seen)>=4096:raise ValueError('Local tree safety limit exceeded')
        if not isinstance(node,dict) or set(node)!={'id','scenario','children'}:raise ValueError('Expected node id, scenario, children')
        id=node['id']
        if not isinstance(id,str) or not id.strip() or id in seen:raise ValueError('Unique nonblank branch id required')
        seen.add(id);s=validate_scenario(node['scenario']);children=node['children']
        if not isinstance(children,list):raise ValueError('children must be a list')
        lore=s['story_cards'] if s['story_cards'] else inherited; source=id if s['story_cards'] else origin
        path=ancestry+[id]
        if children:
            menus.append({'id':id,'path':path,'title':s['title'],'menu_description':s['opening'],'warning':'Parent text is not included in the leaf prompt; script inheritance requires separate review.'})
            for child in children:walk(child,path,lore,source)
        else:
            effective=deepcopy(s);effective['story_cards']=deepcopy(lore)
            leaves.append({'id':id,'path':path,'scenario':s,'lore_source':source,'effective_story_cards':deepcopy(lore),'placeholder_inventory':placeholder_inventory(effective),'audit':audit_scenario(effective)})
    walk(tree,[],[],None)
    return {'native_verified':False,'editorial_only':True,'menus':menus,'leaves':leaves,'warning':'Only Story Cards inheritance is modeled here. Scripts are separately reviewed; no native scenario export.'}
