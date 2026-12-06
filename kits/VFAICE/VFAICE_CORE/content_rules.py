"""JAICE original cross-format editorial and static checks (stdlib only).
These routines deliberately prefer high-confidence findings to guesswork.
"""
import re
import unicodedata
from .common import finding,linecol


def css_extras(text, inline=False, declarations=None):
    """Conservative lexical CSS audit; never treat strings as syntax or cascade as proof."""
    issues=[]; masked=list(text); i=0; state=None
    def add(rule,sev,msg,pos,confidence='structural'):
        issues.append(finding(rule,sev,msg,*linecol(text,pos),confidence))
    def mask(lo,hi):
        for j in range(lo,hi):
            if text[j]!='\n':masked[j]=' '
    while i<len(text):
        c=text[i]
        if state=='comment':
            if text.startswith('*/',i):mask(i,i+2);i+=2;state=None;continue
            mask(i,i+1);i+=1;continue
        if state in ('"',"'"):
            if c=='\\' and i+1<len(text):mask(i,i+2);i+=2;continue
            if c==state:state=None
            mask(i,i+1);i+=1;continue
        if text.startswith('/*',i):mask(i,i+2);i+=2;state='comment';continue
        if c in ('"',"'"):state=c;mask(i,i+1);i+=1;continue
        if c=='\\' and i+1<len(text):
            if declarations is not None:
                add('BIO_STYLE_ESCAPE','blocking','Ambiguous CSS escape outside a quoted literal; use ordinary declarations.',i)
            mask(i,i+2);i+=2;continue
        i+=1
    if state:add('CSS_LEXICAL','blocking','Unterminated CSS comment or string.',len(text))
    clean=''.join(masked)
    for m in re.finditer(r'(?i)\b(?:expression\s*\(|(?:-moz-binding|behavior)\s*:)',clean):
        add('CSS_UNSAFE_VALUE','blocking','Legacy executable CSS value.',m.start())
    for m in re.finditer(r'(?i)\burl\(\s*["\']?\s*(javascript\s*:|vbscript\s*:|data:text/html\b|https?://|//)',text):
        if clean[m.start():m.start()+3].lower()!='url':continue
        if m.group(1).lower().startswith(('javascript','vbscript','data:text/html')):
            add('CSS_UNSAFE_URL','blocking','Potentially executable CSS URL.',m.start())
        else:add('CSS_EXTERNAL_ASSET','important','Remote CSS asset; check availability and platform policy.',m.start())
    for m in re.finditer(r'@import\s+',clean,re.I):
        add('CSS_IMPORT','important','CSS @import creates an external dependency.',m.start())
    # Each block owns its declaration set; nested selectors cannot contaminate it.
    frames=[{'start':0,'props':set(),'opening':None,'enabled':inline}]
    delimiters=[]
    def declaration(frame,end):
        lo=frame['start'];part=clean[lo:end];raw=text[lo:end]
        if not part.strip():return
        m=re.match(r'\s*(--[\w-]+|[-a-zA-Z][\w-]*)\s*:',part)
        if not m:
            add('CSS_DECLARATION','important','Expected a CSS property and colon.',lo,'heuristic');return
        key=m.group(1);key=key if key.startswith('--') else key.lower()
        pos=lo+m.start(1)
        if key in frame['props']:
            add('CSS_DUPLICATE_DECLARATION','warning','Repeated CSS property '+key+'; check intentional cascade or fallback.',pos,'heuristic')
        frame['props'].add(key)
        value=raw[m.end():].strip()
        if declarations is not None:
            declarations.append((key, raw[m.end():], part[m.end():], pos))
        if not value or not re.sub(r'/\*.*?\*/','',value,flags=re.S).strip():
            add('CSS_DECLARATION','important','Missing CSS value for '+key,pos)
        if re.search(r'!\s*important\b',part[m.end():],re.I):
            add('CSS_IMPORTANT','warning','Review whether !important is necessary for '+key,pos,'heuristic')
    for j,c in enumerate(clean):
        frame=frames[-1]
        if c in '([':delimiters.append((c,j));continue
        if c in ')]':
            expected='(' if c==')' else '['
            if delimiters and delimiters[-1][0]==expected:delimiters.pop()
            else:add('CSS_DELIMITER','blocking','Unmatched CSS delimiter '+c,j)
            continue
        if delimiters:
            # A closing rule before a function closes is a malformed value.
            if c=='}' and len(frames)>1:
                for mark,pos in delimiters:add('CSS_DELIMITER','blocking','Unclosed CSS delimiter '+mark,pos)
                delimiters.clear()
            else:continue
        if c=='{':
            frames.append({'start':j+1,'props':set(),'opening':j,'enabled':True})
        elif c==';':
            if frame['enabled']:declaration(frame,j)
            frame['start']=j+1
        elif c=='}':
            if len(frames)==1:add('CSS_BRACES','blocking','Unexpected closing CSS brace.',j);continue
            declaration(frame,j);frames.pop();frames[-1]['start']=j+1
    for mark,pos in delimiters:add('CSS_DELIMITER','blocking','Unclosed CSS delimiter '+mark,pos)
    for frame in frames[1:]:add('CSS_BRACES','blocking','Unclosed CSS block.',frame['opening'])
    if inline and len(frames)==1:declaration(frames[0],len(text))
    return issues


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


