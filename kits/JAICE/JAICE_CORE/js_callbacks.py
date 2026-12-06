"""ESLint-inspired callback and catch checks, limited to demonstrable syntax.

References: ESLint 10.15 lib/rules/array-callback-return.js and
no-useless-catch.js, including their positive/negative tests.  This is an
original, conservative analyzer; it is NOT the upstream implementation.
"""
from .common import finding, linecol
from .js_scope import _pairs
from .js_control_flow import _Completion

ARRAY_RETURNS = frozenset({'map','filter','flatMap','some','every',
                           'find','findIndex','findLast','findLastIndex',
                           'reduce','reduceRight','sort','toSorted'})


def callback_findings(source, tokens):
    v = [t.value for t in tokens]
    n = len(tokens)
    pairs = _pairs(tokens)
    issues = []
    completion = _Completion(source, tokens)

    def add(rule, message, at):
        issues.append(finding(rule, 'warning', message,
                              *linecol(source, tokens[at].pos), 'structural'))

    # Detect the minimum unambiguous no-useless-catch form. ESLint also
    # inspects catches with additional statements; those cases are outside
    # JAICE's exact-match subset and must not be guessed.
    for i, x in enumerate(v):
        if x != 'catch' or i + 2 >= n or v[i+1] != '(' or i+1 not in pairs:
            continue
        paren_end = pairs[i+1]
        if paren_end != i+3 or tokens[i+2].kind != 'id':
            continue
        if paren_end+1 >= n or v[paren_end+1] != '{':
            continue
        begin = paren_end+1
        if begin not in pairs:
            continue
        ending = pairs[begin]
        contents = v[begin+1:ending]
        if contents in (['throw',v[i+2],';'], ['throw',v[i+2]]):
            add('JS_USELESS_CATCH',
                'catch qui relance uniquement la même exception : bloc potentiellement superflu',i)

    for i, x in enumerate(v):
        if x not in ARRAY_RETURNS or i == 0 or v[i-1] not in ('.','?.'):
            continue
        # Only a direct inline first-argument function/arrow passed to a named
        # instance method. ESLint covers additional conditional/IIFE callbacks.
        opening = i+1
        if opening >= n or v[opening] != '(' or opening not in pairs:
            continue
        close = pairs[opening]
        start = opening+1
        if start >= close:
            continue
        # ESLint excludes async callbacks in these methods (they return a
        # Promise and an additional rule covers that mistake).
        if v[start] == 'async':
            continue
        body = None
        if v[start] == 'function':
            j = start+1
            if j < close and v[j] == '*':
                continue
            if j < close and tokens[j].kind == 'id':
                j += 1
            if j < close and v[j] == '(' and j in pairs:
                j = pairs[j]+1
                if j < close and v[j] == '{':
                    body = j
        else:
            # Locate the direct arrow after simple or destructured parameters.
            # Reject anything more complex rather than mistake an inner arrow
            # or another argument for the callback.
            j = start
            if v[j] == '(' and j in pairs:
                j = pairs[j]+1
            elif tokens[j].kind == 'id':
                j += 1
            else:
                continue
            if j+1 < close and v[j] == '=>' and v[j+1] == '{':
                body = j+1
            # `x => expression` implicitly returns; it is never a violation.
        if body is None or body not in pairs or pairs[body] >= close:
            continue
        end = pairs[body]
        # Nested function returns belong to nested functions, not this callback.
        # E.g. map(x => { function helper() {return x;} helper(); })
        nested = []
        for k in range(body+1, end):
            if v[k] == 'function':
                m = k+1
                if m < end and v[m] == '*':m += 1
                if m < end and tokens[m].kind == 'id':m += 1
                if m < end and v[m] == '(' and m in pairs:
                    m = pairs[m]+1
                    if m < end and v[m] == '{' and m in pairs:
                        nested.append((m,pairs[m]))
            elif v[k] == '=>' and k+1 < end and v[k+1] == '{' and k+1 in pairs:
                nested.append((k+1,pairs[k+1]))
        def in_nested(k):
            return any(a < k < b for a,b in nested)
        returns = [k for k in range(body+1,end) if v[k] == 'return' and not in_nested(k)]
        empty_return = False
        for k in returns:
            if k+1 >= end or v[k+1] in (';', '}'):
                empty_return = True
                break
            between = source[tokens[k].pos+len('return'):tokens[k+1].pos]
            if '\n' in between or '\r' in between:
                empty_return = True
                break
        # Completion from JAICE's structured analyzer is conservative for
        # unknown constructs. A missing return in an incomplete branch is a
        # candidate for review; don't rewrite its logic automatically.
        may_complete = completion._block(body+1,end)
        if empty_return or may_complete:
            reason = 'return sans valeur' if empty_return else 'chemin sans valeur retournée'
            add('JS_ARRAY_CALLBACK_RETURN',
                f'Callback de {x} : {reason} ; vérifier le résultat attendu', i)
    return issues
