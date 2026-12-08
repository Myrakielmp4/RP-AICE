"""Optional RedLine editor worksheet audit. Never a native import or runtime."""
import json
import math

PROFILE_FIELDS=('appearance','personality','voice_speech','background','goals_fears',
                'quirks_habits','relationships','other_notes','prior_memories')
TARGETS=('Guidelines','Plot','World Reminder','Output Formatting',
         'Character Biography','Dialogue Examples','Direct chat only')
CODEX_OPTIONS=('AI can update','Auto expand on read','Read once','Unlockable',
               'Hidden (AI only)','Spoiler','Pinned')
FORGE_LIMITS={'writing_style':4000,'functions_prompt':5000,'system_reminder':100,
              'name_generator':500,'character_manager':500,'dice_rolls':500,
              'character_stats':500}
STORY_LIMITS={'prompt_plot':20000,'guidelines':20000,'reminder':20000,'output':100}

def strict_load(raw):
    def pairs(xs):
        result={}
        for k,v in xs:
            if k in result:raise ValueError('Duplicate JSON key: '+k)
            result[k]=v
        return result
    def invalid(x):raise ValueError('Nonfinite JSON: '+x)
    def number(x):
        n=float(x)
        if not math.isfinite(n):raise ValueError('Nonfinite JSON number')
        return n
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid,parse_float=number)

