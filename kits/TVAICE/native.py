"""Bounded text-only Character Card V2 interchange, not a platform runtime contract."""
import json, math
from copy import deepcopy
TEXT=('name','description','personality','scenario','first_mes','mes_example','creator_notes','system_prompt','post_history_instructions','creator','character_version')
FIELDS=set(TEXT)|{'alternate_greetings','tags','extensions'}
def strict_load(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('Duplicate key: '+k)
            d[k]=v
        return d
    def invalid(x):raise ValueError('Nonfinite JSON: '+x)
    def num(x):
        v=float(x)
        if not math.isfinite(v):raise ValueError('Nonfinite JSON number')
        return v
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid,parse_float=num)
def validate(card):
    if not isinstance(card,dict) or set(card)!={'spec','spec_version','data'} or card['spec']!='chara_card_v2' or card['spec_version']!='2.0':raise ValueError('Expected exact V2 text-only envelope')
    d=card['data']
    if not isinstance(d,dict) or set(d)!=FIELDS:raise ValueError('Unsupported or missing V2 fields; embedded books and foreign metadata require separate review')
    for k in TEXT:
        if not isinstance(d[k],str):raise ValueError('Expected text: '+k)
        d[k].encode('utf-8')
    if not d['name'].strip() or not d['first_mes'].strip() or not (d['description'].strip() or d['personality'].strip()):raise ValueError('Name, first message and character core required by authoring profile')
    for k in ('alternate_greetings','tags'):
        if not isinstance(d[k],list) or any(not isinstance(x,str) or not x.strip() for x in d[k]):raise ValueError('Expected nonblank string array: '+k)
        for x in d[k]:x.encode('utf-8')
    if d['extensions']!={}:raise ValueError('Extensions not supported by this bounded profile')
    return deepcopy(card)
def create(fields):
    if not isinstance(fields,dict) or set(fields)-FIELDS:raise ValueError('Unexpected fields')
    d=dict.fromkeys(TEXT,'');d.update(alternate_greetings=[],tags=[],extensions={});d.update(deepcopy(fields));return validate({'spec':'chara_card_v2','spec_version':'2.0','data':d})


# Bounded TavernAI 2 TAI Pack 1.0 authoring, independent of legacy CCv2.
# Source profile intentionally does not parse or downgrade arbitrary native packs.
from uuid import uuid4

def _tai_fields(value,required,optional,label):
    if not isinstance(value,dict) or not set(required)<=set(value)<=set(required)|set(optional):
        raise ValueError('Missing or unsupported '+label+' fields; preserve source and review separately')

def _tai_text(value,label,blank=False,content=False):
    if not isinstance(value,str) or (not blank and not value.strip()):
        raise ValueError('Expected text: '+label)
    value.encode('utf-8')
    if content and '![[' in value:
        raise ValueError('File references require the full native pack route, not text-only authoring')

def _tai_source(source):
    _tai_fields(source,('name','description','prompts','openings'),('metadata',),'TAI card')
    _tai_text(source['name'],'name')
    _tai_text(source['description'],'description',True)
    if 'metadata' in source:
        _tai_fields(source['metadata'],(),('author','version','note','caption'),'metadata')
        for k,v in source['metadata'].items():_tai_text(v,k,True)
    prompts=source['prompts'];openings=source['openings']
    if not isinstance(prompts,list) or not prompts or not isinstance(openings,list) or not openings:
        raise ValueError('At least one prompt and independent opening required by this character profile')
    for item in prompts:
        _tai_fields(item,('name','content'),('isEnabled','chatRolePlaceholder','activationConfig'),'prompt')
        _tai_text(item['name'],'prompt name')
        _tai_text(item['content'],'prompt content',content=True)
        if type(item.get('isEnabled',True)) is not bool:raise ValueError('Expected isEnabled boolean')
        if item.get('chatRolePlaceholder','System') not in ('System','AI','User'):
            raise ValueError('Custom role requires explicit native role-preset review')
        if 'activationConfig' in item:
            a=item['activationConfig']
            _tai_fields(a,('conditions','matchLogic','scanScope','scanDepth'),(),'activation config')
            if a['matchLogic'] not in ('any','all') or a['scanScope']!='last_n' or type(a['scanDepth']) is not int or a['scanDepth']<1 or a['scanDepth']>2147483647:
                raise ValueError('Expected any/all and positive explicit last_n scan depth')
            if not isinstance(a['conditions'],list) or not a['conditions']:raise ValueError('Expected nonempty conditions')
            for c in a['conditions']:
                _tai_fields(c,('type','pattern','caseSensitive'),(),'condition')
                if c['type']!='keyword' or type(c['caseSensitive']) is not bool:
                    raise ValueError('Only explicit literal keyword conditions supported by this authoring profile')
                _tai_text(c['pattern'],'keyword')
    if not any(i.get('isEnabled',True) and 'activationConfig' not in i for i in prompts):
        raise ValueError('Character requires an enabled unconditional core; review prompt-only utility cards separately')
    names=set()
    for opening in openings:
        _tai_fields(opening,('name','text'),(),'opening')
        _tai_text(opening['name'],'opening name')
        _tai_text(opening['text'],'opening text',content=True)
        if opening['name'] in names:raise ValueError('Independent preset names must be distinct in this authoring profile')
        names.add(opening['name'])
    return deepcopy(source)

