"""Bounded reviewed static destinations. Never execute source or certify import."""
from copy import deepcopy
from .reverse import digest
from .import_formats import inspect_external
from .lore_profiles import EMBEDDED_BOOKS, BINDING_REVIEW, static_lore_source, static_review_errors, literal_keys, has_decorator, static_control_paths

CARD_TEXT = ('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')
CARD_FIELDS = set(CARD_TEXT) | {'alternate_greetings','tags','extensions'}


def pointer(value):
    return str(value).replace('~','~0').replace('/','~1')


def text(obj, key, required=False):
    value = obj.get(key, '')
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError('Expected text: '+key)
    value.encode('utf-8')
    return value


def strings(value):
    return isinstance(value, list) and all(isinstance(s,str) and s.strip() for s in value)


def plan_result(source,kind,route,draft,mapping,review):
    return {'schema':'rp-aice-bridge.'+route+'-plan/v1','source_kind':kind,'source_sha256':digest(source),'draft':draft,'mapping':mapping,'review':review,'native_verified':False,'free_release_status':'PROVISIONAL','status':'editorial_review_required'}


def plan_st_character(source):
    if not isinstance(source,dict):raise ValueError('Expected source object')
    d=dict.fromkeys(CARD_TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={})
    mapping=[];review=[]
    def note(path,reason):review.append({'path':path,'reason':reason})
    def mapped(path,target):mapping.append({'source':path,'target':target})
    if source.get('schema')=='vflip_character_v1':
        info=inspect_external(source)
        if not info['shape_ok']:raise ValueError('Invalid native source envelope or shape')
        a=source['avatar'];prefix='/avatar/';kind='vflip_character_v1'
        chat_name=text(a,'chatName')
        if chat_name.strip():
            d['name']=chat_name;mapped(prefix+'chatName','name')
        else:
            d['name']=text(a,'name',True);mapped(prefix+'name','name')
            note(prefix+'chatName','Optional chat name empty or absent; public name used as fallback')
        sections=a.get('definitionSections',{})
        core=text(a,'personality')
        blocks=['# Personality\n'+core] if core.strip() else []
        blocks.extend('# '+k+'\n'+text(sections,k) for k in sections if text(sections,k).strip())
        d['personality']='\n\n'.join(blocks)
        if core.strip():mapped(prefix+'personality','personality')
        if sections:mapped(prefix+'definitionSections','personality (review allocation)')
        if not d['personality']:note('@core','No nonblank character core in source; provide reviewed model-facing identity before build')
        for k,t in [('scenario','scenario'),('greeting','first_mes'),('exampleDialogue','mes_example')]:
            d[t]=text(a,k,k=='greeting');mapped(prefix+k,t)
        for i,row in enumerate(a.get('firstMessages',[])):
            path=prefix+'firstMessages/'+str(i)
            if isinstance(row,dict):
                d['alternate_greetings'].append(text(row,'text',True))
                for k in row:
                    if k!='text':note(path+'/'+pointer(k),'Opening-specific private metadata requires manual adaptation')
            elif isinstance(row,str) and row.strip():
                d['alternate_greetings'].append(row);note(path,'Legacy textual opening; review setup separately')
            else:raise ValueError('Invalid alternate opening')
            mapped(path,'alternate_greetings/'+str(i))
        used={'chatName','personality','definitionSections','scenario','greeting','exampleDialogue','firstMessages'}
        if not chat_name.strip():used.add('name')
        for k in source:
            if k not in ('schema','schema_version','avatar'):note('/'+pointer(k),'Unmapped envelope metadata')
    elif not any(k in source for k in ('schema','spec')) and {'card','display_name','starting_scenarios'}<=source.keys():
        a=source;prefix='/';kind='saucepan_companion'
        d['name']=text(a,'name',True);d['personality']=text(a,'card',True);d['mes_example']=text(a,'example_dialogue')
        for k,t in [('name','name'),('card','personality'),('example_dialogue','mes_example')]:mapped(prefix+k,t)
        starts=a['starting_scenarios']
        if not isinstance(starts,list) or not starts or any(not isinstance(x,dict) for x in starts):raise ValueError('At least one valid opening required')
        messages=[text(x,'message',True) for x in starts];d['first_mes']=messages[0];d['alternate_greetings']=messages[1:]
        for i,row in enumerate(starts):
            path='/starting_scenarios/'+str(i);mapped(path+'/message','first_mes' if not i else 'alternate_greetings/'+str(i-1))
            for k in row:
                if k!='message':note(path+'/'+pointer(k),'Opening-specific metadata needs review')
        used={'name','card','example_dialogue','starting_scenarios'}
    else:raise ValueError('Expected native vFlip Character or Saucepan Companion')
    for k in a:
        if k not in used:note(prefix+pointer(k),'Unmapped source field; review public profile, private prompts, controls, tags, assets and links separately')
    note('@identity','Redistribute model-facing fields; public descriptions are not runtime identity')
    note('@classification','Explicitly reconcile age, content warnings, tags and target publication settings; no classification inferred')
    note('@openings','Preserve agency, reconcile private opening assumptions and keep each variant')
    return plan_result(source,kind,'st-character',d,mapping,review)