def audit(data,counts=None):
    """Report source shape and supplied counter observations without changing data."""
    errors=[]; warnings=[]; openings=[]; budgets={}; sizes={}
    def text(value):
        return isinstance(value,str)
    def nonblank(value):
        return text(value) and bool(value.strip())
    def require(ok,message):
        if not ok:errors.append(message)
    def shape(value,required,optional=(),label='object'):
        if not isinstance(value,dict):
            errors.append(label+': expected object');return False
        valid=set(required)<=set(value)<=set(required)|set(optional)
        require(valid,label+': missing or unsupported keys')
        return valid
    def texts(value,label,allow_empty=True):
        ok=isinstance(value,list) and all(nonblank(x) for x in value)
        require(ok and (allow_empty or bool(value)),label+': expected text list')
        return ok
    def scalar_fields(value,required,optional=(),label='fields'):
        if not shape(value,required,optional,label):return False
        require(all(text(v) for v in value.values()),label+': expected text values')
        return True
    def opening_rows(value):
        if not isinstance(value,list) or not value:
            errors.append('openings: expected at least one independent hook/scene pair');return
        for i,row in enumerate(value):
            if not shape(row,('hook','scene'),label='opening '+str(i)):continue
            if not nonblank(row['hook']) or not nonblank(row['scene']):
                errors.append('opening '+str(i)+': nonblank hook and scene required');continue
            words=len(row['hook'].split())
            openings.append({'index':i,'hook_words':words,'scene_characters':len(row['scene'])})
            if words!=20:warnings.append('opening '+str(i)+': hook target is about 20 words; local whitespace count '+str(words))
    def rating():
        require(data.get('rating') in ('SFW','M17','NSFW'),'Explicit SFW/M17/NSFW rating required')
        require(type(data.get('involves_minors')) is bool,'Explicit involves_minors flag required')
        if data.get('involves_minors') is True:
            require(data.get('rating')=='SFW','Content involving minors must be SFW')
    def limit(key,n):budgets[key]={'limit':n,'count':None,'status':'unknown'}
    kind=data.get('kind') if isinstance(data,dict) else None
    if not isinstance(data,dict):
        errors.append('Expected local worksheet object')
    else:
        require(nonblank(data.get('name')),'Name required')
        if kind=='universe':
            if shape(data,('kind','name','fields'),label='universe'):
                f=data['fields']
                if scalar_fields(f,('world_overview','guidelines','reminder')):
                    require(nonblank(f['world_overview']),'World Overview required')
        elif kind=='story':
            if shape(data,('kind','name','fields','rating','involves_minors'),
                     ('universe','cast','systems','character_minds'),label='story'):
                rating(); f=data['fields']
                if shape(f,('prompt_plot','guidelines','reminder','output','openings'),label='story fields'):
                    require(nonblank(f['prompt_plot']),'Prompt Plot required')
                    require(all(text(f[k]) for k in ('guidelines','reminder','output')),'Guidelines/reminder/output must be text')
                    opening_rows(f['openings'])
                if 'universe' in data:require(nonblank(data['universe']),'Universe association must be named')
                for k in ('cast','systems'):
                    if k in data:texts(data[k],k)
                if 'character_minds' in data:require(type(data['character_minds']) is bool,'Character minds must be boolean')
            for k,n in STORY_LIMITS.items():limit(k,n)
        elif kind=='character':
            if shape(data,('kind','name','fields','rating','involves_minors','character_type'),
                     ('story','universe','secrets','codex_keywords'),label='character'):
                rating()
                require(data['character_type'] in ('character','oc_player'),'Explicit Character or OC / Player type required')
                f=data['fields']
                if shape(f,('profile','summary','example_dialogues','openings'),label='character fields'):
                    require(nonblank(f['summary']),'Summary required by editorial profile')
                    if scalar_fields(f['profile'],PROFILE_FIELDS,label='profile'):
                        require(any(nonblank(v) for v in f['profile'].values()),'Nonblank character core required')
                    require(text(f['example_dialogues']),'Example Dialogues must be text')
                    opening_rows(f['openings'])
                for k in ('story','universe'):
                    if k in data:require(nonblank(data[k]),k+' association must be named')
                if 'codex_keywords' in data:texts(data['codex_keywords'],'codex keywords')
                secrets=data.get('secrets',[])
                if isinstance(secrets,list):
                    require(len(secrets)<=20,'At most 20 secrets per character (guide)')
                    for i,s in enumerate(secrets):
                        if shape(s,('text',),('reveal_when',),label='secret '+str(i)):
                            require(nonblank(s['text']),'Secret text required')
                            if 'reveal_when' in s:require(text(s['reveal_when']),'Reveal when must be text')
                else:errors.append('Secrets must be a list')
            limit('profile',2000);limit('example_dialogues',1000)
        elif kind=='codex':
            if shape(data,('kind','name','scope','owner','entries'),label='codex'):
                require(data['scope'] in ('universe','story','character'),'Explicit codex scope required')
                require(nonblank(data['owner']),'Codex owner required')
                entries=data['entries']; seen=set()
                if not isinstance(entries,list):errors.append('Entries must be a list')
                else:
                    for i,e in enumerate(entries):
                        label='entries['+str(i)+']'
                        if not shape(e,('title','type','description','keywords','links','options'),
                                     ('hint','concerned_characters'),label):continue
                        if nonblank(e['title']):
                            title=e['title'].strip().casefold()
                            require(title not in seen,label+': duplicate title');seen.add(title)
                        else:errors.append(label+': title required')
                        require(nonblank(e['type']),label+': type required')
                        if text(e['type']):require(e['type'].strip().casefold() not in ('person','character','npc','oc'),label+': use a character card for a person')
                        require(nonblank(e['description']),label+': description required')
                        texts(e['keywords'],label+' keywords')
                        texts(e['links'],label+' links')
                        if texts(e['options'],label+' options'):
                            require(all(x in CODEX_OPTIONS for x in e['options']),label+': unknown option')
                            require(len(set(e['options']))==len(e['options']),label+': duplicate option')
                            if 'Pinned' in e['options'] and 'AI can update' in e['options']:
                                warnings.append(label+': verify incompatible pin/update behavior before transfer')
                        if 'hint' in e:require(text(e['hint']),label+': hint must be text')
                        if 'concerned_characters' in e:texts(e['concerned_characters'],label+' concerned characters')
                        limit(label+'.description',1500)
        elif kind=='system':
            if shape(data,('kind','name','fields','stories'),label='system'):
                texts(data['stories'],'story associations')
                f=data['fields']
                if scalar_fields(f,('category','target','template')):
                    require(nonblank(f['category']) and nonblank(f['template']),'Category and template required')
                    require(f['target'] in TARGETS,'Unrecognized documented module target')
        elif kind=='system_forge':
            if shape(data,('kind','name','fields','stories'),label='system forge'):
                texts(data['stories'],'story associations',False)
                f=data['fields']
                if scalar_fields(f,(),tuple(FORGE_LIMITS)+('codex_instructions',)):
                    require(bool(f),'At least one Forge field required')
                    for k,n in FORGE_LIMITS.items():
                        if k in f:limit(k,n)
        elif kind=='media':
            if shape(data,('kind','name','fields'),label='media'):
                f=data['fields']
                if shape(f,('role','asset','keywords'),('description','owner','outfit','emotion'),label='media fields'):
                    require(nonblank(f['role']) and nonblank(f['asset']),'Role and asset reference required')
                    texts(f['keywords'],'media keywords')
                    for k in ('description','owner','outfit','emotion'):
                        if k in f:require(text(f[k]),k+' must be text')
                    warnings.append('Verify file, rights, format, dimensions, size, upload and preview; no execution or upload checked')
        else:errors.append('Unknown local worksheet kind')
        def walk(v,path):
            if isinstance(v,str):
                try:sizes[path]={'characters':len(v),'utf8_bytes':len(v.encode('utf-8'))}
                except UnicodeError:errors.append(path+': invalid UTF-8 text')
            elif isinstance(v,dict):
                for k,x in v.items():walk(x,path+'.'+str(k) if path else str(k))
            elif isinstance(v,list):
                for i,x in enumerate(v):walk(x,path+'['+str(i)+']')
        walk(data,'')
    if counts is not None:
        if not isinstance(counts,dict) or set(counts)-set(budgets):
            raise ValueError('Counts must refer to reported budget fields')
        for k,n in counts.items():
            if type(n) is not int or n<0:raise ValueError('Counts must be nonnegative integers')
            budgets[k].update(count=n,status='over' if n>budgets[k]['limit'] else 'within_reported_limit')
    return {'scope':'local editorial worksheet only; not a RedLine import or prompt',
            'kind':kind,'structure_valid':not errors,'errors':errors,'warnings':warnings,
            'field_sizes':sizes,'token_budgets':budgets,'counter_basis':'caller-supplied exact-field observations; not independently verified',
            'openings':openings,'selected_opening':None,'native_context_limit':None,
            'native_verified':False,'release_verified':False}
