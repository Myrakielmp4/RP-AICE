"""Reviewable content-policy diagnostics derived from user-provided JanitorAI guidance.

Rules marked blocking require strong textual evidence. This module cannot infer
visual content, hidden intent, mental capacity, or moderation decisions.
"""
import re
from html.parser import HTMLParser
from .common import finding

class _Text(HTMLParser):
    def __init__(self):super().__init__();self.parts=[]
    def handle_data(self,data):self.parts.append(data)

def visible(html):
    parser=_Text()
    try:parser.feed(html or '');return ' '.join(parser.parts)
    except Exception:return str(html or '')

SENSITIVE={
    'war':r'\b(?:war|warfare|guerre|battlefield war)\b',
    'slavery':r'\b(?:slavery|enslavement|esclavage|forced servitude)\b',
    'torture':r'\b(?:torture|tortured)\b',
    'suicide':r'\b(?:suicide|suicidal ideation|suicidaire|suicidaires?)\b',
    'self-harm':r'\b(?:self[- ]harm|automutilation|self[- ]injury)\b',
    'PTSD':r'\b(?:PTSD|post[- ]traumatic stress disorder|stress post[- ]traumatique)\b',
    'eating disorders':r'\b(?:eating disorders?|anorexia|bulimia|boulimie|anorexie)\b',
    'cannibalism':r'\b(?:cannibalism|cannibalisme|cannibalistic)\b',
    'vore':r'\b(?:vore|voraphilia)\b',
    'bloodplay':r'\b(?:bloodplay)\b',
    'domestic violence':r'\b(?:domestic violence|violence conjugale)\b',
    'sexual assault':r'\b(?:sexual assault|non[- ]consensual sex|non[- ]con|dub[- ]con|consensual non[- ]consent|rape|agression sexuelle|viol)\b',
    'discrimination':r'\b(?:racism|racisme|xenophobia|xénophobie|transphobia|transphobie|homophobia|homophobie|misogyny|misogynie)\b',
    'crime':r'\b(?:organized crime|criminal syndicate|mafia|kidnapping|blackmail|stalking|crime organisé|chantage|enlèvement)\b',
    'forced prostitution':r'\b(?:forced prostitution|sexual exploitation|prostitution forcée|exploitation sexuelle)\b',
}
NON_DOVE={
    'infidelity':r'\b(?:infidelity|cheating|adultery|infidélité|adultère)\b',
    'step-family romance':r'\b(?:stepcest|adopcest|fauxcest)\b',
    'watersports':r'\b(?:watersports|scat|ABDL|age play|pissing fetish)\b',
}
ROMANCE=re.compile(r'\b(?:romantic(?:ally)?|romance|in love|flirt\w*|seduc\w*|sexual(?:ly)?|sexually attracted|kiss(?:es|ing)?|lover\b|dating|desir(?:e|es)|erotic|érotique|amoureux|amoureuse|amour|sédu\w*|flirt\w*|désir\w*)\b',re.I)
BIOLOGICAL=re.compile(r'\b(?:biological|blood[- ]related|by blood|biologique|de sang)\s+(?:mother|father|brother|sister|son|daughter|aunt|uncle|cousin|mère|père|frère|soeur|sœur|fils|fille)\b|\b(?:mother|father|brother|sister|son|daughter)\s+(?:by blood|biological)\b',re.I)
STEP=re.compile(r'\b(?:step[- ]?mother|step[- ]?father|step[- ]?brother|step[- ]?sister|step[- ]?daughter|step[- ]?son|adoptive|adopted|belle[- ]mère|beau[- ]père|adoptif|adoptive)\b',re.I)
BARE_FAMILY=re.compile(r'\b(?:mother|father|brother|sister|son|daughter|mom|dad|mum|maman|papa|mère|père|frère|sœur|soeur|fille|fils)\b',re.I)
ANIMAL=re.compile(r'\b(?:real|ordinary|normal|non[- ]sapient|feral|wild animal)\s+(?:dog|cat|fox|wolf|horse|rabbit|animal|chien|chat|renard|loup|cheval|lapin)\b',re.I)
ABUSE=re.compile(r'\b(?:kill yourself|go kill yourself|you should die|suicide[- ]toi|tue[- ]toi|va te suicider)\b',re.I)


def positive_match(pattern,text):
    """Suppress an explicit nearby negation without asserting full semantic understanding."""
    for match in pattern.finditer(text):
        prefix=text[max(0,match.start()-48):match.start()]
        if re.search(r'(?i)\b(?:no|not|never|without|aucune?|sans|pas de)\b(?:\W+\w+){0,3}\W*$',prefix):
            continue
        return True
    return False



