"""JAICE's original multi-format analyzers. No optional third-party packages."""
import collections, html.parser, json, re
from pathlib import Path
from .common import finding, linecol, SEVERITY_ORDER
from .js import audit_js

TEXT_EXT={'.js','.mjs','.cjs','.json','.html','.htm','.css','.md','.markdown','.txt'}

def strict_json(text):
    duplicates=[]
    def object_hook(pairs):
        d={}
        for k,v in pairs:
            if k in d:duplicates.append(k)
            d[k]=v
        return d
    def reject_constant(token):
        # Python accepts these JavaScript numeric literals by default, but JSON does not.
        # Skip quoted strings when finding the offending literal for diagnostics.
        pattern = r'"(?:\\.|[^"\\])*"|(?:-Infinity|Infinity|NaN)'
        pos = next((m.start() for m in re.finditer(pattern, text) if m.group()==token), 0)
        raise json.JSONDecodeError('Non-standard JSON numeric constant: '+token, text, pos)
    data=json.loads(text,object_pairs_hook=object_hook,parse_constant=reject_constant)
    return data,duplicates

PLAYER_EN=re.compile(r'''(?ix)
    \b(?:you|\{\{user\}\})\s+(?:(?:will|would|can|must|start\s+to|begin\s+to)\s+)?
      (?:walk\w*|nod\w*|smil\w*|blush\w*|think\w*|feel\w*|decid\w*|reply|replies|respond\w*|say|said|step\w*|move\w*|turn\w*|sit|stand|kneel\w*|reach\w*|shiver\w*|trembl\w*|agree\w*|accept\w*|follow\w*|notice\w*|look\w*|hear|heard|realiz\w*|remember\w*|gasp\w*|freeze|hesitat\w*|know\w*)\b
  |\b(?:you|\{\{user\}\})\s+(?:are|were)\s+(?:standing|sitting|smiling|walking|thinking|afraid|angry|excited|sad|happy)\b
  |\b(?:your|\{\{user\}\}'s)\s+(?:hands?|eyes?|heart|thoughts?|mind|face|mouth)\s+(?:race\w*|widen\w*|trembl\w*|smil\w*|reach\w*|turn\w*|mov\w*)\b
''')
PLAYER_FR=re.compile(r'''(?ix)\b(?:tu|vous)\s+(?:vas\s+|allez\s+)?(?:avanc\w*|marche\w*|regard\w*|pens\w*|hoche\w*|ressens\w*|r[eé]pond\w*|souris|d[eé]cid\w*|accept\w*|recule\w*|trembl\w*|saisi\w*|tourne\w*|comprends|entends)\b''')


def _masked_dialogue(text):
    # Ignore speech in straight or curly double quotes; preserve positions.
    spans=re.compile(r'"(?:\\.|[^"\\])*"|“[^”\n]*”',re.S)
    return spans.sub(lambda m: re.sub(r'[^\n]', ' ',m.group(0)),text)

def narrative(text,prefix=''):
    from .content_rules import mask_fenced_code
    out=[];narration=mask_fenced_code(text)
    # A First Message may address {{user}} but must not write a dialogue turn
    # in the player's name.  This is distinct from quoting a NPC's dialogue.
    for match in re.finditer(r'(?im)^[ \t]*(?:\*\*)?(?:\{\{\s*user\s*\}\}|user)(?:\*\*)?[ \t]*:',narration):
        out.append(finding('BOT_PLAYER_VOICE_OPENING','blocking',prefix+'L’ouverture attribue une réplique au joueur ; écrire uniquement les PNJ.',*linecol(text,match.start()),confidence='structural'))
    from .narrative_semantics import detect_player_agency
    for item in detect_player_agency(text,field='opening',legacy=True):
        item['message']=prefix+item['message']
        out.append(item)
    # Avoid treating stylistic narration as program instructions.
    for m in re.finditer(r'\[(?:TODO|FILL|INSERT|À REMPLIR)[^\]]*\]',text,re.I):
        out.append(finding('BOT_PLACEHOLDER','important',prefix+'Placeholder non remplacé',*linecol(text,m.start())))
    return out


def bot_data(data):
    """Read known card envelopes without changing the supplied data."""
    if isinstance(data,dict) and data.get('spec') in ('chara_card_v2','chara_card_v3') and isinstance(data.get('data'),dict):
        return data['data']
    return data


