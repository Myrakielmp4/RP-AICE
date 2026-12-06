"""Conservative, provider-neutral narrative diagnostics for JAICE.

Only explicitly recognizable textual patterns receive deterministic findings.
No NLP inference is represented as a proven semantic contradiction.
"""
from __future__ import annotations
import re
from .content_rules import mask_fenced_code, mask_inline_code
from .common import finding, linecol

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


def declared_player_aliases(data):
    result=[]
    for key in ('player_aliases','user_aliases','player_name','user_name','persona_name'):
        val=data.get(key)
        if isinstance(val,str):result.append(val)
        elif isinstance(val,list):result.extend(x for x in val if isinstance(x,str))
    return list(dict.fromkeys(result))[:12]


def _formal_fields(fields):
    for name,text in fields.items():
        if not isinstance(text,str):continue
        if name.startswith(('first_mes','first_message','initial_message','alternate_greetings','mes_example','example_dialogs','example_dialogues')):continue
        yield name,mask_fenced_code(text)


def _clauses(fields):
    for name,text in _formal_fields(fields):
        for ln,line in enumerate(_masked_quotes(text).splitlines(),1):
            for sentence in re.split(r'(?<=[.!?])\s+',line):
                sentence=sentence.strip(' -*\t')
                if sentence and len(sentence)<=1500:
                    yield name,ln,sentence


def _literal_clauses(fields):
    # Keep original content and coordinates. Do not split quoted or inline-code
    # lines into fragments whose meaning depends on the omitted literal.
    for name,text in _formal_fields(fields):
        for ln,line in enumerate(text.splitlines(),1):
            cuts=[] if any(ch in line for ch in ('"','“','”','`')) else list(re.finditer(r'(?<=[.!?])\s+',line))
            start=0
            for stop,next_start in [(m.start(),m.end()) for m in cuts]+[(len(line),len(line))]:
                raw=line[start:stop]
                literal=raw.strip()
                if literal and len(literal)<=1500:
                    yield name,ln,start+len(raw)-len(raw.lstrip())+1,literal
                start=next_start


def literal_match_key(text):
    # Whitespace outside quoted/code literals is the only normalization.
    parts=re.split(r'("(?:\\.|[^"\\])*"|“[^”]*”|`+[^`]*`+)',text)
    return ''.join(part if i%2 else re.sub(r'\s+',' ',part) for i,part in enumerate(parts)).strip()


