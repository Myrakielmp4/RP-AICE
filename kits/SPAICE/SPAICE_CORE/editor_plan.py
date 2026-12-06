"""SPAICE-only editor design plan; NOT Saucepan JSON. Pure, case-sensitive gate preview.
No Lua, regex, message evaluation, LLM calls or remote identity resolution.
"""
from collections import defaultdict
from .playbook import LIMITS, number

SCHEMA='spaice.editor-plan/v1'
OPS={'eq','ne','gt','gte','lt','lte','contains','not_contains','starts_with'}

def fits(v,s):
    t=s.get('type')
    if t=='boolean':return type(v) is bool
    if t=='text':return isinstance(v,str) and len(v)<=LIMITS['text_chars']
    if t=='number':return number(v) and number(s.get('min')) and number(s.get('max')) and s['min']<=v<=s['max'] and (s.get('integer') is not True or v%1==0)
    return False

def audit_editor_plan(p):
    findings=[];specs={};metrics={};writers=defaultdict(list)
    def add(code,path,message,severity='blocking'):findings.append(dict(code=code,path=path,message=message,severity=severity))
    def obj(x,path):
        if isinstance(x,dict):return True
        add('SHAPE',path,'Expected object');return False
    def seq(x,path):
        if isinstance(x,list):return x
        add('SHAPE',path,'Expected list');return []
    def string(x,path):
        if isinstance(x,str) and x.strip():return True
        add('SHAPE',path,'Expected nonblank text');return False
    def ref(x,path):
        if isinstance(x,str) and x in specs:return specs[x]
        add('VARIABLE_REF',path,'Unknown variable');return None
    def cond(c,path,gate=False,depth=0,phase=None):
        if depth>32:add('CONDITION_DEPTH',path,'Local nesting limit 32');return
        if not obj(c,path):return
        op=c.get('op')
        if op=='always':return
        if op in ('all','any'):
            children=seq(c.get('conditions'),path+'.conditions')
            if not children:add('EMPTY_GROUP',path,'Empty groups have uncertain semantics')
            for i,x in enumerate(children):cond(x,f'{path}.{i}',gate,depth+1,phase)
        elif isinstance(op,str) and op in OPS:
            s=ref(c.get('variable'),path+'.variable');v=c.get('value')
            if s is None:return
            t=s.get('type');ok=(number(v) if t=='number' else type(v) is bool if t=='boolean' else isinstance(v,str) if t=='text' else False)
            if not ok or (op in ('gt','gte','lt','lte') and t!='number') or (op in ('contains','not_contains','starts_with') and t!='text'):add('CONDITION_TYPE',path,'Incompatible comparison')
        elif op=='chance' and not gate:
            if not number(c.get('percent')) or not 0<=c['percent']<=100:add('CHANCE',path,'Expected 0–100 percent')
        elif op=='message' and not gate:
            if c.get('source') not in ('user','previous_companion','generated','scan'):add('MESSAGE_SOURCE',path,'Unknown message source')
            if phase=='before' and c.get('source')=='generated':add('PHASE_INPUT',path+'.source','Current generated response is not available before generation under the reported phase contract')
            if c.get('comparison') not in ('contains','regex'):add('MESSAGE_COMPARISON',path,'Unsupported editor-plan comparison')
            string(c.get('value'),path+'.value')
        else:add('CONDITION_OP',path,'Unsupported editor-plan condition; gate preview supports only state conditions')
    def action(a,path):
        if not obj(a,path):return None
        op=a.get('op');v=a.get('variable');s=ref(v,path+'.variable')
        if s is None:return None
        if op=='set':
            if not fits(a.get('value'),s):add('ACTION_VALUE',path,'Value outside type or bounds')
        elif op=='toggle':
            if s.get('type')!='boolean':add('ACTION_TYPE',path,'Toggle requires boolean')
        elif op in ('increase','decrease'):
            if s.get('type')!='number' or not number(a.get('value')) or a['value']<0 or (s.get('integer') is True and a['value']%1):add('ACTION_TYPE',path,'Expected nonnegative compatible numeric increment')
        elif op=='expression':string(a.get('code'),path+'.code')
        else:add('ACTION_OP',path,'Unknown editor-plan action')
        return v
    def budget(k,n):
        metrics[k]=n
        if n>LIMITS[k]:add(k.upper().rstrip('S')+'_LIMIT',k,f'{n} exceeds community guide limit {LIMITS[k]}')
    def result():return {'schema':SCHEMA,'ready':not any(f['severity']=='blocking' for f in findings),'native_verified':False,'scope':'Local editorial design audit, not native import validation or runtime execution','metrics':metrics,'findings':findings}
    if not obj(p,'plan'):return result()
    if p.get('schema')!=SCHEMA:add('SCHEMA','schema','Expected SPAICE editor-plan schema, not native JSON')
    vs=seq(p.get('variables'),'variables');budget('variables',len(vs))
    for i,v in enumerate(vs):
        path=f'variables[{i}]'
        if not obj(v,path) or not string(v.get('id'),path+'.id'):continue
        k=v['id']
        if k in specs:add('DUPLICATE',path,'Duplicate variable ID');continue
        specs[k]=v
        if not fits(v.get('default'),v):add('VARIABLE_DEFAULT',path,'Invalid default, type, or bounds')
        if 'integer' in v and type(v['integer']) is not bool:add('SHAPE',path+'.integer','Expected boolean')
    rules=p.get('rules');total=llm=scripts=0;ids=set()
    if obj(rules,'rules'):
        if set(rules)-{'before','after'}:add('RULE_PHASE_UNKNOWN','rules','Unexpected editor-plan phase; only before and after are supported')
        for phase in ('before','after'):
            rr=seq(rules.get(phase),'rules.'+phase);total+=len(rr)
            for i,r in enumerate(rr):
                path=f'rules.{phase}[{i}]'
                if not obj(r,path):continue
                rid=r.get('id')
                if string(rid,path+'.id'):
                    if rid in ids:add('DUPLICATE',path,'Duplicate rule ID')
                    ids.add(rid)
                c=r.get('condition');cond(c,path+'.condition',phase=phase);kind=r.get('kind');writes=set()
                if kind=='logic':
                    for j,a in enumerate(seq(r.get('actions'),path+'.actions')):
                        v=action(a,f'{path}.actions[{j}]')
                        if v is not None:writes.add(v)
                elif kind in ('llm','script'):
                    llm+=kind=='llm';scripts+=kind=='script';field='may_update' if kind=='llm' else 'writes'
                    string(r.get('prompt' if kind=='llm' else 'code'),path)
                    for v in seq(r.get(field),path+'.'+field):
                        if ref(v,path+'.'+field) is not None:writes.add(v)
                    if kind=='llm':
                        fb=r.get('fallback')
                        if obj(fb,path+'.fallback'):
                            cond(fb.get('condition'),path+'.fallback.condition',phase=phase)
                            for j,a in enumerate(seq(fb.get('actions'),path+'.fallback.actions')):
                                v=action(a,f'{path}.fallback.actions[{j}]')
                                if v is not None and v not in writes:add('FALLBACK_SCOPE',path,'Fallback writes outside planned LLM update scope (SPAICE design rule)')
                else:add('RULE_KIND',path,'Unknown rule kind')
                for v in writes:writers[(phase,v)].append((path,c))
    budget('rules',total);budget('llm_rules',llm);budget('scripts',scripts)
    for (phase,v),ws in writers.items():
        if len(ws)>1:add('MULTIPLE_WRITERS',phase+'.'+v,'Review ordered writes: '+', '.join(x[0] for x in ws),'warning')
        for i,(pa,a) in enumerate(ws):
            for pb,b in ws[i+1:]:
                if isinstance(a,dict) and isinstance(b,dict) and a.get('variable')==b.get('variable') and ((a.get('op') in ('gt','gte') and b.get('op') in ('gt','gte')) or (a.get('op') in ('lt','lte') and b.get('op') in ('lt','lte'))):add('OVERLAPPING_THRESHOLDS',pb,'Same-direction thresholds can overlap with '+pa+'; verify precedence and reset','warning')
    books=seq(p.get('lorebooks'),'lorebooks');budget('lorebooks',len(books));keys=set()
    for i,b in enumerate(books):
        path=f'lorebooks[{i}]'
        if not obj(b,path):continue
        k=b.get('key')
        if not string(k,path+'.key'):continue
        if '/' in k or k in keys:add('DUPLICATE',path,'Book key duplicated or contains slash')
        keys.add(k)
        if type(b.get('default_enabled')) is not bool:add('SHAPE',path,'Book default_enabled must be boolean')
        ck=set()
        for j,ch in enumerate(seq(b.get('chapters'),path+'.chapters')):
            q=f'{path}.chapters[{j}]'
            if not obj(ch,q) or not string(ch.get('key'),q+'.key'):continue
            key=ch['key']
            if '/' in key or key in ck:add('DUPLICATE',q,'Chapter key duplicated or contains slash')
            ck.add(key)
            if type(ch.get('default_enabled')) is not bool:add('SHAPE',q,'Explicit chapter default_enabled required')
            if 'condition' in ch:cond(ch['condition'],q+'.condition',True)
    return result()