def opening_views(data):
    """Return (field, text) views and structural findings; preserve divergent aliases.

    Labelled entries are authoring representations, not native import claims.
    Identical mirrors across fields are not extra openings. Repetition within a
    single list is a real review candidate.
    """
    rows=[];issues=[];primary=None;seen=set()
    if not isinstance(data,dict):return rows,issues
    def add(rule,sev,message,field):
        item=finding(rule,sev,message);item['source_field']=field;issues.append(item)
    for key in ('first_messages','first_message','first_mes','initial_message','alternate_greetings'):
        if key not in data:continue
        value=data[key];local=set();group=[];alternate=key=='alternate_greetings'
        if isinstance(value,list):items=[(f'{key}[{i}]',v) for i,v in enumerate(value)]
        elif isinstance(value,str) and not alternate:items=[(key,value)]
        else:
            add('BOT_TYPE','important' if alternate else 'blocking',f'{key} must contain opening text or an opening list.',key);continue
        for field,entry in items:
            texts=[]
            if isinstance(entry,str):texts=[(field,entry)]
            elif isinstance(entry,dict):
                for alias in ('message','text'):
                    if alias in entry:
                        if isinstance(entry[alias],str):texts.append((field+'.'+alias,entry[alias]))
                        else:add('BOT_TYPE','blocking','Opening text must be a string.',field+'.'+alias)
                if len(texts)==2:
                    if texts[0][1].strip()!=texts[1][1].strip():add('BOT_OPENING_TEXT_CONFLICT','important','Opening text aliases disagree; review both before selecting.',field)
                    else:texts=texts[:1]
            if not texts:
                add('BOT_TYPE','blocking','Opening entry has no recognized text.',field);continue
            for loc,text in texts:
                if not text.strip():
                    add('BOT_EMPTY_ALTERNATE' if alternate else 'BOT_MISSING_FIELD','warning' if alternate else 'blocking','Opening is blank.',loc);continue
                norm=re.sub(r'\s+',' ',text).strip()
                if norm in local:
                    add('BOT_DUPLICATE_OPENER','warning','Opening repeats another opening in this list.',loc)
                else:
                    local.add(norm)
                    if norm not in seen:rows.append((loc,text));seen.add(norm)
                group.append((loc,text))
        if not alternate and group:
            if primary is None:primary=group[0][1]
            elif group[0][1].strip()!=primary.strip():add('BOT_INCONSISTENT_OPENING_ALIAS','important','Primary opening aliases disagree; review both before selecting.',group[0][0])
        if key=='first_messages' and isinstance(value,list):
            for meta in ('first_message_labels','first_message_ids'):
                if meta in data and (not isinstance(data[meta],list) or len(data[meta])!=len(value)):
                    add('BOT_OPENING_METADATA_MISMATCH','important',f'{meta} does not align with the opening list.',meta)
    return rows,issues



# Sample turn markers are explicit; unknown narrative/speaker formats require
# semantic review rather than assuming that all text is spoken by the bot.
_SAMPLE_MARKER = re.compile(r'(?im)^[ \t]*(?:\*\*)?\{\{\s*(char|user)\s*\}\}(?:\*\*)?[ \t]*:(?:\*\*)?[ \t]*|^[ \t]*<START>[ \t\r]*$', re.I)
EXAMPLE_FIELDS = ('mes_example','example_dialogs','example_dialogues')


def example_views(data):
    """Field-local example text and explicit role, without dropping divergent aliases."""
    rows=[]; prior=set()
    for key in EXAMPLE_FIELDS:
        value=data.get(key)
        entries=value if isinstance(value,list) else [value]
        local=set()
        for i,entry in enumerate(entries):
            loc=f'{key}[{i}]' if isinstance(value,list) else key
            role=None
            if isinstance(entry,dict):
                role=entry.get('role')
                role=role.casefold() if isinstance(role,str) else None
                role={'assistant':'char','char':'char','user':'user'}.get(role)
                loc+='.content';entry=entry.get('content')
                if role is None:continue
            if not isinstance(entry,str) or not entry.strip():continue
            identity=(role,entry.strip())
            if identity not in prior:rows.append((loc,entry,role))
            local.add(identity)
        prior.update(local)
    return rows



def example_coverage(data):
    """Structural attribution coverage, not a measure of dialogue quality."""
    from .content_rules import mask_fenced_code
    result={'blocks':0,'assistant_turns':0,'user_turns':0,'unattributed_blocks':0}
    for field,source,role in example_views(data):
        result['blocks']+=1
        if role:
            result['assistant_turns' if role=='char' else 'user_turns']+=1
            continue
        markers=[m.group(1).casefold() for m in _SAMPLE_MARKER.finditer(mask_fenced_code(source)) if m.group(1)]
        result['assistant_turns']+=markers.count('char')
        result['user_turns']+=markers.count('user')
        result['unattributed_blocks']+=not bool(markers)
    return result

def example_agency(data):
    """Check only attributed assistant turns. Keep evidence and field coordinates."""
    from .content_rules import mask_fenced_code
    from .narrative_semantics import detect_player_agency, declared_player_aliases
    out=[];aliases=declared_player_aliases(data)
    for field,source,role in example_views(data):
        if role=='user':continue
        masked=mask_fenced_code(source)
        if role=='char':spans=[(0,len(source))]
        else:
            markers=list(_SAMPLE_MARKER.finditer(masked))
            spans=[(m.end(),markers[i+1].start() if i+1<len(markers) else len(source))
                   for i,m in enumerate(markers) if (m.group(1) or '').casefold()=='char']
        for start,end in spans:
            sample=masked[start:end]
            for issue in detect_player_agency(sample,field,aliases):
                lines=sample.splitlines(keepends=True)
                offset=start+sum(len(line) for line in lines[:issue['line']-1])+issue['col']-1
                line,col=linecol(source,offset)
                evidence=source[offset:offset+len(issue['evidence'])]
                result=dict(issue,rule='BOT_EXAMPLE_AGENCY',severity='important',line=line,col=col,
                            source_field=field,source_line=line,evidence=evidence,
                            message='An attributed assistant example assigns behavior or an internal state to the player: '+repr(evidence))
                out.append(result)
    return out

