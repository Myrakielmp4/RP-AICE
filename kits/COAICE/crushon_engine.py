"""Local World Card and character review; never execute or publish content.
Documented retrieval rules are separated from explicit simulation assumptions.
"""
from collections import defaultdict, Counter
from copy import deepcopy
import re
import unicodedata
from world_card import validate_world
from native import validate_draft

VISIBILITIES={'private','unlisted','public','unknown'}
MAX_NOTES=4096  # local analysis guard, not a platform limit
MAX_KEYWORDS=16384

def normalize(text):
    if not isinstance(text,str):raise ValueError('Expected string')
    # Casefold + punctuation deletion is our reproducible interpretation;
    # deliberately no compatibility normalization (width is significant).
    return ''.join(c for c in text.casefold() if not unicodedata.category(c).startswith('P'))

def _index(world):
    w=validate_world(world)
    notes={g['note_type']+'/'+n['name']:n for g in w['notes'] for n in g['items']}
    if len(notes)>MAX_NOTES or sum(len(n['key_words']) for n in notes.values())>MAX_KEYWORDS:
        raise ValueError('Local analysis limit exceeded')
    return w,notes

def _int(v,name,minimum=0):
    if type(v) is not int or v<minimum:raise ValueError(f'{name} must be an integer >= {minimum}')
    return v

def _keys(n):
    keys=[normalize(k) for k in n['key_words']]
    if n['trigger_mode']=='keyword' and any(not k.strip() for k in keys):raise ValueError('Keyword empty after punctuation normalization')
    return keys

def _find(code,locations,detail,confidence='review'):
    return {'code':code,'locations':locations,'detail':detail,'confidence':confidence}

def _result(**kwargs):return dict(native_verified=False,**kwargs)

