"""Workspace-wide health: observable evidence, never a manufactured parity score.
JAICE treats subjective design review as a separate, human/LLM-reviewed dimension.
"""
from collections import Counter
from pathlib import Path
from .audit import analyze_text,TEXT_EXT
from .clones import clone_findings, clone_coverage


def health_report(ws):
    paths=[p for p in ws.list_files() if Path(p).suffix.lower() in TEXT_EXT]
    findings=[];high_complexity=[];large_files=[];js_files={};tests=[];lines=0
    architecture_by_file={};arch_total={'functions':0,'call_edges':0,'hotspots':0,'unreachable_function_candidates':0}
    control_flow_by_file={}
    code_quality_by_file={}
    quality_total={'functions_measured':0,'deeply_nested_functions':0,'parameter_reassignments':0,'var_declarations':0,'loose_equality_operators':0}
    quality_total['max_control_nesting']=0
    flow_keys=('blocks_checked','certain_branch_exits','unreachable_ranges',
               'switches_analyzed','switches_proven_terminal','switches_uncertain',
               'loops_analyzed','loops_proven_non_fallthrough')
    flow_total={key:0 for key in flow_keys}
    for path in paths:
        src=ws.read(path);report=analyze_text(path,src,root=ws.root)
        lines+=len(src.splitlines())
        for entry in report['findings']:
            findings.append({'file':path,**entry})
            if entry['rule']=='JS_COMPLEXITY':high_complexity.append(path)
        if len(src.encode('utf-8'))>100_000:large_files.append({'path':path,'bytes':len(src.encode('utf-8'))})
        if path.endswith(('.js','.cjs','.mjs')):
            js_files[path]=src
            from .js import tokenize
            from .js_architecture import architecture_js
            from .js_control_flow import control_flow_js
            q=report.get('metadata',{}).get('metrics',{}).get('quality',{})
            code_quality_by_file[path]=q
            for key in quality_total:
                if key=='max_control_nesting':quality_total[key]=max(quality_total[key],q.get(key,0))
                else:quality_total[key]+=q.get(key,0)
            tokens=tokenize(src)[0]
            arch=architecture_js(src,tokens)
            flow=control_flow_js(src,tokens)['metrics']
            control_flow_by_file[path]=flow
            for key in flow_keys:flow_total[key]+=flow.get(key,0)
            architecture_by_file[path]={**arch['metrics'],
                 'unused_named_functions':arch['unused_named_functions'][:10],
                 'unreachable_function_candidates':arch['unreachable_function_candidates'][:15],
                 'entry_points':arch['entry_points'][:15],
                 'recursive_groups':arch['recursive_groups'][:10],
                 'hotspots':arch['hotspots'][:10]}
            for metric in arch_total:arch_total[metric]+=arch['metrics'][metric]
            if '/tests/' in '/'+path or path.endswith(('.test.js','.spec.js')):tests.append(path)
        if path.endswith(('.test.json','.spec.json')) or '/tests/' in '/'+path:tests.append(path)
    clones=clone_findings(js_files,min_tokens=40) if len(js_files)>1 else []
    duplication=clone_coverage(js_files,clones)
    from .js_coupling import analyze_context_coupling,MAX_SCRIPTS
    coupling=analyze_context_coupling(js_files) if len(js_files)<=MAX_SCRIPTS else {'status':'skipped','reason':'more_than_48_scripts'}
    counts=Counter(x['severity'] for x in findings)
    by_rule=Counter(x['rule'] for x in findings)
    priority=sorted(findings,key=lambda f:({'blocking':0,'important':1,'warning':2,'info':3}[f['severity']],f['file'],f['line']))[:25]
    from .bot_folders import read_bot_directory
    bot_folders=[]
    for path in paths:
        if path.endswith(('/01_Options.txt','/Options.txt')):
            b=read_bot_directory(ws,path.rsplit('/',1)[0])
            from .tags import analyze_tags
            tag_data=analyze_tags(b['compiled'])
            bot_folders.append({'path':b['path'],'ready':b['ready'],'openers':b['openers'],'errors':b['errors'],'warnings':b['warnings'],
                                'tags':{'used':tag_data['used'],'remaining':tag_data['remaining'],'max_tags':tag_data['max_tags'],
                                        'official':tag_data['official'],'custom':tag_data['custom'],'content_rating':tag_data['content_rating'],
                                        'findings':tag_data['findings']}})
    return {'files_checked':len(paths),'lines_checked':lines,'bot_folders':bot_folders,
            'dimensions':{
                'lint':{'findings':len(findings),'by_severity':dict(counts),'most_common_rules':by_rule.most_common(12)},
                'duplication':{'clusters':len(clones),'examples':clones[:6],**duplication,
                               'interpretation':'exact-cross-file-token-clones-only'},
                'context_coupling':coupling,
                'complexity':{'files_flagged':sorted(set(high_complexity))},
                'architecture':{**arch_total,'by_file':architecture_by_file,
                    'resolution':'conservative static function graph; dynamic calls and JS imports not resolved',
                    'comparability':'These are JAICE original measures, not equivalent to Desloppify scoring'},
                'control_flow':{**flow_total,'by_file':control_flow_by_file,
                    'comparability':'Conservative JAICE structured completion; no full ECMAScript CFG and no ESLint parity claim'},
                'code_quality':{**quality_total,'by_file':code_quality_by_file,
                    'policy':'Style advice only. No unattended const conversion, param refactoring or early-return rewrite.',
                    'comparability':'Original JAICE heuristics, not ESLint max-depth or Desloppify scores'},
                'file_health':{'large_files':large_files,'large_threshold_bytes':100_000},
                'test_coverage':{'test_files_detected':sorted(set(tests)),'line_coverage_percent':None,'status':'not_measured' if tests else 'no_tests_detected'},
                'runtime':{'status':'not_measured','scope':'L’exécution de tests dépend du contexte JanitorAI et des scénarios simulés'},
            },
            'subjective_review':{'status':'required','evaluated':False,'score':None,
                'dimensions':['clarté des intentions','préservation du canon','qualité des abstractions','séparation bot/monde/moteurs','comportement longue durée','consentement et autonomie du joueur','plaisir narratif','maintenance des scripts'],
                'requirement':'L’agent doit lire les sources et justifier chaque appréciation qualitative.'},
            'priorities':priority,
            'grade':'requires_llm_scorecard',
            'scoring_policy':'Apply rules/SCORING.md to available evidence; report a provisional weighted score and coverage even without native tests. Mechanical diagnostics alone are not the overall score.',
            'references':'JAICE original quality checks; no claim of ESLint or Desloppify equivalence'}
