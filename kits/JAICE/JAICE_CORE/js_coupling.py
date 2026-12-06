"""Original JAICE cross-script coupling analyzer for JanitorAI context.

Unlike normal ES modules, standalone JanitorAI scripts share the *runtime context*
indirectly. Static reads/writes to `context.character.scenario/personality`
therefore act as coupling edges even when there are no imports. Findings are
advisory: cooperative memory engines routinely share the scenario field.
"""
import re
from pathlib import PurePosixPath
from .js import ASSIGN, aliases_for, context_path, tokenize

MAX_SCRIPTS = 48
MAX_BYTES = 400_000



_CAPSULE_CALLS = {'jaiceSafeCapsule': 'write', 'jaiceClearCapsule': 'clear'}
_CAPSULE_LABEL = re.compile(r'[A-Z][A-Z0-9_]{0,63}\Z')


def _capsule_labels(tokens):
    """Find literal/constant capsule ownership; unknown dynamic labels stay unknown.

    This is advisory lexical evidence only. Tokenization excludes comments and
    quoted strings from executable identifier matches.
    """
    values = [token.value for token in tokens]
    constants = {}
    ambiguous = set()
    declaration_positions = set()
    for i, word in enumerate(values):
        if word != 'const':
            continue
        # A single `const` statement can define several immutable labels:
        # `const STATE='...', REPLY='...'` (as in the native population script).
        j = i+1
        while j+2 < len(tokens):
            if (tokens[j].kind != 'id' or values[j+1] != '=' or
                    tokens[j+2].kind != 'string'):
                break
            name = values[j]
            declaration_positions.add(j)
            if name in constants:
                ambiguous.add(name)
            constants[name] = values[j+2]
            j += 3
            if j >= len(tokens) or values[j] != ',':
                break
            j += 1
    for i in range(len(tokens) - 1):
        if values[i] in ('let', 'var') and tokens[i+1].kind == 'id':
            ambiguous.add(values[i+1])
        if values[i] in constants and values[i+1] in ('=', '+=', '-=', '++', '--'):
            if i not in declaration_positions:
                ambiguous.add(values[i])
    for name in ambiguous:
        constants.pop(name, None)

    def literal(value):
        if (not value or value[0] not in ("'", '"') or value[-1] != value[0]):
            return None
        candidate = value[1:-1]
        return candidate if _CAPSULE_LABEL.fullmatch(candidate) else None

    owned, cleared, unknown = set(), set(), 0
    for i, token in enumerate(tokens):
        kind = _CAPSULE_CALLS.get(token.value)
        if (kind is None or i + 1 >= len(tokens) or values[i+1] != '(' or
                i and values[i-1] in ('.', '?.', 'function')):
            continue
        depth, commas, second = 1, 0, []
        j = i+2
        while j < len(tokens) and depth > 0:
            word = values[j]
            if word == '(':
                depth += 1
            elif word == ')':
                depth -= 1
                if depth == 0:
                    break
            if depth == 1 and word == ',':
                commas += 1
                if commas == 2:
                    break
            elif commas == 1:
                second.append(tokens[j])
            j += 1
        label = None
        if commas >= 1 and len(second) == 1:
            arg = second[0]
            if arg.kind == 'string':
                label = literal(arg.value)
            elif arg.kind == 'id' and arg.value in constants:
                label = literal(constants[arg.value])
        if label is None:
            unknown += 1
        elif kind == 'write':
            owned.add(label)
        else:
            cleared.add(label)
    return sorted(owned), sorted(cleared), unknown


