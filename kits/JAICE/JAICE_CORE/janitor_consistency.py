"""Evidence-led JanitorAI canon and First Message comparison.

The user supplies an explicit contract. Literal matching is a search aid,
not an automated judgement about synonyms, truth or fictional causality.
"""
import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from .audit import strict_json,bot_data,opening_views,example_views
from .bot_folders import read_bot_directory
from .js import tokenize,aliases_for,context_path
from .workspace import WorkspaceError

SCHEMA='jaice-canon/v1'
FIELD_NAMES={'name','chat_name','personality','scenario','first_messages','example_dialogs','bio_html'}


def _normalize(text):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',text).casefold()).strip()


def _matches(text, phrase):
    if not phrase:return []
    normalized=_normalize(text)
    escaped=re.escape(_normalize(phrase)).replace(r'\ ',r'\s+')
    regex=re.compile(r'(?<!\w)'+escaped+r'(?!\w)')
    return [m.start() for m in regex.finditer(normalized)]


def _affirmative_occurrences(text,phrase):
    # Common explicit negations only. Unresolved natural-language meaning
    # always requires human review, not an automatic 'contradiction' verdict.
    normalized=_normalize(text)
    found=[]
    for idx in _matches(text,phrase):
        preceding=normalized[max(0,idx-25):idx]
        if re.search(r"(?:\bnot(?:\s+the)?|\bnever|\bisn't(?:\s+the)?|\bn'est\s+pas(?:\s+la)?|\bpas(?:\s+la)?)\s*$",preceding):
            continue
        found.append(idx)
    return found


def _bot_views(ws,bot):
    if ws._safe(bot).is_dir():
        info=read_bot_directory(ws,bot)
        return info['compiled'],{
            'name':[(bot+'/01_Options.txt',info['compiled']['name'])],
            'chat_name':[(bot+'/01_Options.txt',info['compiled']['chat_name'])],
            'personality':[(bot+'/03_Personality.md',info['compiled']['personality'])],
            'scenario':[(bot+'/04_Scenario.md',info['compiled']['scenario'])],
            'first_messages':[(m['file'],m['content']) for m in info['first_messages']],
            'example_dialogs':[(bot+'/06_Example_dialogs.md',info['compiled']['mes_example'])],
            'bio_html':[(bot+'/02_Bio.html',info['compiled']['bio_html'])],
        }
    obj,duplicates=strict_json(ws.read(bot))
    if duplicates or not isinstance(obj,dict):raise WorkspaceError('Fiche JSON de travail invalide')
    obj=bot_data(obj)
    openings,_=opening_views(obj)
    views={name:[(bot+'#'+name,str(obj.get(name,'') or ''))] for name in FIELD_NAMES}
    views['first_messages']=[(bot+'#'+loc,v) for loc,v in openings]
    views['example_dialogs']=[(bot+'#'+loc,text) for loc,text,_ in example_views(obj)]
    views['bio_html']=[(bot+'#bio_html',str(obj.get('bio_html','') or ''))]
    return obj,views


def _script_literals(source):
    """Only immediately assigned static strings. No claims about dynamic JS."""
    tokens,_=tokenize(source);alias=aliases_for(tokens)
    found=[];dynamic=0
    for i,t in enumerate(tokens):
        if t.value!='context' and t.value not in alias:continue
        path,end,is_dynamic=context_path(tokens,i,alias)
        if is_dynamic:dynamic+=1;continue
        if path not in ('context.character.scenario','context.character.personality') or end>=len(tokens):continue
        if tokens[end].value not in ('=','+=','??=','||='):continue
        j=end+1
        while j<len(tokens) and tokens[j].value=='(':j+=1
        if j<len(tokens) and tokens[j].kind=='string':
            token=tokens[j]
            # Decode JSON strings when possible; retain single-quoted JS contents
            # conservatively. Escaped interpolation / concatenation not resolved.
            try:
                value=json.loads(token.value) if token.value.startswith('"') else token.value[1:-1]
            except (ValueError,TypeError):value=token.value[1:-1]
            found.append({'value':value,'line':source.count('\n',0,token.pos)+1,'field':path})
        else:dynamic+=1
    return found,dynamic


