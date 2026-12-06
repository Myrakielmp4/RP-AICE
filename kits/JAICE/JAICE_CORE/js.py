"""Original JavaScript lexical analyzer and Janitor-specific lint rules.
Node's built-in parser checks syntax; lexer supplies conservative structural checks.
No third-party compiler, parser, package or network dependency.
"""
import re, shutil, subprocess
from dataclasses import dataclass
from .common import finding, linecol

SCRIPT_LIMIT=400_000
ASSIGN={'=','+=','-=','*=','/=','%=','**=','??=','||=','&&=','++','--','&=','|=','^=','<<=','>>=','>>>='}
PUNCT=sorted(['>>>=','<<=','>>=','===','!==','>>>','**=','??=','&&=','||=','=>','?.','==','!=','<=','>=','++','--','+=','-=','*=','/=','%=','&&','||','??','**','<<','>>','&=','|=','^=','...','??','?.'],key=len,reverse=True)
EXTERNAL={'require','fetch','XMLHttpRequest','WebSocket','eval','setTimeout','setInterval'}
CONTROL={'if','for','while','switch','case','catch','&&','||','??','?'}

@dataclass(frozen=True)
class Token:
    value:str
    kind:str
    pos:int


def tokenize(source):
    """Lossless offsets of executable token spans (comments/strings are inert)."""
    tokens=[];issues=[];n=len(source);i=0
    def fail(msg,p):issues.append(finding('JS_LEXICAL','blocking',msg,*linecol(source,p)))
    def segment(lo,hi):
        i=lo
        while i<hi:
            c=source[i]
            if c.isspace():i+=1;continue
            if source.startswith('//',i):
                e=source.find('\n',i+2,hi);i=hi if e<0 else e;continue
            if source.startswith('/*',i):
                e=source.find('*/',i+2,hi)
                if e<0:fail('Commentaire /* non terminé',i);return
                i=e+2;continue
            if c in "'\"":
                q=c;start=i;i+=1
                while i<hi:
                    if source[i]=='\\':i+=2;continue
                    if source[i]==q:i+=1;break
                    if source[i]=='\n':break
                    i+=1
                else:pass
                if i>hi or i<=start+1 or source[i-1]!=q:fail('Chaîne non terminée',start)
                tokens.append(Token(source[start:i],'string',start));continue
            if c=='`':
                start=i;i+=1
                # Preserve interpolation content as executable tokens, not opaque prose.
                while i<hi:
                    if source[i]=='\\':i+=2;continue
                    if source[i]=='`':i+=1;break
                    if source.startswith('${',i):
                        i+=2;expr=i;level=1;quote=None
                        while i<hi and level:
                            a=source[i]
                            if quote:
                                if a=='\\':i+=2;continue
                                if a==quote:quote=None
                            elif a in "'\"`":quote=a
                            elif source.startswith('//',i):
                                e=source.find('\n',i,hi);i=hi if e<0 else e;continue
                            elif source.startswith('/*',i):
                                e=source.find('*/',i+2,hi);i=hi if e<0 else e+2;continue
                            elif a=='{':level+=1
                            elif a=='}':level-=1
                            i+=1
                        if level:fail('Interpolation ${...} non fermée',expr);break
                        segment(expr,i-1)
                        continue
                    i+=1
                if i>hi or source[i-1]!='`':fail('Template string non terminée',start)
                tokens.append(Token('`','template',start));continue
            if c=='/' and not source.startswith(('//','/*'),i):
                prev=tokens[-1].value if tokens else ''
                # Conservative recognition of regex literals (so patterns are not read as JS code).
                if prev in ('','=', '(', '[', '{', ',', ':', 'return','=>','!','?','&&','||',';', 'case'):
                    start=i;i+=1;esc=False;klass=False
                    while i<hi and source[i]!='\n':
                        z=source[i]
                        if esc:esc=False
                        elif z=='\\':esc=True
                        elif z=='[':klass=True
                        elif z==']':klass=False
                        elif z=='/' and not klass:
                            i+=1
                            while i<hi and (source[i].isalpha()):i+=1
                            break
                        i+=1
                    tokens.append(Token(source[start:i],'regex',start));continue
            if c.isalpha() or c in '_$':
                start=i;i+=1
                while i<hi and (source[i].isalnum() or source[i] in '_$'):i+=1
                tokens.append(Token(source[start:i],'id',start));continue
            if c.isdigit():
                start=i;i+=1
                while i<hi and (source[i].isalnum() or source[i] in '._'):i+=1
                tokens.append(Token(source[start:i],'number',start));continue
            p=next((p for p in PUNCT if source.startswith(p,i)),c)
            tokens.append(Token(p,'punct',i));i+=len(p)
    segment(0,n)
    tokens.sort(key=lambda t:t.pos)
    return tokens,issues


