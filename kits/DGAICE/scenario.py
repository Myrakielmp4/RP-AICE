"""DreamGen scenario planning and deterministic editorial checks.
Not a native import schema or the DreamGen runtime. No model calls.
"""
from copy import deepcopy
from collections import Counter
import re
from native import validate_draft

SCHEMA='rp-aice.dreamgen-scenario/v1'
GROUPS=('cast','locations','objects')
MODES={'take-turns','npc-only','spectate','author'}
KINDS={'narrative','character','instruction'}
VIS={'normal','hidden','excluded'}
ID=re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,63}\Z')
MACRO=re.compile(r'\{\{\s*([^{}]+?)\s*\}\}')

def check(ok,msg):
    if not ok: raise ValueError(msg)

def obj(x,fields,where):
    check(isinstance(x,dict) and set(x)==set(fields), 'Invalid fields: '+where)
    return x

def text(x,where,blank=False):
    check(isinstance(x,str) and (blank or bool(x.strip())), 'Expected text: '+where)
    check(len(x)<=1_000_000,'Text exceeds local safety bound: '+where)
    x.encode('utf-8');return x

def ident(x,where):
    check(isinstance(x,str) and ID.fullmatch(x) is not None,'Invalid identifier: '+where);return x

def seq(x,where):
    check(isinstance(x,list) and len(x)<=4096,'Expected bounded list: '+where);return x

def boolean(x,where):
    check(type(x) is bool,'Expected boolean: '+where);return x

def integer(x,where):
    check(type(x) is int and 0<=x<=1_000_000_000,'Expected nonnegative bounded token count: '+where);return x

def unique(xs,where):
    check(len(set(xs))==len(xs),'Duplicate identifier: '+where)

def own(d):
    d=validate_draft(d);check(d['target']=='dreamgen' and d['kind']=='scenario','DreamGen scenario required; use Bridge for foreign resources');return d

def structure(q):
    """Explicit 1:1 mapping; original text remains unmodified. Further editing is separate."""
    obj(q,('draft','labels','player_label','behavior','narrative_enabled','openings','examples'),'structure request')
    d=own(q['draft']);s=d['sections'];labels=obj(q['labels'],GROUPS,'labels');elements=[]
    for group in GROUPS:
        src=s.get(group,[]);rows=seq(labels[group],group)
        check(len(rows)==len(src),'Explicit mapping required for each '+group+' entry')
        for row,content in zip(rows,src):
            obj(row,('label','name'),group+' mapping')
            elements.append({'group':group,'label':row['label'],'name':row['name'],'text':content})
    out={'schema':SCHEMA,'native_verified':False,'sections':{k:v for k,v in s.items() if k not in GROUPS+('openings','examples')},'review_only':d['review_only'],'elements':elements,'player_label':q['player_label'],'behavior':q['behavior'],'narrative_enabled':q['narrative_enabled']}
    for group in ('openings','examples'):
        rows=seq(q[group],group);src=s.get(group,[])
        check(len(rows)==len(src),'Explicit mapping required for every '+group+' entry')
        out[group]=[]
        for row,content in zip(rows,src):
            if isinstance(row,dict) and 'interactions' in row:
                obj(row,('id','description','interactions'),group+' mapping')
                interactions=seq(row['interactions'],group+' interactions')
                check(bool(interactions),'Interaction list cannot be empty')
                for i in interactions:
                    obj(i,('kind','speaker','visibility','sticky','text'),'interaction mapping')
                    text(i['text'],'interaction source text')
                check('\n'.join(i['text'] for i in interactions)==content,'Split interactions must preserve source text exactly, including order and line breaks')
                out[group].append(deepcopy(row))
            else:
                obj(row,('id','description','kind','speaker','visibility','sticky'),group+' mapping')
                out[group].append({'id':row['id'],'description':row['description'],'interactions':[{k:v for k,v in row.items() if k not in ('id','description')}|{'text':content}]})
    return validate(out)