def _bot_audit(data):
    if not isinstance(data,dict):return []
    recognized={'personality','scenario','first_mes','first_message','first_messages','initial_message','mes_example','example_dialogs'}
    if not recognized.intersection(data):return []
    issues=[]
    for field in ('name','personality','scenario'):
        if not isinstance(data.get(field),str) or not data[field].strip():
            issues.append(finding('BOT_MISSING_FIELD','blocking',f'Champ texte requis absent ou vide : {field}'))
    openings,opening_issues=opening_views(data)
    issues.extend(opening_issues)
    if not openings:issues.append(finding('BOT_MISSING_FIELD','blocking','At least one nonblank First Message is required.'))
    for i,(field,msg) in enumerate(openings):
        for item in narrative(msg,f'First Message {i+1}: '):
            item['source_field']=field
            item.setdefault('source_line',item.get('line',1))
            lines=msg.splitlines();line=item['source_line']
            item.setdefault('evidence',lines[line-1].strip()[:500] if 1<=line<=len(lines) else '')
            issues.append(item)
        if len(msg)>3500:
            item=finding('BOT_OPENER_LENGTH','warning',f'First Message {i+1} has {len(msg)} characters; review pacing and player entry.',confidence='estimate');item['source_field']=field;issues.append(item)
    # Review explicit public HTML; do not mistake a private character description for a bio.
    if isinstance(data.get('bio_html'),str):
        bio=data['bio_html']; bio_lines=bio.splitlines()
        for item in audit_html(bio, public_bio=True):
            item['source_field']='bio_html'
            item['source_line']=item.get('line',1)
            line=item['source_line']
            item.setdefault('evidence',bio_lines[line-1].strip()[:500] if 1<=line<=len(bio_lines) else '')
            issues.append(item)
    # An ordered literal passage is evidence of repetition, not a shared bag
    # of words (which may describe opposite relationships or different events).
    p=data.get('personality');sc=data.get('scenario')
    if isinstance(p,str) and isinstance(sc,str) and len(p)>100 and len(sc)>100:
        from .narrative_semantics import literal_match_key
        from .content_rules import mask_fenced_code
        def passages(text):
            return {literal_match_key(x) for x in re.split(r'\n\s*\n',mask_fenced_code(text)) if len(literal_match_key(x))>100}
        shared=passages(p)&passages(sc)
        if shared:
            issues.append(finding('BOT_DUPLICATION','warning',f'Personality and Scenario share {len(shared)} literal long passage(s); review whether both placements are necessary.',confidence='heuristic'))
    for k in ('mes_example','example_dialogs','example_dialogues'):
        if k in data and not isinstance(data[k],(str,list)):
            issues.append(finding('BOT_TYPE','important',f'Champ {k} : texte ou liste attendu'))
    if 'tags' in data and not(isinstance(data['tags'],list) and all(isinstance(x,str) for x in data['tags'])):
        issues.append(finding('BOT_TYPE','important','tags doit être une liste de chaînes'))
    # Uncertain token cost: report lengths, don't invent model tokenizer counts.
    for k in ('personality','scenario'):
        s=data.get(k)
        if isinstance(s,str) and len(s)>12000:
            issues.append(finding('BOT_CONTEXT_BUDGET','warning',f'Champ {k} de {len(s)} caractères : mesurer les tokens avec le modèle réellement utilisé',confidence='estimate'))
    issues.extend(example_agency(data))
    from .narrative_semantics import audit_bot_fields
    issues.extend(audit_bot_fields(data))
    from .policy import policy_audit
    issues.extend(policy_audit(data))
    return issues