def preview_gates(p,overrides):
    audit=audit_editor_plan(p)
    if not audit['ready']:raise ValueError('Invalid editor plan; run audit first')
    specs={v['id']:v for v in p['variables']};state={k:v['default'] for k,v in specs.items()}
    if not isinstance(overrides,dict):raise ValueError('State overrides must be object')
    for k,v in overrides.items():
        if k not in specs or not fits(v,specs[k]):raise ValueError('Invalid state override: '+str(k))
        state[k]=v
    def evaluate(c):
        op=c['op']
        if op=='always':return True
        if op=='all':return all(evaluate(x) for x in c['conditions'])
        if op=='any':return any(evaluate(x) for x in c['conditions'])
        a,b=state[c['variable']],c['value']
        return {'eq':lambda:a==b,'ne':lambda:a!=b,'gt':lambda:a>b,'gte':lambda:a>=b,'lt':lambda:a<b,'lte':lambda:a<=b,'contains':lambda:b in a,'not_contains':lambda:b not in a,'starts_with':lambda:a.startswith(b)}[op]()
    out={}
    for b in p['lorebooks']:
        for c in b['chapters']:
            on=c['default_enabled']
            if 'condition' in c and evaluate(c['condition']):on=not on
            out[b['key']+'/'+c['key']]=b['default_enabled'] and on
    return {'native_verified':False,'scope':'Conceptual state-only gate preview; case-sensitive; book-off suppresses chapters by local convention; no rules executed, no retrieval','availability':out,'state':state}