def heading_slug(title):
    title=re.sub(r'\[([^]]+)\]\([^)]*\)',r'\1',title)
    title=re.sub(r'[`*_~]','',title)
    title=unicodedata.normalize('NFKC',title).lower().strip()
    title=''.join(c for c in title if c.isalnum() or c in (' ','-','_'))
    return re.sub(r'\s+','-',title)


def markdown_extras(text):
    issues=[];fence=None;headings={};links=[];table_width=None;prev_line=''
    lines=text.splitlines()
    for i,line in enumerate(lines,1):
        m=re.match(r'^\s*(`{3,}|~{3,})([^\n]*)',line)
        if m:
            marker=m.group(1)
            if fence is None:fence=(marker[0],len(marker))
            elif marker[0]==fence[0] and len(marker)>=fence[1] and not m.group(2).strip():fence=None
            prev_line='';continue
        if fence:continue
        link_line=mask_inline_code(line)
        h=re.match(r'^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$',line)
        if h:
            slug=heading_slug(h.group(2));
            if slug in headings:
                issues.append(finding('MD_DUPLICATE_ANCHOR','warning','Titre dupliqué ; les générateurs d’ancres ajoutent souvent un suffixe',i,confidence='structural'))
            headings[slug]=headings.get(slug,0)+1
        for link in re.finditer(r'(?<!!)\[([^\]]+)\]\(([^\s)]+)(?:\s+["\'][^)]*["\'])?\)',link_line):
            target=link.group(2)
            if re.match(r'(?i)^(javascript|vbscript|data:text/html):',target):
                issues.append(finding('MD_UNSAFE_URL','blocking','Lien Markdown contenant un schéma exécutable',i,link.start()+1))
            if target.startswith('#'):links.append((target[1:],i,link.start()+1))
        def width(s):
            s=s.strip()
            if s.startswith('|'):s=s[1:]
            if s.endswith('|'):s=s[:-1]
            return len(re.split(r'(?<!\\)\|',s))
        # Only act on GFM tables with separator rows.
        if re.fullmatch(r'\s*\|?\s*:?[-]{3,}:?\s*(?:\|\s*:?[-]{3,}:?\s*)+\|?\s*',line):
            table_width=width(prev_line) if '|' in prev_line else None
        elif table_width is not None:
            if not line.strip() or '|' not in line:table_width=None
            elif width(line)!=table_width:
                issues.append(finding('MD_TABLE_COLUMNS','warning',f'Ligne de tableau avec {width(line)} colonnes au lieu de {table_width}',i))
        prev_line=line
    for slug,line,col in links:
        if slug and slug not in headings:
            # GitHub-style duplicate headings have suffix -1, -2, etc.
            base=re.sub(r'-\d+$','',slug)
            if base not in headings or not re.search(r'-\d+$',slug):
                issues.append(finding('MD_ANCHOR','important','Ancre interne absente : #'+slug,line,col,'structural'))
    return issues


