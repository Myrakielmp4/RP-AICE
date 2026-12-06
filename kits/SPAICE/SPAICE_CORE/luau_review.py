"""Conservative lexical review, not a Luau parser, compiler or execution sandbox."""
import re
TOKEN=re.compile(r'--\[(=*)\[|\[(=*)\[|--[^\n]*|"|\'|`|[A-Za-z_][A-Za-z_0-9]*|[^\s]')

def review_luau(r):
    if not isinstance(r,dict):raise ValueError('Expected review request')
    code=r.get('code');variables=r.get('variables',[]);phase=r.get('phase','before');kind=r.get('kind','script')
    if not isinstance(code,str) or len(code)>400000 or not isinstance(variables,list) or any(not isinstance(v,str) for v in variables) or phase not in ('before','after') or kind not in ('script','expression'):raise ValueError('Invalid lexical review input')
    findings=[];tokens=[];pos=0
    def add(c,p,m):findings.append({'code':c,'line':code.count('\n',0,p)+1,'message':m,'severity':'warning'})
    while (m:=TOKEN.search(code,pos)):
        s=m.group();pos=m.end()
        if m.group(1) is not None or m.group(2) is not None:
            end=']'+(m.group(1) if m.group(1) is not None else m.group(2))+']';j=code.find(end,pos)
            if j<0:add('UNCLOSED',m.start(),'Unclosed long literal/comment');break
            pos=j+len(end);continue
        if s.startswith('--'):continue
        if s in ('"',"'",'`'):
            if s=='`':add('INTERPOLATION',m.start(),'Interpolated string contents not inspected')
            while pos<len(code) and code[pos]!=s:
                if code[pos]=='\\':pos+=1
                pos+=1
            if pos>=len(code):add('UNCLOSED',m.start(),'Unclosed string');break
            pos+=1;continue
        tokens.append((s,m.start()))
    values=[x[0] for x in tokens];refs=set();stack=[];pairs={')':'(',']':'[','}':'{'}
    for i,(v,p) in enumerate(tokens):
        if v in '({[':stack.append((v,p))
        elif v in pairs:
            if not stack or stack[-1][0]!=pairs[v]:add('DELIMITER',p,'Unmatched delimiter')
            else:stack.pop()
        if v in ('state','param') and values[i+1:i+2]==['.'] and i+2<len(values):
            name=values[i+2];refs.add(name)
            if name not in variables:add('UNKNOWN_STATE',p,'Undeclared variable '+name+' (check local shadowing)')
            if (kind=='expression' and v=='state') or (kind=='script' and v=='param'):add('CONTEXT_OBJECT',p,'Use param in expressions and state in scripts unless verified otherwise')
        if v=='generated_message' and phase=='before':add('PHASE_INPUT',p,'Generated message may be unavailable before generation')
        if values[i:i+3]==['while','true','do']:add('UNBOUNDED_LOOP',p,'Review termination of unconditional loop')
        if v in ('require','loadstring','dofile','loadfile','io','os','debug'):add('HOST_API',p,'Host availability not established: '+v)
    for _,p in stack:add('DELIMITER',p,'Unclosed delimiter')
    return {'native_verified':False,'scope':'Lexical warnings only; ignores comments and literals, not scope-aware; dynamic indexing, return shape, text bounds, syntax and runtime require separate tests','metrics':{'tokens':len(tokens),'lines':len(code.splitlines()),'direct_state_references':sorted(refs)},'findings':findings}

def review_playbook(d):
    """Review only observed native logic action code; list unsupported rule shapes."""
    if not isinstance(d,dict):raise ValueError('Expected Playbook object')
    root=d.get('definition',d)
    if not isinstance(root,dict) or not isinstance(root.get('variables'),list) or not isinstance(root.get('rules'),dict):raise ValueError('Expected native definition with variables and rules')
    ids=[v['id'] for v in root['variables'] if isinstance(v,dict) and isinstance(v.get('id'),str)]
    snippets=[];unreviewed=[]
    for phase,kind in [('phase_1','before'),('phase_2','after')]:
        rr=root['rules'].get(phase,[])
        if not isinstance(rr,list):raise ValueError('Expected rule array')
        for i,r in enumerate(rr):
            path=f'rules.{phase}[{i}]'
            if not isinstance(r,dict) or r.get('type')!='logic' or not isinstance(r.get('actions'),list):unreviewed.append(path);continue
            for j,a in enumerate(r['actions']):
                p=f'{path}.actions[{j}]'
                if not isinstance(a,dict):unreviewed.append(p);continue
                t=a.get('type')
                if t not in ('run_code','set_from_expression'):
                    if t not in ('set','toggle'):unreviewed.append(p)
                    continue
                key='code' if t=='run_code' else 'expression';code=a.get(key)
                if not isinstance(code,str):unreviewed.append(p+'.'+key);continue
                result=review_luau({'code':code,'variables':ids,'phase':kind,'kind':'script' if t=='run_code' else 'expression'})
                if code.lstrip().startswith('Write a short Luau snippet'):result['findings'].append({'code':'EXPRESSION_PLACEHOLDER','line':1,'severity':'warning','message':'Editor help is not authored code'})
                snippets.append({'path':p+'.'+key,**result})
    return {'native_verified':False,'snippets':snippets,'unreviewed_paths':unreviewed,'scope':'Lexical review of observed native rule action fields only; does not execute or certify Luau'}
