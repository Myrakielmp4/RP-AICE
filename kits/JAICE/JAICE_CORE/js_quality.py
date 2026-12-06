"""Original JAICE code-quality measurements inspired by ESLint style rules.

Purposefully advisory. Quality principles (immutability, early returns, concise
functions) are context-sensitive and must not be silently auto-applied to
JanitorAI scripts that mutate the two explicitly writable context fields.
"""
from .common import finding, linecol
from .js_scope import _pairs

CONDITION_HEADS = {'if', 'for', 'while', 'switch', 'catch', 'with'}
DIRECT_HEADS = {'else', 'do', 'try', 'finally'}
MAX_CONTROL_DEPTH = 4


def quality_js(source, tokens, arch, scope):
    """Report proven braced-control nesting per recognized function or method.

    Unlike brace-depth counting, object literals/blocks do not increase the
    depth. Inner function bodies are measured independently. Unbraced nesting
    and dynamic dispatch are outside this conservative heuristic.
    """
    v = [t.value for t in tokens]
    pair = _pairs(tokens)
    functions = arch['functions']
    intervals = {i: [] for i in range(len(functions))}
    for i,x in enumerate(v):
        if x != '{' or i not in pair or i == 0:
            continue
        prev=v[i-1]
        control = prev in DIRECT_HEADS
        if prev == ')' and (i-1) in pair:
            lp=pair[i-1]
            control = lp > 0 and v[lp-1] in CONDITION_HEADS
        if not control:
            continue
        closing=pair[i]
        enclosing=[(f['body_close_token']-f['body_open_token'],j)
                   for j,f in enumerate(functions)
                   if f['body_open_token'] < i and closing < f['body_close_token']]
        if enclosing:
            j=min(enclosing)[1]
            intervals[j].append((i, closing))
    findings=[]
    by_function=[]
    max_depth=0
    for j,f in enumerate(functions):
        blocks=sorted(intervals[j])
        stack=[];depth=0;at=None
        for opening,closing in blocks:
            while stack and stack[-1] < opening:
                stack.pop()
            stack.append(closing)
            if len(stack)>depth:
                depth=len(stack);at=opening
        max_depth=max(max_depth,depth)
        by_function.append({'name':f['name'],'line':f['line'],
                            'control_nesting':depth})
        if depth > MAX_CONTROL_DEPTH and at is not None:
            findings.append(finding('JS_CONTROL_NESTING','warning',
                f'{f["name"]} : {depth} niveaux de contrôle imbriqués (seuil {MAX_CONTROL_DEPTH}); envisager des retours anticipés',
                *linecol(source,tokens[at].pos),'structural',
                'Revoir les conditions et les invariants avant toute extraction ou retour anticipé.'))
    param_reassignments=sum(x['rule']=='JS_PARAM_REASSIGN' for x in scope['findings'])
    return {'findings':findings,'functions':by_function,
            'metrics':{'functions_measured':len(functions),
                       'max_control_nesting':max_depth,
                       'deeply_nested_functions':sum(f['control_nesting']>MAX_CONTROL_DEPTH for f in by_function),
                       'parameter_reassignments':param_reassignments,
                       'var_declarations':sum(x=='var' for x in v),
                       'loose_equality_operators':sum(x in ('==','!=') for x in v)},
            'limitations':[
                'Contrôle uniquement les blocs de contrôle {...} reconnus ; les conditions sans accolades demandent une revue manuelle.',
                'Nesting et réaffectations de paramètres sont des signaux de revue, jamais des corrections sûres automatiques.',
                'Une mutation de context.character.scenario/personality peut être nécessaire au contrat JanitorAI.',
            ]}