# Dated community observations, not an official sanitizer allowlist.
_BIO_TAGS=frozenset('p h1 h2 h3 h4 h5 h6 strong em u mark span img a div'.split())
_BIO_PASSIVE_UNVERIFIED=frozenset('br hr b i ul ol li blockquote pre code small s del sub sup figure figcaption'.split())
_BIO_STYLE_KEYS=frozenset('''color background-color text-align font-weight line-height text-decoration
 display grid-template-columns flex flex-direction flex-wrap justify-content align-items gap column-count column-gap
 width height max-width min-width max-height min-height aspect-ratio padding padding-top padding-right padding-bottom padding-left
 margin margin-top margin-right margin-bottom margin-left overflow white-space writing-mode float clear
 font-family font-size font-style text-transform text-shadow text-overflow text-wrap letter-spacing word-spacing
 background-image background-size background-position background-repeat background-blend-mode border border-radius
 border-image border-style border-width border-color box-shadow outline outline-offset filter backdrop-filter clip-path
 mix-blend-mode opacity transform'''.split())
_BIO_FONTS=frozenset(x.casefold() for x in (
 'Berkshire Swash','Crimson Text','Dancing Script','Fraunces','Inter','JetBrains Mono','Jura','Lexend','Monoton',
 'Noto Sans JP','Noto Sans KR','Noto Sans SC','Poppins','Press Start 2P','Rock Salt','VT323',
 'serif','sans-serif','monospace','cursive','fantasy','system-ui','ui-serif','ui-sans-serif','ui-monospace',
 'Arial','Georgia','Times New Roman','Verdana','Tahoma','Trebuchet MS','Courier New','Consolas','inherit','initial','unset'))


def bio_tag_findings(tag, attrs):
    """Local delivery guard and advisory compatibility notes; never publish or sanitize."""
    items=dict(attrs);out=[]
    def add(rule,level,message):out.append((rule,level,message))
    if tag in ('style','script','link'):
        add('BIO_STRIPPED_TAG','blocking',f'<{tag}> is reported stripped (2026-10-16); use self-contained inline presentation.')
    elif tag not in _BIO_TAGS:
        if tag in _BIO_PASSIVE_UNVERIFIED:
            add('BIO_TAG_UNVERIFIED','warning',f'<{tag}> is passive markup but survival is not established by the supplied guide.')
        else:
            add('BIO_UNSUPPORTED_TAG','blocking',f'<{tag}> is outside the local public-bio delivery subset; use passive supported markup.')
    allowed={'style','title','class','id','lang','dir','aria-label','aria-hidden'}
    if tag=='img':allowed|={'src','alt','width','height'}
    if tag=='a':allowed|={'href','target','rel'}
    if tag=='mark':allowed.add('data-color')
    for key,value in attrs:
        if key.startswith('on') or key not in allowed:
            add('BIO_UNSUPPORTED_ATTR','blocking',f'{tag}[{key}] is outside the local public-bio delivery subset.')
        elif key=='class':
            add('BIO_CLASS_UNVERIFIED','warning','Class styling depends on a verified available stylesheet; prefer inline CSS.')
        elif key not in {'style','src','href','alt','target','rel','data-color'}:
            add('BIO_ATTR_UNVERIFIED','info',f'Survival of {tag}[{key}] has not been established by this guide.')
    if tag=='img' and not (items.get('src') or '').startswith('https://'):
        add('BIO_IMAGE_URL','blocking','Public image must use an approved HTTPS URL.')
    if tag=='a' and not (items.get('href') or '').startswith('https://'):
        add('BIO_LINK_URL','blocking','Public link must use HTTPS under the local delivery contract.')
    return out