class HTMLAudit(html.parser.HTMLParser):
    VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
    OPTIONAL={'p','li','td','th','dt','dd','option'}
    def __init__(self, public_bio=False):super().__init__(convert_charrefs=True);self.tags=[];self.ids=set();self.issues=[];self.labels=[];self.buttons=[];self.styles=[];self.style_open=None;self.public_bio=public_bio
    def add(self,rule,sev,msg):self.issues.append(finding(rule,sev,msg,*self.getpos()))
    def handle_starttag(self,tag,attrs):
        items=dict(attrs)
        if self.public_bio:
            from .content_rules import bio_tag_findings
            for rule,level,message in bio_tag_findings(tag,attrs):
                self.issues.append(finding(rule,level,message,self.getpos()[0],self.getpos()[1]+1,'heuristic' if level!='blocking' else 'mechanical'))
        for key,count in collections.Counter(k for k,_ in attrs).items():
            if count>1:self.add('HTML_DUPLICATE_ATTRIBUTE','important',f'Duplicate HTML attribute: {key}')
        for key,value in attrs:
            if key=='style' and value:
                declarations=[] if self.public_bio else None
                css_issues=audit_css(value, inline=True, declarations=declarations)
                if self.public_bio:
                    from .content_rules import bio_css_findings
                    css_issues.extend(bio_css_findings(value,tag,declarations))
                for issue in css_issues:
                    issue['line']+=self.getpos()[0]-1
                    issue['col']=self.getpos()[1]+1
                    self.issues.append(issue)
        if tag=='label' and items.get('for'):self.labels.append((items['for'],*self.getpos()))
        if tag=='button':
            self.buttons.append({'depth':len(self.tags),'text':'','accessible':bool((items.get('aria-label') or items.get('title') or '').strip()),'line':self.getpos()[0],'col':self.getpos()[1]})
        if tag=='style':self.style_open=(self.getpos()[0],[])
        if tag in ('script','img','link','iframe') and any((items.get(attr) or '').strip().lower().startswith(('https://','http://','//')) for attr in ('src','href')):
            self.add('HTML_EXTERNAL_ASSET','important','Ressource externe : fonctionnement autonome non garanti')
        if tag=='img' and not items.get('alt') and items.get('alt')!='':self.add('HTML_IMG_ALT','important','Image sans attribut alt')
        if tag=='img' and items.get('alt')=='':self.add('HTML_IMG_ALT','warning','Image avec alt vide : vérifier si elle est décorative')
        for attr in ('href','src','action','formaction'):
            value=(items.get(attr) or '').strip().lower()
            if value.startswith(('javascript:','vbscript:','data:text/html')):
                self.add('HTML_UNSAFE_URL','blocking',f'URL exécutable potentiellement dangereuse dans {attr}')
        if 'id' in items:
            if items['id'] in self.ids:self.add('HTML_DUPLICATE_ID','important',f'Identifiant HTML répété : {items["id"]}')
            self.ids.add(items['id'])
        for key,_ in attrs:
            if key and key.lower().startswith('on'):self.add('HTML_INLINE_HANDLER','important',f'Gestionnaire JS inline : {key} (préférer un comportement explicite)')
        if tag=='a' and items.get('target')=='_blank' and 'noopener' not in (items.get('rel') or ''):
            self.add('HTML_TARGET_BLANK','warning','target="_blank" sans rel="noopener"')
        if tag in ('script','iframe','object','embed'):
            self.add('HTML_ACTIVE_CONTENT','important',f'Élément actif {tag} : vérifier les contraintes JanitorAI')
        if tag in self.OPTIONAL and self.tags and self.tags[-1][0]==tag:self.tags.pop()
        if tag not in self.VOID:self.tags.append((tag,self.getpos()))
    def handle_startendtag(self,tag,attrs):self.handle_starttag(tag,attrs);self.handle_endtag(tag)
    def handle_data(self,data):
        if self.buttons:
            for b in self.buttons:b['text']+=data
        if self.style_open:
            self.style_open[1].append(data)
    def handle_endtag(self,tag):
        if tag=='style' and self.style_open:
            raw=''.join(self.style_open[1]);start_line=self.style_open[0]
            for issue in audit_css(raw):
                issue['line']+=start_line-1
                self.issues.append(issue)
            self.style_open=None
        if tag=='button' and self.buttons:
            b=self.buttons.pop()
            if not b['text'].strip() and not b['accessible']:
                self.issues.append(finding('HTML_BUTTON_NAME','important','Bouton sans nom accessible',b['line'],b['col']+1))
        if tag in self.VOID:return
        if self.tags and self.tags[-1][0]==tag:self.tags.pop();return
        if any(e[0]==tag for e in self.tags):
            self.add('HTML_NESTING','important',f'Balises imbriquées mal fermées avant </{tag}>')
            idx=max(i for i,e in enumerate(self.tags) if e[0]==tag)
            self.tags=self.tags[:idx];return
        if tag in self.OPTIONAL:
            for i in range(len(self.tags)-1,-1,-1):
                if self.tags[i][0]==tag:self.tags=self.tags[:i];return
        self.add('HTML_MISMATCH','warning',f'Balise fermante sans ouverture correspondante : </{tag}>')
    def finish(self):
        for ref,line,col in self.labels:
            if ref not in self.ids:self.issues.append(finding('HTML_LABEL_TARGET','important',f'Label for={ref} sans cible id correspondante',line,col+1))
        for tag,(line,col) in self.tags:
            if tag not in self.OPTIONAL:self.issues.append(finding('HTML_UNCLOSED','important',f'Balise <{tag}> non fermée',line,col+1))
        return self.issues


def audit_html(text, public_bio=False):
    parser=HTMLAudit(public_bio=public_bio)
    try:parser.feed(text);parser.close()
    except Exception as e:return [finding('HTML_PARSE','blocking',str(e))]
    issues=parser.finish()
    if public_bio:
        # Source report describes a literal, payload-wide rewrite, including prose.
        # Do not rewrite the text or infer that it occurred on the live site.
        for m in re.finditer(r'z-index',text):
            issues.append(finding('BIO_Z_INDEX_LITERAL','warning','Community report (2026-10-16): literal z-index may be removed even outside CSS; verify saved text.',*linecol(text,m.start()),'heuristic'))
    return issues


def audit_css(text, inline=False, declarations=None):
    from .content_rules import css_extras
    return css_extras(text, inline=inline, declarations=declarations)