def analyze_context_coupling(scripts):
    if not isinstance(scripts, dict) or len(scripts)>MAX_SCRIPTS:
        raise ValueError('Attendu : dictionnaire contenant au maximum 48 scripts JavaScript')
    records=[]
    for path, source in sorted(scripts.items()):
        if (not isinstance(path,str) or not path or PurePosixPath(path).suffix.lower() not in ('.js','.cjs','.mjs')
                or not isinstance(source,str) or len(source.encode('utf-8'))>MAX_BYTES):
            raise ValueError('Script JS invalide, chemin ou taille non conforme (400 000 octets maximum)')
        tokens,_ = tokenize(source)
        v=[t.value for t in tokens]
        aliases=aliases_for(tokens)
        reads=set();writes=set();uncertain=[]
        for i,t in enumerate(tokens):
            if t.value!='context' and t.value not in aliases:
                continue
            if i and v[i-1] in ('.','?.','const','let','var','function','class'):
                continue
            path_ref,end,dynamic=context_path(tokens,i,aliases)
            if not path_ref or end<=i+1:
                continue
            if not path_ref.startswith(('context.character','context.chat')):
                continue
            # Ignore bare branch references such as `const char=context.character`;
            # the interesting coupling is the concrete field reached later.
            field='.'.join(path_ref.split('.')[:3])
            if dynamic:
                uncertain.append({'line':source.count('\n',0,t.pos)+1,'access':path_ref,
                                  'reason':'computed_property'})
                continue
            if field in ('context.character','context.chat'):
                continue
            operator=v[end] if end<len(v) else ''
            assignment=operator in ASSIGN or (i>0 and v[i-1] in ('++','--'))
            if assignment:
                writes.add(field)
                if operator != '=':
                    reads.add(field)
            else:
                reads.add(field)
        # Object/Reflect assignments can mutate context through APIs that
        # direct assignment detection does not cover. The normal linter handles
        # dangerous writes; this report is only a coupling signal.
        for match in re.finditer(r'\b(?:Object\s*\.\s*(?:assign|defineProperty|defineProperties)|Reflect\s*\.\s*(?:set|deleteProperty))\s*\(',source):
            uncertain.append({'line':source.count('\n',0,match.start())+1,
                              'access':'indirect mutation call','reason':'indirect_api'})
        capsule_writes, capsule_clears, capsule_unknown = _capsule_labels(tokens)
        capsules=sorted(set(re.findall(r'\bownCapsule\s*=\s*[\'\"](ure_[a-z0-9_]+_v\d+)[\'\"]',source)))
        records.append({'path':path,'reads':sorted(reads),'writes':sorted(writes),
                        'dynamic_or_indirect':uncertain[:25],
                        'dynamic_or_indirect_total':len(uncertain),
                        'owned_capsule_indicators':capsules,
                        'owned_capsule_labels':capsule_writes,
                        'cleared_capsule_labels':capsule_clears,
                        'unresolved_capsule_calls':capsule_unknown})
    writers={};readers={}
    for record in records:
        for field in record['writes']:
            writers.setdefault(field,[]).append(record['path'])
        for field in record['reads']:
            readers.setdefault(field,[]).append(record['path'])
    shared=[{'field':field,'writers':paths,'classification':'review',
             'note':'Plusieurs scripts écrivent ce champ. Vérifier les marqueurs, la conservation du texte initial et l’ordre d’exécution ; une coordination peut être volontaire.'}
            for field,paths in sorted(writers.items()) if len(paths)>1]
    capsule_writers, capsule_clearers = {}, {}
    for row in records:
        for label in row['owned_capsule_labels']:
            capsule_writers.setdefault(label, []).append(row['path'])
        for label in row['cleared_capsule_labels']:
            capsule_clearers.setdefault(label, []).append(row['path'])
    capsule_collisions=[]
    for label in sorted(set(capsule_writers) | set(capsule_clearers)):
        owners = capsule_writers.get(label, [])
        cleaners = capsule_clearers.get(label, [])
        if len(owners) > 1 or (owners and any(path not in owners for path in cleaners)):
            capsule_collisions.append({
                'label': label, 'writers': owners, 'clearers': cleaners,
                'classification': 'review',
                'note': 'Possible cross-script capsule collision or cleanup; review ownership and execution order.'})
    dependencies=[]
    for field,from_paths in sorted(writers.items()):
        for writer in from_paths:
            for reader in readers.get(field,[]):
                if writer != reader:
                    dependencies.append({'field':field,'writer':writer,'reader':reader,
                                         'classification':'potential_runtime_dependency'})
    return {
        'scripts':records,'shared_writes':shared,'dependencies':dependencies,
        'capsule_collisions':capsule_collisions,
        'summary':{'script_count':len(records),'shared_write_fields':len(shared),
                   'dependency_edges':len(dependencies),
                   'dynamic_or_indirect_accesses':sum(r['dynamic_or_indirect_total'] for r in records),
                   'capsule_collision_count':len(capsule_collisions),
                   'unresolved_capsule_calls':sum(r['unresolved_capsule_calls'] for r in records)},
        'limitations':['Les labels dynamiques ou ambigus ne prouvent aucun propriétaire de capsule',
                       'Une collision de capsule impose une revue, sans prouver un bug ni le fonctionnement JanitorAI',
                       'Analyse lexicale conservatrice, pas d’interprétation des branches ou des valeurs dynamiques',
                       'Les alias de contexte ne sont reconnus que pour des déclarations statiques simples',
                       'Une lecture/écriture statique peut se trouver dans une branche jamais exécutée',
                       'Partage du champ Scenario fréquent et intentionnel dans les moteurs de mémoire ; aucun verdict bloquant',
                       'Aucune hypothèse sur la persistance réelle ou l’ordre de JanitorAI'],
    }