def _static_svg_uri(uri):
    """Only a small, bounded geometry-only SVG data URL subset; not a general sanitizer."""
    from urllib.parse import unquote
    from xml.etree import ElementTree as ET
    if not uri.lower().startswith('data:image/svg+xml,') or len(uri)>12000:return False
    raw=unquote(uri.split(',',1)[1])
    if '<!' in raw or '<?' in raw:return False
    try:root=ET.fromstring(raw)
    except (ET.ParseError,ValueError):return False
    ns='{http://www.w3.org/2000/svg}'
    if root.tag not in ('svg',ns+'svg'):return False
    tags={'svg','g','rect','line','circle','ellipse','path','polygon','polyline'}
    attrs={'width','height','viewBox','preserveAspectRatio','x','y','x1','x2','y1','y2','cx','cy','r','rx','ry','d','points','fill','stroke','stroke-width','opacity','fill-opacity','stroke-opacity','stroke-linecap','stroke-linejoin','transform'}
    for el in root.iter():
        if el.tag.removeprefix(ns) not in tags or (el.text or '').strip() or (el.tail or '').strip():return False
        for k,v in el.attrib.items():
            if k not in attrs or re.search(r'(?i)url\s*\(|[<>&\\]',v):return False
    return True


def bio_css_findings(text,tag,declarations):
    """Apply dated observations only to actual inline declarations, not quoted examples."""
    out=[]
    def add(rule,level,msg,pos):out.append(finding(rule,level,msg,*linecol(text,pos),'mechanical' if level=='blocking' else 'heuristic'))
    for key,raw,masked,pos in declarations:
        val=re.sub(r'/\*.*?\*/','',raw,flags=re.S).strip()
        effective=re.sub(r'!\s*important\s*$','',val,flags=re.I).strip().casefold()
        if key in ('position','z-index'):
            add('BIO_STRIPPED_PROPERTY','blocking',f'{key} is reported stripped (2026-10-16); do not depend on it.',pos)
        elif key=='animation' or key.startswith('animation-') or key.startswith('-webkit-animation'):
            add('BIO_ANIMATION_UNVERIFIED','warning','Animation depends on unavailable or unstable keyframes; use a static fallback.',pos)
        elif key not in _BIO_STYLE_KEYS and not key.startswith('--'):
            add('BIO_STYLE_UNVERIFIED','info',f'{key} is outside the reported inline property set; compatibility unknown.',pos)
        if tag=='p' and key=='display' and effective in ('grid','inline-grid'):
            add('BIO_GRID_PARAGRAPH','warning','Grid is reported unreliable on paragraphs; use a div container.',pos)
        if key in ('width','height','min-width','min-height','max-width','max-height') and re.search(r'(?i)(?<![\w.])\d+(?:\.\d+)?(?:d|s|l)?v[wh]\b',masked):
            add('BIO_VIEWPORT_SIZE','warning','Viewport-relative dimension can escape the bio container; prefer bounded percentages and responsive sizing.',pos)
        if key=='font-family':
            # A list is advisory; standard installed fallbacks are not guaranteed.
            fonts=[f.strip().strip('\"\'').casefold() for f in val.split(',')]
            for font in fonts:
                if font and font not in _BIO_FONTS:
                    add('BIO_FONT_UNVERIFIED','info',f'Font {font!r} is not in the reported site list or common fallbacks.',pos)
        # Inspect actual URL functions using the lexical mask, excluding quoted prose.
        # Escaped or ambiguous CSS URLs are not admitted by the local delivery subset.
        for m in re.finditer(r'(?i)\burl\s*\(',masked):
            match=re.match(r'''(?is)url\s*\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*))\s*\)''',raw[m.start():])
            uri=next((x for x in match.groups() if x is not None),'').strip() if match else ''
            if '\\' in uri or not uri:
                add('BIO_UNSAFE_STYLE','blocking','Ambiguous or escaped CSS URL; provide an explicit safe HTTPS image URL.',pos)
            elif uri.startswith('https://'):
                pass  # generic CSS_EXTERNAL_ASSET still reports the dependency
            elif _static_svg_uri(uri):
                add('BIO_SVG_REVIEW','warning','Static geometry SVG data image; community-reported compatibility, verify actual rendering.',pos)
            else:
                add('BIO_UNSAFE_STYLE','blocking','CSS URL outside the local HTTPS/static-geometry SVG subset.',pos)
    return out
