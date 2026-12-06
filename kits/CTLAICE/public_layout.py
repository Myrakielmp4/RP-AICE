"""Optional host-side public-copy renderer. No publishing or native approval."""
import html,re

SECTIONS={'premise':'Premise','universe':'Universe','cast':'Cast','player_role':'Your role','scenario':'Starting situation','play_style':'Play style','features':'Features','openings':'Openings','mechanics':'Mechanics','warnings':'Content warnings','credits':'Credits','authors_notes':"Author’s notes"}
THEMES={
 'cozy':('#232B25','#303A31','#F7F1DE','#C8E6AF',18,'sans-serif'),
 'industrial':('#151A20','#232C35','#F3F4F6','#F2C46D',2,'monospace'),
 'fantasy':('#211B2C','#30283E','#F8F1DE','#E7C589',14,'serif'),
 'cyberpunk':('#141827','#21243B','#F4F5FF','#75F0DA',4,'monospace'),
 'horror':('#211719','#322428','#F7EBE8','#FFB6A9',3,'serif'),
 'romance':('#32212D','#473142','#FFF0F7','#F5B9DA',24,'serif'),
 'oceanic':('#142A35','#203E4D','#F1FAFF','#A8E8E7',16,'sans-serif'),
 'comedy':('#302A20','#433B2C','#FFF9EA','#FFD67A',22,'sans-serif'),
 'neutral':('#20252B','#30363D','#F4F5F7','#B9DBFF',8,'sans-serif')}
KEYS=('bg','panel','text','accent','radius','font')
def _lum(c):
    rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)];v=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb];return sum(a*b for a,b in zip(v,(.2126,.7152,.0722)))
def _theme(t):
    if isinstance(t,str) and t in THEMES:t=dict(zip(KEYS,THEMES[t]))
    if not isinstance(t,dict) or set(t)!=set(KEYS):raise ValueError('invalid theme')
    if any(not isinstance(t[k],str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}',t[k]) for k in KEYS[:4]):raise ValueError('invalid colors')
    if type(t['radius']) is not int or not 0<=t['radius']<=32 or t['font'] not in ('serif','sans-serif','monospace'):raise ValueError('invalid theme geometry')
    ratios=[(max(_lum(t[a]),_lum(t[b]))+.05)/(min(_lum(t[a]),_lum(t[b]))+.05) for a in ('text','accent') for b in ('bg','panel')]
    if min(ratios)<4.5:raise ValueError('insufficient contrast')
    return t,min(ratios)
def _counts(s):return {'codepoints':len(s),'utf16':len(s.encode('utf-16-le'))//2,'utf8':len(s.encode('utf-8'))}
def _md(s):
    # Escape user markup, not generated headings; prevent literal HTML and autolinks.
    s=html.escape(s,quote=False)
    return re.sub(r'([\\`*_\[\]{}()#+.!|~\-])',r'\\\1',s).replace(':','&#58;')
def _text(v):
    if not isinstance(v,str):raise ValueError('public copy must be text')
    return v.strip()
def render(data,*,requested='text',evidence=None,theme='neutral',limit=None,unit='codepoints'):
    if requested not in ('text','markdown','html'):raise ValueError('invalid format')
    if unit not in ('codepoints','utf16','utf8'):raise ValueError('invalid counter')
    if limit is not None and (type(limit) is not int or limit<0):raise ValueError('invalid limit')
    if not isinstance(data,dict) or set(data)-{'title','hook','sections','labels'} or not {'title','hook','sections'}<=set(data):raise ValueError('invalid public fields')
    title,hook=_text(data['title']),_text(data['hook']); sections=data['sections'];labels=data.get('labels',{})
    if not title or not hook or not isinstance(sections,dict) or set(sections)-set(SECTIONS):raise ValueError('invalid public sections')
    if not isinstance(labels,dict) or set(labels)-set(SECTIONS):raise ValueError('invalid labels')
    labels={k:_text(v) for k,v in labels.items()}
    rows=[];seen={title,hook}
    for key,label in SECTIONS.items():
        value=_text(sections.get(key,''))
        if value and (value not in seen or key in ('warnings','credits')):rows.append((labels.get(key) or label,value));seen.add(value)
    t,ratio=_theme(theme)
    es=evidence if isinstance(evidence,list) else [evidence]
    verified={e['mode'] for e in es if isinstance(e,dict) and e.get('mode') in ('html','markdown') and e.get('current') is True and e.get('free') is True and isinstance(e.get('source'),str) and e['source'].strip()}
    def build(mode):
        if mode=='text':return '\n\n'.join([title,hook]+[f'{label}\n{value}' for label,value in rows])
        if mode=='markdown':return '\n\n'.join([f'# {_md(title)}',_md(hook)]+[f'## {_md(label)}\n\n{_md(value)}' for label,value in rows])
        esc=lambda s:html.escape(s).replace('\n','<br>')
        radius=t['radius'];bg,panel,fg,accent,font=(t[k] for k in ('bg','panel','text','accent','font'))
        card=f'background-color:{panel};border:1px solid {accent};border-radius:{radius}px;padding:12px;margin:0 0 12px;overflow-wrap:anywhere;'
        h=f'color:{accent};font-weight:bold;margin:0 0 8px;'
        output=[f'<div style="background-color:{bg};color:{fg};font-family:{font};line-height:1.55;border-radius:{radius}px;padding:12px;overflow-wrap:anywhere;">',f'<div style="{card}"><p style="{h}font-size:1.5em;">{esc(title)}</p><p style="margin:0;">{esc(hook)}</p></div>']
        output.extend(f'<div style="{card}"><p style="{h}">{esc(label)}</p><p style="margin:0;">{esc(value)}</p></div>' for label,value in rows)
        return ''.join(output)+'</div>'
    modes={'html':['html','markdown','text'],'markdown':['markdown','text'],'text':['text']}[requested]
    eligible=[m for m in modes if m=='text' or m in verified]
    for mode in eligible:
        output=build(mode);counts=_counts(output)
        if limit is None or counts[unit]<=limit:break
    status='BLOCKED_LENGTH' if limit is not None and counts[unit]>limit else 'PROVISIONAL' if limit is None or mode!=requested else 'STATIC_CANDIDATE'
    return {'output':output,'mode':mode,'requested':requested,'status':status,'counts':counts,'limit':limit,'unit':unit,'contrast_min':round(ratio,2),'native_verified':False,'free_release_certified':False,'fallback_reason':None if mode==requested else 'requested format unverified or exceeds supplied limit'}
