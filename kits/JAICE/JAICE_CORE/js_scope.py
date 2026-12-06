"""Conservative lexical binding analysis for standalone JanitorAI ES6+ scripts.

This is a purpose-built token/scope analyzer, not a complete ECMAScript AST.
It does not claim ESLint-compatible resolution for dynamic names, class private
fields, eval, all destructuring patterns, or expression-bodied arrow functions.
Uncertain constructs are skipped rather than guessed at.
"""
from dataclasses import dataclass, field
from .common import finding, linecol
from .js_class import class_members

WRITE_OPS = {'=', '+=', '-=', '*=', '/=', '%=', '**=', '??=', '||=', '&&=', '&=', '|=', '^=', '<<=', '>>=', '++', '--'}


@dataclass
class _Scope:
    parent: int | None
    kind: str = 'block'
    bindings: dict = field(default_factory=dict)


@dataclass
class _Binding:
    name: str
    kind: str
    token_idx: int
    initialized: bool = False
    reads: int = 0
    writes: int = 0


def _pairs(tokens):
    openings = {'(': ')', '{': '}', '[': ']'}
    stack = []
    pairs = {}
    for i, token in enumerate(tokens):
        if token.value in openings:
            stack.append((token.value, i))
        elif token.value in openings.values() and stack and openings[stack[-1][0]] == token.value:
            _, j = stack.pop()
            pairs[j] = i
            pairs[i] = j
    return pairs


def _identifier(tokens, i):
    return 0 <= i < len(tokens) and tokens[i].kind == 'id'


def _split_pattern_items(tokens, lo, hi, pairs):
    """Split top-level commas, keeping nested groupings opaque."""
    groups = []
    a = lo
    i = lo
    while i < hi:
        if tokens[i].value in ('(', '{', '[') and i in pairs:
            i = pairs[i] + 1
        elif tokens[i].value == ',':
            if a < i:
                groups.append((a, i))
            a = i + 1
            i += 1
        else:
            i += 1
    if a < hi:
        groups.append((a, hi))
    return groups


def _binding_item(tokens, lo, hi, pairs):
    """Binding identifiers in one declarator or argument (not object keys)."""
    if lo >= hi:
        return []
    v = [t.value for t in tokens]
    while lo < hi and v[lo] == '...':
        lo += 1
    # Object property aliases: `{source: target}` binds `target` only.
    # Default values are expressions, never additional binding names.
    k = lo
    while k < hi:
        if v[k] in ('{', '[', '(') and k in pairs:
            k = pairs[k] + 1
        elif v[k] == ':':
            return _binding_item(tokens, k + 1, hi, pairs)
        elif v[k] == '=':
            hi = k
            break
        else:
            k += 1
    if lo >= hi:
        return []
    if v[lo] in ('{', '[') and lo in pairs:
        return _names_in_pattern(tokens, lo, pairs)
    if tokens[lo].kind == 'id':
        return [lo]
    return []


def _names_in_pattern(tokens, start, pairs):
    """Recursively extract unambiguous names from basic object/array patterns."""
    if start not in pairs or tokens[start].value not in ('{', '['):
        return []
    end = pairs[start]
    names = []
    for lo, hi in _split_pattern_items(tokens, start + 1, end, pairs):
        names.extend(_binding_item(tokens, lo, hi, pairs))
    return sorted(set(names))


def _parameter_names(tokens, opening, pairs):
    """Formal names, including destructured and defaulted parameters."""
    if opening not in pairs or tokens[opening].value != '(':
        return []
    names = []
    for lo, hi in _split_pattern_items(tokens, opening + 1, pairs[opening], pairs):
        names.extend(_binding_item(tokens, lo, hi, pairs))
    return sorted(set(names))


def _expression_end(tokens, start, pairs):
    """End of an expression arrow body at its enclosing delimiter."""
    v = [t.value for t in tokens]
    k = start
    while k < len(tokens):
        if v[k] in (',', ';', ')', ']', '}'):
            return k
        if v[k] in ('(', '{', '[') and k in pairs:
            k = pairs[k] + 1
            continue
        k += 1
    return k


