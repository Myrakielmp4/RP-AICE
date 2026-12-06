"""Offline Quick Reply V2 and conservative flat STscript checks; never executes."""
import re
from copy import deepcopy
from collections import Counter
from .common import finding

EVENTS=('executeOnStartup','executeOnUser','executeOnAi','executeOnChatChange','executeOnGroupMemberDraft','executeOnNewChat','executeBeforeGeneration')
ROW_DEFAULT={'icon':'','showLabel':False,'title':'','contextList':[],'preventAutoExecute':True,'isHidden':False,**dict.fromkeys(EVENTS,False),'automationId':''}
SET_DEFAULT={'disableSend':False,'placeBeforeInput':False,'injectInput':False,'color':'transparent','onlyBorderColor':False}
READ={'getvar','getglobalvar','echo'}
LOCAL={'setvar','addvar','incvar','decvar','flushvar'}
GLOBAL={'setglobalvar','addglobalvar','incglobalvar','decglobalvar','flushglobalvar'}


def inspect_script(script):
    if not isinstance(script,str): raise ValueError('script must be text')
    issues=[]; commands=[]
    def warn(rule,msg): issues.append(finding(rule,'warning',msg))
    # Flat, unquoted, literal pipes only. Deliberately decline nested grammar.
    if script.startswith('/') is False and script.lstrip().startswith('/'):
        warn('leading_whitespace','Leading whitespace can prevent slash execution in Quick Replies')
        return {'commands':[], 'effect':'unknown','findings':issues,'scope':'static subset'}
    if not script.startswith('/'):
        return {'commands':[], 'effect':'plain_text','findings':[], 'scope':'static subset'}
    if any(x in script for x in ('{: ', '{:', ':}', '"', '\\n', '\\r', '\\"')) or re.search(r'(?<!\\)\|\|',script):
        warn('complex_syntax','Nested or quoted syntax requires native parser review')
        return {'commands':[], 'effect':'unknown','findings':issues,'scope':'static subset'}
    segments=re.split(r'(?<!\\)\|',script)
    unknown=False
    for part in segments:
        m=re.match(r'^\s*/([a-zA-Z][\w-]*)(?:\s|$)',part)
        if not m:
            warn('unparsed_segment','Unparsed command segment; review native syntax'); unknown=True; continue
        cmd=m.group(1); commands.append(cmd)
        if cmd not in READ|LOCAL|GLOBAL:
            warn('unknown_command',f'/{cmd} outside verified effect subset'); unknown=True
    # Only explicitly read-only macro forms are classified; dynamic inputs and assignment are not.
    for macro in re.findall(r'\{\{(.*?)\}\}',script,re.S):
        if not re.fullmatch(r'(?:pipe|(?:getvar|getglobalvar)::[A-Za-z0-9_.-]+)',macro):
            warn('dynamic_macro','Macro outside verified read-only subset'); unknown=True
    stripped=re.sub(r'\{\{(?:pipe|(?:getvar|getglobalvar)::[A-Za-z0-9_.-]+)\}\}','',script)
    if '{{' in stripped or '}}' in stripped: unknown=True
    effect='unknown' if unknown else 'global_write' if GLOBAL.intersection(commands) else 'local_write' if LOCAL.intersection(commands) else 'read_only'
    return {'commands':commands,'effect':effect,'findings':issues,'scope':'static subset'}