def check_syntax(source, timeout=8):
    node=shutil.which('node')
    if not node:return None,'Node.js absent (l’analyse syntaxique complète ne peut pas être certifiée)'
    try:
        p=subprocess.run([node,'--check','--input-type=commonjs','-'],input=source,text=True,capture_output=True,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired) as e:return None,str(e)
    return p.returncode==0, (p.stderr or '').strip()[-850:]


def context_path(t,i,aliases):
    if i>=len(t):return None,i,False
    root=t[i].value
    if root!='context' and root not in aliases:return None,i,False
    path=aliases.get(root,'context');j=i+1;dynamic=False
    while j<len(t):
        if t[j].value in ('.','?.') and j+1<len(t) and t[j+1].kind=='id':
            path+='.'+t[j+1].value;j+=2;continue
        if t[j].value=='?.' and j+1<len(t) and t[j+1].value=='[':
            j+=1
        if t[j].value=='[':
            if j+2<len(t) and t[j+2].value==']' and t[j+1].kind in ('string','number'):
                part=t[j+1].value
                path+='.'+part[1:-1] if t[j+1].kind=='string' else '.'+part
                j+=3;continue
            dynamic=True
            # Advance over a computed property so the caller can see the assignment operator.
            nesting=1;j+=1
            while j<len(t) and nesting:
                if t[j].value=='[':nesting+=1
                elif t[j].value==']':nesting-=1
                j+=1
            continue
        break
    return path,j,dynamic


def aliases_for(t):
    a={}
    for i in range(len(t)-4):
        if t[i].value in ('let','const','var') and t[i+1].value=='{':
            # Only static destructuring of known context roots; reject dynamic bindings elsewhere.
            k=i+2;bindings=[]
            while k<len(t) and t[k].value!='}':
                if t[k].kind=='id' and (k==i+2 or t[k-1].value==','):
                    key=t[k].value;alias=key
                    if k+2<len(t) and t[k+1].value==':' and t[k+2].kind=='id':
                        alias=t[k+2].value;k+=2
                    bindings.append((key,alias))
                k+=1
            if k+2<len(t) and t[k+1].value=='=' and t[k+2].value=='context':
                for key,alias in bindings:
                    if key in ('chat','character'):a[alias]='context.'+key
        if t[i].value in ('let','const','var') and t[i+1].kind=='id' and t[i+2].value=='=':
            path,end,dyn=context_path(t,i+3,a)
            if path and not dyn and path in ('context','context.chat','context.character') and end<len(t) and t[end].value in (';',',','}'):
                a[t[i+1].value]=path
    return a


def _readonly(path):
    if not path:return False
    if path in ('context','context.chat','context.character'):return True
    if path.startswith('context.chat.'):return True
    if path.startswith('context.character.') and path not in ('context.character.scenario','context.character.personality'):return True
    return False


