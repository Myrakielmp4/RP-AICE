"""Bounded, read-only adaptation of JAICE's opening_matrix; lexical cues only."""
from difflib import SequenceMatcher
import re
import unicodedata

MAX_OPENINGS=100
MAX_BYTES=4*1024*1024
PREFIX=2500
MAX_PAIRS=40


def compare_openings(rows, *, complete=True):
    """Rows: (stable source path, declared audience scope, exact text).

    Compare full normalized text for duplicate candidates, bounded prefixes
    for near similarity. Completeness refers only to the supplied inventory.
    """
    if not isinstance(rows,list) or type(complete) is not bool:
        raise ValueError('Expected opening rows and explicit coverage')
    result={'opening_count':len(rows),'complete':complete,'empty_paths':[],
            'pairs':[],'pairs_total':0,'comparison_prefix_chars':PREFIX,
            'automatic_narrative_approval':False,'native_verified':False,
            'scope':'Lexical candidates only; audience labels are supplied, not actual activation. Full normalized equality is not raw equality. Prefix similarity is not whole-text equivalence.'}
    if len(rows)>MAX_OPENINGS:
        return {**result,'complete':False,'reason':'opening_count_bound'}
    normalized=[];seen=set();size=0
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=3 or any(not isinstance(x,str) for x in row):
            raise ValueError('Expected path, scope and text strings')
        path,scope,text=row
        if not path.strip() or not scope.strip() or path in seen:
            raise ValueError('Missing or duplicate path or scope')
        seen.add(path);size+=sum(len(x.encode('utf-8')) for x in row)
        if size>MAX_BYTES:
            return {**result,'complete':False,'reason':'opening_bytes_bound','empty_paths':[]}
        norm=re.sub(r'\s+',' ',unicodedata.normalize('NFKC',text).casefold()).strip()
        if not norm:result['empty_paths'].append(path)
        else:normalized.append((path,scope,text,norm))
    pairs=[]
    for i,(left,ls,raw,a) in enumerate(normalized):
        for right,rs,other,b in normalized[i+1:]:
            same=a==b;truncated=max(len(a),len(b))>PREFIX
            if same:similarity=1.0
            elif min(len(a),len(b))>=35:
                m=SequenceMatcher(None,a[:PREFIX],b[:PREFIX],autojunk=True)
                similarity=m.ratio() if m.real_quick_ratio()>=.82 and m.quick_ratio()>=.82 else 0.0
            else:continue
            if same or similarity>=.82:
                pairs.append({'left':left,'right':right,'left_scope':ls,'right_scope':rs,'same_scope':ls==rs,
                              'raw_duplicate':raw==other,'normalized_duplicate':same,
                              'similarity':round(similarity,3),'prefix_truncated':truncated and not same,'requires_review':True})
    pairs.sort(key=lambda r:(-r['similarity'],not r['normalized_duplicate'],r['left'],r['right']))
    result.update(pairs=pairs[:MAX_PAIRS],pairs_total=len(pairs))
    return result