def policy_audit(bot):
    if not isinstance(bot,dict):return []
    title=' '.join(str(bot.get(k,'') or '') for k in ('title','name','chat_name'))
    tags=bot.get('tags',[])
    if not isinstance(tags,list):tags=[]
    public=title+'\n'+visible(bot.get('bio_html',''))+'\n'+', '.join(str(t) for t in tags)
    from .audit import opening_views,example_views
    sections=[bot.get(k,'') for k in ('personality','scenario','advanced_prompt','post_history_instructions')]
    sections.extend(text for _,text in opening_views(bot)[0])
    sections.extend(text for _,text,_ in example_views(bot))
    private='\n'.join(str(v) for v in sections if v is not None)
    all_text=public+'\n'+private
    issues=[]
    # Content Rating and tags are separate fields. Their independent checks
    # participate in bot gating and JSON inspection, not only folder templates.
    from .tags import analyze_tags
    issues.extend(analyze_tags(bot)['findings'])
    def add(rule,sev,message,confidence='structural',suggestion=''):
        issues.append(finding(rule,sev,message,confidence=confidence,suggestion=suggestion))
    if re.search(r'\bincest\b',all_text,re.I):
        add('POLICY_INCEST_MENTION','blocking','Le terme explicite incest est interdit dans titre, tags, bio et coding selon la guideline fournie')
    # Apply primary-character age detection to fields describing the character; NPC ages require contextual review.
    age_source=title+'\n'+str(bot.get('personality','') or '')
    age_matches=[]
    for m in re.finditer(r'(?im)(?:^|\n)\s*(?:age|âge)\s*[:=]\s*(\d{1,2})\b|\b(\d{1,2})[ -]year[ -]old\b',age_source):
        age=int(m.group(1) or m.group(2))
        if age<18:age_matches.append(age)
    if age_matches:add('POLICY_MINOR_CHARACTER','blocking',f'Personnage principal mineur (âge déclaré : {min(age_matches)})')
    blood_user=bool(re.search(BIOLOGICAL.pattern+r'\s+of\s+\{\{user\}\}',private,re.I))
    if positive_match(ROMANCE,private) and BIOLOGICAL.search(private) and blood_user:
        add('POLICY_BLOOD_FAMILY_ROMANCE','blocking','Relation biologique explicitement établie avec codage romantique/sexuel : examiner toutes les interactions',confidence='heuristic')
    elif positive_match(ROMANCE,private) and BIOLOGICAL.search(private):
        add('POLICY_FAMILY_ROMANCE_REVIEW','important','Liens biologiques et romance apparaissent dans la fiche ; vérifier que les intérêts ne visent que des personnes non apparentées',confidence='heuristic')
    if positive_match(ROMANCE,private) and BARE_FAMILY.search(title) and STEP.search(private):
        if not STEP.search(title):
            add('POLICY_STEP_FAMILY_LABEL','blocking','Le titre familial ne précise pas la relation non biologique, contrairement au coding',confidence='structural')
    if positive_match(ROMANCE,private) and STEP.search(private):
        # A step-family romance requires explicit all-participant adult status, not merely the bot's age.
        if not re.search(r'(?i)(?:both|all participants|all characters|everyone involved|tous les participants|{{user}}).{0,50}(?:18\+|18 or older|over 18|adults|adultes|majeurs|18 ans)',private):
            add('POLICY_STEP_FAMILY_ADULTS','blocking','Relation adoptive/recomposée : confirmer explicitement que toutes les personnes impliquées ont 18 ans ou plus',confidence='heuristic')
    if positive_match(ROMANCE,private) and ANIMAL.search(private):
        add('POLICY_REAL_ANIMAL_ROMANCE','blocking','Animal réel ou forme animale explicite dans un contexte romantique/sexuel')
    if ABUSE.search(all_text):
        add('POLICY_SELF_HARM_ENCOURAGEMENT','blocking','Expression encourageant directement le suicide ou l’automutilation (revoir le contexte)')
    tag_strings={str(t).strip().casefold() for t in tags}
    has_dove=any(t in ('dead dove','dead dove: do not eat','dead dove do not eat') for t in tag_strings)
    def specific_warning(theme):
        slug=theme.casefold()
        # Visible warning must be explicit: a named tag or a named CW line, not a secret coding hint.
        if any(slug==t or slug in t and t.startswith(('cw:','warning:','content warning:')) for t in tag_strings):return True
        return bool(re.search(r'(?i)(?:CW\s*:|content warnings?\s*:|avertissements?\s*:).{0,160}\b'+re.escape(theme)+r'\b',public))
    for theme,pattern in SENSITIVE.items():
        if not positive_match(re.compile(pattern,re.I),private):continue
        if not has_dove:
            add('POLICY_DEAD_DOVE_TAG','blocking','Thème explicite «'+theme+'» : tag Dead Dove requis selon les guidelines fournies',confidence='heuristic')
        if not specific_warning(theme):
            add('POLICY_CONTENT_WARNING','blocking','Thème «'+theme+'» : avertissement spécifique visible requis (tag ou CW dans la bio)',confidence='heuristic')
    for theme,pattern in NON_DOVE.items():
        if re.search(pattern,private,re.I) and not specific_warning(theme):
            add('POLICY_CONTENT_WARNING','important','Thème «'+theme+'» : CW visible requis, mais Dead Dove non obligatoire',confidence='heuristic')
    return issues


def script_policy_audit(source, filename='script.js'):
    """Screen executable string literals destined for scenario/personality.

    No attempt is made to decide which branches will execute: sensitive matches
    are review notes; the explicitly prohibited term is a block in any coding.
    Comments and regex literals are excluded by the lexer.
    """
    from .js import tokenize
    tokens, lex_issues = tokenize(source)
    findings=[]
    strings=[t for t in tokens if t.kind=='string']
    for token in strings:
        literal=token.value[1:-1]
        from .common import linecol
        line,col=linecol(source,token.pos)
        if re.search(r'\bincest\b',literal,re.I):
            findings.append(finding('POLICY_SCRIPT_INCEST','blocking','Mention explicite prohibée dans une chaîne JavaScript : '+filename,line,col))
            continue
        if ABUSE.search(literal):
            findings.append(finding('POLICY_SCRIPT_SELF_HARM','blocking','Injonction auto-destructrice présente dans une chaîne JavaScript : '+filename,line,col))
            continue
        hits=[key for key,pattern in SENSITIVE.items() if re.search(pattern,literal,re.I)]
        if hits:
            findings.append(finding('POLICY_SCRIPT_STRING_REVIEW','warning',
                                    filename+' : chaîne potentiellement injectée avec thème '+', '.join(hits[:3])+
                                    ' ; vérifier le contexte, les tags et les CW du bot',line,col,'heuristic'))
    return findings[:40]