def validate(s):
    obj(s,('schema','native_verified','sections','review_only','elements','player_label','behavior','narrative_enabled','openings','examples'),'scenario')
    check(s['schema']==SCHEMA and s['native_verified'] is False,'Local scenario schema required')
    check(isinstance(s['sections'],dict) and not (set(s['sections']) & set(GROUPS+('openings','examples'))),'Invalid structured sections')
    mode=s['sections'].get('mode');check(mode in ('roleplay','story'),'Invalid mode')
    behavior=s['behavior'];check(isinstance(behavior,str) and behavior in MODES,'Invalid behavior')
    check((mode=='story')==(behavior=='author'),'Story mode requires author; roleplay uses explicit behavior mode')
    player=s['player_label'];
    if mode=='roleplay': ident(player,'player_label')
    else: check(player is None,'Story mode has no protected player label')
    boolean(s['narrative_enabled'],'narrative_enabled')
    elements=seq(s['elements'],'elements');names=[];labels=[];actors=set();groups={g:[] for g in GROUPS}
    for e in elements:
        obj(e,('group','label','name','text'),'element');g=e['group'];check(isinstance(g,str) and g in GROUPS,'Unknown element group');l=ident(e['label'],'element label');n=text(e['name'],'element name');t=text(e['text'],'element text');labels.append(l.casefold());names.append(n.casefold());groups[g].append(t)
        if g=='cast':actors.add(l)
    unique(labels,'element labels (case-insensitive)')
    if player is not None:
        check(not any(e['label'].casefold()==player.casefold() and (e['group']!='cast' or e['label']!=player) for e in elements),'Player label conflicts with element')
        actors.add(player)
    reconstructed=deepcopy(s['sections'])|groups
    for group in ('openings','examples'):
        items=seq(s[group],group);ids=[];reconstructed[group]=[]
        for item in items:
            obj(item,('id','description','interactions'),group+' item');ids.append(ident(item['id'],group+' ID'));text(item['description'],group+' description',True)
            interactions=seq(item['interactions'],group+' interactions');check(bool(interactions),'Interaction list cannot be empty');parts=[]
            for i in interactions:
                obj(i,('kind','speaker','text','visibility','sticky'),'interaction');k=i['kind'];v=i['visibility'];p=i['speaker'];check(isinstance(k,str) and k in KINDS,'Unknown interaction kind');check(isinstance(v,str) and v in VIS,'Unknown visibility');boolean(i['sticky'],'sticky');check(not(i['sticky'] and v=='excluded'),'Excluded interaction cannot be sticky in local profile');t=text(i['text'],'interaction text');parts.append(t)
                if k=='character':
                    check(isinstance(p,str) and p in actors,'Unknown character speaker')
                    check(not(group=='openings' and mode=='roleplay' and behavior!='spectate' and p==player),'Protected player speaker in opening')
                else:check(p is None,'Narrative/instruction cannot have character speaker')
                # Examples are demonstrations; do not model per-message visibility/pinning as a native capability.
                if group=='examples':check(v=='normal' and not i['sticky'],'Example interaction flags unsupported in local profile')
            reconstructed[group].append('\n'.join(parts))
        unique(ids,group+' IDs')
    own({'schema':'rp-aice.editor-draft/v1','target':'dreamgen','kind':'scenario','sections':reconstructed,'review_only':s['review_only']})
    return deepcopy(s)

def selected_opening(s,opening):
    for o in s['openings']:
        if o['id']==opening:return o
    raise ValueError('Unknown opening: '+str(opening))

def preview(s,opening):
    s=validate(s);o=selected_opening(s,opening);model=[];player=[]
    for i in o['interactions']:
        if i['visibility']!='excluded':model.append(deepcopy(i))
        if i['visibility']!='hidden':player.append(deepcopy(i))
    return {'native_verified':False,'opening':opening,'selection_description':o['description'],'player':player,'model':model,'examples_are_not_events':True,'warning':'Hidden is not a publication secrecy guarantee; preview only selected opening, not full prompt.'}

def interaction_volume(rows):
    rows=list(rows)
    return {'interactions':len(rows),'body_chars':sum(len(i['text']) for i in rows),'body_utf8_bytes':sum(len(i['text'].encode('utf-8')) for i in rows)}

