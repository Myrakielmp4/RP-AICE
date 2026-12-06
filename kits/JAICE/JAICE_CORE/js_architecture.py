"""Small, dependency-free JS function topology and maintainability measurements.

No eval or code execution. Named declarations and assigned block-body arrows are
recognized. Dynamic dispatch, prototype methods and computed calls are explicitly
out of scope; therefore unused/recursive reports are *candidates*, not facts.
"""
from .js_scope import _pairs
from .js_class import class_members
from .common import finding, linecol

BRANCH = {'if', 'for', 'while', 'catch', 'case', '&&', '||', '??', '?'}


def architecture_js(source, tokens):
    v = [t.value for t in tokens]
    n = len(v)
    pair = _pairs(tokens)
    nodes = []
    def_pos = set()

    def insert(name, definition, opening, kind):
        if opening not in pair or v[opening] != '{':
            return
        closing = pair[opening]
        def_pos.add(definition)
        nodes.append({'name':name, 'kind':kind, 'definition':definition,
                      'opening':opening, 'closing':closing})

    for i, x in enumerate(v):
        if x == 'function':
            j=i+1
            if j<n and v[j]=='*':j+=1
            if j>=n or tokens[j].kind!='id':continue
            name=v[j]
            k=j+1
            if k<n and v[k]=='(' and k in pair:
                following=pair[k]+1
                if following<n and v[following]=='{':
                    insert(name,j,following,'function')
        if x == '=>' and i+1<n and v[i+1]=='{':
            # const fn = (args) => {...} or const fn = x => {...}
            j=i-1
            if j>=0 and v[j]==')' and j in pair:
                j=pair[j]-1
            elif j>=0 and tokens[j].kind=='id':
                j-=1
            if j>=2 and v[j]=='=' and tokens[j-1].kind=='id' and v[j-2] in ('const','let','var'):
                insert(v[j-1],j-1,i+1,'arrow')

    # Class methods are functions for maintainability even when their calls are
    # dispatched dynamically. They are NOT orphan candidates by default.
    class_info = class_members(tokens, pair)
    for method in class_info['methods']:
        insert(method['class_name'] + '.' + method['name'],
               method['name_idx'],method['body_open'],'method')

    by_name = {}
    for node in nodes:
        by_name.setdefault(node['name'], []).append(node)
    unique = {name:items[0] for name,items in by_name.items() if len(items)==1}

    def current_node(i):
        smallest = None
        for node in nodes:
            if node['opening'] < i < node['closing']:
                if smallest is None or node['opening'] > smallest['opening']:
                    smallest=node
        return smallest

    edges=set()
    externally_used=set()
    referenced_by=set()
    for i, x in enumerate(v):
        if x not in unique or i in def_pos or tokens[i].kind!='id':
            continue
        if i and v[i-1] in ('.','?.'):
            continue
        if i+1<n and v[i+1]==':':
            continue
        # Object/class concise method declaration (`{f() {...}}`) isn't a call.
        if i+1<n and v[i+1]=='(' and i+1 in pair:
            after=pair[i+1]+1
            if after<n and v[after]=='{' and i>0 and v[i-1] in ('{',',','}',';','static','async'):
                continue
        caller=current_node(i)
        if caller is None:
            externally_used.add(x)
        else:
            referenced_by.add((caller['name'],x))
        if i+1<n and v[i+1]=='(':
            edges.add((caller['name'] if caller else '<top-level>',x))

    # Resolve only explicit `this.method()` and `ClassName.method()` calls
    # inside a method of the same class. Dynamic calls (`this[key]()`),
    # inheritance and monkey-patching remain deliberately out of scope.
    for i,x in enumerate(v):
        if i+3 >= n or v[i+1] not in ('.','?.') or v[i+3] != '(':
            continue
        caller=current_node(i)
        if not caller or caller['kind'] != 'method':
            continue
        class_name=caller['name'].split('.',1)[0]
        if x not in ('this',class_name) or tokens[i+2].kind!='id':
            continue
        callee=class_name + '.' + v[i+2]
        if callee in unique:
            edges.add((caller['name'],callee))
            referenced_by.add((caller['name'],callee))

    # Reachability includes direct calls and references passed as callbacks.
    # A helper only referenced by another orphan helper is itself an orphan
    # candidate. No deletion should follow without a human review.
    names=set(unique)
    reference_graph={name:set() for name in names}
    for caller,callee in referenced_by:
        if caller in names and callee in names:
            reference_graph[caller].add(callee)
    roots=set(externally_used)&names
    reachable=set(roots)
    frontier=list(roots)
    while frontier:
        cur=frontier.pop()
        for nxt in reference_graph[cur] - reachable:
            reachable.add(nxt)
            frontier.append(nxt)
    method_names={node['name'] for node in nodes if node['kind']=='method'}
    unreachable_candidates=sorted(names - reachable - method_names)
    fan_in={name:set() for name in names}
    fan_out={name:set() for name in names}
    for caller,callee in edges:
        if callee in fan_in:fan_in[callee].add(caller)
        if caller in fan_out:fan_out[caller].add(callee)

    function_rows=[]
    for node in nodes:
        opening=node['opening'];closing=node['closing']
        count=1
        depth=0
        maximum=0
        # A function has its own cyclomatic paths. Branches inside nested
        # declarations/arrow bodies must not inflate its parent's estimate.
        nested_intervals=sorted((child['opening'],child['closing']) for child in nodes
                                if child is not node and opening < child['opening']
                                and child['closing'] < closing)
        k=opening+1
        while k<closing:
            containing=next((end for start,end in nested_intervals if start==k),None)
            if containing is not None:
                k=containing+1
                continue
            if v[k]=='{':depth+=1;maximum=max(depth,maximum)
            elif v[k]=='}':depth=max(0,depth-1)
            elif v[k] in BRANCH:count+=1
            k+=1
        begin=tokens[node['definition']].pos
        end=tokens[closing].pos+1
        line=linecol(source,begin)[0]
        end_line=linecol(source,end)[0]
        function_rows.append({'name':node['name'],'kind':node['kind'],'line':line,
                              'end_line':end_line,'lines':end_line-line+1,
                              'body_open_token':opening,'body_close_token':closing,
                              'cyclomatic_estimate':count,'max_nesting':maximum,
                              'calls':[b for a,b in sorted(edges) if a==node['name']],
                              'fan_in':len(fan_in.get(node['name'],())),
                              'fan_out':len(fan_out.get(node['name'],()))})

    adjacency={name:set() for name in unique}
    for caller,callee in edges:
        if caller in adjacency:
            adjacency[caller].add(callee)
    # Tarjan's SCC; detection is structural, but resolution of dynamic calls is incomplete.
    index=0;stack=[];indices={};low={};on=set();groups=[]
    def visit(name):
        nonlocal index
        indices[name]=low[name]=index;index+=1;stack.append(name);on.add(name)
        for neighbor in sorted(adjacency.get(name,())):
            if neighbor not in indices:
                visit(neighbor);low[name]=min(low[name],low[neighbor])
            elif neighbor in on:
                low[name]=min(low[name],indices[neighbor])
        if low[name]==indices[name]:
            members=[]
            while True:
                item=stack.pop();on.remove(item);members.append(item)
                if item==name:break
            if len(members)>1 or (len(members)==1 and name in adjacency[name]):
                groups.append(sorted(members))
    for name in unique:
        if name not in indices:visit(name)

    used=set(externally_used)
    for _,callee in edges:used.add(callee)
    unused=sorted(name for name in unique if name not in used and name not in method_names)
    hotspots=[{'name':f['name'],'line':f['line'],'lines':f['lines'],
               'cyclomatic_estimate':f['cyclomatic_estimate'],'max_nesting':f['max_nesting']}
              for f in function_rows if f['lines']>80 or f['cyclomatic_estimate']>15 or f['max_nesting']>6]

    # Keep expensive call graph output capped for ordinary tool responses.
    return {
        'functions':function_rows,
        'call_edges':[{'caller':a,'callee':b} for a,b in sorted(edges)],
        'recursive_groups':sorted(groups),
        'unused_named_functions':unused,
        'unreachable_function_candidates':unreachable_candidates,
        'entry_points':sorted(roots),
        'hotspots':hotspots,
        'metrics':{'functions':len(nodes),'class_methods':sum(node['kind']=='method' for node in nodes),
                   'call_edges':len(edges),'hotspots':len(hotspots),
                   'max_function_lines':max((f['lines'] for f in function_rows),default=0),
                   'max_cyclomatic_estimate':max((f['cyclomatic_estimate'] for f in function_rows),default=0),
                   'unreachable_function_candidates':len(unreachable_candidates),
                   'max_fan_in':max((len(x) for x in fan_in.values()), default=0),
                   'max_fan_out':max((len(x) for x in fan_out.values()), default=0)},
        'limitations':[
            'Analyse conservatrice des fonctions nommées et des flèches affectées avec corps {...}',
            'Appels dynamiques, méthodes calculées, alias, héritage et modules externes non résolus',
            'Complexité cyclomatique estimée sur les jetons, pas un graphe de contrôle complet',
            'Fonctions apparemment inutilisées ou inaccessibles à confirmer humainement avant suppression',
        ],
    }


def architecture_findings(source,tokens,architecture):
    issues=[]
    for item in architecture['hotspots']:
        name=item['name']
        if item['cyclomatic_estimate']>15:
            issues.append(finding('JS_COMPLEXITY','warning',
                f'{name} : complexité estimée {item["cyclomatic_estimate"]}, examiner les branches',item['line'],1,'heuristic'))
        if item['lines']>80:
            issues.append(finding('JS_LONG_FUNCTION','warning',
                f'{name} : {item["lines"]} lignes, envisager la séparation des responsabilités',item['line'],1,'heuristic'))
        if item['max_nesting']>6:
            issues.append(finding('JS_DEEP_NESTING','warning',
                f'{name} : profondeur de blocs {item["max_nesting"]}',item['line'],1,'heuristic'))
    return issues
