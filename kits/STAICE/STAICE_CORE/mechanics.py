"""Host-side design lint only. Never executes mechanics or mutates a chat."""
import math
import re
from collections import Counter, defaultdict

PROFILES={'P0':0,'P1':1,'P2':2,'P3':3,'P4':4}
MODES={'semantic':0,'configured':1,'stscript':2,'ui_extension':3,'server_plugin':4}
PLACEMENTS={'card':0,'world_constant':0,'world_keyword':0,'author_note':1,'manual_editor':1,'quick_reply':2,'ui_extension':3,'server_plugin':4}
CATEGORIES=set('general physical biological anatomical chemical magical game technological relational psychological societal legal economic environmental mathematical spatial temporal narrative literary memory'.split())
CASE_KINDS={'success','blocked','replay','branch','boundary','failure'}
ID=re.compile(r'[a-z][a-z0-9_.-]{0,79}\Z')

def _id(x): return isinstance(x,str) and bool(ID.fullmatch(x))
def _text(x): return isinstance(x,str) and bool(x.strip())
def _number(x): return type(x) in (int,float) and (type(x) is int or math.isfinite(x))
def _valid_value(s,v):
    t=s.get('type')
    if t=='bool':return type(v) is bool
    if t=='text':return isinstance(v,str)
    if t=='enum':return isinstance(v,str) and isinstance(s.get('values'),list) and v in s['values']
    if t in ('int','number'):
        if not (_number(v) and (t!='int' or type(v) is int)):return False
        for k in ('min','max'):
            if k in s and not _number(s[k]):return False
        return ('min' not in s or v>=s['min']) and ('max' not in s or v<=s['max'])
    return False

