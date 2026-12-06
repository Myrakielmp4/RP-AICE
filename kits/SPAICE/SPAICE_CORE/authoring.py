"""Local authoring heuristics and editorial metadata checks, not Saucepan parsers."""
import re
from .native import split_chunks
LABEL = re.compile(r'^(?:>\s*)?(?:Hook|Note|Core Information|Scene Function|Answer / Consistency Function|Output Bias|Limit|Avoid|Judgment|Formation|Unresolved|Tint|OB)\s*:', re.I)
HEADER = re.compile(r'^#{1,6}\s+\S')

def lint_chapter(text):
    if not isinstance(text,str): raise ValueError('Expected chapter text string')
    chunks=split_chunks(text.replace('\r\n','\n').replace('\r','\n'))
    findings=[]
    for i,chunk in enumerate(chunks):
        lines=chunk.splitlines(); first=lines[0].strip()
        def warn(rule,message): findings.append({'rule':rule,'chunk':i+1,'severity':'warning','message':message})
        if HEADER.match(first) and len(lines)==1: warn('ORPHAN_HEADER','Heading may be separated from its content by a chunk boundary.')
        if LABEL.match(first) and i>0: warn('ORPHAN_LABEL','Labeled field begins a separate estimated chunk; review whether intentional.')
        if any(re.match(r'^\s*(?:```|~~~)',line) for line in lines): warn('CODE_FENCE','Review internal fences and chunk boundaries; do not paste delivery wrappers.')
    return {'chunks_estimate':len(chunks),'findings':findings,'native_verified':False,'scope':'Approximate Markdown splitting; warnings require review, not retrieval proof'}

STATES={'ACTIVE','SOFT','DORMANT','HISTORY','ARCHIVED','—'}
ACTIONS={'KEEP','MERGE','UPDATE','CUT','FACT-ONLY','LATER-MERGE'}
FLAGS={'CORE','TINTED','CAUTION'}
LAYERS={'fact','behavior','compact','anchor','cluster','cut'}

def review_memory(data):
    if not isinstance(data,dict): raise ValueError('Expected editorial review object')
    findings=[]
    def fail(loc,msg): findings.append({'location':loc,'message':msg,'severity':'blocking'})
    mode=data.get('mode'); entries=data.get('entries')
    if mode not in ('A','B','C','D','E'): fail('mode','Expected A/B/C/D/E')
    if mode=='E' and data.get('compose'): fail('compose','Verify mode produces verdicts only')
    if not isinstance(entries,list): fail('entries','Expected list'); entries=[]
    for i,e in enumerate(entries):
        loc=f'entries[{i}]'
        if not isinstance(e,dict): fail(loc,'Expected object'); continue
        layer,state,action=e.get('layer'),e.get('state'),e.get('action')
        flags=e.get('flags',[])
        for key,value,allowed in [('layer',layer,LAYERS),('state',state,STATES),('action',action,ACTIONS)]:
            if not isinstance(value,str) or value not in allowed: fail(loc+'.'+key,'Unknown editorial label')
        if not isinstance(flags,list) or any(not isinstance(f,str) or f not in FLAGS for f in flags): fail(loc+'.flags','Unknown flags'); flags=[]
        if layer=='cluster' and mode in ('A','B'): fail(loc,'Create clusters only in Update or Compress; Verify may inspect existing ones')
        if layer=='compact' and (state not in ('SOFT','DORMANT') or 'TINTED' in flags or e.get('tint') or e.get('unresolved')): fail(loc,'Compact format requires SOFT/DORMANT and no tint or unresolved material')
        if state=='—' and action not in ('CUT','FACT-ONLY'): fail(loc,'No-state placeholder reserved for CUT or FACT-ONLY')
    return {'structure_ok':not findings,'findings':findings,'native_verified':False,'scope':'SPAICE editorial metadata only; no semantic fact verification or platform state changes'}