def audit_markdown(text,path=None,root=None):
    from .content_rules import mask_inline_code, mask_fenced_code
    issues=[];fence=None;hprev=0
    for i,line in enumerate(text.splitlines(),1):
        m=re.match(r'^\s*(`{3,}|~{3,})([^\n]*)',line)
        if m:
            seq=m.group(1)
            if fence is None:fence=(seq[0],len(seq),i,m.group(2).strip())
            elif seq[0]==fence[0] and len(seq)>=fence[1] and not m.group(2).strip():fence=None
            continue
        if fence:continue
        m=re.match(r'^(#{1,6})\s+(.+)',line)
        if m:
            level=len(m.group(1))
            if hprev and level>hprev+1:issues.append(finding('MD_HEADING_JUMP','warning',f'Titre H{level} après H{hprev}',i))
            hprev=level
        line=mask_inline_code(line)
        for img in re.finditer(r'!\[\]\([^)]+\)',line):issues.append(finding('MD_IMAGE_ALT','warning','Image Markdown sans texte alternatif',i,img.start()+1))
        for link in re.finditer(r'(?<!!)\[[^\]]+\]\(([^)]*)\)',line):
            parts=link.group(1).strip().split()
            if not parts:
                issues.append(finding('MD_EMPTY_LINK','warning','Empty Markdown link destination.',i,link.start()+1));continue
            target=parts[0].strip('<>')
            if root and path and target and not target.startswith(('#','http:','https:','mailto:','data:')):
                candidate=(root/Path(path).parent/target.split('#')[0]).resolve()
                try: candidate.relative_to(root.resolve());safe=True
                except ValueError:safe=False
                if not safe or not candidate.exists():issues.append(finding('MD_LOCAL_LINK','important',f'Lien local absent ou hors projet : {target}',i,link.start()+1))
    if fence:
        issues.append(finding('MD_FENCE','important',f'Bloc de code {fence[0]*fence[1]} non fermé (ligne {fence[2]})',fence[2]))
    original_text=text
    text=mask_fenced_code(text)
    # Bot cards authored as Markdown use first-message sections, not JSON keys.
    head_rx=re.compile(r'(?i)^(?:first[ _-]*messages?|initial[ _-]*messages?|starter[ _-]*messages?|premier[s]?[ _-]*messages?|ouvertures?)(?:[ _-]+\d+)?$')
    all_heads=list(re.finditer(r'(?m)^[ ]{0,3}(#{1,6})[ \t]+([^\n]+)$',text))
    covered_until=0
    for index,head in enumerate(all_heads):
        if head.start()<covered_until or not head_rx.fullmatch(head.group(2).strip().rstrip('#').strip()):continue
        level=len(head.group(1))
        following=next((x.start() for x in all_heads[index+1:] if len(x.group(1))<=level),len(text))
        block=text[head.end():following]
        base=text.count('\n',0,head.end())
        for issue in narrative(block, 'Markdown First Message : '):
            issue['line']+=base
            issues.append(issue)
        covered_until=following
    # Narrative declarations in Markdown bot-card sections: do not audit arbitrary docs.
    if re.search(r'(?im)^#{1,6}\s+(?:personality|scenario|ai guidance|behavior|relationships|personnalit[eé]|sc[eé]nario)\b', text):
        from .narrative_semantics import audit_bot_fields
        sections={}
        anchors=list(re.finditer(r'(?im)^#{1,6}\s+([^\n#]+)',text))
        for idx,h in enumerate(anchors):
            field=re.sub(r'[^a-z_]+','_',h.group(1).strip().lower()).strip('_')
            if field in ('personality','scenario','ai_guidance','behavior','relationships','personnalit_','sc_nario'):
                sections[field]=text[h.end():anchors[idx+1].start() if idx+1<len(anchors) else len(text)]
        for item in audit_bot_fields(sections):
            header=next((h for h in anchors if re.sub(r'[^a-z_]+','_',h.group(1).strip().lower()).strip('_')==item['source_field']),None)
            if header:
                item['line']+=text.count('\n',0,header.end())
                item['source_line']=item['line']
            issues.append(item)
    # Identify overlong, recurring boilerplate for *manual* editorial review, never delete automatically.
    lines=[x.strip() for x in text.splitlines() if len(x.strip())>=100]
    for line,n in collections.Counter(lines).items():
        if n>=3:issues.append(finding('TEXT_DUPLICATION','info',f'Longue ligne répétée {n} fois : {line[:75]}…',confidence='heuristic'))
    from .content_rules import markdown_extras
    issues.extend(markdown_extras(original_text))
    return issues


def _structured_report(issue,source,filename,lines=None):
    """Backward-compatible enrichment: retain JAICE legacy rule and severity."""
    item=dict(issue)
    rule=item.get('rule','')
    category=('player_agency' if 'AGENCY' in rule or 'PLAYER_VOICE' in rule else
              'markdown' if rule.startswith('MD_') else
              'json' if rule.startswith('JSON_') else
              'lorebook' if rule.startswith('LOREBOOK_') else
              'javascript' if rule.startswith('JS_') else
              'publication' if rule.startswith('PUBLISH_') else
              'narrative' if rule.startswith(('BOT_','NARRATIVE_','CONTRADICTION_','RULES_','BEHAVIOR_')) else 'structure')
    item.setdefault('code',rule)
    item.setdefault('category',category)
    item.setdefault('source_field','document')
    item.setdefault('source_line',item.get('line',1))
    if lines is None:lines=source.splitlines()
    pos=item.get('line',1)
    if isinstance(pos,int) and 1<=pos<=len(lines):
        # For native JSON fields, the explicit field-relative evidence from audit_bot_fields wins.
        item.setdefault('evidence',lines[pos-1].strip()[:500])
    else:item.setdefault('evidence','')
    item.setdefault('evidence_type','source_excerpt' if item['evidence'] else 'missing_or_not_line_local')
    item.setdefault('explanation',item.get('message',''))
    item.setdefault('detection_method','deterministic_pattern' if item.get('confidence') in ('heuristic','estimate') else 'deterministic')
    item.setdefault('confidence_score',0.7 if item.get('confidence')=='estimate' else (0.83 if item.get('confidence')=='heuristic' else 1.0))
    item.setdefault('suggested_fix',item.get('suggestion',''))
    item.setdefault('severity_standard',{'blocking':'error','important':'warning','warning':'advisory','info':'information'}.get(item['severity'],'unclassified'))
    return item


