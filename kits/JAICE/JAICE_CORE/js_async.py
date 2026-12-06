"""JAICE-specific checks for ES6+ asynchronous control flow.

These are deliberately narrow signatures, not a complete Promise/type analyzer.
The checks operate on JAICE's inert-string/comment-aware token stream, without
any npm dependency. Diagnostic findings are advisory; no automatic rewrites.
"""
from .common import finding, linecol

PREDICATES = frozenset({'filter', 'some', 'every', 'find', 'findIndex'})


def _direct_async_callback(values, token_index):
    """Recognize `async x =>`, `async (...) =>`, `async function`.

    Do not confuse a callback variable *named* async with a function declared
    async. Unexpected expression shapes are left unclassified.
    """
    j = token_index
    if j >= len(values) or values[j] != 'async' or j + 1 >= len(values):
        return False
    if values[j + 1] == 'function':
        return True
    if values[j + 1] == '(':
        depth = 1
        k = j + 2
        while k < len(values) and depth:
            if values[k] == '(': depth += 1
            elif values[k] == ')': depth -= 1
            k += 1
        return depth == 0 and k < len(values) and values[k] == '=>'
    return j + 2 < len(values) and values[j + 2] == '=>'



def _promise_is_possibly_shadowed(values):
    """Conservative reference guard, not a full lexical resolver.

    Avoid false claims about a user-defined constructor named Promise. This
    deliberately sacrifices some detections across unrelated scopes until
    JAICE has a complete lexical reference resolver.
    """
    n = len(values)
    for j, x in enumerate(values):
        if x in ('let', 'const', 'var', 'class', 'function') and j+1 < n and values[j+1] == 'Promise':
            return True
        if x == 'function':
            k = j+1
            if k<n and values[k]=='*':k+=1
            if k<n and values[k]!='(':k+=1  # optional function name
            if k<n and values[k]=='(':
                depth=1;k+=1
                while k<n and depth:
                    if values[k]=='(':depth+=1
                    elif values[k]==')':depth-=1
                    if depth==1 and values[k]=='Promise' and values[k-1] in ('(',','):
                        return True
                    k+=1
    return False


def _first_argument_async(values, opening):
    """Accept parenthesized async callback expressions without parsing types."""
    j=opening+1
    while j<len(values) and values[j]=='(':
        j+=1
    return _direct_async_callback(values,j)

def async_flow_js(source, tokens):
    values = [t.value for t in tokens]
    issues = []
    promise_is_shadowed = _promise_is_possibly_shadowed(values)
    for i, token in enumerate(tokens):
        if (token.value in PREDICATES | {'forEach'}
            and i > 0 and values[i - 1] in ('.', '?.')
            and i + 2 < len(tokens) and values[i + 1] == '('
            and _first_argument_async(values, i + 1)):
            if token.value == 'forEach':
                rule = 'JS_ASYNC_FOREACH'
                message = 'forEach ne patiente pas les callbacks async ; utiliser for...of/await ou Promise.all avec map si pertinent'
            else:
                rule = 'JS_ASYNC_PREDICATE'
                message = token.value + ' reçoit une fonction async : une Promise est truthy, pas un résultat booléen attendu'
            issues.append(finding(rule, 'important', message, *linecol(source, token.pos), 'structural'))
        if (token.value == 'new' and i + 3 < len(tokens)
            and values[i + 1] == 'Promise' and values[i + 2] == '('
            and not promise_is_shadowed and _first_argument_async(values, i + 2)):
            issues.append(finding('JS_ASYNC_PROMISE_EXECUTOR', 'important',
                'L’exécuteur de new Promise ne doit pas être async : ses rejets peuvent échapper à la Promise créée',
                *linecol(source, token.pos), 'structural'))
    return issues