def audit_design(d):
    issues=[]
    def issue(code,at,message,severity='error'):issues.append({'code':code,'at':at,'severity':severity,'message':message})
    def finish():return {'valid':not any(i['severity']=='error' for i in issues),'issues':issues,'scope':'host design lint; not native validation or mechanic execution'}
    if not isinstance(d,dict):issue('shape','design','Expected object');return finish()
    profile=d.get('profile');level=PROFILES.get(profile,-1) if isinstance(profile,str) else -1
    if level<0:issue('profile','design','Unknown profile')
    if level==4:issue('server_scope','design','Server plugins are outside standard scope','warning')
    for key in ('state','mechanics','cases'):
        if not isinstance(d.get(key),list):issue('shape',key,'Expected array')
    if issues and any(i['code']=='shape' for i in issues):return finish()
    states={};mechanics={};writers=defaultdict(list);dependencies={};coverage=defaultdict(set)
    def index(rows,target,kind):
        for i,row in enumerate(rows):
            at=f'{kind}[{i}]'
            if not isinstance(row,dict) or not _id(row.get('id')):issue('id',at,'Expected object with stable lowercase ID');continue
            if row['id'] in target:issue('duplicate',at,'Duplicate ID');continue
            target[row['id']]=row
    index(d['state'],states,'state');index(d['mechanics'],mechanics,'mechanics')
    for k,s in states.items():
        t=s.get('type');scope=s.get('scope');authority=s.get('authority')
        if scope not in ('chat','global','canon'):issue('scope',k,'Unsupported scope')
        if authority not in ('manual','narrative','automation','canon'):issue('authority',k,'Unknown authority')
        if scope=='global' and (not _text(s.get('shared_reason')) or level<2):issue('global',k,'Global state needs P2+ and explicit shared reason')
        if (scope=='canon') != (authority=='canon'):issue('canon',k,'Canon scope and authority must agree')
        if authority=='automation' and level<2:issue('authority_profile',k,'Automation authority requires P2+')
        if t=='enum':
            vals=s.get('values');
            if not isinstance(vals,list) or not vals or not all(_text(v) for v in vals) or len(set(vals))!=len(vals):issue('enum',k,'Enum requires unique nonempty text values')
        if t in ('int','number'):
            if any(not _number(s[b]) or (t=='int' and type(s[b]) is not int) for b in ('min','max') if b in s):issue('bounds',k,'Invalid numeric bounds')
            elif 'min' in s and 'max' in s and s['min']>s['max']:issue('bounds',k,'Reversed bounds')
        if 'initial' not in s or not _valid_value(s,s.get('initial')):issue('initial',k,'Initial value violates state domain')
    for k,m in mechanics.items():
        mode=m.get('mode');placement=m.get('placement');cat=m.get('category')
        ml=MODES.get(mode,-1) if isinstance(mode,str) else -1;pl=PLACEMENTS.get(placement,-1) if isinstance(placement,str) else -1
        if min(ml,pl)<0 or max(ml,pl)>level:issue('mechanism_profile',k,'Mechanism or placement exceeds profile')
        if ml>=2 and ml!=pl:issue('placement',k,'Executable mechanism requires its matching integration placement')
        if ml<2 and pl>=2:issue('placement',k,'Declarative rule cannot be deployed as executable integration')
        if not isinstance(cat,str) or cat not in CATEGORIES:issue('category',k,'Unknown category')
        if not _text(m.get('rule')):issue('rule',k,'Explicit rule required')
        if m.get('trigger') not in ('confirmed_event','manual','before_generation','after_generation','world_activation','continuous'):issue('trigger',k,'Unknown trigger')
        if m.get('replay') not in ('reconcile','idempotent','read_only'):issue('replay',k,'Explicit replay policy required')
        if type(m.get('critical')) is not bool:issue('critical',k,'Critical flag must be boolean')
        if m.get('critical') is True and placement in ('world_keyword','author_note'):issue('critical_placement',k,'Critical invariant cannot rely solely on conditional injection')
        if ml>=2 and not _text(m.get('artifact')):issue('artifact',k,'Identify the separate executable artifact')
        for f,known in [('reads',states),('writes',states),('depends_on',mechanics)]:
            refs=m.get(f)
            if not isinstance(refs,list) or not all(_id(x) for x in refs):issue('references',k,f'Invalid {f}');refs=[]
            elif len(set(refs))!=len(refs):issue('references',k,f'Duplicate {f}')
            for ref in refs:
                if ref not in known:issue('unknown_reference',k,f'{f}: {ref}')
            if f=='depends_on':dependencies[k]=[r for r in refs if r in known]
            if f=='writes':
                if refs and m.get('replay')=='read_only':issue('read_only',k,'Read-only mechanic declares writes')
                if refs and m.get('trigger') in ('before_generation','world_activation','continuous'):issue('repeated_trigger',k,'Repeated evaluation cannot itself commit state')
                for ref in refs:
                    if ref not in states:continue
                    writers[ref].append(k);auth=states[ref].get('authority')
                    if auth=='canon':issue('canon_write',k,f'Canon is immutable: {ref}')
                    if auth=='automation' and ml<2:issue('writer_authority',k,f'Automation state needs executable writer: {ref}')
                    if ml>=2 and auth!='automation':issue('writer_authority',k,f'Executable writer cannot own non-automation state: {ref}')
    for k,ws in writers.items():
        if len(set(ws))>1:issue('multiple_writers',k,'Use one authoritative writer; others propose changes: '+', '.join(ws))
    # Iterative topological removal avoids recursion limits.
    remaining={k:set(v) for k,v in dependencies.items()}
    while remaining:
        ready={k for k,v in remaining.items() if not v}
        if not ready:issue('dependency_cycle','mechanics','Cycle or blocked dependent: '+', '.join(sorted(remaining)));break
        remaining={k:v-ready for k,v in remaining.items() if k not in ready}
    for i,c in enumerate(d['cases']):
        at=f'cases[{i}]'
        if not isinstance(c,dict):issue('case_shape',at,'Expected object');continue
        mid=c.get('mechanic');kind=c.get('kind')
        if not isinstance(mid,str) or mid not in mechanics or not isinstance(kind,str) or kind not in CASE_KINDS:issue('case_target',at,'Unknown mechanic or case kind');continue
        m=mechanics[mid];before=c.get('given');after=c.get('expected')
        if not isinstance(before,dict) or not isinstance(after,dict) or set(before)!=set(after):issue('case_snapshot',at,'Given and expected must have identical explicit state keys');continue
        refs=set(x for f in ('reads','writes') for x in (m.get(f) if isinstance(m.get(f),list) else []) if isinstance(x,str))
        if not refs<=set(before):issue('case_coverage',at,'Case must cover every declared read/write state')
        for ref in before:
            if ref not in states or not _valid_value(states[ref],before[ref]) or not _valid_value(states[ref],after[ref]):issue('case_domain',at,f'Invalid state value: {ref}')
            if before[ref]!=after[ref] and ref not in (m.get('writes') if isinstance(m.get('writes'),list) else []):issue('case_write',at,f'Unexpected change: {ref}')
            if kind in ('blocked','replay','branch','failure') and before[ref]!=after[ref]:issue('case_no_commit',at,f'{kind} case must not commit a change: {ref}')
        coverage[mid].add(kind)
    for k,m in mechanics.items():
        required={'success'}|({'blocked','replay','branch'} if m.get('critical') is True else set())
        missing=required-coverage[k]
        if missing:issue('missing_cases',k,'Missing review cases: '+', '.join(sorted(missing)))
    return finish()

def audit_case(d,index,observed):
    report=audit_design(d)
    if not report['valid']:raise ValueError('Design must pass static audit first')
    if type(index) is not int or not 0<=index<len(d['cases']):raise ValueError('Invalid case index')
    if not isinstance(observed,dict):raise ValueError('Observed snapshot must be object')
    expected=d['cases'][index]['expected']; states={s['id']:s for s in d['state']};differences=[]
    for k in sorted(set(expected)|set(observed)):
        if k not in expected or k not in observed or not _valid_value(states.get(k,{}),observed[k]) or observed[k]!=expected[k]:differences.append(k)
    return {'match':not differences,'differences':differences,'scope':'comparison of supplied observation; no execution or native proof'}
