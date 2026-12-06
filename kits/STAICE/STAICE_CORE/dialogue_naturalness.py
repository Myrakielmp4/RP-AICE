"""Conservative guards for NPC dialogue revisions (stdlib only).

This does NOT humanize text deterministically, infer whether text is AI-written,
or invoke a language model. It proves only that an authored revision changes
quoted spoken dialogue, leaving the remaining source byte-for-byte unchanged.
"""
from __future__ import annotations

import re

_SYNTHETIC = re.compile(r'(?i)\b(?:cyborgs?|robots?|androids?|automatons?|synthetic\s+(?:being|person|lifeform|human|mind)|artificial\s+(?:being|person|lifeform|consciousness)|AI[- ]powered\s+robot)\b')
_ORGANIC = re.compile(r'(?i)\b(?:human|humanoid|anthro(?:pomorphic)?|elf|elven|orc|dragon|demon|angel|fairy|fae|werewolf|vampire|mermaid|dwarf|goblin|living\s+creature|organic\s+being|biological\s+being|person)\b')
_LABEL = re.compile(r'(?im)(?:^|[;\n])\s*(?:species|race|identity|nature|origin|type|body)\s*[:=]\s*([^.;\n]{1,100})')
_IS_SYNTH = re.compile(r'(?i)\b(?:he|she|they|the character|the bot|this character|it)\s+is\s+(?:an?\s+)?(?:cyborg|robot|android|automaton|synthetic\s+(?:being|person|lifeform))\b')
_IS_ORGANIC = re.compile(r'(?i)\b(?:he|she|they|the character|this character)\s+is\s+(?:an?\s+)?(?:human|elf|anthro(?:pomorphic)?|organic\s+(?:being|creature))\b')
_PAIRS={'"':'"','“':'”','«':'»'}
_SPEECH=re.compile(r'(?i)\b(?:say|says|said|speak|speaks|reply|replies|replied|ask|asks|asked|whisper|whispers|murmur|murmurs|shout|shouts|utter|utters|mutter|mutters|sigh|sighs|dit|disait|dit-il|r[eé]pond|demande|murmure|chuchote|souffle|soupire|s[eé]\s+met\s+[aà]\s+parler)\b')
_SPEAKER=re.compile(r'(?i)^\s*(\{\{\s*(?:char|user)\s*\}\}|[a-zà-ÿ][\wà-ÿ -]{0,35})\s*:')


def classify_character_voice(data):
    """Use identity statements, not incidental mentions of robots in the setting."""
    if not isinstance(data,dict):raise ValueError('Character data must be a mapping')
    fields=('name','species','race','identity','nature','type','body','personality','description','bio')
    text='\n'.join(f'{field}: {data[field]}' if field in ('species','race','identity','nature','type','body')
                   else str(data[field]) for field in fields if isinstance(data.get(field),str))[:16000]
    labeled=[m.group(1) for m in _LABEL.finditer(text)]
    if any(_SYNTHETIC.search(v) for v in labeled) or _IS_SYNTH.search(text) or re.search(r'(?i)^\s*(?:an?\s+)?(?:fully\s+)?synthetic\s+(?:person|being|lifeform)\b',text):
        return {'kind':'synthetic','reason':'explicit synthetic/cyborg identity', 'confidence':'declared'}
    if any(_ORGANIC.search(v) for v in labeled) or _IS_ORGANIC.search(text):
        return {'kind':'organic','reason':'explicit organic character identity','confidence':'declared'}
    return {'kind':'unknown','reason':'no unambiguous species/identity declaration','confidence':'unknown'}


def _code_spans(text):
    """Protected fenced/inline code, no attempt to parse Markdown with regex fully."""
    ranges=[];fence_start=None;fence=None
    cursor=0
    for line in text.splitlines(keepends=True):
        m=re.match(r'^\s{0,3}(`{3,}|~{3,})([^\n]*)',line)
        if m:
            marker=m.group(1)
            if fence is None:fence_start=cursor;fence=(marker[0],len(marker))
            elif marker[0]==fence[0] and len(marker)>=fence[1] and not m.group(2).strip():
                ranges.append((fence_start,cursor+len(line)));fence_start=None;fence=None
        cursor+=len(line)
    if fence_start is not None:ranges.append((fence_start,len(text)))
    # Only paired backticks outside fenced code; unbalanced spans are not editable.
    for match in re.finditer(r'`[^`\n]*`',text):
        if not any(a<=match.start()<b for a,b in ranges):ranges.append(match.span())
    return ranges


