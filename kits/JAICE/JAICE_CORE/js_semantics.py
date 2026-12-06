"""Additional ESLint-inspired conservative lexical rules.

Only standalone syntactic forms are reported; no full binding/scope equivalence
is claimed. In particular, unused binding warnings are local candidates.
"""
from .common import finding,linecol

LITERAL={'true','false','null','undefined'}

def semantic_js(source,tokens):
    issues=[];v=[t.value for t in tokens]
    def add(rule,sev,msg,i,conf='structural'):
        issues.append(finding(rule,sev,msg,*linecol(source,tokens[i].pos),conf))
    for i,t in enumerate(tokens):
        x=t.value;prev=v[i-1] if i else '';nxt=v[i+1] if i+1<len(v) else ''
        if x=='throw' and nxt and (tokens[i+1].kind in ('number','string') or nxt in LITERAL):
            add('JS_THROW_LITERAL','important','Exception lancée sans objet Error ; stack et message potentiellement perdus',i)
        if x==';' and prev in ('{',';'):
            # Empty statements in a block or repeated semicolons. Not a for(;;) clause.
            add('JS_EMPTY_STATEMENT','warning','Instruction vide, potentiellement inutile',i)
    return issues