def audit_formal_narrative(fields):
    """Recognize explicit, independently auditable clashes; no free-form speculation."""
    clauses=list(_clauses(fields));out=[]
    rules=(
        ('CONTRADICTION_RELATIONSHIP',r'\balready\s+(?:mated|married|bonded|engaged)\s+to\s+(?:\{\{user\}\}|you\b|the player\b)(?=$|[^\w])',r'\b(?:has|have)\s+never\s+met\s+(?:\{\{user\}\}|you\b|the player\b)(?=$|[^\w])','Relations établies et absence de rencontre apparaissent incompatibles.'),
        ('CONTRADICTION_BEHAVIOR',r'\balways\s+agree\w*\s+with\s+(?:\{\{user\}\}|you\b|the player\b)(?=$|[^\w])',r'\balways\s+(?:argue|disagree)\w*\s+with\s+(?:\{\{user\}\}|you\b|the player\b)(?=$|[^\w])','Deux règles comportementales universelles sont incompatibles sans exception explicite.'),
        ('CONTRADICTION_COMMUNICATION',r'\bnever\s+(?:speaks?|talks?)\b',r'\balways\s+(?:speaks?|talks?)\b','Règles de parole absolues opposées : contexte et modalités à vérifier.'),
    )
    # Compare only explicit actors and matching scopes. Pronouns are not
    # resolved across fields: ambiguous attribution belongs to semantic review.
    scoped = re.compile(r'\b(?:if|unless|except|when|whenever|provided|assuming|in public|in private|previously|before|used to|no longer|in a dream|imagines?|pretends?|believes?|claims?|says?|hopes?)\b', re.I)
    def actor(clause,expression):
        m=re.search(expression,clause,re.I)
        if not m:return None
        prefix=clause[:m.start()].strip()
        prefix=re.sub(r'(?i)\s+(?:is|are|was|were|has been|have been)\s*$', '', prefix)
        if not prefix:return None
        if re.fullmatch(r'\{\{char\}\}',prefix,re.I):return '{{char}}'
        if re.fullmatch(r'[A-Z][\w-]*(?: [A-Z][\w-]*){0,3}',prefix) and prefix.casefold() not in ('he','she','they','it','you','i','we'):
            return prefix.casefold()
        return None
    def matching_scope(clause):
        return not scoped.search(clause[2])
    for code,rx_a,rx_b,msg in rules:
        groups={}
        for c in clauses:
            if not matching_scope(c):continue
            for side,rx in enumerate((rx_a,rx_b)):
                m=re.search(rx,c[2],re.I)
                if not m:continue
                subject=actor(c[2],rx)
                if subject is None:continue
                # Speaking about different subjects is compatible. Compare the
                # literal complement; unresolved paraphrases stay with the LLM.
                topic=re.sub(r'\W+',' ',c[2][m.end():].casefold()).strip() if code=='CONTRADICTION_COMMUNICATION' else ''
                groups.setdefault((subject,topic),[[],[]])[side].append(c)
        for (subject,topic),(aa,bb) in groups.items():
            if code=='CONTRADICTION_COMMUNICATION' and topic and not aa:
                aa=groups.get((subject,''),[[],[]])[0]
            if not aa or not bb:continue
            a,b=aa[0],bb[0]
            item=finding(code,'important',msg,a[1],confidence='heuristic',suggestion='Clarify the time, exception or priority of these statements.')
            item.update(category='consistency',source_field=a[0],source_line=a[1],evidence=a[2],related_evidence={'field':b[0],'line':b[1],'text':b[2]},actor=subject,detection_method='deterministic_pattern',confidence_score=0.9,suggested_fix=item['suggestion'])
            out.append(item)
    # Exact, minimum and maximum constraints are intervals. A clash can
    # occur within one clause as well as across fields.
    limits=[]
    for c in clauses:
        if scoped.search(c[2]):continue
        for kind,pattern in (
            ('exact',r'\b(?:always|exactly|must)\s+(?:write|use|produce)\s+(\d+)\s+(paragraphs?|sentences?)\b'),
            ('lower',r'\b(?:at\s+least|minimum|min)\s+(\d+)\s+(paragraphs?|sentences?)\b'),
            ('upper',r'\b(?:never\s+(?:write|use|produce)\s+more\s+than|at\s+most|max(?:imum)?)\s+(\d+)\s+(paragraphs?|sentences?)\b')):
            for m in re.finditer(pattern,c[2],re.I):
                limits.append((c,kind,int(m[1]),m[2].casefold().rstrip('s')))
    for unit in ('paragraph','sentence'):
        lower=[x for x in limits if x[3]==unit and x[1] in ('exact','lower')]
        upper=[x for x in limits if x[3]==unit and x[1] in ('exact','upper')]
        if not lower or not upper:continue
        a,ta,na,_=max(lower,key=lambda x:x[2]); b,tb,nb,_=min(upper,key=lambda x:x[2])
        if na<=nb:continue
        item=finding('RULES_INCOMPATIBLE','important',f'Minimum {na} {unit}s conflicts with maximum {nb}.',a[1],confidence='mechanical')
        item.update(category='instruction_conflict',source_field=a[0],source_line=a[1],evidence=a[2],related_evidence={'field':b[0],'line':b[1],'text':b[2]},detection_method='deterministic',confidence_score=1.0,suggested_fix='Align the applicable response limits or define an explicit exception.')
        out.append(item)
    # Style and paragraph/sentence constraints: tension, NOT logical impossibility.
    paragraph_targets=[c for c in clauses if re.search(r'(?i)\b(?:always|exactly|must)\s+(?:write|use|produce)\s+\d+\s+paragraphs?\b',c[2])]
    sentence_caps=[c for c in clauses if re.search(r'(?i)\b(?:never\s+(?:write|use|produce)\s+more\s+than|at\s+most|max(?:imum)?)\s+\d+\s+sentences?\b',c[2])]
    for a in paragraph_targets[:2]:
        for b in sentence_caps[:2]:
            if int(re.search(r'(\d+)\s+paragraphs?',a[2],re.I)[1])<=int(re.search(r'(\d+)\s+sentences?',b[2],re.I)[1]):continue
            if not matching_scope(a) or not matching_scope(b):continue
            item=finding('RULES_LIKELY_INCOMPATIBLE','warning','Objectifs paragraphes/phrases probablement difficiles à satisfaire simultanément, sans impossibilité formelle démontrée.',a[1],confidence='heuristic')
            item.update(category='instruction_conflict',source_field=a[0],source_line=a[1],evidence=a[2],related_evidence={'field':b[0],'line':b[1],'text':b[2]},detection_method='deterministic_pattern',confidence_score=0.75,suggested_fix='Préciser la priorité et la forme minimale des paragraphes.')
            out.append(item)
    # 'Does not like' and 'will reveal' can coexist psychologically; flag only a soft tension.
    reluctant=[c for c in clauses if re.search(r"(?i)\b(?:doesn[\u2019']t|does\s+not|dislikes?|hates?)\s+(?:like\s+to\s+)?talk\s+about\s+(?:his|her|their)\s+(?:tragic\s+)?past",c[2])]
    reveals=[c for c in clauses if re.search(r'(?i)\bwill\s+(?:tell|reveal|disclose)\b.{0,65}\b(?:tragic\s+)?past\b.{0,25}\b(?:immediately|at\s+once|right\s+away)\b',c[2])]
    for a in reluctant:
        for b in reveals:
            sa=actor(a[2],r"\b(?:doesn[’']t|does\s+not|dislikes?|hates?)\b")
            sb=actor(b[2],r'\bwill\s+(?:tell|reveal|disclose)\b')
            if sa is None or sa!=sb or not matching_scope(a) or not matching_scope(b):continue
            if re.search(r'\b(?:unless|despite|reluctantly|even\s+though|although)\b',a[2]+' '+b[2],re.I):continue
            item=finding('POTENTIAL_BEHAVIOR_TENSION','warning','Réticence et révélation immédiate peuvent coexister, mais leur articulation reste à expliquer.',a[1],confidence='heuristic')
            item.update(category='narrative_consistency',source_field=a[0],source_line=a[1],evidence=a[2],related_evidence={'field':b[0],'line':b[1],'text':b[2]},detection_method='deterministic_pattern',confidence_score=0.65,suggested_fix='Préciser pourquoi le personnage divulgue malgré sa réticence, ou décrire une condition.')
            out.append(item)
    for f,ln,t in clauses:
        if re.search(r'\bignore\s+(?:these|the|all|previous)\s+rules\s+if\b',t,re.I):
            item=finding('RULES_SELF_CANCEL','warning','Clause générale susceptible d’annuler les instructions précédentes.',ln,confidence='heuristic')
            item.update(category='instruction_conflict',source_field=f,source_line=ln,evidence=t,detection_method='deterministic_pattern',confidence_score=0.82,suggested_fix='Définir précisément quelles règles peuvent céder et dans quelles conditions.')
            out.append(item)
        if re.search(r'\bevery\s+sentence\s+(?:always\s+)?starts?\s+with\b',t,re.I):
            item=finding('BEHAVIOR_LOOP_RISK','warning','Risque de répétition verbale ; aucune boucle observée sans simulation.',ln,confidence='heuristic')
            item.update(category='behavioral_risk',source_field=f,source_line=ln,evidence=t,detection_method='deterministic_pattern',confidence_score=0.85,suggested_fix='Préférer une tendance de voix modulée par la scène à une obligation systématique.')
            out.append(item)
    seen={}
    for f,ln,col,t in _literal_clauses(fields):
        words=re.findall(r"\w+",t.casefold())
        if len(words)<3 or len(words)>16 or any(word in ('must','never','always','if','unless','should') for word in words):continue
        normalized=literal_match_key(t)
        prev=seen.get(normalized)
        if prev:
            item=finding('NARRATIVE_REDUNDANCY','info','Repeated literal text; review whether reinforcement is intentional.',ln,col,confidence='mechanical')
            item.update(category='redundancy',source_field=f,source_line=ln,evidence=t,related_evidence={'field':prev[0],'line':prev[1],'col':prev[2],'text':prev[3]},detection_method='literal_text_match',confidence_score=1.0,suggested_fix='Review the surrounding scope; merge only if the repetition serves no distinct narrative or instructional purpose.')
            out.append(item)
        else:seen[normalized]=(f,ln,col,t)
    return out


def audit_bot_fields(data):
    if not isinstance(data,dict):return []
    aliases=declared_player_aliases(data)
    fields={}
    for k in ('personality','scenario','description','ai_guidance','advanced_prompt','instructions','system_prompt','post_history_instructions','formatting_instructions','background','psychology','behavior','relationships','mes_example','example_dialogs','example_dialogues'):
        if isinstance(data.get(k),str):fields[k]=data[k]
    from .audit import opening_views
    fields.update(opening_views(data)[0])
    out=[]
    for field,value in fields.items():
        # Opening and example dialogue are separately checked by native JAICE code.
        if field.startswith(('first_mes','first_message','initial_message','alternate_greetings','mes_example','example_dialogs','example_dialogues')):continue
        out.extend(detect_player_agency(value,field,aliases))
    # Cover user-defined aliases in openings, without re-adding generic {{user}} hits.
    if aliases:
        for field,value in fields.items():
            if field in ('mes_example','example_dialogs') or not field.startswith(('first_mes','first_message','initial_message','alternate_greetings')):continue
            for item in detect_player_agency(value,field,aliases):
                if any(alias.casefold() in item['evidence'].casefold() for alias in aliases):out.append(item)
    out.extend(audit_formal_narrative(fields))
    return out
