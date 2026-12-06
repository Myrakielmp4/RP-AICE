"""JAICE's independently implemented JanitorAI tag classifier and recommendation engine.

JanitorAI's Content Rating is NOT a tag and does NOT consume any of the ten slots.
The official taxonomy is user-supplied (2026-11-21); recommendations are evidence-based
proposals, never a claim of platform moderation approval.
"""
from __future__ import annotations
import re
from collections import OrderedDict
from .common import finding

# Exact official display names and concise purposes from the creator-supplied reference.
_OFFICIAL = (
    ('Male', 'Male-presenting character'),
    ('Female', 'Female-presenting character'),
    ('Trans', 'Transgender character'),
    ('Dominant', 'Dominant role / BDSM dynamics'),
    ('Submissive', 'Submissive role / BDSM dynamics'),
    ('Switch', 'Dominant and submissive roles'),
    ('Fictional', 'Fictional character'),
    ('OC', 'Creator original character'),
    ('Smut', 'Primarily sexual content'),
    ('Game', 'From a video game'),
    ('Anime', 'From anime'),
    ('Non-Human', 'Not human'),
    ('AnyPOV', 'Any player point of view'),
    ('MalePOV', 'Male player point of view'),
    ('FemalePOV', 'Female player point of view'),
    ('Dead Dove', 'Sensitive themes requiring specific content warnings'),
    ('Fluff', 'Soft or wholesome themes'),
    ('Multiple', 'Multiple characters'),
    ('Magical', 'Magic or superpowers'),
    ('Villain', 'Villainous character'),
    ('MLM', 'Male-love-male'),
    ('WLW', 'Woman-love-woman'),
    ('Scenario', 'Scenario, simulator or guide bot'),
    ('Hero', 'Heroic character'),
    ('Angst', 'Angsty or moody themes'),
    ('Royalty', 'Royal lineage'),
    ('Monster', 'Monster character'),
    ('Historical', 'Historical period'),
    ('Enemies to Lovers', 'Enemies-to-lovers relationship arc'),
    ('Non-English', 'Primary language is not English'),
    ('Furry', 'Fully anthropomorphic animal-like person'),
    ('Demi-Human', 'Humanoid with animal traits'),
    ('Giant', 'Giant character'),
    ('Non-Binary', 'Non-binary character'),
    ('RPG', 'Roleplaying game scenario'),
    ('Horror', 'Horror theme'),
    ('Monster Girl', 'Female monster character'),
    ('Robot', 'Robot or android'),
    ('Comedy', 'Comedy theme'),
    ('Vampire', 'Vampire character'),
    ('Books', 'From books or literature'),
    ('Pokemon', 'Pokémon-related bot'),
    ('Alien', 'Alien character'),
    ('Detective', 'Detective character'),
    ('Elf', 'Elven character'),
    ('Political', 'Political character; subject to real-person prohibitions'),
    ('OpenAI', 'Designed for OpenAI model compatibility'),
    ('Religion', 'Religious scenario or character'),
    ('Sci-Fi', 'Science fiction'),
    ('Philosophical', 'Philosophical content'),
    ('Assistant', 'Task assistant'),
)
OFFICIAL = OrderedDict(_OFFICIAL)
OFFICIAL_BY_KEY = {name.casefold():name for name in OFFICIAL}
ALIASES = {'pokémon':'Pokemon'}
RATINGS = {'limited':'Limited', 'limitless':'Limitless'}
MAX_TAGS=10


def canonical_tag(tag):
    if not isinstance(tag,str):raise ValueError('Tag texte attendu')
    name=tag.strip()
    if not name or len(name)>60 or ',' in name or '\n' in name or '\r' in name:
        raise ValueError('Tag non vide, sans virgule, de 60 caractères maximum')
    return OFFICIAL_BY_KEY.get(name.casefold(),ALIASES.get(name.casefold(),name))


def separate_rating(tags,content_rating,*,allow_unknown=False):
    """Move legacy rating labels out of tags; reject ambiguous/conflicting ratings.

    Does not limit the number of tags until AFTER rating labels are removed.
    """
    if content_rating in (None,'') and allow_unknown:
        rating=None
    elif not isinstance(content_rating,str) or content_rating.casefold() not in RATINGS:
        raise ValueError('Content rating : Limited ou Limitless requis')
    else:
        rating=RATINGS[content_rating.casefold()]
    if not isinstance(tags,list):raise ValueError('Tags : liste attendue')
    selected=[];embedded=set();seen=set()
    for raw in tags:
        name=canonical_tag(raw)
        if name.casefold() in RATINGS:
            embedded.add(RATINGS[name.casefold()])
            continue
        key=name.casefold()
        if key in seen:raise ValueError('Tags répétés : '+name)
        selected.append(name);seen.add(key)
    if len(embedded)>1 or embedded and rating is not None and rating not in embedded:
        raise ValueError('Content rating contradictoire entre Tags et Content rating')
    if embedded and rating is None:rating=next(iter(embedded))
    if rating is None:rating='Unspecified'
    if len(selected)>MAX_TAGS:raise ValueError('10 tags maximum, hors Content rating')
    return selected,rating