def context_inventory(s):
    openings={}
    for o in s['openings']:
        rows=o['interactions']
        openings[o['id']]={'stored':interaction_volume(rows),'model':interaction_volume(i for i in rows if i['visibility']!='excluded'),'player':interaction_volume(i for i in rows if i['visibility']!='hidden'),'hidden':interaction_volume(i for i in rows if i['visibility']=='hidden'),'excluded':interaction_volume(i for i in rows if i['visibility']=='excluded'),'sticky':interaction_volume(i for i in rows if i['sticky']),'selection_description_chars':len(o['description'])}
    examples={e['id']:{**interaction_volume(e['interactions']),'description_chars':len(e['description']),'description_utf8_bytes':len(e['description'].encode('utf-8'))} for e in s['examples']}
    return {'openings':openings,'examples':examples,'sections':{k:{'body_chars':len(v),'body_utf8_bytes':len(v.encode('utf-8'))} for k,v in s['sections'].items() if isinstance(v,str)},'elements':{e['label']:{'group':e['group'],'body_chars':len(e['text']),'body_utf8_bytes':len(e['text'].encode('utf-8'))} for e in s['elements']},'scope':'Source text volumes, not token counts or assembled native context; openings are alternatives, examples are demonstrations.'}

def repetition_relationship(a,b):
    x=a.split('/');y=b.split('/')
    if x[0]==y[0]=='openings' and x[1]!=y[1]:return 'alternative_openings'
    if 'examples' in (x[0],y[0]):return 'style_demonstration'
    if 'openings' in (x[0],y[0]):return 'opening_and_other_context'
    return 'source_overlap'

def audit(s,private_markers=None):
    s=validate(s);findings=[];indexed=[];public=[]
    def add(code,path,**extra):findings.append({'code':code,'path':path,'status':'review_required',**extra})
    def collect(path,value,visible=False):
        indexed.append((path,value));
        if visible:public.append((path,value))
    for k,v in s['sections'].items():
        if isinstance(v,str):collect('sections/'+k,v,k in ('title','publication'))
        elif isinstance(v,list):
            for j,t in enumerate(v):collect(f'sections/{k}/{j}',t,k=='tags')
    for e in s['elements']:
        collect('elements/'+e['label'],e['text']);collect('elements/'+e['label']+'/name',e['name'],True)
    known={e['label'] for e in s['elements']};
    if s['player_label'] is not None:known.add(s['player_label'])
    if s['behavior']=='spectate':add('player-agency-mode','behavior',detail='Spectate authorizes AI player turns; confirm intent.')
    if len({e['name'].casefold() for e in s['elements']})<len(s['elements']):add('duplicate-name','elements')
    for group in ('openings','examples'):
        for o in s[group]:
            p=group+'/'+o['id'];collect(p+'/description',o['description'],group=='openings')
            if group=='openings' and all(i['visibility']=='hidden' for i in o['interactions']):add('no-visible-opening',p)
            if group=='openings' and all(i['visibility']=='excluded' for i in o['interactions']):add('no-model-opening',p)
            if group=='openings' and not 3<=len(o['interactions'])<=8:add('opening-length-review',p,detail='Guide suggests 3–8 interactions; not a hard limit.')
            for j,i in enumerate(o['interactions']):
                path=f'{p}/{j}';collect(path,i['text'],group=='openings' and i['visibility']!='hidden')
                if group=='openings' and i['sticky']:add('sticky-cost-review',path)
                if group=='openings' and s['behavior'] in ('take-turns','npc-only') and i['kind'] in ('instruction','narrative'):
                    # Intentionally conservative clue, not a semantic verdict.
                    if re.search(r'\b(?:you|tu|vous)\s+(?:say|said|decide|feel|think|walk|réponds|décides|ressens|pensez|décidez)\b',i['text'],re.I):add('possible-player-control',path)
    exact={};normalized={}
    for path,t in indexed:
        if path.endswith('/description') and path.startswith('openings/'):continue # user-facing selection metadata is not model prompt
        for label in sorted(set(MACRO.findall(t))):
            if label not in known:add('unresolved-label',path,label=label)
        norm=' '.join(t.casefold().split())
        if len(norm)>=8:
            if t in exact:
                other=exact[t];add('duplicate-text',path,other=other,relationship=repetition_relationship(path,other))
            else:exact[t]=path
            variants=normalized.setdefault(norm,{})
            if t not in variants and variants:
                other=next(iter(variants.values()));add('normalized-text-match',path,other=other,relationship=repetition_relationship(path,other))
            variants.setdefault(t,path)
    # Public scenario preview exposure is unverified: distinguish visible vs potential.
    markers=[] if private_markers is None else seq(private_markers,'private markers')
    for m in markers:
        text(m,'private marker');check(len(m.strip())>=4,'Private marker must contain at least four characters')
    public_paths={p for p,_ in public}
    for path,t in indexed:
        for j,m in enumerate(markers):
            if m.casefold() in t.casefold():add('private-marker' if path in public_paths else 'potential-preview-exposure',path,marker_index=j)
    return {'native_verified':False,'context_inventory':context_inventory(s),'findings':findings,'finding_count':len(findings),'counts':{'elements':len(s['elements']),'openings':len(s['openings']),'examples':len(s['examples'])},'review_required':['Canon and player agency beyond heuristics','Actual publication preview (Hidden is not a secrecy guarantee)','Model behavior and context inclusion']}