def build_tai_card(source):
    """Emit a text-only TAI Pack 1.0 candidate from explicitly authored native-purpose fields."""
    s=_tai_source(source)
    def aid():return str(uuid4())
    card_id,set_id,pm_id=aid(),aid(),aid()
    items=[]
    for src in s['prompts']:
        i={'assetId':aid(),'name':src['name'],'content':src['content'],'itemType':'prompt',
           'isEnabled':src.get('isEnabled',True),'position':'relative','chatRolePlaceholder':src.get('chatRolePlaceholder','System'),
           'trim':False,'hasStructuralPlaceholder':False,'hasRules':'activationConfig' in src,'contentAction':'insert'}
        if 'activationConfig' in src:i['activationConfig']=src['activationConfig']
        items.append(i)
    card={'assetId':card_id,'name':s['name'],'description':s['description'],'promptManagerSetAssetId':set_id,'chatPresetAssetIds':[]}
    if 'metadata' in s:card['metadata']=s['metadata']
    presets=[];messages=[];participants=[]
    for opening in s['openings']:
        preset_id,link_id,participant_id,message_id,content_id=aid(),aid(),aid(),aid(),aid()
        card['chatPresetAssetIds'].append(preset_id)
        presets.append({'assetId':preset_id,'name':opening['name'],
            'defaultInputChatRolePlaceholder':'User','defaultGeneratedChatRolePlaceholder':'AI',
            'chatCards':[{'assetId':link_id,'cardAssetId':card_id,'chatRolePlaceholder':'AI',
                          'isSelectedForGenerated':True,'isSelectedForInput':False,'isSelectedForContext':True}],
            'messageOwnerships':[{'messageAssetId':message_id,'structuralParentMessageAssetId':None,
                                  'activeParentMessageAssetId':None,'activeChildMessageAssetId':None,
                                  'siblingGroupId':aid(),'siblingBranchPosition':0}],
            'activeRootMessageAssetId':message_id,'activeEndMessageAssetId':message_id})
        participants.append({'assetId':participant_id,'chatAssetId':preset_id,'cardAssetId':card_id,'name':s['name'],'isManual':False})
        messages.append({'assetId':message_id,'chatRolePlaceholder':'AI','origin':'input',
                         'activeContentAssetId':content_id,'contents':[{'assetId':content_id,'isActive':True,
                         'blocks':[{'type':'text','content':opening['text']}]}],
                         'participantAssetIds':[participant_id],'excludedFromContext':False})
    return {'format':'tavernai','version':'1.0','source':'RP-AICE TVAICE',
            'pack':{'name':s['name'],'packType':'card','primaryAssetId':card_id},'cards':[card],
            'promptManagerSets':[{'assetId':set_id,'name':s['name'],'activePromptManagerAssetId':pm_id}],
            'promptManagers':[{'assetId':pm_id,'name':s['name'],'setAssetId':set_id,'items':items,'hasScripts':False}],
            'chatPresets':presets,'messages':messages,'participants':participants}

def _tai_volume(values):
    rows=list(values)
    return {'entries':len(rows),'body_chars':sum(len(v) for v in rows),
            'body_utf8_bytes':sum(len(v.encode('utf-8')) for v in rows)}

def audit_tai_source(source):
    s=_tai_source(source);p=s['prompts'];o=s['openings']
    return {'native_verified':False,'complete_prompt_budget':False,
            'prompt_inventory':{'stored':_tai_volume(i['content'] for i in p),
                'enabled_fixed':_tai_volume(i['content'] for i in p if i.get('isEnabled',True) and 'activationConfig' not in i),
                'enabled_conditional':_tai_volume(i['content'] for i in p if i.get('isEnabled',True) and 'activationConfig' in i),
                'disabled':_tai_volume(i['content'] for i in p if not i.get('isEnabled',True))},
            'opening_inventory':[{'name':i['name'],**_tai_volume([i['text']])} for i in o],
            'library_description_chars':len(s['description']),
            'metadata_chars':{k:len(v) for k,v in s.get('metadata',{}).items()},
            'required_chat_nodes':['CARD PROMPTS','CHAT'],
            'scope':'Declared original bodies; alternatives are separate presets, not simultaneous history. No measured tokens or activation test.',
            'review_required':['Verify the selected chat Prompt Manager has CARD PROMPTS and CHAT, and the card has Ctx enabled.',
                               'Review actual role mapping, independent preset openings, all imported references and active prompt preview.',
                               'Review actual context, lore activation and any needed assets or unsupported controls before release.']}
