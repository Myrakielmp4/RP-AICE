"""Bounded foreign format detection and Companion authoring diagnostics."""
import math,re

def companion_diagnostics(d,core_tokens=None,longest_scenario_tokens=None):
    def estimate(s):return math.ceil(len(s)/4) if isinstance(s,str) else 0
    def count(v, fallback):
        if v is None:return fallback
        if type(v) is not int or v<0:raise ValueError('Token counts must be nonnegative integers')
        return v
    core=count(core_tokens,estimate(d.get('card')))
    starts=d.get('starting_scenarios'); starts=starts if isinstance(starts,list) else []
    longest=count(longest_scenario_tokens,max((estimate(x.get('message')) for x in starts if isinstance(x,dict)),default=0))
    desc=d.get('full_description');words=len(re.findall(r"\b\w+(?:[-’']\w+)*\b",desc)) if isinstance(desc,str) else 0
    findings=[]
    def add(rule,location,message,confidence):findings.append(dict(rule=rule,location=location,message=message,severity='warning',confidence=confidence))
    if core>6000:add('HIGH_CONTEXT','card','Core above the reported 6000-token advisory threshold; review history/memory headroom.','supplied_count' if core_tokens is not None else 'heuristic')
    if core+longest<=5:add('LOW_CONTEXT','card + longest starting scenario','At or below the supplied 5-token warning example; actual cutoff unknown.','supplied_count' if core_tokens is not None and longest_scenario_tokens is not None else 'heuristic')
    if words<=3:add('SHORT_FULL_DESCRIPTION','full_description','At or below the supplied 3-word warning example; actual cutoff unknown. Review public promise and relevant warnings.','heuristic')
    return dict(metrics=dict(core_estimated_tokens=core,longest_scenario_estimated_tokens=longest,core_plus_longest_estimated_tokens=core+longest,full_description_words=words,core_count_source='supplied' if core_tokens is not None else 'ceil(chars/4)',scenario_count_source='supplied' if longest_scenario_tokens is not None else 'ceil(chars/4)'),findings=findings)

def inspect_external(d):
    k='unknown'; errors=[]
    def fields(obj,expected,loc):
        if not isinstance(obj,dict):errors.append(loc+' must be object');return
        for key,typ in expected.items():
            if type(obj.get(key)) is not typ:errors.append(loc+'.'+key+' must be '+typ.__name__)
    if isinstance(d,list):
        try:
            from .lore_profiles import static_lore_source
            k,*_=static_lore_source(d)
        except (ValueError,TypeError) as e:errors.append(str(e))
    elif isinstance(d,dict):
        if 'spec' in d and 'schema' in d:
            errors.append('Ambiguous source envelope: both spec and schema present')
        elif d.get('spec')=='lorebook_v3':
            k='lorebook_v3'
            try:
                from .lore_profiles import standard_book
                standard_book(d,'lorebook-v3')
            except (ValueError,TypeError) as e:errors.append(str(e))
        elif d.get('spec')=='chara_card_v2':
            k='chara_card_v2';fields(d,{'spec_version':str,'data':dict},'$');fields(d.get('data'),dict.fromkeys(('name','description','personality','scenario','first_mes','mes_example'),str),'data')
            if d.get('spec_version')!='2.0':errors.append('Expected supported Tavern V2 spec_version 2.0')
        elif d.get('schema') in ('vflip_character_v1','vflip_persona_v1','vflip_lorebook_v1','vflip_world_v1'):
            k=d['schema'];fields(d,{'schema_version':int},'$')
            if type(d.get('schema_version')) is not int or d['schema_version']!=1:errors.append('Expected schema_version 1')
            if k=='vflip_character_v1':
                avatar=d.get('avatar')
                fields(avatar,{'name':str,'bio':str,'scenario':str,'greeting':str},'avatar')
                if isinstance(avatar,dict):
                    fields(avatar,{key:typ for key,typ in {'chatName':str,'firstMessages':list,'definitionSections':dict}.items() if key in avatar},'avatar')
            elif k=='vflip_persona_v1':fields(d.get('persona'),{'name':str,'appearance':str,'personality':str,'background':str},'persona')
            elif k=='vflip_lorebook_v1':
                fields(d,{'name':str,'entries':list},'$')
                if isinstance(d.get('entries'),list):
                    for i,e in enumerate(d['entries']):
                        fields(e,{'title':str,'content':str,'keys':list},f'entries[{i}]')
                        if isinstance(e,dict) and e.get('contentKind')=='script':fields(e,{'scriptSource':str},f'entries[{i}]')
            else:fields(d.get('world'),{'name':str,'premise':str,'setting':str,'rooms':list,'cast':list,'chapters':list,'lorebookIds':list},'world')
        elif 'spec' in d or 'schema' in d:
            errors.append('Unsupported explicit format envelope')
        elif isinstance(d.get('entries'),dict):
            k='sillytavern_world_info'
            for i,e in d['entries'].items():fields(e,{'content':str,'key':list},f'entries[{i}]')
        elif {'warning','chat_name','first_message'}<=d.keys():k='vflip_authoring_only';errors.append('Authoring-only record, not a native import')
    return dict(kind=k,shape_ok=k!='unknown' and not errors,errors=errors,native_verified=False,scope='Observed source shape only; no target import or conversion certification')
