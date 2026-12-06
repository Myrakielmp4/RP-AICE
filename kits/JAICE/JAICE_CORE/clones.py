"""Original token-exact cross-file clone locator, with maximal-span coalescing.
No third-party clone scanner or parser is required.
"""
from collections import defaultdict
import hashlib
from .js import tokenize

def clone_findings(files,min_tokens=35,max_results=100):
    if not isinstance(files,dict):raise TypeError('files doit être un dictionnaire chemin→source')
    if not isinstance(min_tokens,int) or not 12<=min_tokens<=200:raise ValueError('Fenêtre de clonage de 12 à 200 tokens requise')
    if len(files)>100 or sum(len(src) for src in files.values())>2_500_000:raise ValueError('Entrée trop volumineuse pour analyse de clonage')
    sequences={}
    for filename,source in sorted(files.items()):
        ts,_=tokenize(source)
        sequences[filename]=[t for t in ts if t.kind!='template']
    idx=defaultdict(list)
    for filename,seq in sequences.items():
        if len(seq)<min_tokens:continue
        # k-grams hash a bounded portion; verified against actual tokens afterwards.
        values=[t.value for t in seq]
        for i in range(min(len(seq)-min_tokens+1,20000)):
            token_slice='\0'.join(values[i:i+min_tokens])
            fp=hashlib.blake2s(token_slice.encode('utf-8'),digest_size=12).digest()
            if len(idx[fp])<14:idx[fp].append((filename,i))
    candidates=[];seen=set()
    values={p:[t.value for t in ts] for p,ts in sequences.items()}
    for hits in idx.values():
        if len(hits)<2:continue
        for a in range(len(hits)):
            p0,pi0=hits[a]
            for b in range(a+1,len(hits)):
                p,pi=p0,pi0
                q,qi=hits[b]
                if p==q:continue
                if p>q:p,q=q,p;pi,qi=qi,pi
                # Verify digest collisions, then extend to the full maximal matching span.
                if values[p][pi:pi+min_tokens]!=values[q][qi:qi+min_tokens]:continue
                l=0
                while pi-l-1>=0 and qi-l-1>=0 and values[p][pi-l-1]==values[q][qi-l-1]:l+=1
                r=min_tokens
                while pi+r<len(values[p]) and qi+r<len(values[q]) and values[p][pi+r]==values[q][qi+r]:r+=1
                lo1=pi-l;lo2=qi-l;size=l+r;key=(p,lo1,q,lo2,size)
                if key in seen:continue
                seen.add(key)
                candidates.append((size,p,lo1,q,lo2))
    candidates.sort(reverse=True)
    chosen=[]
    def high_overlap(p,lo,q,lq,size):
        for s,p2,i2,q2,j2 in chosen:
            if p!=p2 or q!=q2:continue
            ovp=max(0,min(lo+size,i2+s)-max(lo,i2))
            ovq=max(0,min(lq+size,j2+s)-max(lq,j2))
            if min(ovp,ovq) >= .55 * min(s,size):return True
        return False
    for item in candidates:
        size,p,i,q,j=item
        if high_overlap(p,i,q,j,size):continue
        chosen.append(item)
        if len(chosen)>=max_results:break
    output=[]
    for size,p,i,q,j in chosen:
        pt=sequences[p][i];qt=sequences[q][j]
        digest=hashlib.sha256('\0'.join(values[p][i:i+size]).encode('utf-8')).hexdigest()[:24]
        output.append({'fingerprint':digest,'files':[p,q],
                       'positions':[[p,pt.pos],[q,qt.pos]],
                       'tokens':size,'confidence':'Exact token sequence; manual semantic review required'})
    return output


def clone_coverage(files, matches):
    """Measure the union of exact cross-file clone token intervals.

    This measures duplication *evidence* rather than estimating a quality
    score. Tokens overlapping several clone hits are counted only once per
    file. Same-file repetitions and renamed/near-miss clones are excluded.
    """
    if not isinstance(files, dict) or not isinstance(matches, list):
        raise TypeError('Clonage : fichiers et correspondances invalides')
    sequences = {}
    positions = {}
    covered = {}
    for path, source in files.items():
        if not isinstance(path, str) or not isinstance(source, str):
            raise TypeError('Clonage : chemins et sources texte requis')
        seq = [t for t in tokenize(source)[0] if t.kind != 'template']
        sequences[path] = [t.value for t in seq]
        positions[path] = {t.pos:i for i,t in enumerate(seq)}
        covered[path] = bytearray(len(seq))
    for match in matches:
        if not isinstance(match, dict):
            continue
        names = match.get('files')
        pos = match.get('positions')
        length = match.get('tokens')
        if (not isinstance(names, list) or len(names) != 2 or names[0] == names[1]
                or any(p not in files for p in names)
                or not isinstance(pos, list) or len(pos) != 2
                or not isinstance(length, int) or length < 1):
            continue
        try:
            a=positions[names[0]][pos[0][1]]
            b=positions[names[1]][pos[1][1]]
        except (KeyError,IndexError,TypeError):
            continue
        left=sequences[names[0]][a:a+length]
        right=sequences[names[1]][b:b+length]
        if len(left) != length or left != right:
            continue
        covered[names[0]][a:a+length]=b'\x01'*length
        covered[names[1]][b:b+length]=b'\x01'*length
    by_file={}
    total_tokens=0
    total_covered=0
    for path, seq in sorted(sequences.items()):
        count=sum(covered[path]);size=len(seq)
        by_file[path]={'tokens':size,'duplicated_tokens':count,
                       'ratio':round(count/size,4) if size else 0.0}
        total_tokens+=size
        total_covered+=count
    return {'by_file':by_file,
            'total':{'tokens':total_tokens,'duplicated_tokens':total_covered,
                     'ratio':round(total_covered/total_tokens,4) if total_tokens else 0.0},
            'scope':'Maximal exact cross-file clone spans, deduplicated by token position',
            'limitations':['No renaming/near-miss clone inference',
                           'Only spans returned by clone_findings are counted; result limits may undercount',
                           'Duplicated code is not necessarily redundant behavior']}