def _spoken(text,index,speaker_kinds):
    line_start=text.rfind('\n',0,index)+1
    prefix=text[line_start:index]
    if not prefix.strip():return True
    if prefix.lstrip().startswith(('#','>','- [','|')):return False
    # A quoted text inside *narration* is never a spoken line.
    if prefix.count('*')%2:return False
    speaker=_SPEAKER.match(prefix)
    if speaker:
        label=speaker.group(1).casefold().strip()
        if label in ('{{char}}','char','character'):return True
        if label in ('{{user}}','user','player','the player','you','robot','cyborg','android','automaton','synthetic'):return False
        return speaker_kinds.get(label)=='organic'

    if _SPEECH.search(prefix):return True
    # A closed *narration beat* directly before the quote conventionally opens speech.
    if re.search(r'\*[^*\n]*\*\s*$',prefix):return True
    return False


def _quotes(text,speaker_kinds):
    protected=_code_spans(text);found=[];i=0
    while i<len(text):
        if text[i] not in _PAIRS or any(a<=i<b for a,b in protected):i+=1;continue
        op=text[i];close=_PAIRS[op];j=i+1
        while j<len(text):
            if text[j]=='\\' and op=='"':j+=2;continue
            if text[j]==close:break
            j+=1
        if j==len(text):i+=1;continue
        if _spoken(text,i,speaker_kinds):found.append((i,j+1,op,close))
        i=j+1
    return found


def check_dialogue_revision(original,revised,kind='organic',speaker_kinds=None):
    """Check that only dialogue quoted by the author changed; never writes files."""
    if not isinstance(original,str) or not isinstance(revised,str):raise ValueError('Expected two texts')
    if not isinstance(kind,str) or kind.casefold() not in ('organic','synthetic','cyborg','robot','unknown'):
        raise ValueError('character_kind must be organic, synthetic, cyborg, robot or unknown')
    kind=kind.casefold()
    if len(original)>500000 or len(revised)>500000:raise ValueError('Bounded input: max 500000 characters each')
    if speaker_kinds is None:speaker_kinds={}
    if not isinstance(speaker_kinds,dict) or len(speaker_kinds)>32:
        raise ValueError('speaker_kinds must be a mapping with at most 32 entries')
    kinds={}
    for label,identity in speaker_kinds.items():
        if not isinstance(label,str) or not 1<=len(label)<=40 or not isinstance(identity,str) or identity not in ('organic','synthetic','cyborg','robot','unknown'):
            raise ValueError('Invalid speaker mapping')
        kinds[label.strip().casefold()]=identity
    unchanged=original==revised
    spans=_quotes(original,kinds)
    revised_spans=_quotes(revised,kinds)
    findings=[]
    def report(code,evidence):findings.append({'code':code,'severity':'blocking','evidence':evidence,'source_field':'dialogue','detection_method':'structural_scope'})
    if kind!='organic' and not unchanged:
        report('DIALOGUE_TARGET_NOT_ORGANIC','No rewriting permitted for synthetic, cyborg, robot or unknown identity')
    if len(spans)!=len(revised_spans):
        report('SPOKEN_SPAN_COUNT_CHANGED',f'{len(spans)} source spans vs {len(revised_spans)} revised spans')
    changed=0
    if len(spans)==len(revised_spans):
        parts_a=[];parts_b=[];last_a=0;last_b=0
        for (a,b,oa,ca),(x,y,ob,cb) in zip(spans,revised_spans):
            parts_a.append(original[last_a:a]+oa+ca)
            parts_b.append(revised[last_b:x]+ob+cb)
            if original[a+1:b-1]!=revised[x+1:y-1]:changed+=1
            last_a=b;last_b=y
        parts_a.append(original[last_a:]);parts_b.append(revised[last_b:])
        if parts_a!=parts_b:report('OUTSIDE_DIALOGUE_CHANGED','Text outside recognized spoken quotes or quote delimiters has changed')
    if not spans and not unchanged:report('NO_SPOKEN_DIALOGUE','No recognized spoken dialogue spans; cannot authorize edits')
    return {'ready':not findings,'scope_only':True,'character_kind':kind,'spoken_spans':len(spans),
            'changed_spoken_spans':changed,'unchanged':unchanged,'findings':findings,
            'meaning_preservation_certified':False,'human_origin_detected':False,
            'humanization_performed':False,'requires_semantic_review':bool(changed)}
