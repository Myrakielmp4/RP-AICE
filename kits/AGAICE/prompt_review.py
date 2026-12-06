"""Bounded lexical review of documented Agnai prompt examples, not native parser."""
import re
from agnai_contract import bounded,exact,require,text,integer
RESOURCES={'personality','history','memory','user_embed','chat_embed','scenario','example_dialogue','system_prompt','ujb'}
TOKEN=re.compile(r'\{\{([^{}\r\n]+)\}\}')

def review_prompt(r):
    bounded(r);exact(r,{'template','resources'},{'loaded_history','expected_history'})
    t=text(r['template'],True); require(len(t)<=131072,'Local template review bound')
    rs=r['resources'];exact(rs,RESOURCES)
    require(all(v is None or type(v) is bool for v in rs.values()),'Resource state must be true, false or null')
    require(('loaded_history' in r)==('expected_history' in r),'Provide both history counts')
    fs=[];stack=[];insertions=set();random_roll=0;unknown=False
    def flag(code,**kw):fs.append(dict(code=code,**kw))
    for match in TOKEN.finditer(t):
        tag=match.group(1).strip();pos=match.start()
        if tag.startswith('#'):
            op,_,arg=tag[1:].partition(' ')
            if op not in ('if','each') or not arg.strip():unknown=True
            stack.append((op,arg.strip(),pos));continue
        if tag.startswith('/'):
            op=tag[1:].strip()
            if op not in ('if','each'):unknown=True
            if not stack:flag('unmatched-close',position=pos,block=op)
            else:
                opening,_,start=stack.pop()
                if opening!=op:flag('mismatched-close',position=pos,opening=opening,closing=op,opening_position=start)
            continue
        if tag.startswith(('random ','roll ')):
            random_roll+=1;continue
        if tag in RESOURCES-{'history'}:insertions.add(tag)
        elif tag=='.msg' and any(op=='each' and arg=='msg' for op,arg,_ in stack):insertions.add('history')
        elif tag.startswith(('!','>','else')):unknown=True
    for op,_,pos in stack:flag('unclosed-block',position=pos,block=op)
    if unknown:flag('manual-syntax-review',reason='Construct outside documented if/each subset; verify actual renderer')
    # Absence of the documented insertion is a review finding, not proof of omission from native context.
    for resource,v in sorted(rs.items()):
        if v is True and resource not in insertions:flag('missing-insertion',resource=resource)
        if v is None:flag('resource-availability-unknown',resource=resource)
    if 'loaded_history' in r:
        loaded=integer(r['loaded_history']);expected=integer(r['expected_history']);require(loaded<=expected,'Loaded history exceeds expected total')
        if rs['chat_embed'] is True and loaded<expected:flag('incomplete-loaded-history',loaded=loaded,expected=expected)
    return dict(native_verified=False,complete_native_parser=False,findings=fs,documented_insertions=sorted(insertions),random_roll_review_count=random_roll,review_required=['Inspect actual rendered prompt, conditional branches, native syntax, model-specific formatting, and context allocation. No rendering, random draws, or guarantee of resource inclusion.'])
