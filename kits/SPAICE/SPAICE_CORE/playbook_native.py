"""Bounded checks of Saucepan's user-supplied native Playbook sample.
No Lua execution, remote lookups, full enum or full schema claims.
"""
from .playbook import number, LIMITS
from .native import is_uuid


def check_native(d, root, variables, add, metrics):
    def arr(value, path):
        if not isinstance(value, list):
            add('FIELD_TYPE', path, 'Expected array'); return []
        return value
    def obj(value, path):
        if not isinstance(value, dict):
            add('FIELD_TYPE', path, 'Expected object'); return False
        return True
    def typed(value, expected, path):
        if type(value) is not expected:
            add('FIELD_TYPE', path, f'Expected {expected.__name__}'); return False
        return True
    def nonblank(value, path):
        if not isinstance(value, str) or not value.strip():
            add('FIELD_TYPE', path, 'Expected nonblank string'); return False
        return True
    def uuid(value, path):
        if not is_uuid(value):
            add('UUID_REFERENCE', path, 'Expected UUID'); return None
        return value.lower()
    def unobserved(code, path, msg):
        add(code, path, msg, 'warning')
    def discriminator(value, path):
        return value if nonblank(value, path) else None
    specs = {v['id']:v for v in variables if isinstance(v,dict) and isinstance(v.get('id'),str)}
    for i,v in enumerate(variables):
        if not isinstance(v,dict):continue
        p=f'variables[{i}]'
        for k,t in (('name',str),('hide_from_status',bool),('true_description',str),('false_description',str),('integer',bool)):
            if k in v:typed(v[k],t,p+'.'+k)
        if isinstance(v.get('status_tiers'),list):
            for j,t in enumerate(v['status_tiers']):
                if isinstance(t,dict) and 'description' in t:typed(t['description'],str,f'{p}.status_tiers[{j}].description')
    counts={'logic_rules':0,'run_code_actions':0,'expression_actions':0,'unknown_rule_types':0,'unknown_condition_types':0,'unknown_action_types':0,'referenced_chapters':0,'manifest_chapters':0}
    def variable_id(value,path,code):
        if not isinstance(value,str) or value not in specs:
            add(code,path,'Variable not declared');return None
        return specs[value]
    def literal_ok(value,typ,spec,check_bounds=True):
        if typ=='boolean':return type(value) is bool
        if typ=='text':return isinstance(value,str) and len(value)<=LIMITS['text_chars']
        if typ=='number':
            if not number(value):return False
            if not check_bounds:return True
            lo,hi=spec.get('min'),spec.get('max')
            return not ((number(lo) and value<lo) or (number(hi) and value>hi) or (spec.get('integer') is True and value%1))
        return False
    def comparison(c,p,observed):
        val=c.get('comparison')
        if nonblank(val,p+'.comparison') and val not in observed:unobserved('COMPARISON_UNOBSERVED',p+'.comparison','Operator not present in sample; verify editor')
    def condition(c,p,depth=0):
        if depth>64:add('CONDITION_DEPTH',p,'Local safety limit: nesting exceeds 64');return
        if not obj(c,p):return
        t=discriminator(c.get('type'),p+'.type')
        if t is None:return
        if t=='always':return
        if t in ('all','any'):
            seq=arr(c.get('conditions'),p+'.conditions')
            if not seq:unobserved('EMPTY_CONDITIONS',p,'Empty group semantics unverified')
            for i,x in enumerate(seq):condition(x,f'{p}.conditions[{i}]',depth+1)
        elif t=='chance':
            if not number(c.get('percent')) or not 0<=c['percent']<=100:add('CHANCE_RANGE',p+'.percent','Expected percentage from 0 to 100')
        elif t in ('chat_length','character_count','word_count'):
            comparison(c,p,{'greater_than_or_equal'})
            if type(c.get('value')) is not int or c['value']<0:add('CONDITION_COUNT',p+'.value','Expected nonnegative integer count')
            if t!='chat_length' and nonblank(c.get('source'),p+'.source') and c['source']!='current_user_message':unobserved('SOURCE_UNOBSERVED',p+'.source','Message source not observed in sample')
        elif t in ('current_user_message','previous_companion_message','scan_messages'):
            comparison(c,p,{'contains'})
            if 'value' in c:typed(c['value'],str,p+'.value')
            if 'values' in c:
                values=arr(c['values'],p+'.values')
                for i,v in enumerate(values):typed(v,str,f'{p}.values[{i}]')
            elif 'value' not in c:add('FIELD_TYPE',p,'Expected text operand')
            for key in ('case_sensitive','ignore_spaces','whole_word'):
                if key in c:typed(c[key],bool,p+'.'+key)
            if t=='scan_messages':
                if type(c.get('depth')) is not int or c['depth']<1:add('SCAN_DEPTH',p+'.depth','Expected positive integer depth')
                if nonblank(c.get('speakers'),p+'.speakers') and c['speakers']!='both':unobserved('SPEAKERS_UNOBSERVED',p+'.speakers','Speaker selection not observed in sample')
        elif t=='variable':
            q=p+'.condition';inner=c.get('condition')
            if not obj(inner,q):return
            typ=discriminator(inner.get('type'),q+'.type');spec=variable_id(inner.get('variable_id'),q+'.variable_id','CONDITION_VARIABLE')
            if typ is None:return
            if spec is not None and typ!=spec.get('type'):add('CONDITION_TYPE',q+'.type','Must agree with declared variable type')
            if typ=='number':
                comparison(inner,q,{'equal'})
                if not number(inner.get('value')):add('CONDITION_VALUE',q+'.value','Expected finite number')
            else:unobserved('CONDITION_UNOBSERVED',q,'Typed variable condition variant not observed');counts['unknown_condition_types']+=1
        else:unobserved('CONDITION_UNOBSERVED',p,'Unknown condition shape; preserve and verify');counts['unknown_condition_types']+=1
    def action(a,p):
        if not obj(a,p):return
        t=discriminator(a.get('type'),p+'.type')
        if t is None:return
        if t=='run_code':
            counts['run_code_actions']+=1;nonblank(a.get('code'),p+'.code');return
        if t not in ('set','toggle','set_from_expression'):
            unobserved('ACTION_UNOBSERVED',p,'Action shape not observed; preserve and verify');counts['unknown_action_types']+=1;return
        spec=variable_id(a.get('variable_id'),p+'.variable_id','ACTION_VARIABLE')
        if t=='set_from_expression':
            counts['expression_actions']+=1
            if nonblank(a.get('expression'),p+'.expression') and a['expression'].lstrip().startswith('Write a short Luau snippet'):
                unobserved('EXPRESSION_PLACEHOLDER',p+'.expression','Editor help text is not an authored Luau expression')
        elif t=='toggle':
            if spec is not None and spec.get('type')!='boolean':add('ACTION_TYPE',p,'Toggle requires boolean variable')
        else:
            val=a.get('value')
            if not obj(val,p+'.value'):return
            typ=discriminator(val.get('type'),p+'.value.type')
            if typ is None:return
            if spec is not None:
                if typ!=spec.get('type') or (typ in ('boolean','number','text') and not literal_ok(val.get('value'),typ,spec)):
                    add('ACTION_VALUE',p+'.value','Literal type or declared bounds incompatible with variable')
            if typ not in ('boolean','number','text'):unobserved('VALUE_UNOBSERVED',p+'.value','Value variant not observed');return
            if spec is None and not literal_ok(val.get('value'),typ,{}):add('ACTION_VALUE',p+'.value','Invalid literal')
            if typ=='text':unobserved('VALUE_UNOBSERVED',p+'.value','Text set literal shape inferred, not present in sample')
    ids=set();rules=root.get('rules')
    if isinstance(rules,dict):
        for phase in ('phase_1','phase_2'):
            if not isinstance(rules.get(phase),list):continue
            for i,r in enumerate(rules[phase]):
                p=f'rules.{phase}[{i}]'
                if not obj(r,p):continue
                rid=r.get('id')
                if nonblank(rid,p+'.id'):
                    if rid in ids:add('RULE_ID_DUPLICATE',p+'.id','Rule IDs must be distinct across phases')
                    ids.add(rid)
                if 'label' in r:typed(r['label'],str,p+'.label')
                typ=discriminator(r.get('type'),p+'.type')
                if typ=='logic':
                    counts['logic_rules']+=1;condition(r.get('condition'),p+'.condition')
                    for j,a in enumerate(arr(r.get('actions'),p+'.actions')):action(a,f'{p}.actions[{j}]')
                elif typ is not None:counts['unknown_rule_types']+=1;unobserved('RULE_UNOBSERVED',p,'Rule type not observed (including LLM); verify native editor')
    if counts['run_code_actions']>LIMITS['scripts']:add('SCRIPT_LIMIT','rules',f"{counts['run_code_actions']} run_code actions exceed community guide budget of {LIMITS['scripts']}")
    if root.get('starting_scenarios'):unobserved('SCENARIO_UNOBSERVED','starting_scenarios','Nonempty scenario shape not observed')
    for key in ('status_template','prompt_template'):
        value=root.get(key)
        if value is not None:
            if not isinstance(value,str) or not value.strip():add(key.upper(),key,'Expected null, omitted, or nonempty string')
            else:unobserved('TEMPLATE_UNOBSERVED',key,'Nonempty template rendering and semantics not observed in supplied export; test in editor')
    wrapped=d is not root
    manifest={}; listed=None
    if wrapped:
        for k in ('short_description','user_instructions','fallback_user_instructions','access_level','collaboration_type','definition_protection'):
            if k in d:typed(d[k],str,k)
        for k in ('very_nsfw','hide_on_owner_profile','allow_use_as_template'):
            if k in d:typed(d[k],bool,k)
        for k in ('tags','fandom_tags'):
            if k in d:
                for i,x in enumerate(arr(d[k],k)):nonblank(x,f'{k}[{i}]')
        for k in ('id','image_id'):
            if k in d:uuid(d[k],k)
        for k in ('image_crop_zoom','image_crop_x','image_crop_y'):
            if k in d and d[k] is not None and not number(d[k]):add('FIELD_TYPE',k,'Expected null or finite number')
        if 'lorebook_ids' in d:
            listed=set();seq=arr(d['lorebook_ids'],'lorebook_ids')
            if len(seq)>LIMITS['lorebooks']:add('LOREBOOK_LIMIT','lorebook_ids','Exceeds reported attached book limit')
            for i,x in enumerate(seq):
                val=uuid(x,f'lorebook_ids[{i}]')
                if val is not None:
                    if val in listed:add('LOREBOOK_REFERENCE','lorebook_ids','Duplicate book UUID')
                    listed.add(val)
        if 'lorebooks' in d:
            for i,b in enumerate(arr(d['lorebooks'],'lorebooks')):
                p=f'lorebooks[{i}]'
                if not obj(b,p):continue
                bid=uuid(b.get('id'),p+'.id');chapter_ids=set()
                if bid in manifest:add('LOREBOOK_REFERENCE',p+'.id','Duplicate manifest book UUID')
                for k in ('name','access_level'):typed(b.get(k),str,p+'.'+k)
                for j,c in enumerate(arr(b.get('chapters'),p+'.chapters')):
                    q=f'{p}.chapters[{j}]'
                    if not obj(c,q):continue
                    cid=uuid(c.get('id'),q+'.id');typed(c.get('title'),str,q+'.title')
                    if cid is not None:
                        if cid in chapter_ids:add('CHAPTER_REFERENCE',q+'.id','Duplicate manifest chapter UUID')
                        chapter_ids.add(cid)
                counts['manifest_chapters']+=len(chapter_ids)
                if bid is not None:manifest[bid]=chapter_ids
            if listed is not None and listed!=set(manifest):add('LOREBOOK_REFERENCE','lorebooks','Manifest and lorebook_ids do not match')
    context=root.get('starting_context');attached=set()
    if isinstance(context,dict) and isinstance(context.get('lorebooks'),list):
        for i,b in enumerate(context['lorebooks']):
            p=f'starting_context.lorebooks[{i}]'
            if not obj(b,p):continue
            bid=uuid(b.get('lorebook_id'),p+'.lorebook_id');typed(b.get('default_enabled'),bool,p+'.default_enabled')
            if set(b)-{'lorebook_id','default_enabled','chapters'}:unobserved('GATING_UNOBSERVED',p,'Additional context book fields not present in sample; preserve and test in editor')
            if bid is not None:
                if bid in attached:add('LOREBOOK_REFERENCE',p+'.lorebook_id','Duplicate context book UUID')
                attached.add(bid)
                if (listed is not None and bid not in listed) or (wrapped and 'lorebooks' in d and bid not in manifest):add('LOREBOOK_REFERENCE',p+'.lorebook_id','Book absent from attachment inventory')
                elif not wrapped or 'lorebooks' not in d:unobserved('MANIFEST_MISSING',p,'Cannot check membership without book manifest')
            seen=set()
            for j,c in enumerate(arr(b.get('chapters'),p+'.chapters')):
                q=f'{p}.chapters[{j}]'
                if not obj(c,q):continue
                cid=uuid(c.get('chapter_id'),q+'.chapter_id')
                if set(c)-{'chapter_id'}:unobserved('GATING_UNOBSERVED',q,'Additional chapter fields not present in sample; preserve and test in editor')
                if cid is not None:
                    if cid in seen:add('CHAPTER_REFERENCE',q+'.chapter_id','Duplicate chapter reference')
                    seen.add(cid)
                    if bid in manifest and cid not in manifest[bid]:add('CHAPTER_REFERENCE',q+'.chapter_id','Chapter not in corresponding book manifest')
            counts['referenced_chapters']+=len(seen)
    metrics.update(counts)