def catalog():
    return {'content_ratings':['Limited','Limitless'],'rating_separate':True,
            'max_tags':MAX_TAGS,'official_tags':dict(OFFICIAL),
            'custom_tags_allowed':True,
            'custom_tag_roles':['Content Warning / CW','description précise','univers partagé'],
            'source':'Liste fournie par le créateur (2026-11-21)',
            'scope':'Les tags ne remplacent pas les Content Warnings visibles dans les guidelines'}


def _sections(bot):
    from .audit import opening_views,example_views
    values=[bot.get(k,'') for k in ('personality','scenario','advanced_prompt','post_history_instructions')]
    values.extend(text for _,text in opening_views(bot)[0])
    values.extend(text for _,text,_ in example_views(bot))
    return '\n'.join(x for x in values if isinstance(x,str))


def _warnings_from_bot(bot):
    # Match the same themes that the mandatory content-guidelines engine checks.
    from .policy import SENSITIVE,NON_DOVE,positive_match
    private=_sections(bot)
    themes=[]
    for name,rx in {**SENSITIVE,**NON_DOVE}.items():
        if positive_match(re.compile(rx,re.I),private):themes.append(name)
    mandatory=[name for name in themes if name in SENSITIVE]
    return themes,mandatory


def analyze_tags(bot):
    """Structural and editorial findings, not an inferred moderation decision."""
    if not isinstance(bot,dict):return {'ready':False,'findings':[finding('TAG_INVALID','blocking','Fiche non objet')], 'tags':[]}
    raw=bot.get('tags',[]);rating=bot.get('content_rating')
    findings=[]
    # Strict authoring validation must not destroy the review inventory. Keep
    # valid distinct tags even when another field or the overall list is invalid.
    tags=[]; embedded=set(); seen=set(); errors=[]
    if not isinstance(raw,list):
        errors.append('Tags : liste attendue')
    else:
        for i,value in enumerate(raw):
            try:name=canonical_tag(value)
            except ValueError as exc:
                errors.append(f'Tags[{i}]: {exc}');continue
            key=name.casefold()
            if key in RATINGS:
                embedded.add(RATINGS[key]);continue
            if key in seen:
                errors.append('Tags répétés : '+name);continue
            seen.add(key);tags.append(name)
    canonical_rating='Unspecified'
    if rating not in (None,''):
        if isinstance(rating,str) and rating.casefold() in RATINGS:
            canonical_rating=RATINGS[rating.casefold()]
        else:errors.append('Content rating : Limited ou Limitless requis')
    if len(embedded)>1 or (embedded and canonical_rating!='Unspecified' and canonical_rating not in embedded):
        errors.append('Content rating contradictoire entre Tags et Content rating')
        canonical_rating='Unspecified'
    elif len(embedded)==1 and rating in (None,''):
        canonical_rating=next(iter(embedded))
    if embedded:
        findings.append(finding('TAG_RATING_IN_TAGS','important','Limited et Limitless doivent figurer dans Content rating, pas dans Tags',confidence='structural'))
    if len(tags)>MAX_TAGS:errors.append('10 tags maximum, hors Content rating')
    for message in errors:
        findings.append(finding('TAG_INVALID','blocking',message,confidence='structural'))
    if isinstance(raw,list) and tags!=raw:
        findings.append(finding('TAG_CANONICALIZATION','info','Review tag normalization; raw entries remain available.',confidence='structural'))
    chosen=set(tags)
    if canonical_rating=='Unspecified' and chosen.intersection({'Smut','MLM','WLW','Enemies to Lovers'}):
        findings.append(finding('TAG_RATING_UNKNOWN','important','Le JSON ne déclare pas le Content Rating : le type Limited/Limitless doit être confirmé, pas supposé',confidence='structural'))
    if canonical_rating=='Limited':
        for explicit in ('Smut','MLM','WLW','Enemies to Lovers'):
            if explicit in chosen:
                findings.append(finding('TAG_RATING_MISMATCH','blocking',f'{explicit} implique une dimension sexuelle ou romantique, incompatible avec le rating Limited',confidence='structural'))
        for ambiguous in ('Dominant','Submissive','Switch'):
            if ambiguous in chosen:
                findings.append(finding('TAG_RATING_REVIEW','important',f'{ambiguous} évoque généralement une dynamique BDSM : vérifier le rating et le contexte',confidence='heuristic'))
    pov=chosen.intersection({'AnyPOV','MalePOV','FemalePOV'})
    if len(pov)>1:
        findings.append(finding('TAG_POV_CONFLICT','important','Tags POV contradictoires : '+', '.join(sorted(pov)),confidence='structural'))
    if 'Furry' in chosen and 'Demi-Human' in chosen:
        findings.append(finding('TAG_SPECIES_REVIEW','important','Furry et Demi-Human décrivent deux catégories distinctes : vérifier les espèces',confidence='heuristic'))
    if {'Dominant','Submissive','Switch'} <= chosen:
        findings.append(finding('TAG_DYNAMIC_REDUNDANCY','warning','Switch peut rendre Dominant et Submissive redondants ; vérifier l’intention',confidence='editorial'))
    return {'ready':not any(f['severity']=='blocking' for f in findings), 'tags':tags,
            'raw_tags':raw,'raw_content_rating':rating,'content_rating':canonical_rating,'official':[t for t in tags if t in OFFICIAL],
            'custom':[t for t in tags if t not in OFFICIAL],
            'used':len(tags),'remaining':MAX_TAGS-len(tags),'findings':findings,
            'max_tags':MAX_TAGS,'rating_counts_toward_tags':False,
            'moderation_approved':False}


