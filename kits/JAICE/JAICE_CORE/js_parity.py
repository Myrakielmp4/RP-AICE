"""Inspect JAICE against an explicit *expected outcome* corpus.

An oracle case is an assertion authored independently from JAICE. The bundled
ones were written after inspecting ESLint 10.15.0 rule tests, NOT copied from
ESLint, and are not actual executions of ESLint. This tool must never claim
full ESLint parity or a score equivalent to Desloppify.
"""
from pathlib import Path
import json
from .js import audit_js

# JAICE diagnostics implement only subsets of these ESLint rule contracts.
RULE_MAP = {
    'no-unused-vars': ('JS_UNUSED_BINDING', 'partial-variable-bindings'),
    'no-shadow': ('JS_SHADOW_CANDIDATE', 'partial-advisory'),
    'no-undef': (('JS_IMPLICIT_GLOBAL_WRITE','JS_UNDEFINED_REFERENCE'), 'partial-conservative-reads-and-writes'),
    'no-unreachable': ('JS_UNREACHABLE', 'partial-control-flow'),
    'no-async-promise-executor': ('JS_ASYNC_PROMISE_EXECUTOR', 'partial'),
    'no-self-assign': ('JS_SELF_ASSIGN', 'partial-direct-assignments'),
    'no-const-assign': ('JS_CONST_REASSIGN', 'partial-direct-reassignments'),
    'prefer-const': ('JS_PREFER_CONST', 'partial-simple-declarators'),
    'no-param-reassign': ('JS_PARAM_REASSIGN', 'partial-direct-assignment-default-props-false'),
    'max-depth': ('JS_CONTROL_NESTING', 'partial-braced-controls-default-max-4'),
    'eqeqeq': ('JS_LOOSE_EQUALITY', 'partial-always-operator-only'),
    'no-var': ('JS_VAR', 'partial-declaration-token'),
    'array-callback-return': ('JS_ARRAY_CALLBACK_RETURN', 'partial-direct-block-callbacks'),
    'no-useless-catch': ('JS_USELESS_CATCH', 'partial-rethrow-only'),
}
MAX_CASES = 300
MAX_CORPUS_BYTES = 2_000_000
MAX_SOURCE_BYTES = 400000


def bundled_oracle():
    path = Path(__file__).resolve().parent.parent / 'references' / 'ESLINT_BEHAVIOR_ORACLE.json'
    return json.loads(path.read_text(encoding='utf-8'))


def compare_oracle(corpus):
    if not isinstance(corpus,dict) or corpus.get('schema_version') != 1:
        raise ValueError('Oracle : objet schema_version=1 requis')
    if len(json.dumps(corpus,ensure_ascii=False).encode('utf-8')) > MAX_CORPUS_BYTES:
        raise ValueError('Oracle : 2 Mo maximum au total')
    cases=corpus.get('cases')
    if not isinstance(cases,list) or not (1 <= len(cases) <= MAX_CASES):
        raise ValueError('Oracle : 1 à 300 cas requis')
    ids=set(); groups={}; mismatches=[]; assertions=0;matched=0
    for case in cases:
        if not isinstance(case,dict):
            raise ValueError('Oracle : cas objet requis')
        cid=case.get('id');source=case.get('source');expected=case.get('expect')
        if not isinstance(cid,str) or not cid or len(cid)>120 or cid in ids:
            raise ValueError('Oracle : id unique non vide (120 caractères maximum)')
        ids.add(cid)
        if not isinstance(source,str) or len(source.encode('utf-8'))>MAX_SOURCE_BYTES:
            raise ValueError('Oracle : source JS trop longue ou invalide pour '+cid)
        if not isinstance(expected,dict) or not expected:
            raise ValueError('Oracle : expect doit être un objet non vide pour '+cid)
        for rule,truth in expected.items():
            if rule not in RULE_MAP:
                raise ValueError('Oracle : règle non prise en charge : '+str(rule))
            if type(truth) is not bool:
                raise ValueError('Oracle : attente booléenne requise pour '+str(rule))
        actual_rules={f['rule'] for f in audit_js(source)['findings']}
        for rule,truth in expected.items():
            code,coverage=RULE_MAP[rule]
            outcome=bool(set(code if isinstance(code,tuple) else (code,)) & actual_rules)
            group=groups.setdefault(rule,{'jaice_code':code,'coverage':coverage,
                                          'assertions':0,'matched':0,'false_positives':0,'false_negatives':0})
            assertions+=1
            group['assertions']+=1
            if outcome == truth:
                matched+=1
                group['matched']+=1
            else:
                kind='false_negative' if truth else 'false_positive'
                group['false_negatives' if truth else 'false_positives']+=1
                mismatches.append({'case_id':cid,'rule':rule,'jaice_code':code,
                                   'expected':truth,'actual':outcome,'type':kind})
    return {'success':len(mismatches)==0,
            'origin':corpus.get('origin','user_supplied'),
            'cases':len(cases),'assertions':assertions,'matched':matched,
            'mismatched':len(mismatches),'by_rule':groups,'mismatches':mismatches,
            'interpretation':'Comparaison avec des attentes déclarées, PAS exécution ESLint/Desloppify ; tous les mappings sont partiels. Les résultats servent à mesurer les lacunes et régressions, jamais à certifier la parité.'}