def scope_js(source, tokens):
    """Read-only lexical diagnostics and an inspectable scope summary."""
    if not tokens:
        return {'findings': [], 'metrics': {'scope_count': 1, 'local_bindings': 0, 'resolved_references': 0,
                                             'unresolved_reference_candidates': 0}}
    v = [t.value for t in tokens]
    n = len(tokens)
    pair = _pairs(tokens)
    scope_types = {}
    params_at = {}
    expression_arrows = []
    declaration_indices = set()
    bindings_to_add = []

    def register_param(opening, idx):
        if opening is not None and _identifier(tokens, idx) and v[idx] not in ('this', 'undefined'):
            params_at.setdefault(opening, []).append(idx)

    def arrow_parameters(i):
        if i > 0 and _identifier(tokens, i - 1):
            return i - 1, [i - 1]
        if i > 0 and v[i - 1] == ')' and i - 1 in pair:
            start = pair[i - 1]
            return start, _parameter_names(tokens, start, pair)
        return i, []

    # Identify function-body scopes and parameter bindings.
    for i, x in enumerate(v):
        if x == 'function' and (i == 0 or v[i-1] not in ('.', '?.')):
            j = i + 1
            if j < n and v[j] == '*':
                j += 1
            if _identifier(tokens, j):
                # Name is bound in the enclosing scope (for function declarations).
                bindings_to_add.append((j, 'function', False, i))
                j += 1
            if j < n and v[j] == '(' and j in pair:
                close = pair[j]
                if close+1 < n and v[close+1] == '{':
                    opening = close+1
                    scope_types[opening] = 'function'
                    for k in _parameter_names(tokens, j, pair):
                        register_param(opening, k)
        if x == '=>' and i+1 < n:
            param_start, param_indices = arrow_parameters(i)
            if v[i+1] == '{':
                opening = i+1
                scope_types[opening] = 'arrow'
                for k in param_indices:
                    register_param(opening,k)
            else:
                expression_arrows.append((i,param_start,param_indices,_expression_end(tokens,i+1,pair)))
        
        if x == 'catch':
            j = i+1
            if j<n and v[j]=='(' and j in pair:
                close=pair[j]
                if close+1<n and v[close+1]=='{':
                    opening=close+1
                    scope_types[opening]='catch'
                    for k in _parameter_names(tokens, j, pair):
                        register_param(opening, k)


    classes = class_members(tokens, pair)
    for method in classes['methods']:
        scope_types[method['body_open']] = 'method'
        for k in _parameter_names(tokens,method['params_open'],pair):
            register_param(method['body_open'],k)
    declaration_indices.update(classes['member_name_indices'])
    # Concise methods in object literals also bind their formal parameters.
    # A method name is a property key, NOT a lexical identifier reference.
    # Classes have already been handled above; this accepts only syntactically
    # recognizable method heads followed immediately by a block body.
    non_method_head = {'if','while','for','switch','catch','with','function','new',
                       'return','throw','try','else','do','class'}
    for i in range(1, n - 1):
        if not _identifier(tokens,i) or v[i] in non_method_head:
            continue
        if v[i+1] != '(' or i+1 not in pair:
            continue
        close=pair[i+1]
        if close+1>=n or v[close+1]!='{':
            continue
        # Do not reinterpret standalone function declarations or call sites.
        if v[i-1] not in ('{',',','}',';','get','set','async','*'):
            continue
        opening=close+1
        scope_types.setdefault(opening,'method')
        declaration_indices.add(i)
        for k in _parameter_names(tokens,i+1,pair):
            register_param(opening,k)


    scopes = [_Scope(None, 'root')]
    scope_at = [0] * n
    open_scope = {}
    stack = [0]
    for i, x in enumerate(v):
        scope_at[i] = stack[-1]
        if x == '{':
            sid=len(scopes)
            scopes.append(_Scope(stack[-1], scope_types.get(i,'block')))
            open_scope[i]=sid
            stack.append(sid)
        elif x == '}' and len(stack)>1:
            stack.pop()

    def statement_end(start):
        """Inclusive boundary for simple ECMAScript statements.

        In particular `for (...) if (...) {...}` must stop at the matching
        block, not at the semicolon of the *following* statement. This is a
        bounded structural approximation, not a CFG or complete JS parser.
        """
        if start >= n:
            return n-1
        if v[start] == '{' and start in pair:
            return pair[start]
        if v[start] in ('if','for','while','with','switch') and start+1<n and v[start+1]=='(' and start+1 in pair:
            body_start=pair[start+1]+1
            end=statement_end(body_start)
            if v[start]=='if' and end+1<n and v[end+1]=='else':
                return statement_end(end+2)
            return end
        if v[start]=='do':
            end=statement_end(start+1)
            k=end+1
            if k<n and v[k]=='while' and k+1<n and v[k+1]=='(' and k+1 in pair:
                end=pair[k+1]
                if end+1<n and v[end+1]==';':
                    end+=1
            return end
        if v[start]=='try':
            end=statement_end(start+1)
            k=end+1
            if k<n and v[k]=='catch':
                k+=1
                if k<n and v[k]=='(' and k in pair:
                    k=pair[k]+1
                end=statement_end(k)
                k=end+1
            if k<n and v[k]=='finally':
                end=statement_end(k+1)
            return end
        k=start
        while k<n:
            if v[k]==';':
                return k
            if v[k] in ('(', '[', '{') and k in pair:
                k=pair[k]+1
            elif v[k]=='}':
                return max(start,k-1)
            else:
                k+=1
        return n-1

    # A `for (const x of xs)` binding has its own lexical lifetime even when
    # the loop body is not braced. Create a virtual scope covering the header
    # and its statement, otherwise sequential loops falsely redeclare `x`.
    for i,x in enumerate(v):
        if x != 'for' or i+1>=n or v[i+1]!='(' or i+1 not in pair:
            continue
        close=pair[i+1]
        begin=close+1
        if begin>=n:
            continue
        ending=statement_end(begin)
        parent=scope_at[i]
        virtual=len(scopes)
        scopes.append(_Scope(parent,'for'))
        for k in range(i+1,ending+1):
            if scope_at[k]==parent:
                scope_at[k]=virtual
        for opening,sid in open_scope.items():
            if i<opening<=ending and scopes[sid].parent==parent:
                scopes[sid].parent=virtual

    # Expression-bodied arrows have their own lexical scope despite no `{}`.
    # Introduce virtual scopes after parsing block scopes and loop scopes. A
    # nested arrow inherits the outer arrow only across its own expression.
    for arrow_i,param_start,param_indices,stop in expression_arrows:
        if arrow_i + 1 >= stop:
            continue
        parent=scope_at[arrow_i]
        virtual=len(scopes)
        scopes.append(_Scope(parent,'arrow'))
        for k in range(param_start,stop):
            if scope_at[k]==parent:
                scope_at[k]=virtual
        for opening,sid in open_scope.items():
            if arrow_i < opening < stop and scopes[sid].parent==parent:
                scopes[sid].parent=virtual
        for idx in param_indices:
            add_later = params_at.setdefault(('virtual',virtual),[])
            add_later.append(idx)

    def function_scope(sid):
        while scopes[sid].kind not in ('root','function','arrow','method'):
            sid=scopes[sid].parent
        return sid

    issues=[]
    all_bindings=[]

    def add_binding(idx,kind,scope,initialized=False):
        if not _identifier(tokens,idx):
            return
        name=v[idx]
        declaration_indices.add(idx)
        own=scopes[scope].bindings
        if name in own and kind not in ('param',) and own[name].kind in ('const','let','class'):
            issues.append(finding('JS_DUPLICATE_LEXICAL','important',f'Nom lexical redéclaré dans la même portée : {name}',*linecol(source,tokens[idx].pos)))
            return
        b=_Binding(name,kind,idx,initialized)
        own[name]=b
        all_bindings.append((b,scope))

    for opening,indices in params_at.items():
        target = opening[1] if isinstance(opening,tuple) and opening[0]=='virtual' else open_scope.get(opening)
        if target is not None:
            for idx in indices:
                add_binding(idx,'param',target)

    for idx,kind,initialized,from_idx in bindings_to_add:
        add_binding(idx,kind,scope_at[from_idx],initialized)

    for i,x in enumerate(v):
        if x == 'class' and _identifier(tokens,i+1):
            add_binding(i+1,'class',scope_at[i])
        if x not in ('let','const','var') or (i and v[i-1] in ('.','?.')):
            continue
        j=i+1
        sid=function_scope(scope_at[i]) if x=='var' else scope_at[i]
        # Parse multiple declarators, skipping complete initializer expressions.
        # This prevents treating `const a=1,b=2` as a write to an older `b`.
        while j<n:
            if _identifier(tokens,j):
                target=[j];p=j+1
            elif v[j] in ('{','[') and j in pair:
                target=_names_in_pattern(tokens,j,pair)
                p=pair[j]+1
            else:
                break
            initialized=p<n and v[p]=='='
            for idx in target:
                add_binding(idx,x,sid,initialized)
            if initialized:
                p+=1
                while p<n:
                    if v[p] in (',',';',')','of','in'):
                        break
                    if v[p] in ('(', '[', '{') and p in pair:
                        p=pair[p]+1
                    else:
                        p+=1
            if p<n and v[p]==',':
                j=p+1
                continue
            break

    # Examine fully built scopes: outer lexical bindings may appear *after*
    # inner declarations in source order (e.g. because of temporal dead zones).
    # This is an advisory, not an exact reimplementation of ESLint no-shadow.
    for binding,sid in all_bindings:
        ancestor=scopes[sid].parent
        while ancestor is not None:
            if binding.name in scopes[ancestor].bindings:
                issues.append(finding('JS_SHADOW_CANDIDATE','info',
                    f'{binding.name} masque une déclaration dans une portée parente : vérifier intention et lisibilité',
                    *linecol(source,tokens[binding.token_idx].pos),'heuristic'))
                break
            ancestor=scopes[ancestor].parent

    # Assignment patterns write to existing bindings instead of declaring them.
    # `({value} = data)` and `[value] = data` must suppress prefer-const for
    # that `value`. Restrict to unambiguous statement-position patterns, rather
    # than treating object/array *literals* or declarations as assignments.
    assignment_pattern_writes = set()
    for opening in range(n):
        if v[opening] not in ('{', '[') or opening not in pair:
            continue
        close=pair[opening]
        if close+1 >= n or v[close+1] != '=':
            continue
        prev=v[opening-1] if opening else ''
        if prev in ('let','var','const','...'):
            continue
        if v[opening]=='{':
            # An assignment object pattern must be parenthesized as an
            # expression statement, not a block/normal object literal.
            if prev != '(':
                continue
        elif prev not in ('', ';','{','(',')'):
            continue
        for identifier_idx in _names_in_pattern(tokens,opening,pair):
            assignment_pattern_writes.add(identifier_idx)

    # Identify identifier uses; resolve lexical shadowing by walking enclosing scopes.
    resolved=0
    unresolved=0
    # ESLint no-undef uses scope.through. JAICE deliberately reports only
    # syntactically recognizable unresolved identifier references: unlike
    # Espree, our tokenizer has no full expression AST. Keep the uncertainty
    # visible, never block publishing solely on this heuristic.
    global_names={
        'context','console','Math','JSON','Date','Object','Array','String',
        'Number','Boolean','RegExp','Set','Map','WeakMap','WeakSet','Symbol',
        'Promise','Error','TypeError','RangeError','ReferenceError','SyntaxError',
        'URIError','EvalError','AggregateError','ArrayBuffer','SharedArrayBuffer',
        'DataView','Int8Array','Uint8Array','Uint8ClampedArray','Int16Array',
        'Uint16Array','Int32Array','Uint32Array','Float32Array','Float64Array',
        'BigInt64Array','BigUint64Array','Intl','NaN','Infinity','globalThis',
        'parseFloat','parseInt','isFinite','isNaN','BigInt','Reflect','Proxy',
        'decodeURI','encodeURI','decodeURIComponent','encodeURIComponent',
        'undefined','arguments','Atomics','FinalizationRegistry','WeakRef',
        # Names in the JanitorAI sandbox contract must be checked against
        # runtime docs; never presume browser or Node globals are available.
    }
    keywords={
        'if','else','switch','case','default','for','while','do','break','continue','return','throw','try',
        'catch','finally','function','async','await','yield','new','class','extends','super','this',
        'const','let','var','typeof','instanceof','in','of','void','delete','static',
        'true','false','null','undefined','import','export','as','with','debugger',
        'get','set','constructor','target','meta','this','satisfies',
    }
    def exempt_identifier(i):
        x=v[i]
        if x in keywords or x in global_names:
            return True
        prev=v[i-1] if i else ''
        after=v[i+1] if i+1<n else ''
        if prev in ('.','?.','#'):
            return True
        if after==':' and prev!='?':
            return True  # object key / label; computed expression is handled
        if prev in ('break','continue'):
            return True  # statement labels
        if prev=='typeof' or (prev=='(' and i>=2 and v[i-2]=='typeof'):
            return True  # ESLint no-undef default: typeof:false
        if prev in ('get','set') and after=='(':
            return True
        if prev in ('class','extends') and after=='{':
            return True
        # Class fields and method names are identified via class_members().
        if i in classes['member_name_indices']:
            return True
        return False
    for i,t in enumerate(tokens):
        if t.kind!='id' or i in declaration_indices:
            continue
        x=v[i]
        if i>0 and v[i-1] in ('.','?.'):
            continue
        if i+1<n and v[i+1]==':' and (i==0 or v[i-1] not in ('?',)):
            continue  # object key, label, or case key
        if x in keywords:
            continue
        sid=scope_at[i]
        binding=None
        while sid is not None:
            binding=scopes[sid].bindings.get(x)
            if binding:
                break
            sid=scopes[sid].parent
        if binding is None:
            unresolved+=1
            # ESLint no-undef flags free identifiers; JAICE restricts this
            # production diagnostic to *bare writes*, where scope analysis is
            # less ambiguous than reads in incomplete JS syntax. This detects
            # accidental globals without claiming general no-undef parity.
            bare_write=(i+1<n and v[i+1] in WRITE_OPS) or (i>0 and v[i-1] in ('++','--'))
            if bare_write and x not in global_names and not exempt_identifier(i):
                issues.append(finding('JS_IMPLICIT_GLOBAL_WRITE','important',
                    f'Affectation sans déclaration lexicale visible : {x}',
                    *linecol(source,t.pos),'heuristic'))
            elif not bare_write and not exempt_identifier(i):
                issues.append(finding('JS_UNDEFINED_REFERENCE','warning',
                    f'Référence libre non déclarée dans les portées reconnues : {x}',
                    *linecol(source,t.pos),'heuristic',
                    'Vérifier la déclaration ou expliciter un global autorisé par le sandbox.'))
            continue
        resolved+=1
        written=(i in assignment_pattern_writes or (i+1<n and v[i+1] in WRITE_OPS) or (i>0 and v[i-1] in ('++','--')))
        if written:
            binding.writes+=1
            if binding.kind=='const':
                issues.append(finding('JS_CONST_REASSIGN','important',f'Réaffectation directe de const : {x}',*linecol(source,t.pos)))
            if binding.kind=='param':
                issues.append(finding('JS_PARAM_REASSIGN','info',
                    f'Paramètre {x} réaffecté (normalisation éventuelle) : examiner la lisibilité',
                    *linecol(source,t.pos),'structural',
                    'Ne pas réécrire automatiquement : la normalisation locale peut être intentionnelle.'))
        else:
            binding.reads+=1

    for b,sid in all_bindings:
        if b.kind not in ('let','const','var'):
            continue
        if b.name.startswith('_'):
            continue
        if not b.reads:
            issues.append(finding('JS_UNUSED_BINDING','warning',f'Variable locale {b.name} sans référence dans sa portée',*linecol(source,tokens[b.token_idx].pos),'structural'))
        elif b.kind=='let' and b.initialized and not b.writes:
            issues.append(finding('JS_PREFER_CONST','info',f'let {b.name} jamais réaffectée : const envisageable',*linecol(source,tokens[b.token_idx].pos),'structural'))

    bindings_summary=[{'name':b.name,'kind':b.kind,'scope_id':sid,'line':linecol(source,tokens[b.token_idx].pos)[0],
                       'reads':b.reads,'writes':b.writes,'initialized':b.initialized}
                      for b,sid in all_bindings]
    return {'findings':issues,'bindings':bindings_summary,
            'metrics':{'scope_count':len(scopes),'local_bindings':len(all_bindings),
                       'resolved_references':resolved,'unresolved_reference_candidates':unresolved,
                       'analysis_limits':'Lexical conservative: complex patterns and dynamic references may be skipped.'}}