def canon_matrix(ws,bot,contract,scripts=None):
    """Check user-authored literal assertions against quoted canonical evidence."""
    scripts=scripts or []
    if not isinstance(scripts,list) or len(scripts)>48 or any(not isinstance(s,str) for s in scripts):
        raise WorkspaceError('scripts : liste de 0 à 48 chemins JS')
    doc,dupes=strict_json(ws.read(contract))
    if dupes or not isinstance(doc,dict) or doc.get('schema')!=SCHEMA:
        raise WorkspaceError('Contrat requis : JSON schema jaice-canon/v1 sans clés dupliquées')
    facts=doc.get('facts')
    if not isinstance(facts,list) or not 1<=len(facts)<=100:
        raise WorkspaceError('Contrat canon : 1 à 100 faits requis')
    data,views=_bot_views(ws,bot)
    script_views=[];dynamic_total=0
    for path in scripts:
        if Path(path).suffix.lower() not in ('.js','.mjs','.cjs'):raise WorkspaceError('Script JS requis : '+path)
        text=ws.read(path)
        if len(text.encode('utf-8'))>400000:raise WorkspaceError('Script trop volumineux')
        literals,dynamic=_script_literals(text)
        script_views.extend({'file':path,'value':item['value'],'line':item['line'],'field':item['field']} for item in literals)
        dynamic_total+=dynamic
    findings=[];results=[];seen=set()
    for i,fact in enumerate(facts):
        if not isinstance(fact,dict):raise WorkspaceError('Fait canon non objet')
        fid=fact.get('id');source=fact.get('source');evidence=fact.get('evidence')
        expected=fact.get('expected');required=fact.get('required_in',[])
        forbidden=fact.get('forbidden',[])
        if not all(isinstance(x,str) and 1<=len(x)<=350 for x in (fid,source,evidence,expected)):
            raise WorkspaceError('Fait canon : id/source/evidence/expected texte requis (350 caractères max)')
        if fid in seen:raise WorkspaceError('Identifiant canon dupliqué : '+fid)
        seen.add(fid)
        if (not isinstance(required,list) or not required or any(x not in FIELD_NAMES for x in required)
                or not isinstance(forbidden,list) or len(forbidden)>20 or any(not isinstance(x,str) or not x.strip() or len(x)>150 for x in forbidden)):
            raise WorkspaceError('Fait canon : required_in/forbidden invalides')
        text=ws.read(source)
        if not _matches(text,evidence):
            raise WorkspaceError(f'Preuve {fid} introuvable dans {source} (citation exacte attendue)')
        if not _matches(evidence,expected):
            raise WorkspaceError(f'Preuve {fid} ne contient pas la formulation expected : pas de canon implicite')
        matched=[]
        for field in required:
            for file,value in views[field]:
                if _matches(value,expected):matched.append({'file':file,'field':field})
            if not any(x['field']==field for x in matched):
                findings.append({'rule':'CANON_EXPECTED_NOT_FOUND','severity':'review','fact':fid,'field':field,
                                'file':bot,'message':'Formulation attendue absente ; une paraphrase peut être équivalente, revue humaine requise'})
        conflicts=[]
        for phrase in forbidden:
            for field,values in views.items():
                for file,value in values:
                    if _affirmative_occurrences(value,phrase):
                        conflicts.append({'file':file,'field':field,'phrase':phrase})
            for item in script_views:
                if _affirmative_occurrences(item['value'],phrase):
                    conflicts.append({'file':item['file'],'field':item['field'],'phrase':phrase,'line':item['line']})
        for candidate in conflicts:
            findings.append({'rule':'CANON_FORBIDDEN_PHRASE','severity':'review','fact':fid,**candidate,
                             'message':'Expression explicitement exclue par le contrat ; examiner le contexte et les négations'})
        missing=any(x['rule']=='CANON_EXPECTED_NOT_FOUND' and x['fact']==fid for x in findings)
        results.append({'id':fid,'source':source,'evidence':evidence,'status':'CONFLICT' if conflicts else ('NOT_MENTIONED' if missing else 'MATCHED'),
                        'matched':matched,'possible_conflicts':conflicts})
    return {'bot':bot,'contract':contract,'ready':not findings,'facts_checked':len(results),'facts':results,'findings':findings,
            'script_static_literals_checked':len(script_views),'script_dynamic_writes_unverified':dynamic_total,
            'runtime_certified':False,'scope':'Comparaison littérale de faits explicitement attestés. Synonymes, sens, temporalité, relations implicites et chaînes générées dynamiquement exigent une revue humaine.'}