def _body_volume(notes,ids):
    rows=[notes[k]['description'] for k in ids]
    return {'notes':len(rows),'body_chars':sum(len(v) for v in rows),'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows)}

def _world_inventory(notes):
    return {'stored':_body_volume(notes,notes),'always_on':_body_volume(notes,(k for k,n in notes.items() if n['trigger_mode']=='always_on')),'conditional':_body_volume(notes,(k for k,n in notes.items() if n['trigger_mode']=='keyword'))}

def simulate(world,text,budget=None,costs=None):
    _,notes=_index(world);msg=normalize(text);hits={}
    for key,n in notes.items():
        keys=_keys(n)
        matched=[raw for raw,norm in zip(n['key_words'],keys) if norm.strip() and norm in msg]
        if n['trigger_mode']=='always_on' or matched:hits[key]=matched
    candidates=sorted(hits,key=lambda k:-notes[k]['priority_level'])
    result=_result(candidates=candidates,matched_keywords=hits,selected=None,dropped=None,
        selection_uncertain=None,model='local current user message; casefold; remove Unicode punctuation; literal substring; no width folding or recursive search')
    candidate_ids=set(candidates);volume=_world_inventory(notes)
    volume.update(candidates=_body_volume(notes,candidates),untriggered=_body_volume(notes,(k for k in notes if k not in candidate_ids)),selected=None,dropped=None)
    result['context_volume']=volume
    if budget is None:
        if costs is not None:raise ValueError('Costs require an explicit budget')
        return result
    _int(budget,'budget')
    if not isinstance(costs,dict) or set(costs)!=set(notes):raise ValueError('Provide measured token costs for every note ID, no extras')
    for k,v in costs.items():_int(v,k,1)
    def pack(order,stop=False):
        selected=[];remaining=budget
        for k in order:
            if costs[k]<=remaining:selected.append(k);remaining-=costs[k]
            elif stop:break
        return selected,remaining
    selected,remaining=pack(candidates)
    reverse_order=sorted(reversed(candidates),key=lambda k:-notes[k]['priority_level'])
    reverse,_=pack(reverse_order);stopped,_=pack(candidates,True)
    # If capacity is exceeded, these are examples, not exhaustive possible outcomes.
    result.update(selected=selected,dropped=[k for k in candidates if k not in selected],used=budget-remaining,remaining=remaining,
        budget=budget,reverse_tie_selected=reverse,stop_at_first_overflow_selected=stopped,
        selection_uncertain=sum(costs[k] for k in candidates)>budget,
        selection_model='descending stars; original file order within ties; skip whole non-fitting notes; reverse tie and stop-on-overflow alternatives')
    volume.update(selected=_body_volume(notes,selected),dropped=_body_volume(notes,result['dropped']))
    return result

def audit_world(world):
    w,notes=_index(world);findings=[];bodies=defaultdict(list);normalized_bodies=defaultdict(list);keywords=defaultdict(set)
    for key,n in notes.items():
        bodies[n['description']].append(key)
        normalized_bodies[' '.join(n['description'].split()).casefold()].append(key)
        if n['trigger_mode']=='keyword':
            try:keys=_keys(n)
            except ValueError:
                findings.append(_find('empty_normalized_keyword',[key],'Punctuation-only trigger; fix before simulation','confirmed_local'));continue
            for k in keys:
                keywords[k].add(key)
                if len(k.strip())<=2:findings.append(_find('short_keyword',[key],'Very short substring may match unrelated words'))
            if len(set(keys))<len(keys):findings.append(_find('normalized_duplicate_key',[key],'Keywords collapse under local normalization'))
    for ids in bodies.values():
        if len(ids)>1:findings.append(_find('duplicate_body',ids,'Exact description; review whether duplication is required'))
    for ids in normalized_bodies.values():
        if len({notes[k]['description'] for k in ids})>1:findings.append(_find('normalized_body_match',ids,'Distinct descriptions match after normalization; review meaning and scope before editing'))
    # Bound detailed overlap analysis; exact shared triggers are always reported.
    for k,ids in keywords.items():
        if len(ids)>1:findings.append(_find('keyword_overlap',sorted(ids),'Identical normalized trigger'))
    keys=sorted(keywords,key=lambda k:(len(k),k));overlap_complete=len(keys)<=1500
    if overlap_complete:
        seen=set()
        for i,k in enumerate(keys):
            for other in keys[i+1:]:
                if k in other:
                    ids=tuple(sorted(keywords[k]|keywords[other]))
                    if len(ids)>1 and ids not in seen:
                        findings.append(_find('keyword_overlap',list(ids),'One trigger is a substring of another'));seen.add(ids)
    always=[k for k,n in notes.items() if n['trigger_mode']=='always_on']
    if len(always)>5:findings.append(_find('many_always_on',always,'Guide recommends roughly 3–5 essential permanent notes; not a hard limit'))
    stars=Counter(n['priority_level'] for n in notes.values())
    if len(notes)>5 and len(stars)==1:findings.append(_find('flat_priority',list(notes),'All notes share the same priority; budget pressure cannot distinguish importance'))
    return _result(valid=True,world=w['name'],categories={g['note_type']:len(g['items']) for g in w['notes']},
        note_count=len(notes),always_on=always,priority_counts=dict(stars),description_chars=sum(len(n['description']) for n in notes.values()),
        context_inventory=_world_inventory(notes),overlap_complete=overlap_complete,findings=findings,review_required=['canon and placement','public content and rights','live active-note chip','actual model budget'])

def compare_worlds(before,after,messages,budget=None,before_costs=None,after_costs=None):
    a,old=_index(before);b,new=_index(after)
    if not isinstance(messages,list) or not messages or any(not isinstance(x,str) for x in messages):raise ValueError('Provide a nonempty message test list')
    changed=sorted(k for k in old.keys()&new.keys() if old[k]!=new[k]);turns=[]
    for text in messages:
        ra=simulate(a,text,budget,before_costs);rb=simulate(b,text,budget,after_costs)
        x=set(ra['candidates']);y=set(rb['candidates'])
        row={'text':text,'gained':sorted(y-x),'lost':sorted(x-y),'changed_candidates':sorted(x&y&set(changed))}
        if budget is not None:
            sa=set(ra['selected']);sb=set(rb['selected']);row.update(selection_gained=sorted(sb-sa),selection_lost=sorted(sa-sb),selection_uncertain=ra['selection_uncertain'] or rb['selection_uncertain'],before_selection=ra,after_selection=rb)
        turns.append(row)
    return _result(added=sorted(new.keys()-old.keys()),removed=sorted(old.keys()-new.keys()),changed=changed,
        changed_fields={k:sorted(f for f in old[k].keys()|new[k].keys() if old[k].get(f)!=new[k].get(f) or (f in old[k])!=(f in new[k])) for k in changed},cost_changed=sorted(k for k in old.keys()&new.keys() if budget is not None and before_costs[k]!=after_costs[k]),
        metadata_changed=[k for k in ('name','introduction') if a[k]!=b[k]],order_changed=list(old)!=list(new),turns=turns)

def check_cases(world,cases):
    _,notes=_index(world)
    if not isinstance(cases,list) or not cases:raise ValueError('At least one test case required')
    results=[]
    for c in cases:
        if not isinstance(c,dict) or set(c)!={'text','required','forbidden'}:raise ValueError('Expected text, required, forbidden')
        for k in ('required','forbidden'):
            v=c[k]
            if not isinstance(v,list) or any(not isinstance(x,str) or x not in notes for x in v) or len(set(v))!=len(v):raise ValueError('Unknown or duplicate expected note ID')
        required,forbidden=set(c['required']),set(c['forbidden'])
        if required&forbidden or not (required|forbidden):raise ValueError('Contradictory or empty test expectations')
        active=set(simulate(world,c['text'])['candidates']);missing=sorted(required-active);unexpected=sorted(forbidden&active)
        results.append({'text':c['text'],'passed':not(missing or unexpected),'missing':missing,'unexpected':unexpected,'candidates':sorted(active)})
    return _result(passed=all(r['passed'] for r in results),cases=results,scope='candidate activation, not native runtime or budget selection')

def _character(d):
    d=validate_draft(d)
    if (d['target'],d['kind'])!=('crushon','character'):raise ValueError('Expected CrushOn character worksheet')
    return d

def audit_character(character):
    d=_character(character);s=d['sections'];findings=[];openings=defaultdict(list)
    for i,o in enumerate(s['openings']):
        openings[' '.join(o.split()).casefold()].append(str(i))
        if re.search(r'\{\{user\}\}\s+(?:says?|asks?|replies|feels?|thinks?|decides?|nods?|walks?|dit|répond|pense|décide|hoche|ressent)\b',o,re.I):
            findings.append(_find('player_agency_hint',[f'openings/{i}'],'Possible assigned player action or dialogue; confirm in semantic review'))
    for ids in openings.values():
        if len(ids)>1:findings.append(_find('duplicate_opening',['openings/'+x for x in ids],'Repeated opening'))
    if not s.get('publication','').strip():findings.append(_find('missing_public_intro',['publication'],'Public synopsis not prepared; editorial review'))
    if s.get('cast') and len(s['cast'])>1 and not s.get('examples'):
        findings.append(_find('multi_character_voice',['cast','examples'],'Verify distinct voices and knowledge for each NPC'))
    return _result(valid=True,section_sizes={k:len(v) if isinstance(v,str) else sum(map(len,v)) for k,v in s.items()},findings=findings,
        review_required=['motives, continuity and NPC initiative','player agency','visibility, rating and tags','model-specific behavior'])

def audit_bundle(character,worlds,character_visibility='unknown',world_visibility='unknown',definition_visible=None,private_literals=None):
    d=_character(character);s=d['sections'];findings=audit_character(d)['findings']
    if not isinstance(worlds,list) or len(worlds)>1:raise ValueError('Only one World Card per character/chat; use a different bundle per variant')
    if character_visibility not in VISIBILITIES or world_visibility not in VISIBILITIES:raise ValueError('Invalid visibility')
    if definition_visible is not None and type(definition_visible) is not bool:raise ValueError('definition_visible must be boolean or null')
    if private_literals is None:private_literals=[]
    if not isinstance(private_literals,list) or any(not isinstance(t,str) or not t.strip() for t in private_literals):raise ValueError('Private literals must be nonblank strings')
    surfaces={'character/publication':s.get('publication',''),'character/title':s['title'],'character/character_name':s.get('character_name','')}
    surfaces.update({f'character/openings/{i}':t for i,t in enumerate(s['openings'])})
    surfaces.update({f'character/tags/{i}':t for i,t in enumerate(s.get('tags',[]))})
    if definition_visible is not False:
        for k,v in s.items():
            if k in ('publication','title','character_name','openings','tags'):continue
            if isinstance(v,str):surfaces[f'character/{k}']=v
            elif isinstance(v,list):
                for i,item in enumerate(v):surfaces[f'character/{k}/{i}']=item
    if worlds:
        w,notes=_index(worlds[0]);findings.extend(audit_world(w)['findings'])
        if world_visibility=='private' and character_visibility in ('public','unlisted'):
            findings.append(_find('private_world_attachment',['world'],'Private world availability to other users must be verified; do not assume public access'))
        if world_visibility!='private':
            surfaces.update({'world/name':w['name'],'world/introduction':w['introduction']})
            for k,n in notes.items():
                surfaces['world/'+k+'/name']=n['name'];surfaces['world/'+k+'/description']=n['description']
                for i,kw in enumerate(n['key_words']):surfaces[f'world/{k}/keywords/{i}']=kw
        for k,n in notes.items():
            body=' '.join(n['description'].split()).casefold()
            for field in ('description','personality','history','setting','instructions','premise'):
                if body in ' '.join(s.get(field,'').split()).casefold():
                    findings.append(_find('core_lore_duplicate',[field,k],'World note repeated in character core; review whether essential without attachment'))
    # Never echo the sensitive literal itself in reports.
    for path,t in surfaces.items():
        if any(secret.casefold() in t.casefold() for secret in private_literals):
            findings.append(_find('private_literal_exposed',[path],'User-supplied confidential literal occurs on a potentially exposed surface','confirmed_local'))
    return _result(valid=True,findings=findings,attachment_count=len(worlds),review_required=['actual model eligibility','world attachment in new chat','definition visibility and note visibility','native trigger tests'])

def plan_editor(character,worlds,opening_index=0,character_visibility='unknown',world_visibility='unknown',definition_visible=None,private_literals=None,standalone_notes=None):
    audit=audit_bundle(character,worlds,character_visibility,world_visibility,definition_visible,private_literals)
    d=_character(character);s=d['sections'];_int(opening_index,'opening_index')
    if opening_index>=len(s['openings']):raise ValueError('Opening index out of range')
    # Separate direct copy fields from draft sections that need editorial assembly.
    name=s.get('character_name','')
    fields={'name':name if name.strip() else s['title'],'introduction':s.get('publication',''),'greeting':s['openings'][opening_index]}
    # The documented Personality field includes identity/background/appearance.
    # Keep legacy description whole; never infer or split its appearance details.
    # Copy an explicitly separate Appearance field as-is, without duplicating it.
    fields['personality']='\n\n'.join(f'{label}:\n{s[k]}' for k,label in [('description','Character description'),('personality','Personality')] if s.get(k,'').strip())
    if 'appearance' in s:fields['appearance']=s['appearance']
    if 'premise' in s:fields['scenario']=s['premise']
    if 'examples' in s:fields['example_dialogue']=s['examples']
    if 'tags' in s:fields['tags']=s['tags']
    # Explicit creator allocation only. A fixed field is not a native trigger or a secret store.
    notes=_index(worlds[0])[1] if worlds else {}
    if standalone_notes is None:standalone_notes={}
    if not isinstance(standalone_notes,dict) or any(k not in notes or v not in ('personality','scenario') for k,v in standalone_notes.items()):
        raise ValueError('Standalone note mapping requires known note IDs and personality or scenario')
    placed={};fixed=[];review_findings=audit['findings']
    for k,n in notes.items():
        if k not in standalone_notes:continue
        field=standalone_notes[k];heading=n['name']
        if 'age' in n:heading+=' | Age: '+str(n['age'])
        if 'gender' in n:heading+=' | Gender: '+n['gender']
        block=heading+':\n'+n['description']
        fields[field]='\n\n'.join(v for v in (fields.get(field,''),block) if v)
        placed[k]=field
        if n['trigger_mode']=='keyword':fixed.append(k)
    if definition_visible is not False and private_literals:
        for field in sorted(set(placed.values())):
            if any(secret.casefold() in fields[field].casefold() for secret in private_literals):
                review_findings.append(_find('private_literal_exposed',['editor/'+field],'User-supplied confidential literal occurs in a potentially exposed destination','confirmed_local'))
    unplaced=[k for k in notes if k not in placed]
    coverage={'placed':placed,'unplaced':unplaced,'unplaced_always_on':[k for k in unplaced if notes[k]['trigger_mode']=='always_on'],'conditional_became_fixed':fixed,'all_source_notes_placed':not unplaced,'native_activation_preserved':False,'placed_volume':_body_volume(notes,placed),'unplaced_volume':_body_volume(notes,unplaced)}
    if coverage['unplaced_always_on']:review_findings.append(_find('standalone_always_on_unplaced',coverage['unplaced_always_on'],'Review essential permanent notes before standalone delivery'))
    if fixed:review_findings.append(_find('conditional_note_became_fixed',fixed,'Selected note text is now permanent; keyword and priority behavior is unavailable'))
    mapped_sections={'title':'name','character_name':'name','publication':'introduction','openings':'greeting and alternatives','description':'personality','personality':'personality','appearance':'appearance','premise':'scenario','examples':'example_dialogue','tags':'tags'}
    # Only report a source name/title as transferred if its value is actually used.
    for key in ('title','character_name'):
        if s.get(key)!=fields['name']:mapped_sections.pop(key,None)
    mapped=set(mapped_sections)
    return _result(scope='manual editor worksheet; verify actual field mapping and assemble complete definition before saving',
        editor_fields=fields,mapped_sections={k:v for k,v in mapped_sections.items() if k in s},alternate_openings=[o for i,o in enumerate(s['openings']) if i!=opening_index],
        opening_index=opening_index,unmapped_sections={k:v for k,v in s.items() if k not in mapped},review_only=d['review_only'],
        source_title=s['title'],source_character_name=s.get('character_name'),
        world_candidate=validate_world(worlds[0]) if worlds else None,
        world_candidate_status='archival_only_pending_free_evidence' if worlds else 'not_requested',
        free_runtime_verified=False,standalone_note_coverage=coverage,
        settings={'character_visibility':character_visibility,'world_visibility':world_visibility,'definition_visible':definition_visible},
        findings=review_findings,review_required=audit['review_required']+['review combined Personality field, appearance allocation, history, instructions and all unmapped sections; do not publish review_only automatically']+(['World Card is source/review material only pending current free entitlement evidence; keep essential rules in standalone character fields and report unavailable conditional activation'] if worlds else []))

def context_budget(context_window,allocations,world_budget):
    _int(context_window,'context_window',1);_int(world_budget,'world_budget')
    if not isinstance(allocations,dict) or not allocations:raise ValueError('Provide named token allocations')
    for k,v in allocations.items():
        if not isinstance(k,str) or not k.strip():raise ValueError('Invalid allocation name')
        _int(v,k)
    remaining=context_window-sum(allocations.values())-world_budget
    return _result(context_window=context_window,allocations=deepcopy(allocations),world_budget=world_budget,remaining=remaining,over_budget=remaining<0,scope='user-supplied measured or explicitly estimated tokens; not native budget')


def compare_observed(world,observations):
    """Reconcile user-supplied active-note chip observations; not independent verification."""
    _,notes=_index(world)
    if not isinstance(observations,list) or not observations:raise ValueError('Provide nonempty observation list')
    rows=[]
    for ob in observations:
        if not isinstance(ob,dict) or set(ob)!={'text','active','model','context'}:raise ValueError('Expected text, active, model and context')
        if any(not isinstance(ob[k],str) or not ob[k].strip() for k in ('model','context')):raise ValueError('Record model and test conditions')
        active=ob['active']
        if not isinstance(active,list) or any(not isinstance(x,str) or x not in notes for x in active) or len(set(active))!=len(active):raise ValueError('Unknown or duplicate observed note ID')
        candidate=set(simulate(world,ob['text'])['candidates']);observed=set(active)
        rows.append(dict(text=ob['text'],model=ob['model'],context=ob['context'],observed=sorted(observed),candidate_not_observed=sorted(candidate-observed),observed_not_candidate=sorted(observed-candidate)))
    return _result(turns=rows,scope='user-reported observations only; discrepancies may reflect budget, history, attachment or native normalization')
