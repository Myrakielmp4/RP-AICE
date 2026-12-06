"""Original, conservative ESLint-inspired mechanical checks using JAICE tokens.
All diagnostics here are independent of third-party AST packages. These are not
claims to implement the whole ESLint language semantics or scope manager.
"""
from .common import finding, linecol

TYPEOF_VALUES = frozenset(('undefined','object','boolean','number','string','symbol','bigint','function'))
COMPARE = frozenset(('==','===','!=','!==','<','>','<=','>='))
TERMINATORS = frozenset(('return','throw','break','continue'))
ARRAY_MUTATORS = frozenset(('push','pop','shift','unshift','splice','sort','reverse','fill','copyWithin'))




def _finally_control_flow(source, tokens):
    """Check return/throw exiting a finally block, ignoring nested function bodies.

    Break/continue require loop/label-aware control-flow analysis and are not
    diagnosed here; previous lexical scan emitted false positives on local loops.
    """
    v = [t.value for t in tokens]
    n = len(tokens)
    openings = {'{': '}', '(': ')', '[': ']'}
    pairs = {}
    stack = []
    for i, x in enumerate(v):
        if x in openings:
            stack.append((x, i))
        elif x in openings.values() and stack and openings[stack[-1][0]] == x:
            _, j = stack.pop()
            pairs[j] = i
            pairs[i] = j
    issues = []
    for i, x in enumerate(v):
        if x != 'finally' or i+1 >= n or v[i+1] != '{' or i+1 not in pairs:
            continue
        start = i+1
        end = pairs[start]
        j = start+1
        while j < end:
            # Exclude bodies of nested function/class declarations and arrow callbacks.
            if v[j] in ('function', 'class'):
                k = j+1
                while k < end and v[k] != '{':
                    if v[k] in ('(', '[') and k in pairs:
                        k = pairs[k]+1
                    else: k += 1
                if k < end and k in pairs:
                    j = pairs[k]+1
                    continue
            if v[j] == '=>' and j+1 < end and v[j+1] == '{' and j+1 in pairs:
                j = pairs[j+1]+1
                continue
            # Method shorthand in an object literal, distinct from if/while etc.
            if v[j] == '{' and j and v[j-1] == ')' and j-1 in pairs:
                lp = pairs[j-1]
                before = v[lp-1] if lp > 0 else ''
                if before not in ('if','for','while','switch','catch','with') and j in pairs:
                    j = pairs[j]+1
                    continue
            if v[j] in ('return', 'throw'):
                issues.append(finding('JS_UNSAFE_FINALLY','important',
                    'return/throw dans finally peut masquer une exception ou un retour précédent',
                    *linecol(source, tokens[j].pos), 'structural'))
                # Only one diagnostic per finally; further exits belong to same issue.
                break
            j += 1
    return issues

