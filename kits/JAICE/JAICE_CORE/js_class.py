"""Conservative class member discovery shared by JAICE lint and architecture.

Not a complete ECMAScript parser. Recognizes simple named methods and field
initializers; skips computed names and ambiguous decorators rather than guessing.
No third-party dependencies.
"""


def class_members(tokens, pairs):
    v = [t.value for t in tokens]
    n = len(tokens)
    classes = []
    methods = []
    fields = []
    ignored_names = set()
    keywords = {'static', 'async', 'get', 'set', '*'}

    for i, token in enumerate(v):
        if token != 'class' or (i and v[i - 1] in ('.', '?.')):
            continue
        name = v[i + 1] if i + 1 < n and tokens[i + 1].kind == 'id' and v[i + 1] != 'extends' else '<anonymous>'
        j = i + (2 if name != '<anonymous>' else 1)
        while j < n and v[j] != '{':
            if v[j] in ('(', '[') and j in pairs:
                j = pairs[j] + 1
            else:
                j += 1
        if j >= n or j not in pairs:
            continue
        opening, closing = j, pairs[j]
        classes.append({'name': name, 'opening': opening, 'closing': closing})
        k = opening + 1
        while k < closing:
            if v[k] == ';':
                k += 1
                continue
            if v[k] == 'static' and k + 1 < closing and v[k + 1] == '{' and k + 1 in pairs:
                k = pairs[k + 1] + 1
                continue
            start = k
            while k < closing and v[k] in keywords and not (k + 1 < closing and v[k + 1] == '('):
                k += 1
            if k < closing and v[k] == '#':
                k += 1
            if k >= closing:
                break
            if v[k] == '[' and k in pairs:
                # Computed class member: skip name, but preserve the value expression.
                k = pairs[k] + 1
                continue
            if tokens[k].kind not in ('id', 'string', 'number'):
                k = start + 1
                continue
            name_idx = k
            member_name = v[k].strip("\"'")
            ignored_names.add(k)
            k += 1
            if k < closing and v[k] == '(' and k in pairs:
                param_close = pairs[k]
                body_idx = param_close + 1
                if body_idx < closing and v[body_idx] == '{' and body_idx in pairs:
                    methods.append({'class_name': name, 'name': member_name,
                                    'name_idx': name_idx, 'params_open': k,
                                    'params_close': param_close, 'body_open': body_idx,
                                    'body_close': pairs[body_idx]})
                    k = pairs[body_idx] + 1
                    continue
            if k < closing and v[k] in ('=', ';', '}'):
                fields.append({'class_name': name, 'name': member_name, 'name_idx': name_idx})
                if v[k] == '=':
                    k += 1
                    while k < closing and v[k] != ';':
                        if v[k] in ('(', '{', '[') and k in pairs:
                            k = pairs[k] + 1
                        else:
                            k += 1
                if k < closing and v[k] == ';':
                    k += 1
                continue
            k = max(k, start + 1)
    return {'classes': classes, 'methods': methods,
            'fields': fields, 'member_name_indices': ignored_names}