def opening_matrix(ws,bot):
    _,views=_bot_views(ws,bot)
    openers=views['first_messages'];pairs=[]
    if len(openers)>100:raise WorkspaceError('Maximum 100 ouvertures pour comparaison')
    normalized=[(name,_normalize(text)) for name,text in openers]
    for i,(left,na) in enumerate(normalized):
        for right,nb in normalized[i+1:]:
            # Upper bounds avoid quadratic comparison work for obviously distinct
            # openings. Compare at most 2500 characters and disclose truncation.
            if max(len(na),len(nb))>2500:
                a=na[:2500];b=nb[:2500]
            else:
                a=na;b=nb
            matcher=SequenceMatcher(None,a,b,autojunk=True)
            similarity=(matcher.ratio() if matcher.real_quick_ratio()>=.82 and matcher.quick_ratio()>=.82 else 0.0)
            same=na==nb
            if same or similarity>=.82 and min(len(na),len(nb))>=35:
                pairs.append({'left':left,'right':right,'similarity':round(similarity,3),
                              'requires_review':True,'exact_duplicate':same})
    pairs.sort(key=lambda r:r['similarity'],reverse=True)
    return {'bot':bot,'opening_count':len(openers),'comparison_prefix_chars':2500,'pairs':pairs[:40], 'similarity_pairs_total':len(pairs),
            'automatic_narrative_approval':False,
            'scope':'Similitude textuelle seulement ; deux ouvertures similaires peuvent avoir des intentions différentes, et deux ouvertures différentes peuvent raconter la même scène.'}