def recommend_tags(bot):
    """Non-destructive tag proposal with evidence and no fabricated setting details."""
    base=analyze_tags(bot)
    raw=base['tags']
    suggested_official=[];suggested_custom=[];reasons={};themes,required=_warnings_from_bot(bot)
    def propose(value,reason):
        name=canonical_tag(value)
        if name.casefold() in RATINGS:return  # Rating never becomes a tag, even if given as theme/world.
        if name in raw or name in suggested_official or name in suggested_custom:return
        (suggested_official if name in OFFICIAL else suggested_custom).append(name)
        reasons[name]=reason
    if required:
        propose('Dead Dove','Thème sensible dans les champs narratifs : '+', '.join(required))
    if bot.get('bot_kind')=='duo' or isinstance(bot.get('characters'),list) and len(bot['characters'])>1:
        propose('Multiple','Plusieurs personnages déclarés')
    if bot.get('bot_kind')=='world' or bot.get('scenario_bot') is True:
        propose('Scenario','Bot explicitement décrit comme narrateur/scénario')
    if str(bot.get('pov','')).casefold()=='any':propose('AnyPOV','POV indiqué comme libre')
    if str(bot.get('origin','')).casefold() in ('original','oc'):
        propose('OC','Création explicitement originale')
    if str(bot.get('language','')).casefold() not in ('','en','eng','english'):
        propose('Non-English','Langue principale explicitement fournie')
    from .policy import visible
    visible_text=visible(bot.get('bio_html',''))
    for theme in themes:
        # Never claim a theme is missing when already explicitly warned in public.
        rx=re.compile(r'(?i)\b'+re.escape(theme)+r'\b')
        already=any(x.casefold()==theme.casefold() or x.casefold().startswith(('cw:','warning:','content warning:')) and rx.search(x) for x in raw)
        already|=bool(re.search(r'(?i)(?:\bCW\s*:|content warnings?\s*:|avertissements?\s*:).{0,160}\b'+re.escape(theme)+r'\b',visible_text))
        if not already:propose('CW: '+theme,'Avertissement explicite pour le thème détecté : '+theme)
    editorial_themes=bot.get('themes',[])
    if isinstance(editorial_themes,list):
        for theme in editorial_themes:
            if isinstance(theme,str) and theme.strip() and len(theme.strip())<=60:
                propose(theme.strip(),'Thème descriptif fourni explicitement')
    world=bot.get('world') or bot.get('setting_name')
    if isinstance(world,str) and world.strip() and len(world.strip())<=60:
        propose(world.strip(),'Nom d’univers fourni explicitement')
    proposed=list(raw);not_added=[]
    # Mandatory official label gets the earliest free slot, followed by specific CW, then setting.
    for name in suggested_official+suggested_custom:
        if base['ready'] and len(proposed)<MAX_TAGS:proposed.append(name)
        else:not_added.append(name)
    return {**base, 'recommended_official':suggested_official,
            'recommended_custom':suggested_custom,'proposed_tags':proposed,
            'not_added':not_added,'reasons':reasons,'proposal_requires_review':not base['ready'],
            'warning_themes':themes,'mandatory_dead_dove_themes':required,
            'action_when_full':'Ne jamais supprimer silencieusement les tags : ajouter les CW au Bio.html ou revoir manuellement les tags',
            'proposed_rating':base['content_rating']}