def extra_js_rules(source, tokens, aliases=None):
    issues=[]
    v=[x.value for x in tokens]
    n=len(tokens)
    def add(rule,severity,message,i,confidence='structural'):
        issues.append(finding(rule,severity,message,*linecol(source,tokens[i].pos),confidence))
    def is_destructure(open_idx):
        depth=1;j=open_idx+1
        while j<n and depth:
            if v[j]=='[':depth+=1
            elif v[j]==']':depth-=1
            j+=1
        if depth:return False
        if j<n and v[j] in ('=','of','in'):return True
        # e.g. .filter(([,value]) => ...)
        if j<n and v[j]==')' and j+1<n and v[j+1]=='=>':return True
        return False
    # Include literal tokens, but ignore strings, comments and regular expressions as code.
    for i,t in enumerate(tokens):
        s=t.value
        if s=='typeof' and i+3<n and v[i+2] in COMPARE and tokens[i+3].kind=='string':
            target=v[i+3][1:-1]
            if target not in TYPEOF_VALUES:
                add('JS_INVALID_TYPEOF','important','Chaîne typeof inconnue : '+target,i)
        if t.kind=='string' and i+3<n and v[i+1] in COMPARE and v[i+2]=='typeof' and tokens[i+3].kind=='id':
            target=s[1:-1]
            if target not in TYPEOF_VALUES:
                add('JS_INVALID_TYPEOF','important','Chaîne typeof inconnue : '+target,i)
        if s in ('if','while') and i+3<n and v[i+1]=='(' and v[i+2] in ('true','false') and v[i+3]==')':
            if s=='if':add('JS_CONSTANT_CONDITION','important','Condition toujours '+v[i+2],i)
        if t.kind=='id' and i+2<n and v[i+1]=='=' and v[i+2]==s:
            if i>0 and v[i-1] in ('.','?.','const','let','var'):continue
            if i+3==n or v[i+3] in (';',')','}',','):
                add('JS_SELF_ASSIGN','important','Affectation sans effet : '+s+' = '+s,i)
        if t.kind=='id' and i+2<n and v[i+1] in ('===','==') and v[i+2]==s and (i==0 or v[i-1] not in ('.','?.')):
            add('JS_SELF_COMPARE','important','Comparaison de la même expression : '+s,i)
        if s in ('NaN',) and ((i>0 and v[i-1] in COMPARE) or (i+1<n and v[i+1] in COMPARE)):
            add('JS_NAN_COMPARE','important','NaN n’est jamais égal à lui-même : utiliser Number.isNaN()',i)
        if s=='[' and (i==0 or v[i-1] not in ('.','?.')):
            j=i+1
            # No identification of array vs index unless preceded by declaration/assignment.
            if i and v[i-1] not in ('=', '(', ',', 'return','=>',':','[','{'):continue
            if j<n and v[j]==',' and not is_destructure(i):add('JS_SPARSE_ARRAY','important','Tableau avec emplacement vide',j)
        if s==',' and i+1<n and v[i+1]==',' :
            # Only within simple [...] array literal; not in function parameter lists.
            depth=0;in_arr=False;opening=None
            for j in range(i-1,-1,-1):
                if v[j] in (']',')','}'):depth+=1
                elif v[j] in ('[','(','{'):
                    if depth:depth-=1
                    else:
                        in_arr=v[j]=='[';opening=j;break
            if in_arr and not is_destructure(opening):add('JS_SPARSE_ARRAY','important','Tableau avec emplacement vide',i+1)
        if s=='/' and t.kind=='regex' and t.value in ('/(?:)/','/[]/'):
            add('JS_EMPTY_REGEX','warning','Expression régulière ne correspondant à aucun contenu utile',i)
        if t.kind=='regex' and t.value.startswith('/(?:)/'):
            add('JS_EMPTY_REGEX','warning','Expression régulière vide',i)
        if s=='function':
            j=i+1
            if j<n and v[j]=='*':j+=1
            if j<n and tokens[j].kind=='id':j+=1
            if j<n and v[j]=='(':
                depth=1;j+=1;seen=set();expect_param=True
                while j<n and depth:
                    if v[j]=='(':depth+=1
                    elif v[j]==')':depth-=1
                    elif depth==1 and expect_param and tokens[j].kind=='id':
                        if v[j] in seen:add('JS_DUPLICATE_PARAMS','important','Paramètre répété : '+v[j],j)
                        seen.add(v[j]);expect_param=False
                    elif depth==1 and v[j]==',':expect_param=True
                    j+=1
    # Match each switch block without confusing other switches or nested blocks.
    for i,t in enumerate(tokens):
        if t.value!='switch':continue
        j=i+1
        if j>=n or v[j]!='(':continue
        depth=1;j+=1
        while j<n and depth:
            if v[j]=='(':depth+=1
            elif v[j]==')':depth-=1
            j+=1
        if j>=n or v[j]!='{':continue
        depth=1;j+=1;cases=set()
        while j<n and depth:
            if v[j]=='{':depth+=1
            elif v[j]=='}':depth-=1
            elif v[j]=='case' and depth==1 and j+2<n and tokens[j+1].kind in ('string','number') and v[j+2]==':':
                key=(tokens[j+1].kind,v[j+1])
                if key in cases:add('JS_DUPLICATE_CASE','important','Branche case répétée : '+v[j+1],j)
                cases.add(key)
            j+=1
    # Mutation methods on immutable Janitor context branches, including simple aliases.
    aliases = aliases or {}
    for i,t in enumerate(tokens):
        if t.value != 'context' and t.value not in aliases:continue
        if i>0 and v[i-1] in ('.','?.','const','let','var'):continue
        # local import avoids module initialization dependency
        from .js import context_path
        path,end,dyn=context_path(tokens,i,aliases)
        if path and end<n and v[end]=='(' and path.rsplit('.',1)[-1] in ARRAY_MUTATORS:
            target=path.rsplit('.',1)[0]
            if dyn or target.startswith('context.chat.') or (target.startswith('context.character.') and target not in ('context.character.scenario','context.character.personality')):
                add('JS_INDIRECT_WRITE','blocking','Méthode mutante sur champ protégé : '+path,i)
    issues.extend(_finally_control_flow(source, tokens))
    return issues