def resource_overlap(ws, bot, scripts=None, lorebooks=None):
    """Inventory exact substantial repeated passages in explicitly supplied resources.

    No activation, tokenization, semantic equivalence or automatic removal is
    inferred. Paragraph boundaries and case are preserved; whitespace within a
    paragraph is normalized. Public bios, dialogue examples and opening variants
    are deliberately outside this fixed/injected-text comparison.
    """
    from collections import defaultdict
    from .js import ASSIGN
    from .common import sha
    data,_ = _bot_views(ws,bot)
    if not isinstance(data,dict):
        raise WorkspaceError('Expected a bot object.')
    bot=ws._safe(bot).relative_to(ws.root).as_posix()
    groups=defaultdict(list); triggers=defaultdict(list); inventory=[]; unreadable=[]
    unresolved_entries=unresolved_writes=unresolved_triggers=0
    skipped_disabled=0
    volume_keys=('inventory','enabled_constant','enabled_nonconstant','enabled_constant_unknown','disabled','enablement_unknown','unresolved')
    def empty_volume():
        return {k:{'entries':0,'known_text_entries':0,'characters':0,'utf8_bytes':0} for k in volume_keys}
    lore_volume=empty_volume()
    def paths(values,extensions):
        if values is None:return []
        if not isinstance(values,list) or len(values)>48 or any(not isinstance(p,str) for p in values):
            raise WorkspaceError('Expected at most 48 explicitly supplied resource paths per format.')
        result=[]
        for p in values:
            p=ws._safe(p).relative_to(ws.root).as_posix()
            if Path(p).suffix.lower() not in extensions or p==bot:
                raise WorkspaceError('Resource path does not match its declared role: '+p)
            if p not in result:result.append(p)
        return result
    def add(resource,file,field,kind,text,line=1):
        if not isinstance(text,str):return 0
        n=0;start=0
        for delimiter in [*re.finditer(r'\n[ \t\r]*\n(?:[ \t\r]*\n)*',text),None]:
            end=delimiter.start() if delimiter else len(text)
            raw=text[start:end]; passage=re.sub(r'\s+',' ',raw).strip()
            if len(passage)>=80 and len(passage.split())>=12:
                groups[passage].append({'resource':resource,'file':file,'field':field,'kind':kind,
                                        'line':line if kind.startswith('script_') else line+text.count('\n',0,start)+raw[:len(raw)-len(raw.lstrip())].count('\n'),
                                        'line_basis':'script_literal' if kind.startswith('script_') else 'field_text'})
                n+=1
            if delimiter:start=delimiter.end()
        return n
    bot_fields=('personality','scenario','system_prompt','advanced_prompt','post_history_instructions','formatting_instructions','description')
    count=0
    # Do not assume that different prompt fields are mutually exclusive.
    # Description may be public or character definition; keep its role uncertain.
    for field in bot_fields:
        value=data.get(field)
        if not isinstance(value,str) or not value.strip():continue
        count+=add(bot,bot,field,'bot_role_uncertain' if field=='description' else 'bot_field',value)
    inventory.append({'resource':bot,'kind':'bot','candidate_passages':count})
    def book(obj,resource,file,prefix=''):
        nonlocal unresolved_entries, skipped_disabled, unresolved_triggers
        native_array=isinstance(obj,list) and not prefix
        if native_array:
            if not obj:raise ValueError('Empty standalone lore entry array.')
            entries=obj
        elif isinstance(obj,dict) and isinstance(obj.get('entries'),(dict,list)):
            entries=obj['entries']
        else:raise ValueError('Missing lore entry collection.')
        pairs=entries.items() if isinstance(entries,dict) else enumerate(entries)
        if entries and not any(isinstance(e,dict) and any(k in e for k in ('content','key','keys','keysecondary','secondary_keys')) for e in (entries.values() if isinstance(entries,dict) else entries)):
            raise ValueError('Collection has no recognizable lore entries.')
        n=0;volume=empty_volume()
        for index,e in pairs:
            content=e.get('content') if isinstance(e,dict) else None
            known=isinstance(content,str)
            invalid_flags=not isinstance(e,dict) or any(k in e and type(e[k]) is not bool for k in ('disable','enabled','constant')) or (type(e.get('disable')) is bool and type(e.get('enabled')) is bool and e['disable']==e['enabled'])
            if invalid_flags or not known:bucket='unresolved'
            elif e.get('disable') is True or e.get('enabled') is False:bucket='disabled'
            elif 'disable' not in e and 'enabled' not in e:bucket='enablement_unknown'
            elif 'constant' not in e:bucket='enabled_constant_unknown'
            else:bucket='enabled_constant' if e['constant'] else 'enabled_nonconstant'
            measures={'entries':1,'known_text_entries':int(known),'characters':len(content) if known else 0,'utf8_bytes':len(content.encode('utf-8')) if known else 0}
            for k in ('inventory',bucket):
                for metric,value in measures.items():volume[k][metric]+=value
            if not isinstance(e,dict):unresolved_entries+=1;continue
            if any(k in e and type(e[k]) is not bool for k in ('disable','enabled','constant')) or (type(e.get('disable')) is bool and type(e.get('enabled')) is bool and e['disable']==e['enabled']):
                unresolved_entries+=1;continue
            if e.get('disable') is True or e.get('enabled') is False:
                skipped_disabled+=1;continue
            if not isinstance(e.get('content'),str):unresolved_entries+=1;continue
            field=prefix+('' if native_array else 'entries')+'['+json.dumps(index,ensure_ascii=False)+'].content'
            n+=add(resource,file,field,'lore_constant' if e.get('constant') is True else 'lore_conditional',e['content'])
            if e.get('constant') is True:continue
            keys=e.get('key',e.get('keys',[]))
            if ('key' in e and 'keys' in e and e['key']!=e['keys']) or not isinstance(keys,list) or any(not isinstance(k,str) for k in keys):
                unresolved_triggers+=1;continue
            for key in sorted({k for k in keys if k.strip()}):
                triggers[key].append({'resource':resource,'file':file,'field':field,'payload_bytes':len(e['content'].encode('utf-8'))})
        for k,measures in volume.items():
            for metric,value in measures.items():lore_volume[k][metric]+=value
        inventory.append({'resource':resource,'kind':'lorebook','candidate_passages':n,'entries':len(entries),
                          'entry_shape':'standalone_array' if native_array else 'wrapped_collection','lore_volume':volume})
    if 'character_book' in data and data['character_book'] is not None:
        try:book(data['character_book'],bot+'#character_book',bot,'character_book.')
        except ValueError as exc:unreadable.append({'resource':bot+'#character_book','reason':str(exc)})
    for path in paths(lorebooks,{'.json'}):
        try:
            obj,dupes=strict_json(ws.read(path))
            if dupes:raise ValueError('Duplicate JSON keys; resolve before comparison.')
            book(obj,path,path)
        except (ValueError,OSError,UnicodeError) as exc:
            unreadable.append({'resource':path,'reason':str(exc)})
    for path in paths(scripts,{'.js','.cjs','.mjs'}):
        try:source=ws.read(path)
        except (ValueError,OSError,UnicodeError) as exc:
            unreadable.append({'resource':path,'reason':str(exc)});continue
        tokens,lex_issues=tokenize(source);aliases=aliases_for(tokens);n=0
        unresolved_before=unresolved_writes
        literal_volume={k:{'writes':0,'characters':0,'utf8_bytes':0} for k in ('append','assignment')}
        if lex_issues:
            unreadable.append({'resource':path,'reason':'Lexical errors; static literal coverage unavailable.'});continue
        for i,t in enumerate(tokens):
            if t.kind!='id' or (t.value!='context' and t.value not in aliases) or (i and tokens[i-1].value in ('.','?.')):continue
            target,end,dynamic=context_path(tokens,i,aliases)
            if end>=len(tokens) or tokens[end].value not in ASSIGN:continue
            if dynamic:
                unresolved_writes+=1;continue
            if target not in ('context.character.scenario','context.character.personality'):continue
            j=end+1; op=tokens[end].value
            # Only simple terminated literal RHS. No guessed concatenations,
            # template interpolation, escape semantics or automatic semicolon insertion.
            if op not in ('=','+=','??=','||=') or j>=len(tokens) or tokens[j].kind!='string' or (j+1<len(tokens) and tokens[j+1].value not in (';','}')):
                unresolved_writes+=1;continue
            raw=tokens[j].value
            try:
                if raw.startswith('"'):value=json.loads(raw)
                elif raw.startswith("'") and raw.endswith("'") and '\\' not in raw:value=raw[1:-1]
                else:raise ValueError('Unresolved JS string escape.')
                value.encode('utf-8')
            except (ValueError,UnicodeError):unresolved_writes+=1;continue
            measures=literal_volume['append' if op=='+=' else 'assignment']
            measures['writes']+=1;measures['characters']+=len(value);measures['utf8_bytes']+=len(value.encode('utf-8'))
            n+=add(path,path,target,'script_append_literal' if op=='+=' else 'script_assignment_literal',value,source.count('\n',0,tokens[j].pos)+1)
        inventory.append({'resource':path,'kind':'script','candidate_passages':n,
                          'source_bytes':len(source.encode('utf-8')),'literal_write_volume':literal_volume,
                          'unresolved_script_writes':unresolved_writes-unresolved_before})
    result=[];cross_bytes=within_bytes=0
    for passage,locations in groups.items():
        if len(locations)<2:continue
        size=len(passage.encode('utf-8'));resources=len({x['resource'] for x in locations})
        cross_bytes+=size*(resources-1)
        within_bytes+=size*(len(locations)-resources)
        result.append({'sha256':sha(passage),'normalized_bytes':size,'occurrences':len(locations),'resource_count':resources,
                       'scope':'cross_resource' if resources>1 else 'within_resource','locations':locations[:50],
                       'locations_truncated':len(locations)>50,'excerpt':passage[:180],'requires_review':True})
    result.sort(key=lambda g:(-g['resource_count'],-g['normalized_bytes']*(g['occurrences']-1),g['sha256']))
    trigger_groups=[]
    for key,locations in triggers.items():
        resource_count=len({x['resource'] for x in locations})
        if resource_count<2:continue
        trigger_groups.append({'key':key,'entries':len(locations),'resource_count':resource_count,
                               'payload_bytes':sum(x['payload_bytes'] for x in locations),'locations':locations[:50],
                               'locations_truncated':len(locations)>50,'requires_review':True})
    trigger_groups.sort(key=lambda g:(-g['payload_bytes'],-g['resource_count'],g['key']))
    return {'bot':bot,'resources':inventory,'unreadable_resources':unreadable,'unresolved_entries':unresolved_entries,
            'lore_volume':lore_volume,'volume_basis':'Content-only Unicode code points and UTF-8 bytes for readable lore collections; known_text_entries counts valid strings only. Source flags, not host defaults; unresolved and unknown buckets are not inactive. Script source bytes and simple literal assignment/append volumes are separate lexical evidence, not actual writes or bounds. Dynamic/indirect writes and unreadable resources remain incomplete. No token count or activation inferred.', 
            'skipped_disabled_entries':skipped_disabled,'unresolved_script_writes':unresolved_writes,
            'group_count':len(result),'cross_resource_groups':sum(g['scope']=='cross_resource' for g in result),
            'cross_resource_repeated_normalized_bytes':cross_bytes,'within_resource_repeated_normalized_bytes':within_bytes,
            'groups':result[:100],'groups_truncated':len(result)>100,'token_savings':None,
            'cross_resource_trigger_count':len(trigger_groups),'cross_resource_triggers':trigger_groups[:100],
            'trigger_groups_truncated':len(trigger_groups)>100,'unresolved_trigger_entries':unresolved_triggers,
            'trigger_basis':'Exact case-sensitive shared primary keys in non-disabled, non-constant entries. Payload bytes are not tokens. Secondary conditions, probability, recursion and matching rules are not simulated. Groups may overlap.',
            'scope':'Exact case-sensitive, whitespace-normalized paragraphs only (>=80 characters and >=12 words). Explicit resources only. No proof of coactivation, native field mapping, dynamic JS output, semantic equivalence or token savings. Opening variants, dialogue examples and public bios excluded. Review candidates, not automatic findings or deletions.'}
