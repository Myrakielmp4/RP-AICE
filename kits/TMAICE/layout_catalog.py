"""Optional assistant-side typed public presentation, not a platform runtime."""
from copy import deepcopy
from datetime import date
import html,re
from public_layout import _theme,_counts,_md

# Roles describe copy, not native fields. Explicit order and identity are retained.
KINDS={
 'character':('identity','premise','player_role','relationship','scenario','play_style','openings','features','mechanics','warnings','credits','authors_notes'),
 'group':('premise','cast','player_role','relationships','scenario','play_style','openings','features','mechanics','warnings','credits','authors_notes'),
 'world':('premise','universe','locations','factions','cast','player_role','scenario','play_style','openings','features','mechanics','warnings','credits','authors_notes'),
 'scenario':('premise','setting','stakes','cast','player_role','scenario','choices','openings','play_style','features','mechanics','warnings','credits','authors_notes'),
 'collection':('premise','universe','items','navigation','warnings','credits','authors_notes'),
 'post':('premise','updates','items','call_to_action','warnings','credits','authors_notes'),
}
REQUIRED={'character':('identity','premise'),'group':('cast',),'world':('universe','player_role'),'scenario':('stakes','scenario'),'collection':('items',),'post':('updates',)}
# Route keys are internal names. They do not invent schema keys or grant entitlement.
ROUTES={
 ('janitor','character.bio'):(('character','group','world','scenario'),('html','markdown','text')),
 ('saucepan','companion.long_description'):(('character','group','world','scenario'),('markdown','text')),
 ('saucepan','collection.copy'):(('collection',),('markdown','text')),
 ('saucepan','post.copy'):(('post',),('markdown','text')),
 ('vflip','character.bio'):(('character','group','scenario'),('markdown','text')),
 ('vflip','world.public_copy'):(('world',),('text',)),
 ('vflip','post.public_copy'):(('post',),('text',)),
 ('sillytavern','card.creator_notes'):(('character','group','world','scenario'),('html','markdown','text')),
}
ROUTES.update({('aicharactercards', 'listing.copy'): (('character', 'group', 'world', 'scenario'), ('text',)), ('aicharactercards', 'portable.notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('aidungeon', 'adventure.description'): (('scenario', 'world'), ('text',)), ('agnai', 'character.description'): (('character', 'group', 'scenario'), ('text',)), ('agnai', 'card.creator_notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('airevival', 'hub.description'): (('character',), ('text',)), ('animegf', 'character.description'): (('character', 'group', 'scenario'), ('text',)), ('characteragent', 'card.creator_notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('chub', 'card.creator_notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('clankworld', 'about.copy'): (('character', 'group'), ('text',)), ('crushon', 'character.introduction'): (('character', 'group'), ('text',)), ('charsnap', 'creator.memo'): (('character', 'group', 'scenario'), ('text',)), ('charactertavern', 'character.description'): (('character', 'group', 'scenario'), ('text',)), ('chartale', 'character.description'): (('character', 'group'), ('text',)), ('chartale', 'world.description'): (('world',), ('text',)), ('chatterui', 'card.creator_notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('caveduck', 'character.creator_comment'): (('character', 'group', 'world', 'scenario'), ('html', 'markdown', 'text')), ('charactervault', 'card.preview_copy'): (('character', 'group', 'world', 'scenario'), ('text',)), ('dreamgen', 'scenario.preview'): (('scenario',), ('text',)), ('dreamgen', 'opening.description'): (('scenario',), ('text',)), ('errata', 'story.synopsis'): (('scenario', 'world'), ('text',)), ('fictionlab', 'scenario.public_copy'): (('scenario',), ('text',)), ('hammerai', 'character.summary'): (('character', 'group', 'scenario'), ('text',)), ('harpy', 'character.description'): (('character', 'group'), ('text',)), ('moescape', 'character.public_copy'): (('character', 'group', 'scenario'), ('text',)), ('muahai', 'manual.public_copy'): (('character',), ('text',)), ('rinchat', 'character.synopsis'): (('character', 'group', 'scenario'), ('text',)), ('risuai', 'realm.description'): (('character', 'group', 'world', 'scenario'), ('markdown', 'text')), ('risuai', 'card.creator_notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('spicychat', 'character.description'): (('character', 'group'), ('text',)), ('scyllachat', 'library.public_copy'): (('character', 'group', 'world', 'scenario'), ('text',)), ('scyllachat', 'card.creator_notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('tipsy', 'character.role_summary'): (('character', 'group'), ('text',)), ('talemate', 'manual.scene_pitch'): (('scenario',), ('text',)), ('tavernstudio', 'card.creator_notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('tavernai', 'card.creator_notes'): (('character', 'group', 'world', 'scenario'), ('text',)), ('wyvern', 'card.public_copy'): (('character', 'group', 'scenario'), ('text',)), ('wyvern', 'story.edition_copy'): (('scenario',), ('text',)), ('wyvern', 'lorebook.description'): (('world',), ('text',)), ('xchar', 'character.description'): (('character',), ('text',))})
SUBSETS={'html':'passive-inline-v1','markdown':'headings-v1'}
WEIGHTS={'hierarchy':15,'readability':15,'universe_fit':10,'information':15,'mobile':15,'desktop':10,'native_readback':10,'rights_and_warnings':10}
def _clean(v):
    if not isinstance(v,str) or not v.strip():raise ValueError('nonempty public text required')
    return v.strip()
def _date(v):
    if not isinstance(v,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',v):raise ValueError('ISO date required')
    return date.fromisoformat(v).isoformat()
def _validate(d):
    if not isinstance(d,dict) or set(d)!={'kind','title','hook','blocks'} or d['kind'] not in KINDS:raise ValueError('invalid public document')
    title,hook=_clean(d['title']),_clean(d['hook']);blocks=d['blocks'];rows=[];ids=set()
    if not isinstance(blocks,list):raise ValueError('blocks must be ordered list')
    for b in blocks:
        if not isinstance(b,dict) or set(b)!={'id','role','heading','text'} or b['role'] not in KINDS[d['kind']]:raise ValueError('invalid block')
        i=_clean(b['id']);heading=_clean(b['heading']);text=_clean(b['text'])
        if not re.fullmatch(r'[A-Za-z0-9_-]+',i) or i in ids:raise ValueError('invalid or duplicate block identity')
        ids.add(i);rows.append({'id':i,'role':b['role'],'heading':heading,'text':text})
    return title,hook,rows

def compose(data,*,platform,field,as_of,requested='text',evidence=None,theme='neutral',density='cards',limit=None,unit='codepoints'):
    """Produce static copy; exact-field/date/subset/free evidence is caller-reviewed."""
    title,hook,rows=_validate(data);today=_date(as_of)
    if (platform,field) not in ROUTES:raise ValueError('no supported public route')
    kinds,modes=ROUTES[(platform,field)]
    if data['kind'] not in kinds:raise ValueError('kind incompatible with route')
    if requested not in ('html','markdown','text') or density not in ('cards','compact'):raise ValueError('invalid format or density')
    if unit not in ('codepoints','utf16','utf8') or (limit is not None and (type(limit) is not int or limit<0)):raise ValueError('invalid size constraint')
    t,ratio=_theme(theme);es=evidence or []
    if not isinstance(es,list):raise ValueError('evidence must be a list')
    def verified(mode):
        return mode=='text' or any(isinstance(e,dict) and e.get('platform')==platform and e.get('field')==field and e.get('date')==today and e.get('mode')==mode and e.get('subset')==SUBSETS.get(mode) and e.get('free') is True and isinstance(e.get('source'),str) and e['source'].strip() for e in es)
    def render(mode,style):
        if mode=='text':return '\n\n'.join([title,hook]+[b['heading']+'\n'+b['text'] for b in rows])
        if mode=='markdown':return '\n\n'.join(['# '+_md(title),_md(hook)]+['## '+_md(b['heading'])+'\n\n'+_md(b['text']) for b in rows])
        esc=lambda s:html.escape(s).replace('\n','<br>')
        bg,panel,fg,accent,font=(t[k] for k in ('bg','panel','text','accent','font'));radius=t['radius']
        shell=f'background-color:{bg};color:{fg};font-family:{font};line-height:1.55;border-radius:{radius}px;padding:12px;overflow-wrap:anywhere;'
        heading=f'color:{accent};font-weight:bold;'
        card=f'background-color:{panel};border:1px solid {accent};border-radius:{radius}px;padding:12px;margin:0 0 10px;'
        chunks=[f'<div style="{shell}"><p style="{heading}font-size:1.5em;margin:0;">{esc(title)}</p><p>{esc(hook)}</p>']
        for b in rows:
            h,v=esc(b['heading']),esc(b['text'])
            if style=='cards':chunks.append(f'<div style="{card}"><p style="{heading}margin:0 0 6px;">{h}</p><p style="margin:0;">{v}</p></div>')
            else:chunks.append(f'<p style="{heading}border-top:1px solid {accent};padding-top:6px;">{h}</p><p>{v}</p>')
        return ''.join(chunks)+'</div>'
    order={'html':('html','markdown','text'),'markdown':('markdown','text'),'text':('text',)}[requested]
    candidates=[]
    for mode in order:
        if mode not in modes or not verified(mode):continue
        styles=('cards','compact') if mode=='html' and density=='cards' else (('compact',) if mode=='html' else ('plain',))
        for style in styles:
            out=render(mode,style);counts=_counts(out);candidates.append((mode,style,out,counts))
    selected=next((x for x in candidates if limit is None or x[3][unit]<=limit),candidates[-1]);mode,style,out,counts=selected
    roles={b['role'] for b in rows};missing=[r for r in REQUIRED[data['kind']] if r not in roles]
    if data['kind']=='group' and sum(b['role']=='cast' for b in rows)<2 and 'cast' not in missing:missing.append('second_cast_member')
    status='BLOCKED_LENGTH' if limit is not None and counts[unit]>limit else ('PROVISIONAL' if missing or limit is None or mode!=requested else 'STATIC_CANDIDATE')
    return {'output':out,'mode':mode,'requested':requested,'density':style,'kind':data['kind'],'platform':platform,'field':field,'counts':counts,'limit':limit,'unit':unit,'status':status,'block_ids':[b['id'] for b in rows],'missing_roles':missing,'contrast_min':round(ratio,2) if mode=='html' else None,'native_verified':False,'free_release_certified':False,'fallback_reason':None if mode==requested and (mode!='html' or style==density) else 'mode unsupported/unverified or source budget required simpler layout','manual_literal_copy':mode=='text'}

def assess(candidate,observations):
    """Evidence-based separate presentation rubric; no invented grades or native approval."""
    if not isinstance(observations,dict) or set(observations)-set(WEIGHTS):raise ValueError('unknown review dimension')
    score=0;unknown=100;details={}
    for key,weight in WEIGHTS.items():
        if key not in observations:details[key]={'weight':weight,'grade':None,'reason':'Not inspected'};continue
        o=observations[key]
        if not isinstance(o,dict) or set(o)!={'grade','reason'} or type(o['grade']) is not int or o['grade'] not in (0,1,2):raise ValueError('grade must be 0, 1 or 2')
        reason=_clean(o['reason']);score+=weight*o['grade']/2;unknown-=weight;details[key]={'weight':weight,'grade':o['grade'],'reason':reason}
    return {'score':score if unknown==0 else None,'known_points':score,'unknown_weight':unknown,'dimensions':details,'status':candidate['status'],'native_certified':False,'free_release_certified':False}

def transfer(data,*,source_mode,source_theme,assets=None,source_density='cards',**destination):
    """Transfer explicitly approved structured public copy only; never parse arbitrary HTML."""
    if source_mode not in ('html','markdown','text') or source_density not in ('cards','compact','plain'):raise ValueError('invalid source format')
    _theme(source_theme);source=deepcopy(data);candidate=compose(data,**destination);loss=[]
    if candidate['mode']!=source_mode:loss.append('format')
    if source_mode=='html' and candidate['mode']!='html':loss.extend(['palette','card_geometry','typography'])
    elif source_mode=='html' and candidate['mode']=='html':
        if _theme(source_theme)[0]!=_theme(destination.get('theme','neutral'))[0]:loss.append('theme')
        if candidate['density']!=source_density:loss.append('card_geometry')
    pending=[];seen=set()
    if assets is not None and not isinstance(assets,list):raise ValueError('assets must be a list')
    for a in assets or []:
        if not isinstance(a,dict) or set(a)!={'id','type','description'} or a['type'] not in ('image','link','media','custom_markup'):raise ValueError('invalid asset witness')
        i=_clean(a['id']);_clean(a['description'])
        if i in seen:raise ValueError('duplicate asset identity')
        seen.add(i);pending.append(deepcopy(a))
    # Text remains represented; unresolved assets may carry semantic information, so don't certify equivalence.
    return {'source':source,'candidate':candidate,'visual_losses':loss,'semantic_losses':[],'unresolved_assets':pending,'semantic_equivalence_verified':False,'status':'BLOCKED_LENGTH' if candidate['status']=='BLOCKED_LENGTH' else 'PROVISIONAL','native_verified':False,'destination_review_required':True}