def audit_qr(q):
    issues=[]; scripts=[]; ids=[]; labels=[]
    def add(rule,level,msg):issues.append(finding(rule,level,msg))
    def result():return {'valid':not any(f['severity']=='blocking' for f in issues),'findings':issues,'scripts':scripts,'scope':'static subset; not runtime certification'}
    if not isinstance(q,dict) or type(q.get('version')) is not int or q.get('version')!=2:
        add('qr_version','blocking','Expected native Quick Reply set V2'); return result()
    if not isinstance(q.get('name'),str) or not q['name'].strip():add('qr_name','blocking','Nonempty set name required')
    for k,v in SET_DEFAULT.items():
        if k in q and type(q[k]) is not type(v):add('set_type','blocking',f'{k}: invalid type')
    rows=q.get('qrList')
    if not isinstance(rows,list):add('qr_list','blocking','qrList must be an array');return result()
    for k in q.keys()-({'version','name','qrList','idIndex'}|SET_DEFAULT.keys()):add('unknown_set_field','warning',f'Unverified set field {k}; preserve source')
    for i,r in enumerate(rows):
        p=f'qrList[{i}]'
        if not isinstance(r,dict):add('qr_row','blocking',f'{p}: expected object');continue
        rid=r.get('id');label=r.get('label');msg=r.get('message')
        if type(rid) is not int or rid<0 or rid>9007199254740991:add('qr_id','blocking',f'{p}: invalid ID')
        else:ids.append(rid)
        if not isinstance(label,str) or not label.strip():add('qr_label','blocking',f'{p}: nonempty label required by STAICE')
        else:labels.append(label)
        if not isinstance(msg,str) or not msg.strip():add('qr_message','blocking',f'{p}: nonempty message required by STAICE');continue
        for k,v in ROW_DEFAULT.items():
            if k in r and type(r[k]) is not type(v):add('row_type','blocking',f'{p}.{k}: invalid type')
        for k in r.keys()-({'id','label','message'}|ROW_DEFAULT.keys()):add('unknown_row_field','warning',f'{p}: unverified field {k}; preserve source')
        if isinstance(r.get('contextList',[]),list):
            for link in r.get('contextList',[]):
                if not isinstance(link,dict) or not isinstance(link.get('set'),str) or not link['set'].strip() or type(link.get('isChained',False)) is not bool:add('context_link','blocking',f'{p}: invalid context link')
        auto=any(r.get(k) is True for k in EVENTS) or bool(r.get('automationId'))
        s=inspect_script(msg);scripts.append({'id':rid,'label':label,**s})
        issues.extend(s['findings']);effect=s['effect']
        if effect=='global_write':add('global_state','important',f'{p}: account-wide state; isolate from unrelated chats')
        if auto:
            if effect=='plain_text' and q.get('disableSend') is not True:add('auto_send','important',f'{p}: automatic text can send a message')
            if effect in ('local_write','global_write','unknown'):add('auto_mutation','important',f'{p}: review repeat events, retries, branch isolation and effects')
            if r.get('preventAutoExecute',True) is False:add('nested_auto','important',f'{p}: nested auto execution permitted')
        if effect!='plain_text' and q.get('disableSend') is True:add('script_inserted','warning',f'{p}: disableSend inserts rather than executes')
        if effect!='plain_text' and q.get('injectInput') is True:add('input_injection','important',f'{p}: manual activation can incorporate draft input')
    if len(set(ids))!=len(ids):add('duplicate_id','blocking','Duplicate quick reply ID')
    if len(set(labels))!=len(labels):add('duplicate_label','blocking','Ambiguous label (STAICE policy)')
    if 'idIndex' in q and (type(q['idIndex']) is not int or q['idIndex']<max(ids,default=0)):add('id_index','blocking','idIndex must cover existing IDs (STAICE policy)')
    return result()


def build_qr(name,rows,*,allow_auto=False):
    if not isinstance(rows,list):raise ValueError('rows must be an array')
    q={'version':2,'name':name,**SET_DEFAULT,'qrList':[],'idIndex':len(rows)}
    for i,row in enumerate(rows,1):
        if not isinstance(row,dict) or row.keys()-({'label','message'}|ROW_DEFAULT.keys()):raise ValueError('Unsupported quick reply builder fields')
        if not allow_auto and (any(row.get(k) for k in EVENTS) or row.get('automationId')):raise ValueError('Automatic triggers require explicit opt-in')
        q['qrList'].append({'id':i,**deepcopy(ROW_DEFAULT),**deepcopy(row)})
    r=audit_qr(q)
    if not r['valid']:raise ValueError('; '.join(f['message'] for f in r['findings'] if f['severity']=='blocking'))
    return q


def audit_links(sets,worlds):
    if not isinstance(sets,list) or not isinstance(worlds,list):raise ValueError('Expected arrays of sets and worlds')
    issues=[]; names=Counter(); automation=Counter(); wi=Counter(); contexts=[]
    for q in sets:
        r=audit_qr(q);issues.extend(r['findings'])
        if not r['valid']:continue
        names[q['name']]+=1
        for row in q['qrList']:
            if row.get('automationId'):automation[row['automationId']]+=1
            contexts.extend(c['set'] for c in row.get('contextList',[]))
    for w in worlds:
        if not isinstance(w,dict) or not isinstance(w.get('entries'),dict):raise ValueError('Expected standalone World Info')
        for row in w['entries'].values():
            if not isinstance(row,dict) or not isinstance(row.get('automationId',''),str):raise ValueError('Invalid World Info entry/automationId')
            if row.get('automationId') and not row.get('disable',False):wi[row['automationId']]+=1
    def flag(rule,msg):issues.append(finding(rule,'warning',msg))
    for n,c in names.items():
        if c>1:flag('duplicate_set',f'{n}: duplicate set or multiple activation scopes')
    for n,c in automation.items():
        if c>1:flag('duplicate_automation',f'{n}: {c} supplied replies may execute')
        if n not in wi:flag('unlinked_qr',f'{n}: no matching enabled World Info entry supplied')
    for n in wi.keys()-automation.keys():flag('missing_qr',f'{n}: no matching Quick Reply supplied')
    for n in sorted(set(contexts)-names.keys()):flag('missing_context_set',f'{n}: referenced context set not supplied')
    return {'valid':not any(f['severity']=='blocking' for f in issues),'matched':sorted(wi.keys()&automation.keys()),'findings':issues,'scope':'supplied files only; active scopes and ordering not simulated'}
