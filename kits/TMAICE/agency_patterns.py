"""Portable agency patterns extracted from JAICE's verified narrative diagnostics.
Heuristic only: player-authored actions and consequences require contextual review.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, asdict

@dataclass
class Finding:
    rule: str
    severity: str
    message: str
    line: int = 1
    col: int = 1
    confidence: str = 'mechanical'
    suggestion: str = ''
    def to_dict(self): return asdict(self)

def finding(rule,level,msg,line=1,col=1,confidence='mechanical',suggestion=''):
    return Finding(rule,level,msg,line,col,confidence,suggestion).to_dict()

def linecol(text,i):
    return (text.count('\n',0,i)+1, i-(text.rfind('\n',0,i)+1)+1)


def mask_inline_code(line):
    """Mask matched backtick spans while preserving diagnostic columns."""
    return re.sub(r'(?<!`)(`+)(?!`)(.*?)\1(?!`)',lambda m:' '*len(m.group()),line)


def mask_fenced_code(text):
    """Preserve line offsets while excluding fenced examples from semantic review."""
    lines=[];fence=None
    for line in text.splitlines(keepends=True):
        m=re.match(r'^\s{0,3}(`{3,}|~{3,})([^\n]*)',line)
        if m:
            marker=m.group(1)
            if fence is None:fence=(marker[0],len(marker))
            elif marker[0]==fence[0] and len(marker)>=fence[1] and not m.group(2).strip():
                fence=None
            lines.append(''.join(c if c in '\r\n' else ' ' for c in line));continue
        lines.append(''.join(c if c in '\r\n' else ' ' for c in line) if fence else line)
    return ''.join(lines)


# Speaker identifiers never include non-player aliases unless explicitly supplied.
PLAYER_BASE=(r'\{\{\s*user\s*\}\}',r'\byou\b',r'\bthe\s+player\b')
VERBS={
    'emotion':r'(?:feel\w*|fall\w*\s+in\s+love|become\w*\s+(?:attracted|aroused|afraid|angry|happy|sad)|blush\w*|shiver\w*|trembl\w*|love\w*|hate\w*|adore\w*|desire\w*|feel\w*\s+safe)',
    'thought':r'(?:think\w*|believ\w*|know\w*|realiz\w*|remember\w*|recall\w*|assum\w*|understand\w*|decid\w*|choos\w*|choose|want\w*|wish\w*)',
    'speech':r'(?:speak|speaks|spoke|talk|talks|talked|say|says|said|reply|replies|respond\w*|whisper\w*|shout\w*|ask\w*|answer\w*)',
    'action':r'(?:took\s+a\s+seat|sat|stood|went|came|ran|walk\w*|nod\w*|smil\w*|step\w*|mov\w*|turn\w*|sit|sits|stand|stands|kneel\w*|reach\w*|follow\w*|look\w*|gasp\w*|freeze|hesitat\w*|hug\w*|kiss\w*|approach\w*|enter|enters|entered|entering|accept\w*|agree\w*)',
    'perception':r'(?:notic\w*|see|sees|saw|hear|hears|heard|perceiv\w*|sens\w*)',
}
# Use a small maximum span to avoid matching descriptions of a different subject.
MODIFIER=r'(?:(?:instant(?:ly)?|immediate(?:ly)?|sudden(?:ly)?|automatically|always|never|secretly|deeply|quickly|reluctantly|silently|inevitably|uncontrollably|slowly)\s+){0,3}'
MODAL=r'(?:(?:will|would|must|shall|start(?:s)?\s+to|begin(?:s)?\s+to|is\s+forced\s+to)\s+)?'
FRENCH=r'(?:tu|vous|\{\{\s*user\s*\}\})\s+(?:(?:vas|allez|dois|devez)\s+)?(?:march\w*|avanc\w*|rougi\w*|pens\w*|ressens\w*|aimes?|d[eé]cid\w*|parl\w*|r[eé]pond\w*|souri\w*|trembl\w*|accept\w*|recule\w*|comprends?|entends?|regard\w*)\b'


def _masked_quotes(value):
    return re.sub(r'"(?:\\.|[^"\\])*"|“[^”\n]*”',lambda m:''.join('\n' if c=='\n' else ' ' for c in m.group()),value,flags=re.S)


def _player_pattern(aliases):
    subjects=list(PLAYER_BASE)
    for alias in aliases or []:
        if not isinstance(alias,str):continue
        alias=alias.strip()
        if len(alias)<3 or len(alias)>50 or alias.casefold() in ('char','character','npc','he','she','they'):continue
        subjects.append(r'(?<!\w)'+re.escape(alias)+r'(?!\w)')
    return r'(?:'+('|'.join(subjects))+r')'


def _is_hypothetical(text,at,formal=False):
    # Assess only the current syntactic clause, not an earlier unrelated sentence.
    pre=text[max(0,at-130):at]
    prefix=re.split(r'[.;!?:\n]',pre)[-1].strip().casefold()
    if re.search(r'\b(?:if|whether|unless|assuming|provided|should|could|may|might)\s*$',prefix):return True
    if re.search(r'\b(?:hopes?|wishes?|wants?|expects?|imagines?|dreams?|fears?|pretends?|asks?|believes?|thinks?|says?|tells?|speculates?|assumes?|hypothesiz\w*|doubts?|suspects?)\b[^.!?\n]{0,75}$',prefix):return True
    if re.search(r'\b(?:do\s+not|don[\u2019\']t|never|must\s+not|should\s+not|avoid)\s+(?:assume|infer|declare|state|claim|describe|write|narrate|impose|force)\b[^.!?\n]{0,75}$',prefix):return True
    # In standing rules, a player's response can be a condition, not a generated act.
    # An opening may instead establish that an action happened; keep it reviewable.
    if formal and re.search(r'\b(?:when|whenever|once)\s*$',prefix):return True
    if formal and re.search(r'\b(?:stop|end|pause|wait)(?:\s+\w+){0,4}\s+before\s*$',prefix):return True
    # Conversational idiom, not an assertion that the player has asked a question.
    if re.search(r'\bbefore\s*$',prefix) and re.match(r'(?i)you\s+ask\s*,',text[at:]):return True
    # An explicit request for a player-selected opening is not an assigned desire.
    # Restrict to the relative clause of that request, not a subsequent sentence.
    if re.search(r'\b(?:write|describe|choose|select|specify)\s+(?:the|an?|your|any)\s+(?:opening(?:\s+(?:scene|premise))?|scene|premise|scenario|boundaries)(?:,\s*the mood,\s*and any boundaries)?$',prefix) and re.match(r'(?i)(?:you|\{\{\s*user\s*\}\})\s+(?:want|prefer|choose|wish)(?=\s*(?:[.,;!?*]|$|in natural language\b))',text[at:]):return True
    # An unresolved indirect question about a choice is not a chosen action.
    if re.search(r'\b(?:wait(?:s|ed|ing)?\s+to\s+(?:learn|see|hear|find\s+out)|wonder(?:s|ed|ing)?)\s+(?:which|what|how|whether)\b[^.;!?:\n]{0,60}$',prefix) and re.match(r'(?i)(?:you|\{\{\s*user\s*\}\}|the player)\s+(?:would|will)\s+(?:choose|decide|say|answer)\b',text[at:]):return True
    # Corpus cases: unresolved choices and explicitly unasserted internal states.
    subject=r'(?:you|\{\{\s*user\s*\}\}|the player)'
    tail=text[at:]
    if re.search(r'\b(?:without\s+(?:dictating|assigning|asserting|assuming|deciding)|not\s+a\s+(?:declaration|assertion|claim)\s+of)\s+(?:what|how|whether)\s*$',prefix):return True
    if re.search(r'\bwait(?:s|ed|ing)?\s+to\s+discover\s+(?:what|how|whether|which)\s*$',prefix):return True
    if re.search(r'\b(?:whatever|whichever)\s*$',prefix) and re.match(subject+r'\s+(?:choose|chooses|decide|decides)\b',tail,re.I):return True
    if re.search(r'\bbefore\s*$',prefix) and re.match(subject+r'\s+(?:answer|answers|respond|responds|reply|replies)\s*,',tail,re.I):return True
    # A fronted locative phrase may contain the player as the object of "between";
    # the grammatical subject follows "sits". Require the article after the verb.
    if re.fullmatch(r'[*_ ]*(?:on|under|beside|near|in|at)\s+[^,;.!?]{1,85}\bbetween\s+[^,;.!?]{1,45}\s+and',prefix) and re.match(subject+r'\s+sits\s+(?:a|an|the)\s+\w+',tail,re.I):return True
    if re.fullmatch(r'[*_ ]*describe\s+the\s+point\s+at\s+which',prefix) and re.search(r'(?i)\bout of character\b',pre):return True
    # A conditional example heading labels a possible situation rather than asserting it.
    if re.fullmatch(r'#{1,6}\s+(?:when|if)',prefix) and re.match(subject+r'\s+\w+\s*(?:[#*]*\s*)?(?:\n|$)',tail,re.I):return True
    # Rule 'only if the user agrees' is permission, not imposition.
    if re.search(r'\bonly\s+if\s*$',prefix):return True
    if re.search(r'\b(?:do|does|did|can|could|will|would|have|has|had|should)\s*$',prefix) and '?' in text[at:at+150].split('\n')[0]:return True
    return False


def detect_player_agency(text,field='',aliases=(),legacy=False):
    if not isinstance(text,str) or not text:return []
    masked=_masked_quotes("\n".join(mask_inline_code(line) for line in mask_fenced_code(text).split("\n")))
    severity = "blocking" if legacy or re.match(r"^(?:first_mes|first_message|initial_message|opening)",field) else "important"
    subject=_player_pattern(aliases)
    formal=severity!='blocking' and not field.startswith(('mes_example','example_dialogs','example_dialogues'))
    def delegated(at):
        return formal and re.match(subject+r'\s+(?:decides?|chooses?)\s+(?:what|how|whether|where|when|which|who)\b',masked[at:],re.I)
    results=[];taken=[]
    for kind,verb in VERBS.items():
        rx=re.compile(r'(?i)(?<![\w])'+subject+r'\s+'+MODAL+MODIFIER+r'(?:is\s+|are\s+)?(?:'+verb+r')\b')
        for m in rx.finditer(masked):
            if _is_hypothetical(masked,m.start(),formal):continue
            if kind=='thought' and delegated(m.start()):continue
            if not severity=='blocking' and re.match(r'(?i)you\s+never\s+(?:speak|talk|write|narrate)\w*\s+for\b', masked[m.start():]):continue
            # Do not analyze user-authored sample turns as bot assertions.
            line_start=masked.rfind('\n',0,m.start())+1
            if re.match(r'\s*(?:\{\{\s*user\s*\}\}|user|the player)\s*:',masked[line_start:m.start()],re.I):continue
            if any(a<=m.start()<b for a,b in taken):continue
            evidence=text[m.start():m.end()]
            code='BOT_PLAYER_AGENCY' if legacy else 'AGENCY_FORCED_'+kind.upper()
            sev=severity
            item=finding(code,sev,'Action, perception ou état du joueur écrit sans choix explicite : '+repr(evidence),*linecol(text,m.start()),confidence='heuristic',suggestion='Attribuer ce fait au PNJ ou rendre le choix explicitement conditionnel à {{user}}.')
            item.update(category='player_agency',source_field=field or 'text',source_line=item['line'],evidence=evidence,detection_method='deterministic_pattern',confidence_score=0.88,suggested_fix=item['suggestion'])
            results.append(item);taken.append((m.start(),m.end()))
    # Pronoun + gerund / adjectival emotional statements, conservative explicit pattern.
    p=re.compile(r'(?i)'+subject+r'\s+(?:are|were|is)\s+(?:standing|sitting|smiling|walking|thinking|afraid|angry|excited|sad|happy|in love|attracted)\b')
    for m in p.finditer(masked):
        if _is_hypothetical(masked,m.start(),formal) or any(a<=m.start()<b for a,b in taken):continue
        evidence=text[m.start():m.end()]
        item=finding('BOT_PLAYER_AGENCY' if legacy else 'AGENCY_FORCED_STATE',severity,'État attribué au joueur : '+repr(evidence),*linecol(text,m.start()),confidence='heuristic')
        item.update(category='player_agency',source_field=field or 'text',source_line=item['line'],evidence=evidence,detection_method='deterministic_pattern',confidence_score=0.88,suggested_fix='Formuler depuis le point de vue du PNJ, sans imposer le vécu du joueur.')
        results.append(item)
    # Imperative directed to an LLM can directly mandate user behavior; not normal NPC dialogue.
    directive=re.compile(r'(?i)\b(?:describe|write|narrate|decide|control|force|dictate|determine)\s+(?:\{\{\s*user\s*\}\}|the\s+player|your)\s*(?:[\u2019\']s\s*)?(?:thoughts?|feelings?|emotions?|reactions?|speech|actions?|choices?|decisions?|body\s+responses?)\b')
    for m in directive.finditer(masked):
        if any(a<=m.start()<b for a,b in taken):continue
        directive_prefix=masked[max(0,m.start()-55):m.start()]
        if re.search(r'(?i)\b(?:do\s+not|don[\u2019\']t|never|must\s+not|should\s+not|avoid|without)\s*$',directive_prefix):continue
        if re.search(r'(?i)\b(?:never|do not|must not|should not|avoid)\s+(?:write|describe|narrate|control)\b[^.;!?\n]{0,60}\bor\s*$',directive_prefix):continue
        evidence=text[m.start():m.end()]
        item=finding('BOT_PLAYER_AGENCY' if legacy else 'AGENCY_FORCED_INSTRUCTION',severity,'Instruction imposant le comportement du joueur : '+repr(evidence),*linecol(text,m.start()),confidence='heuristic')
        item.update(category='player_agency',source_field=field or 'text',source_line=item['line'],evidence=evidence,detection_method='deterministic_pattern',confidence_score=0.93,suggested_fix='Exclure les actes, pensées et émotions de {{user}} des instructions de génération.')
        results.append(item)
    # Possessive-body and unambiguous relational assertions: no mind reading.
    possessive=re.compile(r"(?i)(?:\byour\b|\{\{\s*user\s*\}\}\s*[\u2019']s)\s+(?:hands?|eyes?|heart|face|mouth|thoughts?|mind|body)\s+(?:race\w*|widen\w*|trembl\w*|smil\w*|reach\w*|turn\w*|mov\w*|freeze|react\w*|know\w*)\b")
    romance=re.compile(r"(?i)"+subject+r"\s+(?:is|are|was|were)\s+(?:(?:already|secretly|deeply|completely|madly|instantly)\s+)*(?:in\s+love\s+with|attracted\s+to|afraid\s+of|comfortable\s+with)\b")
    for rx,kind in ((possessive,'body'),(romance,'relationship')):
        for m in rx.finditer(masked):
            if _is_hypothetical(masked,m.start(),formal) or any(a<=m.start()<b for a,b in taken):continue
            evidence=text[m.start():m.end()]
            item=finding('BOT_PLAYER_AGENCY' if legacy else 'AGENCY_FORCED_'+kind.upper(),severity,'État attribué au joueur : '+repr(evidence),*linecol(text,m.start()),confidence='heuristic')
            item.update(category='player_agency',source_field=field or 'text',source_line=item['line'],evidence=evidence,detection_method='deterministic_pattern',confidence_score=0.86,suggested_fix='Laisser ces états, sentiments et réactions au choix du joueur.')
            results.append(item);taken.append((m.start(),m.end()))
    # French conservative patterns, no claims of exhaustive multilingual coverage.
    for m in re.finditer(FRENCH,masked,re.I):
        if delegated(m.start()):continue
        if _is_hypothetical(masked,m.start(),formal) or any(a<=m.start()<b for a,b in taken):continue
        evidence=text[m.start():m.end()]
        item=finding('BOT_PLAYER_AGENCY' if legacy else 'AGENCY_FORCED_FR',severity,'Réaction ou action imposée au joueur : '+repr(evidence),*linecol(text,m.start()),confidence='heuristic')
        item.update(category='player_agency',source_field=field or 'text',source_line=item['line'],evidence=evidence,detection_method='deterministic_pattern',confidence_score=0.8,suggested_fix='Décrire les actions du personnage sans inventer celles du joueur.')
        results.append(item)
    return sorted(results,key=lambda x:(x['line'],x['col'],x['rule']))