def _lorebook_audit(data, text, filename='', *, embedded=False, profile=None):
    """Conservative checks of entry-shaped lore; no native activation guarantees."""
    if not isinstance(data,dict) or not isinstance(data.get('entries'),(dict,list)):
        return []
    entries=data['entries']
    pairs=entries.items() if isinstance(entries,dict) else enumerate(entries)
    # An ID alone is not evidence that an arbitrary JSON collection is a lorebook.
    if any(k in data for k in ('personality','scenario','first_mes','first_messages')):
        return []
    values=entries.values() if isinstance(entries,dict) else entries
    explicit='lorebook' in Path(filename).stem.casefold() or 'world_info' in Path(filename).stem.casefold()
    if not explicit and not any(isinstance(e,dict) and any(k in e for k in ('content','key','keysecondary','keys','secondary_keys')) for e in values):
        return []
    issues=[];seen={};seen_native={};seen_content={}
    active=constant_bytes=largest=total=0; shared=collections.defaultdict(lambda: [0,0])
    if not embedded and len(text.encode('utf-8'))>400_000:
        issues.append(finding('LOREBOOK_SIZE_LIMIT','blocking','Lorebook exceeds the 400,000-byte project baseline.'))
    for index,e in pairs:
        label=f'entries[{json.dumps(index, ensure_ascii=False)}]'
        def add(rule,severity,message,field='',value=None,confidence='structural'):
            f=finding(rule,severity,f'{label}: {message}',confidence=confidence)
            f['source_field']=label+('.'+field if field else '')
            f['evidence']=json.dumps(value,ensure_ascii=False)[:500]
            f['evidence_type']='json_value'
            issues.append(f)
        if not isinstance(e,dict):
            add('LOREBOOK_ENTRY_TYPE','important','Entry is not an object; confirm the source schema.',value=e)
            continue
        # Janitor's native entry identifier is a UUID, separate from a numeric ST UID.
        # Only recognize this dual-ID format when native fields are present; generic
        # historical ST and character-book aliases retain the conservative audit.
        native_shape=all(k in e for k in ('activationMode','placement','insertion_order','enabled'))
        native_id=e.get('id')
        native_uuid=isinstance(native_id,str) and re.fullmatch(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89aAbB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}',native_id) is not None
        if native_shape:
            if 'id' not in e or not isinstance(native_id,str) or not native_id.strip():
                add('LOREBOOK_NATIVE_ID_REQUIRED','blocking','Janitor-shaped entry lacks a nonempty native id.','id',native_id)
            elif native_id in seen_native:
                add('LOREBOOK_DUPLICATE_NATIVE_ID','important',f'Native id also occurs in {seen_native[native_id]}.','id',native_id)
            else:seen_native[native_id]=label
        # Both conventions appear in actual source files. Conflicts are ambiguous, not automatic fixes.
        for a,b in (('uid','id'),('key','keys'),('keysecondary','secondary_keys')):
            if a=='uid' and native_shape and native_uuid and type(e.get('uid')) is int:continue
            if a in e and b in e and e[a]!=e[b]:
                add('LOREBOOK_ALIAS_CONFLICT','warning',f'{a} and {b} disagree; establish the active schema before repair.',b,e[b],confidence='heuristic')
        if type(e.get('disable')) is bool and type(e.get('enabled')) is bool and e['disable']==e['enabled']:
            add('LOREBOOK_ALIAS_CONFLICT','warning','disable and enabled disagree; establish the active schema.', 'enabled',e['enabled'],confidence='heuristic')
        uid_field='uid' if 'uid' in e else 'id'
        uid=e.get(uid_field)
        if uid_field in e:
            if type(uid) not in (int,str) or (isinstance(uid,str) and not uid.strip()):
                add('LOREBOOK_UID_TYPE','warning','UID must be an integer or nonempty string in this entry convention.',uid_field,uid)
            else:
                key=str(uid)
                if key in seen:add('LOREBOOK_DUPLICATE_UID','important',f'UID also occurs in {seen[key]}.',uid_field,uid)
                else:seen[key]=label
        for flag in ('constant','selective','disable','useProbability','excludeRecursion','preventRecursion','enabled'):
            if flag in e and type(e[flag]) is not bool:
                add('LOREBOOK_FLAG_TYPE','warning',f'{flag} is not boolean; verify the source schema.',flag,e[flag])
        enabled=e.get('disable') is not True and e.get('enabled') is not False
        content=e.get('content')
        if 'content' in e and not isinstance(content,str):
            add('LOREBOOK_CONTENT_TYPE','important','Content is not a string; verify the source schema.','content',content)
        elif enabled and (content is None or not content.strip()):
            add('LOREBOOK_EMPTY_CONTENT','warning','Active entry has missing or blank content.','content',content,confidence='heuristic')
        elif enabled and isinstance(content,str) and content.strip():
            normalized=content.strip()
            if normalized in seen_content:
                add('LOREBOOK_DUPLICATE_CONTENT','warning',f'Identical active content also occurs in {seen_content[normalized]}; review whether intentional or mergeable.','content',content,confidence='heuristic')
            else:seen_content[normalized]=label
        if enabled:
            active+=1
            size=len(content.encode('utf-8')) if isinstance(content,str) else 0
            total+=size;largest=max(largest,size)
            if e.get('constant') is True:constant_bytes+=size
            else:
                # Count each entry only once per literal; no inference about matching or activation.
                primary=e.get('key',e.get('keys',[]))
                if isinstance(primary,list):
                    for key in {v for v in primary if isinstance(v,str) and v.strip()}:
                        shared[key][0]+=1;shared[key][1]+=size
        for k in ('key','keysecondary','keys','secondary_keys'):
            if k not in e:continue
            triggers=e[k]
            canonical={'keys':'key','secondary_keys':'keysecondary'}.get(k)
            if canonical in e and e[canonical]==triggers:continue
            if not isinstance(triggers,list) or not all(isinstance(v,str) for v in triggers):
                add('LOREBOOK_TRIGGER_TYPE','warning',f'{k} is not a string array; verify format.',k,triggers)
                continue
            if any(not v.strip() for v in triggers):
                add('LOREBOOK_BLANK_TRIGGER','warning','Blank trigger; review match behavior.',k,triggers,confidence='heuristic')
            nonblank=[v for v in triggers if v.strip()]
            if len(set(nonblank))!=len(nonblank):
                add('LOREBOOK_DUPLICATE_TRIGGER','warning','Repeated identical trigger in one field.',k,triggers)
            if k in ('key','keys') and enabled and e.get('constant') is False and not nonblank:
                add('LOREBOOK_NO_PRIMARY_TRIGGER','warning','Conditional entry has no nonblank primary keyword; check alternative activation rules.',k,triggers,confidence='heuristic')
        if 'probability' in e and (type(e['probability']) not in (int,float) or not 0<=e['probability']<=100):
            add('LOREBOOK_PROBABILITY','warning','Probability is outside the expected 0–100 ST-style range; verify format.','probability',e['probability'])
    if profile is not None:
        groups=[{'key':k,'entries':n,'payload_bytes':b} for k,(n,b) in shared.items() if n>1]
        groups.sort(key=lambda g:(-g['payload_bytes'],-g['entries'],g['key']))
        profile.update({'entries':len(entries),'active_entries':active,'constant_payload_bytes':constant_bytes,
                        'largest_payload_bytes':largest,'active_payload_bytes':total,
                        'shared_exact_key_count':len(groups),'shared_exact_keys':groups[:20],
                        'basis':'UTF-8 payload bytes, literal shared keys only; not tokens or predicted activation. Groups may overlap.'})
    return issues