def audit_js(source, filename='script.js'):
    # Oversized scripts are already invalid for the project's sandbox.
    # Do not run expensive token-wide semantics/CFG passes on rejected input.
    # Report an explicit incomplete analysis, never mark syntax verified.
    size=len(source.encode('utf-8'))
    if size>SCRIPT_LIMIT:
        issue=finding('JS_SIZE','blocking',f'{size} octets, plafond projet {SCRIPT_LIMIT} octets',1,1,
                      confidence='structural',suggestion='Découper les fonctions en scripts autonomes, sans dépendances croisées.')
        return {'syntax_ok':False,'findings':[issue],'fix_preview':source,'fix_count':0,
                'metrics':{'lines':source.count('\n')+(0 if not source or source.endswith('\n') else 1),
                           'analysis_truncated':True,'reason':'size_limit_exceeded'},
                'complexity_basis':'Skipped: project script size is already blocking',
                'engine':'JAICE size guard; full JavaScript analysis not attempted', 'bytes':size}
    t,issues=tokenize(source);fixes=[]
    def emit(rule,level,msg,p,suggestion='',confidence='structural'):
        issues.append(finding(rule,level,msg,*linecol(source,p),confidence,suggestion))
    size=len(source.encode('utf-8'))
    if size> SCRIPT_LIMIT:emit('JS_SIZE','blocking',f'{size} octets, plafond projet {SCRIPT_LIMIT} octets',0,'Découper les fonctions en scripts autonomes, sans dépendances croisées.')
    syntax,detail=check_syntax(source)
    if syntax is False:emit('JS_SYNTAX','blocking','Syntaxe invalide : '+detail,0)
    if syntax is None:emit('JS_CHECK_UNAVAILABLE','blocking',detail,0)
    for issue in []:pass
    a=aliases_for(t);values=[x.value for x in t]
    for i,token in enumerate(t):
        v=token.value;prev=values[i-1] if i else ''
        if v=='debugger' and (i+1==len(t) or values[i+1] in (';', '}')):
            emit('JS_DEBUGGER','blocking','Instruction debugger dans le script',token.pos,'Retirer après inspection.')
        if v in ('import','export') and prev not in ('.','?.') and not (i+1<len(t) and values[i+1]==':'):
            emit('JS_EXTERNAL','blocking','Import/export non autonome pour le sandbox JanitorAI',token.pos,'Intégrer uniquement la logique nécessaire dans le script.')
        if v in EXTERNAL and prev not in ('.','?.') and i+1<len(t) and values[i+1]=='(':
            emit('JS_EXTERNAL','blocking',f'Appel non autonome ou non garanti : {v}()',token.pos)
        if v in ('process','document','window','localStorage','sessionStorage') and prev not in ('.','?.','const','let','var','function') and i+1<len(t) and values[i+1] in ('.','?.','['):
            emit('JS_EXTERNAL','blocking',f'Global externe non garanti : {v}',token.pos)
        if v=='Function' and i+1<len(t) and values[i+1]=='(':
            emit('JS_EXTERNAL','blocking','Construction dynamique Function(...)',token.pos)
        if v=='var' and prev not in ('.','?.'):
            emit('JS_VAR','warning','Portée de fonction var : préférer let/const quand cela ne modifie pas les comportements',token.pos)
        if v in ('==','!='):
            emit('JS_LOOSE_EQUALITY','warning','Égalité coercitive : vérifier le comportement voulu (notamment == null)',token.pos)
        if v=='while' and i+3<len(t) and values[i+1]=='(' and values[i+2]=='true' and values[i+3]==')':
            emit('JS_UNBOUNDED_LOOP','important','while(true) : vérifier un arrêt explicite, les budgets d’exécution et les branches break',token.pos,confidence='heuristic')
        if v=='catch':
            j=i+1
            if j<len(t) and values[j]=='(':
                depth=1;j+=1
                while j<len(t) and depth:
                    if values[j]=='(':depth+=1
                    elif values[j]==')':depth-=1
                    j+=1
            if j+1<len(t) and values[j]=='{' and values[j+1]=='}':
                # catch(_) is a common deliberate recoverable-parse guard.
                ignored= any(x=='_' for x in values[i+1:j])
                level='info' if ignored else 'important'
                emit('JS_EMPTY_CATCH',level, 'catch vide'+(' (paramètre _ : omission potentiellement volontaire)' if ignored else ' : l’erreur est silencieusement absorbée'),token.pos,confidence='heuristic')
        if token.kind=='regex' and re.search(r'\([^)]*[+*][^)]*\)[+*]',v):
            emit('JS_REGEX_BACKTRACK','important','Quantificateurs imbriqués dans RegExp : risque de retour arrière exponentiel',token.pos,confidence='heuristic')
        if v=='console' and i+2<len(t) and values[i+1]=='.' and values[i+2]=='log':
            emit('JS_CONSOLE','info','Journalisation à réduire dans le script publié',token.pos)
        if v in ('context',*a.keys()) and prev not in ('.','?.','let','const','var','function'):
            path,end,dyn=context_path(t,i,a)
            if path and end<len(t):
                op=values[end]
                if op in ASSIGN or prev in ('++','--'):
                    if dyn:emit('JS_DYNAMIC_CONTEXT_WRITE','blocking','Écriture sur une clé dynamique du contexte : cible non vérifiable',token.pos)
                    elif _readonly(path):emit('JS_READONLY','blocking',f'Champ de contexte en lecture seule : {path}',token.pos)
                    elif path in ('context.character.scenario','context.character.personality') and op=='+=':
                        emit('JS_CONTEXT_GROWTH','warning',f'Accumulation potentiellement répétée : {path}',token.pos,'Utiliser un bloc balisé, idempotent et borné.')
        if v in ('delete',) and i+1<len(t):
            path,end,dyn=context_path(t,i+1,a)
            if path and (dyn or _readonly(path)):emit('JS_READONLY','blocking','Suppression interdite de '+path,token.pos)
        if v in ('Object','Reflect') and i+3<len(t) and values[i+1]=='.' and values[i+3]=='(':
            api=values[i+2]
            if api in ('assign','defineProperty','defineProperties','set','deleteProperty','setPrototypeOf'):
                path,end,dyn=context_path(t,i+4,a)
                if path:
                    allow=False
                    if path=='context.character' and api=='assign':
                        # Strictly accept only a single static literal containing scenario/personality.
                        arg=values[end:]
                        if len(arg)>3 and arg[0]==',' and arg[1]=='{':
                            k=end+2;props=[];safe=True;depth=0
                            while k<len(t):
                                if values[k]=='}' and depth==0:break
                                if values[k] in ('{','[','('):depth+=1
                                if values[k] in ('}',']',')'):depth-=1
                                if depth==0 and values[k] in ('...', '['):safe=False
                                if depth==0 and values[k] in ('personality','scenario') and k+1<len(t) and values[k+1]==':':props.append(values[k])
                                k+=1
                            # require only simple key/value pairs at this top level
                            fragment=values[end+2:k]
                            key_count=sum(1 for idx,x in enumerate(fragment) if x==':' and idx>0)
                            allow=safe and bool(props) and key_count==len(props) and all(x in ('personality','scenario') for x in props) and k+1<len(t) and values[k+1]==')'
                    if path=='context.character' and api in ('set','defineProperty') and end+2<len(t) and values[end]==',' and t[end+1].kind=='string':
                        allow=t[end+1].value[1:-1] in ('personality','scenario')
                    if not allow:emit('JS_INDIRECT_WRITE','blocking',f'Mutation indirecte du contexte non prouvée sûre : {v}.{api}({path}, ...)',token.pos)
    # Duplicate object keys: only in object literal contexts (not class/function block).
    for i,x in enumerate(t):
        if x.value!='{' or not (i and values[i-1] in ('=', '(', 'return', '[', '=>',':',',')):continue
        depth=0;keys=set();j=i+1
        while j<len(t):
            z=values[j]
            if z in ('{','[','('):depth+=1
            elif z in ('}',']',')'):
                if z=='}' and depth==0:break
                depth-=1
            if depth==0 and (j==i+1 or values[j-1]==',') and j+1<len(t) and values[j+1]==':':
                key=z.strip('"\'')
                if key in keys:emit('JS_DUPLICATE_KEY','important','Clé objet répétée : '+key,t[j].pos)
                keys.add(key)
            j+=1
    # Recognize safe whitespace-only edits; preserve all other content.
    lines=source.splitlines(keepends=True);offset=0
    for line in lines:
        clean=line.rstrip('\r\n');trail=len(clean)-len(clean.rstrip(' \t'))
        if trail:
            start=offset+len(clean)-trail
            # A template literal can contain meaningful spaces at EOL.
            # Without a complete range-aware parser, never mutate whitespace in such a file.
            if '`' not in source:fixes.append((start,offset+len(clean),''))
            emit('JS_TRAILING_SPACE','info','Espaces en fin de ligne : ne pas modifier sans vérifier les template literals',start)
        offset+=len(line)
    if source and not source.endswith('\n'):
        fixes.append((len(source),len(source),'\n'))
        emit('JS_FINAL_NEWLINE','info','Ajouter un saut de ligne final',len(source))
    proposed=source
    for start,end,replacement in sorted(fixes,reverse=True):proposed=proposed[:start]+replacement+proposed[end:]
    from .js_rules import extra_js_rules
    from .js_semantics import semantic_js
    from .js_async import async_flow_js
    from .js_scope import scope_js
    from .js_control_flow import control_flow_js
    from .js_architecture import architecture_js,architecture_findings
    issues.extend(extra_js_rules(source,t,aliases=a))
    issues.extend(semantic_js(source,t))
    issues.extend(async_flow_js(source,t))
    flow=control_flow_js(source,t)
    issues.extend(flow['findings'])
    scope_report=scope_js(source,t)
    issues.extend(scope_report['findings'])
    arch=architecture_js(source,t)
    issues.extend(architecture_findings(source,t,arch))
    from .js_callbacks import callback_findings
    issues.extend(callback_findings(source,t))
    from .js_quality import quality_js
    quality=quality_js(source,t,arch,scope_report)
    issues.extend(quality['findings'])
    uniq={(f['rule'],f['line'],f['col'],f['message']):f for f in issues}
    metrics={
      'lines':source.count('\n')+(0 if not source or source.endswith('\n') else 1),
      'lexical_tokens':len(t),
      'function_keywords':values.count('function'),
      'arrow_functions':values.count('=>'),
      'conditional_keywords':sum(values.count(k) for k in ('if','switch','for','while','catch')),
      'context_references':values.count('context'),
      'comments':len(re.findall(r'(?m)^\s*//|/\*',source)),
      'max_line_characters':max((len(line) for line in source.splitlines()),default=0),
    }
    metrics['control_flow']=flow['metrics']
    metrics['lexical_scope']=scope_report['metrics']
    metrics['architecture']=arch['metrics']
    metrics['quality']=quality['metrics']
    return {'syntax_ok':syntax is True,'findings':sorted(uniq.values(),key=lambda f:(f['line'],f['col'],f['rule'])),
            'fix_preview':proposed,'fix_count':len(fixes),'metrics':metrics,
            'complexity_basis':'token-based function topology plus conservative structured completion; not a full ECMAScript CFG',
            'engine':'Node.js built-in parser + JAICE original lexical rules', 'bytes':size}
