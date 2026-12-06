"""Stable JSON-first tools accessible to ChatGPT sandbox orchestration."""
import difflib
import re
from pathlib import Path
from .audit import analyze_text,scan_workspace
from .clones import clone_findings,clone_coverage
from .workspace import WorkspaceError
from .common import sha
from .simulate import simulate
from .release import validate_release
from .debt import snapshot,compare,priorities
from .bot_profile import profile
from .catalog import template_list, read_template, generate_template

COMMANDS={
 'review_checklist':('List evidence review questions for an existing JAICE rubric', {'kind':'str'}),
 'evidence_review':('Review declared evidence coverage and comparable scorecard revisions', {'plan':'object','previous':'object?'}),
 'scorecard':('Calculate the active evidence-based JAICE scorecard and comparable progress', {'kind':'str','coverage':'object','issues':'list[object]','scope':'str?','previous':'object?'}),
 'context_budget':('Sum low, typical and concurrent-worst token counts with unknown-aware headroom', {'fixed':'object','resources':'list[object]','budget':'int?','basis':'str?'}),
 'list':('List workspace files',{}),
 'health':('Check project health across files; include mechanical diagnostics and a human-review checklist',{}),
 'hybrid_audit':('Build a local hybrid audit package without invoking any LLM',{'path':'str'}),
 'trace_audit':('Inspect observed responses in a JSON conversation transcript without executing an LLM',{'path':'str'}),
 'trace_long_compare':('Compare two source-bound selected long histories without causal certification',{'path':'str'}),
 'trace_long':('Audit one selected long history, with global evidence and window counts',{'path':'str'}),
 'trace_compare':('Compare supplied transcripts only when prompts are aligned',{'traces':'object'}),
 'bio_class_audit':('Inventory bio HTML class names without assuming current JanitorAI CSS selectors',{'path':'str'}),
 'bio_class_migrate':('Preview or apply an explicitly supplied CSS class mapping with SHA compare-and-swap; preserve CSS, JS and text',{'path':'str','mapping_path':'str','apply':'bool?','expected_sha':'str?'}),
 'dialogue_guard':('Check that a revision changes only spoken dialogue of organic NPCs; do not rewrite text',{'original':'str','revised':'str','character_kind':'str','speaker_kinds':'object?'}),
 'semantic_validate':('Validate evidence in a supplied external LLM JSON report',{'path':'str','report_path':'str'}),
 'semantic_compare':('Compare evidence-backed external model reports tied to source hashes without calling an LLM',{'path':'str','reports':'object'}),
 'benchmark':('Run a reproducible rule benchmark; do not claim ESLint parity',{}),
 'reference_parity':('Compare JAICE diagnostics with an independent built-in or user-supplied declarative ESLint reference',{'path':'str?'}),
 'read':('Read a workspace file',{'path':'str'}),
 'lorebook_preflight':('Validate an explicitly selected JanitorAI standalone lorebook before delivery',{'path':'str'}),
 'inspect':('Inspect JavaScript, JSON, HTML, CSS, Markdown or text',{'path':'str'}),
 'scan':('Scan workspace files',{}),
 'find':('Find a string in workspace files',{'query':'str'}),
 'clones':('Find duplicated JavaScript token sequences across files',{'min_tokens':'int?'}),
 'js_architecture':('Analyze a local JavaScript call graph, cycles and complexity hotspots',{'path':'str'}),
 'context_coupling':('Inspect shared reads and writes among standalone scripts using JanitorAI context',{'paths':'list[str]?' }),
 'js_scope':('Inspect JavaScript scopes, declarations, references and assignments',{'path':'str','name':'str?'}),
 'js_quality':('Non-destructive JavaScript quality review: parameters, const, equality, nesting and metrics',{'path':'str'}),
 'fix':('Preview or apply strictly safe fixes',{'path':'str','apply':'bool?','expected_sha':'str?'}),
 'write':('Create or replace a file with validation and SHA compare-and-swap',{'path':'str','content':'str','expected_sha':'str?'}),
 'rollback':('Restore a previous saved revision',{'path':'str','expected_sha':'str?'}),
 'simulate':('Simulate TRUSTED JavaScript scripts locally',{'paths':'list[str]','messages':'list[str]','persist':'bool?','time_ms':'int?'}),
 'stress':('Run long-conversation simulation and track size growth',{'paths':'list[str]','messages':'list[str]','turns':'int?','budget_bytes':'int?'}),
 'gate':('Review a bot card and associated scripts/lorebooks for local readiness; simulation is opt-in',{'bot':'str','scripts':'list[str]','mode':'str?','avatar_review_confirmed':'bool?','lorebooks':'list[str]?','simulate':'bool?'}),
 'hash':('Calculate a file SHA-256',{'path':'str'}),
 'replace':('Apply a unique targeted replacement with diff, SHA check and rollback',{'path':'str','old':'str','new':'str','apply':'bool?','expected_sha':'str?'}),
 'baseline':('Record an audited technical-debt baseline',{'output':'str?'}),
 'delta':('Compare new findings against a baseline',{'baseline':'str'}),
 'priorities':('Prioritize technical debt',{}),
 'bot_profile':('Inventory and expert review of bot-card fields',{'path':'str'}),
 'janitor_review':('Review JanitorAI openers, fields, scripts, memory and publishing conditions',{'path':'str','scripts':'list[str]?','simulate':'bool?','canon_contract':'str?','lorebooks':'list[str]?'}),
 'canon_matrix':('Compare explicitly sourced canon facts against bot fields and static script strings',{'bot':'str','contract':'str','scripts':'list[str]?'}),
 'resource_overlap':('Compare substantial repeated text and original source volumes across bot fields, supplied native/legacy lorebooks and simple script literals',{'bot':'str','scripts':'list[str]?','lorebooks':'list[str]?'}),
 'opening_matrix':('Compare first-message variants for repetitions without judging the story',{'bot':'str'}),
 'memory_trace':('Trace URE capsules, authored scenario text and token budgets across simulated turns',{'paths':'list[str]','messages':'list[str]','scenario':'str?','persist':'bool?','budget_bytes':'int?'}),
 'tag_catalog':('List official tags and content ratings separate from the ten character tags',{}),
 'tag_report':('Inspect official and custom tags, contradictions and remaining tag slots',{'path':'str'}),
 'tag_recommend':('Suggest official tags, content warnings and worlds with preview and optional SHA-guarded application',{'path':'str','world':'str?','themes':'list[str]?','apply':'bool?','expected_sha':'str?'}),
 'templates':('List bot, lorebook and script templates',{}),
 'template_crash_test':('Run template lifecycle checks for instructions, avatars, bios and URE false positives',{}),
 'ure_profile':('Inspect URE roles, author fields and memory capsules',{'paths':'list[str]'}),
 'ure_matrix':('Run URE engines in two orders and under two persistence hypotheses',{'paths':'list[str]','messages':'list[str]','turns':'int?','budget_bytes':'int?'}),
 'template':('Read a built-in template without creating a file',{'template_id':'str'}),
 'create_template':('Generate a selected authoring template',{'template_id':'str','path':'str','fields':'dict?'}),
 'bot_folder':('Validate and read a bot folder including all opening variants and options',{'path':'str'}),
 'avatar_status':('Inspect an image file or a bot folder without claiming a visual review',{'path':'str'}),
 'avatar_install':('Preview or replace an avatar placeholder using SHA compare-and-swap',{'path':'str','source':'str','expected_sha':'str?','apply':'bool?'}),
 'avatar_placeholder':('Add a neutral PNG placeholder without overwriting the existing bot assets',{'path':'str','apply':'bool?'}),
 'policy_report':('Report content-guideline compliance, uncertainties and required visual review',{'path':'str'}),

}
class Registry:
    def __init__(self,ws):self.ws=ws
    def specs(self):return [{'name':name,'description':data[0],'arguments':data[1]} for name,data in COMMANDS.items()]
    def call(self,name,args=None):
        if name not in COMMANDS:raise WorkspaceError('Outil inconnu : '+name)
        a=args or {};w=self.ws
        if not isinstance(a,dict):raise WorkspaceError('Arguments JSON objet attendus')
        if name in ('review_checklist','evidence_review'):
            from .evidence_review import checklist, evidence_review
            return (checklist if name=='review_checklist' else evidence_review)(**a)
        if name in ('scorecard','context_budget'):
            from .review_metrics import scorecard, context_budget
            return (scorecard if name=='scorecard' else context_budget)(**a)
        if name=='trace_long_compare':
            from .trace_audit import read_long_comparison
            return read_long_comparison(w._safe(a['path']))
        if name=='trace_long':
            from .trace_audit import read_long_trace
            return read_long_trace(w._safe(a['path']))
        if name=='trace_audit':
            from .trace_audit import audit_trace
            return audit_trace(w.read(a['path']))
        if name=='trace_compare':
            from .trace_audit import compare_traces
            traces=a['traces']
            if not isinstance(traces,dict):raise WorkspaceError('traces doit être un objet {nom: chemin}')
            return compare_traces({label:w.read(path) for label,path in traces.items()})
        if name=='hybrid_audit':
            from .semantic_contract import audit_packet
            return audit_packet(a['path'],w.read(a['path']))
        if name=='semantic_validate':
            from .semantic_contract import validate_semantic_report
            return validate_semantic_report(w.read(a['path']),w.read(a['report_path']))
        if name=='semantic_compare':
            import json
            from .semantic_contract import compare_semantic_reports
            report_paths=a['reports']
            if not isinstance(report_paths,dict):raise WorkspaceError('reports doit être un objet {nom: chemin}')
            reports={provider:json.loads(w.read(path)) for provider,path in report_paths.items()}
            return compare_semantic_reports(w.read(a['path']),reports)
        if name=='bio_class_audit':
            from .bio_class_migration import audit_bio_classes
            return audit_bio_classes(w.read(a['path']))
        if name=='bio_class_migrate':
            from .bio_class_migration import migrate_bio_classes
            html=w.read(a['path'])
            result=migrate_bio_classes(html,w.read(a['mapping_path']))
            result['applied']=False
            if a.get('apply') and result['changed']:
                if not a.get('expected_sha'):raise WorkspaceError('expected_sha obligatoire avant migration')
                written=w.write(a['path'],result['preview'],expected_sha=a['expected_sha'])
                result['applied']=True
                result['write']=written
            return result
        if name=='dialogue_guard':
            from .dialogue_naturalness import check_dialogue_revision
            return check_dialogue_revision(w.read(a['original']),w.read(a['revised']),a.get('character_kind','unknown'),a.get('speaker_kinds'))
        if name=='list':return {'files':w.list_files()}

        if name=='tag_catalog':
            from .tags import catalog
            return catalog()
        if name in ('tag_report','tag_recommend'):
            import json
            from .bot_folders import read_bot_directory, parse_options, _format_options
            from .tags import analyze_tags,recommend_tags
            path=a['path']
            is_json=Path(path).suffix.lower()=='.json'
            if is_json:
                data=json.loads(w.read(path))
                if not isinstance(data,dict):raise WorkspaceError('Fiche bot objet attendu')
            else:
                folder=read_bot_directory(w,path)
                if not folder['ready'] and any(e.startswith(('BOT_OPTIONS','BOT_MISSING_FILE')) for e in folder['errors']):
                    raise WorkspaceError('Options invalides : '+str(folder['errors'][:4]))
                data=folder['compiled']
            if name=='tag_report':return analyze_tags(data)
            supplied_world=a.get('world')
            supplied_themes=a.get('themes')
            if supplied_world is not None:
                if not isinstance(supplied_world,str) or not supplied_world.strip() or len(supplied_world)>60:
                    raise WorkspaceError('world : nom fourni explicitement, 1 à 60 caractères')
                data={**data,'world':supplied_world.strip()}
            if supplied_themes is not None:
                if not isinstance(supplied_themes,list) or len(supplied_themes)>10 or any(not isinstance(t,str) or not t.strip() or len(t)>60 for t in supplied_themes):
                    raise WorkspaceError('themes : liste de 0 à 10 libellés de 60 caractères maximum')
                data={**data,'themes':supplied_themes}
            proposal=recommend_tags(data)
            validation=analyze_tags({**data,'tags':proposal['proposed_tags']})
            proposal['proposed_findings']=validation['findings']
            proposal['safe_to_apply']=validation['ready'] and not proposal['not_added']
            if is_json:
                proposal['diff']='';proposal['changed']=False;proposal['applied']=False
                proposal['note']='Fiche JSON : proposition de tags seulement ; modifier avec replace/write sous SHA.'
                if a.get('apply'):raise WorkspaceError('Application sur JSON refusée : utiliser replace/write avec contrôle SHA')
                return proposal
            options_file=path+'/01_Options.txt' if folder['layout']=='numbered' else path+'/Options.txt'
            before=w.read(options_file);opts=parse_options(before)
            # Preserve comments, linked-script blocks and the author's own formatting.
            after=re.sub(r'(?m)^Tags:[^\n\r]*', 'Tags: '+', '.join(proposal['proposed_tags']), before, count=1)
            delta=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+options_file,tofile='b/'+options_file))
            changed=before!=after
            applied=False
            if a.get('apply'):
                if not a.get('expected_sha'):raise WorkspaceError('expected_sha obligatoire avant application')
                if not proposal['safe_to_apply']:
                    raise WorkspaceError('Proposition incompatible ou tags insuffisants ; revoir le rating, les CW et les suggestions')
                if changed:w.write(options_file,after,expected_sha=a['expected_sha']);applied=True
            return {**proposal,'diff':delta,'changed':changed,'applied':applied,'options_file':options_file,'new_sha256':sha(after)}
        if name=='reference_parity':
            import json
            from .js_parity import bundled_oracle,compare_oracle
            data=json.loads(w.read(a['path'])) if a.get('path') else bundled_oracle()
            return compare_oracle(data)
        if name=='template_crash_test':
            from .template_crash import crash_test_templates
            return crash_test_templates()
        if name=='templates':return template_list()
        if name=='ure_profile':
            from .ure import profile_suite
            return profile_suite(w,a['paths'])
        if name=='ure_matrix':
            from .ure import matrix_suite
            return matrix_suite(w,a['paths'],a['messages'],a.get('turns',12),a.get('budget_bytes',30000))
        if name=='template':return read_template(a['template_id'])
        if name=='create_template':return generate_template(w,a['template_id'],a['path'],a.get('fields'))
        if name=='avatar_status':
            from .avatar import inspect_avatar
            return inspect_avatar(w,a['path'])
        if name=='avatar_placeholder':
            from .avatar import add_placeholder
            return add_placeholder(w,a['path'],a.get('apply',False))
        if name=='policy_report':
            from .bot_folders import read_bot_directory
            from .policy import policy_audit
            if Path(a['path']).suffix.lower()=='.json':
                import json
                bot=json.loads(w.read(a['path']))
                avatar={'status':'not_present_in_json','visually_verified':False}
            else:
                info=read_bot_directory(w,a['path'])
                bot=info['compiled'];avatar=info['avatar']
            issues=policy_audit(bot)
            from .policy import script_policy_audit
            script_findings=[]
            for script_path in (bot.get('linked_scripts',[]) if isinstance(bot.get('linked_scripts'),list) else []):
                try:script_findings.extend(script_policy_audit(w.read(script_path),script_path))
                except WorkspaceError:script_findings.append({'rule':'POLICY_SCRIPT_MISSING','severity':'blocking','message':'Script lié introuvable : '+script_path})
            return {'local_rule_check_passed':not any(f['severity']=='blocking' for f in [*issues,*script_findings]),
                    'script_findings':script_findings,
                    'findings':issues,'avatar':avatar,'visual_review_required':True,
                    'moderation_approved':False,
                    'human_review_topics':['age','family','nonhuman','self-harm','violence','discrimination',
                                           'real-world tragedies','sexual consent','Dead Dove','copyright',
                                           'avatar','bio images','script-injected lore'],
                    'reference':'skills/janitor-content-guidelines.md',
                    'scope':'Heuristics only: semantic intent, images and moderation are never certified'}
        if name=='avatar_install':
            from .avatar import install_avatar
            return install_avatar(w,a['path'],a['source'],a.get('expected_sha'),a.get('apply',False))
        if name=='bot_folder':
            from .bot_folders import read_bot_directory
            return read_bot_directory(w,a['path'])
        if name=='context_coupling':
            from .js_coupling import analyze_context_coupling,MAX_SCRIPTS
            paths=a.get('paths')
            if paths is None:
                paths=[p for p in w.list_files() if Path(p).suffix.lower() in ('.js','.mjs','.cjs')]
            if not isinstance(paths,list) or len(paths)>MAX_SCRIPTS or len(set(paths))!=len(paths) or any(not isinstance(p,str) for p in paths):
                raise WorkspaceError('context_coupling : liste de 0 à 48 scripts distincts attendue')
            if any(Path(p).suffix.lower() not in ('.js','.mjs','.cjs') for p in paths):
                raise WorkspaceError('context_coupling : scripts JavaScript seulement')
            try:
                return analyze_context_coupling({p:w.read(p) for p in paths})
            except ValueError as exc:
                raise WorkspaceError(str(exc)) from exc
        if name=='health':
            from .quality import health_report
            return health_report(w)
        if name=='benchmark':
            from .benchmark import run_benchmark
            return run_benchmark()
        if name=='read':return {'path':a['path'],'content':w.read(a['path']),'sha256':w.hash(a['path'])}
        if name=='hash':return {'sha256':w.hash(a['path'])}
        if name=='replace':
            path=a['path'];before=w.read(path);old=a['old'];new=a['new']
            if not isinstance(old,str) or not old or not isinstance(new,str):raise WorkspaceError('old non vide et new de type texte requis')
            n=before.count(old)
            if n!=1:raise WorkspaceError(f'Remplacement refusé : {n} occurrences, exactement une attendue')
            after=before.replace(old,new,1)
            report=analyze_text(path,after,root=w.root)
            if any(x['severity']=='blocking' for x in report['findings']):
                raise WorkspaceError('Remplacement invalide : '+str([x['rule'] for x in report['findings'] if x['severity']=='blocking'][:4]))
            diff=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+path,tofile='b/'+path))
            applied=False
            if a.get('apply'):
                if not a.get('expected_sha'):raise WorkspaceError('expected_sha obligatoire pour la modification')
                w.write(path,after,expected_sha=a['expected_sha']);applied=True
            return {'path':path,'changed':after!=before,'applied':applied,'diff':diff,'new_sha256':sha(after)}
        if name=='baseline':
            output=a.get('output','JAICE_BASELINE.json')
            report=snapshot(w)
            return w.write(output,__import__('json').dumps(report,ensure_ascii=False,indent=2))
        if name=='delta':return compare(w,a['baseline'])
        if name=='priorities':return priorities(w)
        if name=='bot_profile':return profile(w,a['path'])
        if name=='canon_matrix':
            from .janitor_consistency import canon_matrix
            return canon_matrix(w,a['bot'],a['contract'],a.get('scripts'))
        if name=='opening_matrix':
            from .janitor_consistency import opening_matrix
            return opening_matrix(w,a['bot'])
        if name=='memory_trace':
            from .memory_trace import trace_memory
            return trace_memory(w,a['paths'],a['messages'],a.get('scenario',''),
                                a.get('persist',True),a.get('budget_bytes',30000))
        if name=='resource_overlap':
            from .janitor_consistency import resource_overlap
            return resource_overlap(w,a['bot'],a.get('scripts'),a.get('lorebooks'))
        if name=='janitor_review':
            from .janitor_review import review_bot
            return review_bot(w,a['path'],a.get('scripts'),simulate_scripts=a.get('simulate',False),canon_contract=a.get('canon_contract'),lorebooks=a.get('lorebooks'))
        if name=='lorebook_preflight':
            p=a['path']
            if Path(p).suffix.lower()!='.json':raise WorkspaceError('Expected JSON lorebook')
            r=analyze_text(p,w.read(p),root=w.root,janitor_lorebook=True)
            return {**r,'success':r['syntax_ok'] and not any(f['severity']=='blocking' for f in r['findings']),'native_verified':False}
        if name=='inspect':return analyze_text(a['path'],w.read(a['path']),root=w.root)
        if name=='scan':return scan_workspace(w)
        if name=='find':
            q=a['query'];results=[]
            if not q or len(q)>200:raise WorkspaceError('Recherche de 1 à 200 caractères')
            for p in w.list_files():
                if Path(p).suffix.lower() not in ('.js','.json','.css','.html','.md','.txt','.mjs','.cjs'):continue
                for i,line in enumerate(w.read(p).splitlines(),1):
                    if q.lower() in line.lower():results.append({'file':p,'line':i,'excerpt':line[:300]})
                    if len(results)>=150:break
                if len(results)>=150:break
            return {'results':results,'truncated':len(results)>=150}
        if name=='js_quality':
            p=a['path']
            if Path(p).suffix.lower() not in ('.js','.cjs','.mjs'):
                raise WorkspaceError('js_quality exige un fichier JavaScript')
            report=analyze_text(p,w.read(p),root=w.root)
            rules={'JS_PARAM_REASSIGN','JS_CONTROL_NESTING','JS_PREFER_CONST','JS_VAR','JS_LOOSE_EQUALITY','JS_LONG_FUNCTION','JS_COMPLEXITY','JS_DEEP_NESTING'}
            return {'path':p,'syntax_ok':report['syntax_ok'],
                    'quality':report['metadata'].get('metrics',{}).get('quality',{}),
                    'findings':[x for x in report['findings'] if x['rule'] in rules],
                    'scope':'Conseils de revue, aucune refactorisation automatique ni score ESLint/Desloppify'}
        if name=='js_scope':
            from .js import tokenize
            from .js_scope import scope_js
            p=a['path']
            if Path(p).suffix.lower() not in ('.js','.cjs','.mjs'):
                raise WorkspaceError('js_scope exige un fichier JavaScript')
            tokens,lexical=tokenize(w.read(p))
            result=scope_js(w.read(p),tokens)
            if a.get('name'):
                if not isinstance(a['name'],str) or len(a['name'])>120:
                    raise WorkspaceError('name invalide')
                result['bindings']=[x for x in result['bindings'] if x['name']==a['name']]
            result['bindings_total']=len(result['bindings'])
            result['bindings']=result['bindings'][:120]
            result['truncated']=result['bindings_total']>120
            result['path']=p
            result['lexical_issues']=lexical
            return result
        if name=='js_architecture':
            from .js import tokenize
            from .js_architecture import architecture_js
            p=a['path']
            if Path(p).suffix.lower() not in ('.js','.cjs','.mjs'):
                raise WorkspaceError('js_architecture exige un fichier JavaScript')
            source=w.read(p)
            tokens,lexical=tokenize(source)
            result=architecture_js(source,tokens)
            result['path']=p
            result['lexical_issues']=lexical
            return result
        if name=='clones':
            files={p:w.read(p) for p in w.list_files() if Path(p).suffix.lower() in ('.js','.cjs','.mjs')}
            hits=clone_findings(files,int(a.get('min_tokens',40)))
            return {'clones':hits,'coverage':clone_coverage(files,hits)}
        if name=='fix':
            path=a['path'];source=w.read(path);report=analyze_text(path,source,root=w.root)
            proposal=report['fix_preview'];changed=proposal!=source
            diff=''.join(difflib.unified_diff(source.splitlines(True),proposal.splitlines(True),fromfile='a/'+path,tofile='b/'+path))
            applied=False
            if a.get('apply'):
                if 'expected_sha' not in a:raise WorkspaceError('expected_sha obligatoire pour appliquer la correction')
                if changed:w.write(path,proposal,expected_sha=a['expected_sha']);applied=True
            return {'path':path,'changed':changed,'applied':applied,'diff':diff,'new_sha256':sha(proposal),'fixes':report['fix_count'],'findings':report['counts']}
        if name=='write':return w.write(a['path'],a['content'],expected_sha=a.get('expected_sha'))
        if name=='rollback':return w.rollback(a['path'],expected_sha=a.get('expected_sha'))
        if name=='simulate':
            scripts=[{'name':p,'source':w.read(p)} for p in a['paths']]
            return simulate(scripts,a['messages'],persist=a.get('persist',True),time_ms=a.get('time_ms',150))
        if name=='stress':
            turns=a.get('turns',60);messages=a['messages']
            if not isinstance(turns,int) or not 1<=turns<=120:raise WorkspaceError('1 à 120 tours requis')
            if not messages:raise WorkspaceError('Séquence de messages non vide requise')
            texts=[messages[i%len(messages)] for i in range(turns)]
            scripts=[{'name':p,'source':w.read(p)} for p in a['paths']]
            result=[];limit=a.get('budget_bytes',30000)
            for persist in (False,True):
                r=simulate(scripts,texts,persist=persist)
                b=r['turns'][-1]['scenario_bytes'] if r['turns'] else 0
                result.append({'persist':persist,'success':r['success'],'turns':len(r['turns']),'end_scenario_bytes':b,
                               'over_budget':b>limit,'errors':r['findings'][:5]})
            return {'cases':result,'ready':all(c['success'] and not c['over_budget'] for c in result),'budget_bytes':limit}
        if name=='gate':return validate_release(w,a['bot'],a['scripts'],mode=a.get('mode','draft'),avatar_review_confirmed=a.get('avatar_review_confirmed',False),lorebooks=a.get('lorebooks'),simulate_scripts=a.get('simulate',False))
        raise WorkspaceError('Commande non implémentée')

def registry(workspace):return Registry(workspace)