def check_review(request,plan,errors):
    errors.extend(static_review_errors(request,plan))


def result(errors,payload=None):
    return {'ready':not errors,'payload':None if errors else payload,'errors':errors,'native_verified':False,'free_release_status':'BLOCKED' if errors else 'PROVISIONAL','scope':'Bounded reviewed static candidate; no native import, runtime or semantic equivalence certification'}


def build_st_character(request):
    if not isinstance(request,dict):return result(['Expected request object'])
    try:p=plan_st_character(request.get('source'))
    except (ValueError,TypeError) as e:return result([str(e)])
    errors=[];check_review(request,p,errors);d=request.get('data')
    if not isinstance(d,dict) or set(d)!=CARD_FIELDS:return result(errors+['Expected bounded Tavern V2 fields only'])
    try:
        for k in CARD_TEXT:text(d,k,k in ('name','first_mes','personality'))
    except ValueError as e:errors.append(str(e))
    if not strings(d['alternate_greetings']) or len(d['alternate_greetings'])!=len(p['draft']['alternate_greetings']):errors.append('Preserve alternate opening count and text')
    if not strings(d['tags']):errors.append('Expected string tags')
    if d['extensions']!={}:errors.append('No extensions or automations in bounded adapter')
    return result(errors,{'spec':'chara_card_v2','spec_version':'2.0','data':deepcopy(d)})


def new_write(title,body,keys,i):
    return {'chapter':'','title':title,'content':body,'activation':'auto','keys':deepcopy(keys),'secondary':{'any':[],'all':[],'none':[],'notAll':[]},'probability':100,'minMessages':0,'maxMessages':None,'priority':3,'revealMinCloseness':0,'position':i,'enabled':False,'caseSensitive':False,'matchWholeWords':True,'useRegex':False,'scanDepth':None,'inclusionGroup':None,'groupWeight':100,'groupPrioritize':False,'excludeRecursion':False,'preventRecursion':False,'delayUntilRecursion':0,'sticky':0,'cooldown':0,'delay':0,'insertionPosition':'system','insertionDepth':4,'insertionOrder':0,'insertionRole':'system'}