def _native_lorebook_preflight(data, text):
    """Local Janitor delivery contract, not an emulation of the full importer."""
    issues=[]
    def add(rule, message, field='entries'):
        f=finding(rule,'blocking',message)
        f['source_field']=field
        issues.append(f)
    if len(text.encode('utf-8'))>400_000:
        add('LOREBOOK_SIZE_LIMIT','Lorebook exceeds the 400,000-byte project baseline.')
    if not isinstance(data,list):
        add('LOREBOOK_NATIVE_ROOT','Janitor JSON editor delivery requires a top-level array of entry objects, without the entries wrapper.')
    entries=data if isinstance(data,list) else data.get('entries') if isinstance(data,dict) else None
    if not isinstance(entries,(dict,list)) or not entries:
        add('LOREBOOK_SCHEMA_UNRECOGNIZED','Expected nonempty entries dictionary or editor array.')
        return issues
    seen=set()
    pairs=entries.items() if isinstance(entries,dict) else enumerate(entries)
    for key,e in pairs:
        label=f'entries[{json.dumps(key,ensure_ascii=False)}]'
        if not isinstance(e,dict):
            add('LOREBOOK_NATIVE_REQUIRED_FIELDS',f'{label}: expected an entry object.',label)
            continue
        ident=e.get('id')
        if not isinstance(ident,str) or not ident.strip():
            add('LOREBOOK_NATIVE_ID_REQUIRED',f'{label}: native id must be a nonempty string, separate from uid.',label+'.id')
        elif ident.casefold() in seen:
            add('LOREBOOK_DUPLICATE_NATIVE_ID',f'{label}: duplicate native id.',label+'.id')
        else:seen.add(ident.casefold())
        if not isinstance(e.get('key'),list) or not all(isinstance(k,str) for k in e.get('key',[])) or not isinstance(e.get('content'),str):
            add('LOREBOOK_NATIVE_REQUIRED_FIELDS',f'{label}: required key (string array) and content (string).',label)
        # User-provided native editor entry (2026-12-02). These are the delivery baseline,
        # not claims about the full proprietary schema. Extra ST metadata may be retained.
        for field in ('category','keysRaw','keywordsRaw'):
            if not isinstance(e.get(field),str) or (field=='category' and not e[field].strip()):
                add('LOREBOOK_NATIVE_EDITOR_FIELD',f'{label}: {field} must be a string (nonempty category).',label+'.'+field)
        if type(e.get('enabled')) is not bool:
            add('LOREBOOK_NATIVE_EDITOR_FIELD',f'{label}: enabled must be boolean.',label+'.enabled')
        for field in ('minMessages','priority','insertion_order','probability'):
            value=e.get(field)
            if type(value) is not int or value<0 or (field=='probability' and value>100):
                add('LOREBOOK_NATIVE_EDITOR_FIELD',f'{label}: {field} must be a nonnegative integer (probability <=100).',label+'.'+field)
        if e.get('enabled') is True and isinstance(e.get('content'),str) and not e['content'].strip():
            add('LOREBOOK_NATIVE_REQUIRED_FIELDS',f'{label}: active content cannot be blank.',label+'.content')
        if 'uid' in e and (type(e['uid']) is not int or (isinstance(entries,dict) and str(e['uid'])!=key)):
            add('LOREBOOK_NATIVE_UID_MISMATCH',f'{label}: ST uid must be an integer matching the object key.',label+'.uid')
    return issues


