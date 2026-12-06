"""Offline structural audits and explicitly requested bounded JS regex previews."""
from copy import deepcopy
from pathlib import Path
import json, re, shutil, subprocess, uuid
from .common import finding

PLACEMENTS = {1, 2, 3, 5, 6}
FLAGS = ('disabled','markdownOnly','promptOnly','runOnEdit')
SCOPES = ('global','preset','character')

def audit_regex(rule):
    issues=[]
    def add(code, level, msg): issues.append(finding(code,level,msg))
    if not isinstance(rule,dict):
        add('shape','blocking','Expected a regex object')
        return {'valid':False,'findings':issues}
    for key in ('id','scriptName','findRegex','replaceString'):
        val=rule.get(key)
        if not isinstance(val,str) or (key!='replaceString' and not val.strip()):
            add('field','blocking',f'{key}: expected string'+(' (nonempty)' if key!='replaceString' else ''))
    for key in FLAGS:
        if type(rule.get(key)) is not bool: add('flag','blocking',f'{key}: expected boolean')
    p=rule.get('placement')
    if not isinstance(p,list) or any(type(x) is not int or x not in PLACEMENTS for x in p):
        add('placement','blocking','Expected supported placement codes 1,2,3,5,6')
    elif len(p)!=len(set(p)): add('placement','blocking','Duplicate placement')
    elif not p: add('manual_only','info','No automatic placement; manual execution can still apply when enabled')
    if type(rule.get('substituteRegex')) is not int or rule['substituteRegex'] not in (0,1,2):
        add('substitution','blocking','Expected macro mode 0,1,2')
    elif rule['substituteRegex']==1: add('raw_macro','warning','Raw macro values may change the pattern')
    trims=rule.get('trimStrings')
    if not isinstance(trims,list) or any(not isinstance(x,str) or not x for x in trims):
        add('trim','blocking','Expected list of nonempty literal trim strings')
    for k in ('minDepth','maxDepth'):
        if k not in rule or (rule[k] is not None and (type(rule[k]) is not int or rule[k]<-1)):
            add('depth','blocking',f'{k}: expected null or integer >= -1')
    lo,hi=rule.get('minDepth'),rule.get('maxDepth')
    if type(lo) is int and type(hi) is int and hi>=0 and lo>hi:
        add('depth','blocking','Minimum exceeds maximum')
    if rule.get('markdownOnly') is False and rule.get('promptOnly') is False:
        add('persistent_write','important','May permanently change stored chat; review even if currently disabled')
    if rule.get('markdownOnly') != rule.get('promptOnly'):
        add('view_prompt_difference','info','Display and outgoing prompt may differ')
    if rule.get('runOnEdit'): add('edit_reapply','warning','May reapply to edits; test repeatability')
    replacement=rule.get('replaceString')
    if isinstance(replacement,str):
        if re.search(r'<\s*/?\s*[a-zA-Z!]',replacement): add('markup_review','warning','Review HTML/CSS and rendering security; never execute during audit')
        if re.search(r'\$(?:&|`|\x27|\$)',replacement): add('replacement_semantics','warning','Native replacement is custom; standard JS replacement tokens may be literal')
        if not replacement: add('deletion','warning','Matched text is removed')
    pattern=rule.get('findRegex')
    if isinstance(pattern,str) and re.search(r'\([^)]*[+*][^)]*\)[+*{]',pattern):
        add('backtracking_review','warning','Nested repetition may cause excessive backtracking; not a complete detector')
    return {'valid':not any(x['severity']=='blocking' for x in issues),'findings':issues,'syntax_checked':False}

def build_regex(fields, *, allow_enable=False):
    if not isinstance(fields,dict): raise ValueError('Expected object')
    rule={'id':str(uuid.uuid4()),'scriptName':'','findRegex':'','replaceString':'','trimStrings':[], 'placement':[2], 'disabled':True,'markdownOnly':True,'promptOnly':False,'runOnEdit':False,'substituteRegex':0,'minDepth':None,'maxDepth':None}
    rule.update(deepcopy(fields))
    result=audit_regex(rule)
    if not result['valid']: raise ValueError('; '.join(x['message'] for x in result['findings'] if x['severity']=='blocking'))
    if not rule['disabled'] and not allow_enable: raise ValueError('Explicit allow_enable required')
    return rule

def audit_pipeline(scopes):
    if not isinstance(scopes,dict) or set(scopes)-set(SCOPES): raise ValueError('Supply global/preset/character lists only')
    order=[]; issues=[]; ids=set(); names=set(); signatures=set()
    for scope in SCOPES:
        rows=scopes.get(scope,[])
        if not isinstance(rows,list): raise ValueError(f'{scope}: expected array')
        for i,rule in enumerate(rows):
            result=audit_regex(rule)
            issues.extend({**x,'scope':scope,'index':i} for x in result['findings'])
            if not result['valid']: continue
            order.append({'scope':scope,'name':rule['scriptName'],'id':rule['id'],'disabled':rule['disabled']})
            for key,seen,code in [(rule['id'],ids,'duplicate_id'),(rule['scriptName'],names,'duplicate_name'),((rule['findRegex'],rule['replaceString'],tuple(sorted(rule['placement'])),rule['markdownOnly'],rule['promptOnly']),signatures,'duplicate_transform')]:
                if key in seen: issues.append({**finding(code,'warning','Potential repeated or ambiguous rule across supplied lists'),'scope':scope,'index':i})
                seen.add(key)
    return {'valid':not any(x['severity']=='blocking' for x in issues),'findings':issues,'order':order,'note':'Configured order only; native allowlists, enabled state and selected preset must be verified.'}

def preview_regex(rule,text):
    """Explicit editor-style preview, independent of disabled and placement flags."""
    if not audit_regex(rule)['valid']: raise ValueError('Invalid regex structure')
    if not isinstance(text,str) or len(text)>20000: raise ValueError('Preview input limit: 20000 characters')
    if len(rule['findRegex'])>1000 or len(rule['replaceString'])>2000 or len(rule['trimStrings'])>30 or any(len(x)>200 for x in rule['trimStrings']): raise ValueError('Preview pattern/replacement/trim limit exceeded')
    if rule['substituteRegex']!=0 or '{{' in rule['findRegex'] or '{{' in re.sub(r'{{match}}','',rule['replaceString'],flags=re.I) or any('{{' in x for x in rule['trimStrings']) or '{{' in text:
        raise ValueError('Dynamic macros unsupported in preview')
    node=shutil.which('node')
    if not node: raise ValueError('Optional Node.js required for preview; structural audit remains available')
    try:
        p=subprocess.run([node,'--max-old-space-size=64',str(Path(__file__).with_name('regex_preview.cjs'))],input=json.dumps({'rule':rule,'text':text}),text=True,encoding='utf-8',capture_output=True,timeout=1.5,check=False)
    except subprocess.TimeoutExpired as e: raise ValueError('Regex preview exceeded time limit') from e
    if p.returncode!=0: raise ValueError('Regex preview failed or exceeded process resource limit')
    result=json.loads(p.stdout)
    if 'error' in result: raise ValueError(result['error'])
    return result