def plan_vflip_lore(source,name=None,source_format=None):
    kind,root,prefix,field,rows=static_lore_source(source,source_format)
    if kind=='vflip_lorebook_v1':raise ValueError('Same-format native work belongs to VFAICE')
    mapping=[];review=[]
    def note(path,reason):review.append({'path':path,'reason':reason})
    d={'schema':'vflip_lorebook_v1','schema_version':1,'name':name if name is not None else root.get('name',''),'description':'','scan_depth':None,'token_budget':None,'min_activations':None,'max_recursion_steps':None,'entries':[]}
    text(d,'name',True)
    if len(d['name'].encode('utf-16-le'))//2>120:raise ValueError('Name exceeds historical editor threshold')
    if kind=='saucepan_lorebook':d['description']=text(root,'short_description')
    for row in rows:
        path=row['path'];e=row['entry']
        if row['dynamic']:note(path,'Withheld: script or decorator metadata requires separate mechanics review');continue
        if not row['body'].strip():note(path,'Withheld: empty source entry');continue
        idx=len(d['entries']);d['entries'].append(new_write(row['title'],row['body'],row['keys'],idx));mapping.append({'source':path,'target':'/entries/'+str(idx)})
        note(path,'Review source entry controls, keys, IDs, disabled state, privacy and retrieval semantics; candidate disabled with neutral observed defaults'+('; dynamic or ambiguous keys withheld' if row['unsafe_keys'] else '')+('; source constant flag absent, not explicitly conditional' if kind=='janitor_native_lorebook' and 'constant' not in e else ''))
        if row['unsafe_keys'] and row['key_field'] in e:note(path+'/'+row['key_field'],'Dynamic or ambiguous keys withheld; supply reviewed literal replacements or retain outside static adapter')
        for tail,reason in static_control_paths(row):
            if kind=='janitor_native_lorebook' and tail=='/constant' and e['constant'] is True:reason+=' Explicit constant: review equivalent always-on placement before enabling the candidate.'
            note(path+tail,reason)
    for k in root:
        if k not in (field,'name'):note(prefix+'/'+pointer(k),'Review source-level metadata, classification, budgets and relationships')
    note('@activation','Resolve semantic retrieval, regex, secondary conditions, recursion and secrets manually; all entries remain disabled pending target review')
    if source_format in EMBEDDED_BOOKS:note('@binding',BINDING_REVIEW)
    return {**plan_result(source,kind,'vflip-lorebook',d,mapping,review),'draft_sha256':digest(d),**({'source_format':source_format} if source_format is not None else {})}


def build_vflip_lore(request):
    if not isinstance(request,dict):return result(['Expected request object'])
    try:p=plan_vflip_lore(request.get('source'),request.get('name'),request.get('source_format'))
    except (ValueError,TypeError) as e:return result([str(e)])
    errors=[];check_review(request,p,errors);d=request.get('lorebook');original=p['draft']
    if ('source_format' in p or p['source_kind']=='janitor_native_lorebook') and 'reviewed_draft_sha256' not in request:errors.append('Explicit book selection or Janitor native array requires reviewed draft fingerprint')
    if 'reviewed_draft_sha256' in request:
        try:
            if request['reviewed_draft_sha256']!=digest(d):errors.append('Reviewed draft fingerprint mismatch')
        except (ValueError,TypeError) as exc:errors.append(str(exc))
    if not isinstance(d,dict) or set(d)!=set(original):return result(errors+['Expected bounded native lorebook fields'])
    for k in original:
        if k not in ('description','name','entries') and (type(d[k]) is not type(original[k]) or d[k]!=original[k]):errors.append('Protected root field: '+k)
    try:
        for k,cap in [('name',120),('description',4000)]:
            if len(text(d,k,k=='name').encode('utf-16-le'))//2>cap:errors.append(k+' exceeds historical editor threshold')
    except ValueError as e:errors.append(str(e))
    entries=d['entries']
    if not isinstance(entries,list) or not entries or len(entries)!=len(original['entries']):return result(errors+['Keep one entry per mapped source; nonempty candidate required'])
    for i,(e,base) in enumerate(zip(entries,original['entries'])):
        if not isinstance(e,dict) or set(e)!=set(base):errors.append(f'Entry {i}: expected bounded Write fields');continue
        try:
            for k in ('title','chapter','content'):text(e,k,k!='chapter')
        except ValueError as exc:errors.append(str(exc))
        if not literal_keys(e['keys']) or (e['activation']=='auto' and not e['keys']):errors.append(f'Entry {i}: reviewed literal keys required for auto activation')
        if isinstance(e['content'],str) and has_decorator(e['content']):errors.append(f'Entry {i}: decorators require separate mechanics review')
        if e['activation'] not in ('auto','constant'):errors.append(f'Entry {i}: unsupported activation')
        for k,v in base.items():
            if k not in ('title','chapter','content','keys','activation') and (type(e[k]) is not type(v) or e[k]!=v):errors.append(f'Entry {i}: protected field {k}')
    return result(errors,deepcopy(d))