def budget(s,opening,capacity,output_reserve,overhead,costs,history):
    """Measured token counts only. Local policy: fixed, examples, sticky, recent.
    Native priorities between classes are not established; no partial truncation guessed.
    """
    s=validate(s);o=selected_opening(s,opening);c=integer(capacity,'capacity');out=integer(output_reserve,'output reserve');over=integer(overhead,'overhead');check(c>0,'Positive capacity required');check(out+over<=c,'Reserves exceed capacity');obj(costs,('fixed','examples','opening'),'costs');fixed=integer(costs['fixed'],'fixed');check(isinstance(costs['examples'],dict) and isinstance(costs['opening'],dict),'Cost maps required');
    expected_examples={e['id'] for e in s['examples']};expected_open={f'{opening}:{j}' for j,i in enumerate(o['interactions']) if i['visibility']!='excluded'}
    check(set(costs['examples'])==expected_examples and set(costs['opening'])==expected_open,'Provide exactly the measured costs for model-visible items')
    ex=[('example:'+e['id'],integer(costs['examples'][e['id']],'example cost')) for e in s['examples']];early=[];recent=[]
    for j,i in enumerate(o['interactions']):
        if i['visibility']=='excluded':continue
        k=f'{opening}:{j}';pair=('opening:'+k,integer(costs['opening'][k],'opening cost'));(early if i['sticky'] else recent).append(pair)
    hids=[];hs=[];hr=[]
    for h in seq(history,'history'):
        obj(h,('id','tokens','visibility','sticky'),'history item');hids.append(ident(h['id'],'history ID'));n=integer(h['tokens'],'history cost');v=h['visibility'];check(isinstance(v,str) and v in VIS,'Unknown history visibility');boolean(h['sticky'],'history sticky');check(not(h['sticky'] and v=='excluded'),'Excluded history cannot be sticky');
        if v!='excluded':(hs if h['sticky'] else hr).append(('history:'+h['id'],n))
    unique(hids,'history IDs');ordered=ex+early+hs+list(reversed(recent+hr));left=max(0,c-out-over-fixed);overflow=max(0,fixed+out+over-c);chosen=[];omitted=[]
    for key,n in ordered:
        if not overflow and n<=left:chosen.append(key);left-=n
        else:omitted.append(key)
    omitted_set=set(omitted);sticky_keys={k for k,_ in early+hs};example_keys={k for k,_ in ex}
    return {'complete_prompt_budget':False,'omitted_sticky':[k for k in omitted if k in sticky_keys],'omitted_examples':[k for k in omitted if k in example_keys],'selected_token_cost':sum(n for k,n in ordered if k not in omitted_set),'omitted_token_cost':sum(n for k,n in ordered if k in omitted_set),'native_verified':False,'policy':'local whole-item priority: fixed, examples in order, sticky, newest history; not native context algorithm','selected':chosen,'omitted':omitted,'remaining':left,'fixed_overflow':overflow,'capacity':c,'fixed':fixed,'output_reserve':out,'overhead':over,'warnings':['Excluded interactions and opening descriptions not counted. Example descriptions must be included in measured example cost.','Sticky is priority, not guaranteed retention. Fixed context overflow requires manual reduction.']}