def analyze_text(filename,text,root=None,*,janitor_lorebook=False):
    if not isinstance(text,str):raise TypeError('Le contenu doit être du texte UTF-8')
    path=Path(filename);ext=path.suffix.lower()
    issues=[];syntax=True;fix_preview=text;fix_count=0;metadata={}
    if ext in ('.js','.cjs','.mjs'):
        result=audit_js(text,filename);issues=result['findings'];syntax=result['syntax_ok'];fix_preview=result['fix_preview'];fix_count=result['fix_count'];metadata={'engine':result['engine'],'complexity_basis':result['complexity_basis'],'metrics':result['metrics']}
    elif ext=='.json':
        try:
            data,dupes=strict_json(text)
            for d in sorted(set(dupes)):issues.append(finding('JSON_DUPLICATE_KEY','blocking',f'Clé JSON répétée : {d}'))
            profile={}
            # Recognize explicit card envelopes for review, without introducing a conversion workflow.
            wrapped=isinstance(data,dict) and data.get('spec') in ('chara_card_v2','chara_card_v3') and isinstance(data.get('data'),dict)
            bot=bot_data(data)
            bot_issues=_bot_audit(bot)
            if isinstance(bot,dict) and 'character_book' in bot and any(k in bot for k in ('personality','scenario','first_mes','first_messages')):
                book_issues=_lorebook_audit(bot['character_book'],'','embedded.lorebook.json',embedded=True,profile=profile)
                for item in book_issues:item['source_field']='character_book.'+item.get('source_field','document')
                bot_issues.extend(book_issues)
            if wrapped:
                for item in bot_issues:item['source_field']='data.'+item.get('source_field','document')
            issues.extend(bot_issues)
            if not wrapped:issues.extend(_lorebook_audit(data,text,filename,profile=profile))
            # Native export intent is explicit or indicated by the JanitorAI filename.
            # Ordinary historical sources retain their original audit rules.
            native_target=janitor_lorebook or ('janitorai' in path.stem.casefold() and not wrapped and
                (isinstance(data,list) or isinstance(data,dict) and 'entries' in data and
                 not any(k in data for k in ('personality','scenario','first_mes','first_messages'))))
            if native_target:
                for f in _native_lorebook_preflight(data,text):
                    # Do not charge a duplicated diagnostic twice.
                    issues=[old for old in issues if not (old['rule']==f['rule'] and old.get('source_field','entries')==f.get('source_field','entries'))]
                    issues.append(f)

            # Personas and scenes should not inherit Janitor bot field requirements.
            if isinstance(data,dict) and not any(k in data for k in ('personality','scenario','first_mes','first_message','first_messages','initial_message','mes_example','example_dialogs')) and str(data.get('kind',data.get('type',''))).casefold() in ('persona','scene','scenario','character'):
                from .narrative_semantics import audit_bot_fields
                issues.extend(audit_bot_fields(data))
            metadata={'json_type':type(data).__name__}
            if isinstance(bot,dict) and any(k in bot for k in EXAMPLE_FIELDS):metadata['example_coverage']=example_coverage(bot)
            if profile:metadata['lorebook_profile']=profile
        except json.JSONDecodeError as e:
            issues.append(finding('JSON_SYNTAX','blocking',e.msg,e.lineno,e.colno));syntax=False
            if re.match(r'(?is)^\s*(?:<!doctype\s+html\b|<html\b|<!--)',text):
                issues.append(finding('JSON_SOURCE_HTML','important','Source appears to be HTML rather than JSON; retrieve the actual source, do not repair as JSON.'))
    elif ext in ('.htm','.html'):issues=audit_html(text, public_bio=True)
    elif ext=='.css':issues=audit_css(text)
    elif ext in ('.md','.markdown'):
        issues=audit_markdown(text,path,root)
        # A numbered First Message is a full standalone Markdown file, with
        # no required H1 heading.  Apply player-agency rules by source path.
        if any(p.casefold() in ('05_first_messages','first_messages') for p in path.parts):
            issues.extend(narrative(text,'First Message : '))
    elif ext=='.txt':issues=narrative(text) if '{{user}}' in text else []
    else:issues.append(finding('UNSUPPORTED_FORMAT','info',f'Format non audité : {ext}'))
    # Syntax flags represent lexical/structural parsing failures, not every policy or quality finding.
    if any(i['rule'] in ('CSS_LEXICAL','CSS_BRACES','CSS_DELIMITER','HTML_PARSE') for i in issues):syntax=False
    lines=text.splitlines()
    issues=[_structured_report(i,text,filename,lines) for i in issues]
    score=max(0,100-sum({'blocking':20,'important':8,'warning':2,'info':0}[i['severity']] for i in issues))
    return {'file':str(filename),'bytes':len(text.encode('utf-8')),'syntax_ok':syntax,'findings':sorted(issues,key=lambda x:(SEVERITY_ORDER[x['severity']],x['line'],x['col'])),
            'counts':dict(collections.Counter(x['severity'] for x in issues)), 'objective_score':score,'score_scope':'Pénalité mécanique seulement ; canon et qualité narrative non évalués',
            'fix_preview':fix_preview,'fix_count':fix_count,'metadata':metadata}


def scan_workspace(workspace):
    files=[];counts=collections.Counter();total=0
    for path in workspace.list_files():
        if Path(path).suffix.lower() not in TEXT_EXT:continue
        result=analyze_text(path,workspace.read(path),root=workspace.root)
        total+=1;counts.update(result['counts']);files.append({k:v for k,v in result.items() if k not in ('fix_preview',)})
    from .bot_folders import read_bot_directory
    bots=[]
    for path in workspace.list_files():
        if path.endswith(('/01_Options.txt','/Options.txt')):
            bots.append(read_bot_directory(workspace,path.rsplit('/',1)[0]))
    return {'files':files,'files_checked':total,'counts':dict(counts),
            'bot_folders':[{'path':b['path'],'ready':b['ready'],'openers':b['openers'],'errors':b['errors'],'warnings':b['warnings']} for b in bots],
            'scope':'Contrôles mécaniques; expertise narrative et JanitorAI réel non vérifiés'}