def compare(a,b):
    a=validate(a);b=validate(b);r={'native_verified':False,'changed_sections':sorted(k for k in set(a['sections'])|set(b['sections']) if a['sections'].get(k)!=b['sections'].get(k)),'review_metadata_changed':a['review_only']!=b['review_only'],'behavior_changed':any(a[k]!=b[k] for k in ('behavior','player_label','narrative_enabled'))}
    for group,key in [('elements','label'),('openings','id'),('examples','id')]:
        x={e[key]:e for e in a[group]};y={e[key]:e for e in b[group]};r['changed_'+group]=sorted(k for k in x.keys()&y.keys() if x[k]!=y[k]);r['added_'+group]=sorted(y.keys()-x.keys());r['removed_'+group]=sorted(x.keys()-y.keys());r[{'elements':'element','openings':'opening','examples':'example'}[group]+'_order_changed']=list(x)!=list(y)
        detail={}
        for k in r['changed_'+group]:
            fields=sorted(f for f in x[k] if x[k][f]!=y[k][f]);entry={'fields':fields}
            if group!='elements':
                old=x[k]['interactions'];new=y[k]['interactions']
                entry['changed_interactions']={str(i):sorted(f for f in u if u[f]!=v[f]) for i,(u,v) in enumerate(zip(old,new)) if u!=v}
                entry['added_interaction_positions']=list(range(len(old),len(new)))
                entry['removed_interaction_positions']=list(range(len(new),len(old)))
                entry['interaction_comparison']='Positional comparison; insertion, deletion and reordering can shift subsequent positions.'
            detail[k]=entry
        r[{'elements':'element','openings':'opening','examples':'example'}[group]+'_changes']=detail
    return r

def test_cases(s,cases):
    s=validate(s);results=[]
    for c in seq(cases,'test cases'):
        obj(c,('opening','player_texts','model_texts'),'test case');p=preview(s,c['opening']);actual={k+'_texts':[i['text'] for i in p[k]] for k in ('player','model')}
        for k in actual:
            for t in seq(c[k],k):text(t,k)
        results.append({'opening':c['opening'],'passed':all(c[k]==v for k,v in actual.items()),'actual':actual})
    check(bool(results),'At least one test required');return {'native_verified':False,'passed':sum(x['passed'] for x in results),'total':len(results),'all_passed':all(x['passed'] for x in results),'cases':results}

def editor_plan(s):
    """Manual placement guide; private review metadata deliberately never emitted."""
    s=validate(s);sec=s['sections'];editor={}
    for key,target in [('title','title'),('premise','plot'),('setting','setting'),('style','style'),('history','history')]:
        if key in sec:editor[target]=sec[key]
    for group,target in [('cast','characters'),('locations','locations'),('objects','objects')]:
        editor[target]=[{k:v for k,v in e.items() if k!='group'} for e in s['elements'] if e['group']==group]
    for group in ('openings','examples'):
        editor[group]=[]
        for o in s[group]:
            record={'id':o['id'],'description':o['description'],'interactions':[]}
            for i in o['interactions']:
                x={k:v for k,v in i.items() if k not in ('visibility','sticky')}
                if group=='openings':x.update(hidden=i['visibility']=='hidden',excluded=i['visibility']=='excluded',sticky=i['sticky'])
                record['interactions'].append(x)
            editor[group].append(record)
    manual={k:v for k,v in sec.items() if k not in ('title','premise','setting','style','history')}
    manual.update(player_label=s['player_label'],behavior=s['behavior'],narrative_enabled=s['narrative_enabled'])
    return {'native_verified':False,'publish_ready':False,'scope':'manual placement only; not native serialization','editor':editor,'manual_review':manual,'warnings':['Check labels, speaker assignment, visibility and publication preview in editor.','Opening IDs are local tracking identifiers, not platform IDs.','Review-only metadata retained in structured source, excluded from placement plan.','Do not concatenate alternative openings or copy examples into story history.','Review instructions, player role, tags and publication metadata separately.']}

def compare_observed(s,opening,observation):
    obj(observation,('player_texts','model_texts'),'observation');expected=preview(s,opening);r={'native_verified':False,'opening':opening,'scope':'user-supplied opening observations; not a runtime test'}
    for k in ('player','model'):
        v=observation[k+'_texts'];target=[i['text'] for i in expected[k]]
        if v is None:r[k]='unobserved';continue
        for t in seq(v,k):text(t,k)
        r[k]='match' if v==target else 'different'
    return r
