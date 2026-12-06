"""Operational smoke checks: actually exercise every main family of tools."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .audit import analyze_text
from .workspace import Workspace
from .simulate import simulate
from .tools import registry
from .release import validate_release
import json,shutil

def doctor():
    root=Path(__file__).resolve().parent.parent
    tests=[]
    def check(name,fn):
        try:ok=fn();tests.append({'name':name,'ok':bool(ok)})
        except Exception as e:tests.append({'name':name,'ok':False,'error':str(e)})
    check('Python stdlib + Node.js',lambda:bool(shutil.which('node')))
    check('JS parse ES6+',lambda:analyze_text('x.js','const values = [1,2].map(x => x*2);')['syntax_ok'])
    check('JS reject invalid',lambda:any(x['rule']=='JS_SYNTAX' for x in analyze_text('x.js','const = ;')['findings']))
    check('Context read-only',lambda:any(x['rule']=='JS_READONLY' for x in analyze_text('x.js','context.chat.last_message="x";')['findings']))
    check('Async forEach warning',lambda:any(x['rule']=='JS_ASYNC_FOREACH' for x in analyze_text('async.js','[1].forEach(async n => work(n));')['findings']))
    check('Async predicate warning',lambda:any(x['rule']=='JS_ASYNC_PREDICATE' for x in analyze_text('async.js','[1].filter(async n => check(n));')['findings']))
    check('Promise async executor warning',lambda:any(x['rule']=='JS_ASYNC_PROMISE_EXECUTOR' for x in analyze_text('async.js','new Promise(async resolve => resolve(await work()));')['findings']))
    check('Promise local constructor excluded',lambda:not any(x['rule']=='JS_ASYNC_PROMISE_EXECUTOR' for x in analyze_text('async.js','let Promise; new Promise(async resolve => resolve(1));')['findings']))
    check('Nested function in finally not falsely flagged',lambda:not any(x['rule']=='JS_UNSAFE_FINALLY' for x in analyze_text('finally.js','function f(){try{a();}finally{const g=()=>{return 2;};g();}}')['findings']))
    check('Flow: both if/else exits',lambda:any(x['rule']=='JS_UNREACHABLE' for x in analyze_text('flow.js','function f(x){if(x)return 1;else throw Error();next();}')['findings']))
    check('Flow: hoisted function after return is valid',lambda:not any(x['rule']=='JS_UNREACHABLE' for x in analyze_text('flow.js','function f(){return g();function g(){return 1;}}')['findings']))
    check('Flow: ASI return on newline',lambda:any(x['rule']=='JS_UNREACHABLE' for x in analyze_text('flow.js','function f(){return\nnext();}')['findings']))
    check('Flow: exhaustive switch proves terminal',lambda:any(x['rule']=='JS_UNREACHABLE' for x in analyze_text('flow.js','function f(x){switch(x){case 1:return 1;default:throw Error();}next();}')['findings']))
    check('Flow: switch break preserves exit',lambda:not any(x['rule']=='JS_UNREACHABLE' for x in analyze_text('flow.js','function f(x){switch(x){case 1:break;default:return 2;}next();}')['findings']))
    check('Flow: infinite for is terminal',lambda:any(x['rule']=='JS_UNREACHABLE' for x in analyze_text('flow.js','function f(){for(;;){tick();}next();}')['findings']))
    check('Flow: do-while continue may exit',lambda:not any(x['rule']=='JS_UNREACHABLE' for x in analyze_text('flow.js','function f(){do{continue;}while(false);next();}')['findings']))
    check('Scope: arrow expression shadowing',lambda:any(x['rule']=='JS_SHADOW_CANDIDATE' for x in analyze_text('scope.js','function f(){const x=1;return [2].map(x=>x+1)+x;}')['findings']))
    check('Scope: nested destructure used',lambda:not any(x['rule']=='JS_UNUSED_BINDING' for x in analyze_text('scope.js','function f(o){const {a:{b}}=o;return b;}')['findings']))
    check('Scope: class fields not globals',lambda:not any(x['rule']=='JS_IMPLICIT_GLOBAL_WRITE' for x in analyze_text('scope.js','class Store{count=0;add(v){return this.count+v;}}')['findings']))
    check('Architecture: class method complexity',lambda:next(x for x in __import__('JAICE_CORE.js_architecture',fromlist=['architecture_js']).architecture_js('class A{f(x){if(x)return 1;return 2;}}',__import__('JAICE_CORE.js',fromlist=['tokenize']).tokenize('class A{f(x){if(x)return 1;return 2;}}')[0])['functions'] if x['name']=='A.f')['cyclomatic_estimate']==2)
    check('Reference oracle no-undef free read covered',lambda:__import__('JAICE_CORE.js_parity',fromlist=['compare_oracle','bundled_oracle']).compare_oracle(__import__('JAICE_CORE.js_parity',fromlist=['compare_oracle','bundled_oracle']).bundled_oracle())['mismatched']==0)
    check('Quality: reassigned parameter advisory',lambda:any(x['rule']=='JS_PARAM_REASSIGN' for x in analyze_text('q.js','function f(x){x+=1;return x;}')['findings']))
    check('Quality: object field mutation is not param reassignment',lambda:not any(x['rule']=='JS_PARAM_REASSIGN' for x in analyze_text('q.js','function f(x){x.a+=1;return x;}')['findings']))
    check('Quality: five nested controls warned',lambda:any(x['rule']=='JS_CONTROL_NESTING' for x in analyze_text('q.js','function f(a){if(a){if(a){if(a){if(a){if(a){return 1;}}}}}}')['findings']))
    check('Quality: destructuring assignment stops prefer-const advice',lambda:not any(x['rule']=='JS_PREFER_CONST' for x in analyze_text('q.js','function f(x){let a=1;({a}=x);return a;}')['findings']))
    check('No-undef: missing read detected',lambda:any(x['rule']=='JS_UNDEFINED_REFERENCE' for x in analyze_text('undef.js','function f(){return missingRef+1;}')['findings']))
    check('No-undef: typeof missing excluded',lambda:not any(x['rule']=='JS_UNDEFINED_REFERENCE' for x in analyze_text('undef.js','const x=typeof optionalRef;')['findings']))
    check('No-undef: object methods respect parameters',lambda:not any(x['rule']=='JS_UNDEFINED_REFERENCE' for x in analyze_text('method.js','const obj={m(v){return v;}};')['findings']))
    check('ESLint subset: map callback missing value',lambda:any(x['rule']=='JS_ARRAY_CALLBACK_RETURN' for x in analyze_text('array.js','[1].map(x=>{x+1;});')['findings']))
    check('ESLint subset: expression-bodied arrow implicit return',lambda:not any(x['rule']=='JS_ARRAY_CALLBACK_RETURN' for x in analyze_text('array.js','[1].map(x=>x+1);')['findings']))
    check('ESLint subset: rethrow-only catch',lambda:any(x['rule']=='JS_USELESS_CATCH' for x in analyze_text('catch.js','try{work();}catch(e){throw e;}')['findings']))
    check('ESLint subset: catch with side effects excluded',lambda:not any(x['rule']=='JS_USELESS_CATCH' for x in analyze_text('catch.js','try{work();}catch(e){log(e);throw e;}')['findings']))
    check('JSON duplicate',lambda:any(x['rule']=='JSON_DUPLICATE_KEY' for x in analyze_text('x.json','{"x":1,"x":2}')['findings']))
    check('HTML image alt',lambda:any(x['rule']=='HTML_IMG_ALT' for x in analyze_text('x.html','<img src="x">')['findings']))
    check('CSS braces',lambda:any(x['rule']=='CSS_BRACES' for x in analyze_text('x.css','p{color:red;')['findings']))
    check('MD fence',lambda:any(x['rule']=='MD_FENCE' for x in analyze_text('x.md','```js\nconst x=1;')['findings']))
    check('Player agency',lambda:any(x['rule']=='BOT_PLAYER_AGENCY' for x in analyze_text('x.json',json.dumps({'name':'a','personality':'p','scenario':'s','first_mes':'You nod.'}))['findings']))
    check('Simulation persisted',lambda:simulate([{'name':'s','source':'context.character.scenario+="X";'}],['a','b'],persist=True)['turns'][-1]['scenario']=='XX')
    check('Simulation non-persisted',lambda:simulate([{'name':'s','source':'context.character.scenario+="X";'}],['a','b'],persist=False)['turns'][-1]['scenario']=='X')
    check('Bundled templates crash-test',lambda:__import__('JAICE_CORE.template_crash',fromlist=['crash_test_templates']).crash_test_templates()['success'])
    check('False-positive contextual identifier from',lambda:not any(f['rule']=='JS_UNUSED_BINDING' for f in analyze_text('x.js','const from=2; const f=()=>from+1; f();')['findings']))
    with TemporaryDirectory() as d:
        ws=Workspace(Path(d));r=registry(ws)
        check('Bot templates inventoried',lambda:sum(x['kind']=='bot' for x in r.call('templates')['templates'])>=3)
        check('Script templates inventoried',lambda:sum(x['kind']=='script' for x in r.call('templates')['templates'])==9)
        check('Create authoring bot directory',lambda:r.call('create_template',{'template_id':'bot.single','path':'sample_bot'})['first_messages']>=2)
        check('Numbered bot template layout',lambda:all('sample_bot/'+n in ws.list_files() for n in ('01_Options.txt','02_Bio.html','03_Personality.md','04_Scenario.md','05_First_messages/01_Opening.md','05_First_messages/02_Alternative.md','06_Example_dialogs.md')))

        check('Official tag catalog and separate rating',lambda:'Dead Dove' in r.call('tag_catalog')['official_tags'] and 'Limited' not in r.call('tag_catalog')['official_tags'] and r.call('tag_catalog')['max_tags']==10)
        check('Template uses official tags',lambda:r.call('tag_report',{'path':'sample_bot'})['official']==['OC','AnyPOV'])
        check('No content rating inside Tags',lambda:r.call('tag_report',{'path':'sample_bot'})['remaining']==8 and r.call('tag_report',{'path':'sample_bot'})['content_rating']=='Limited')
        check('Non-destructive world tag suggestion',lambda:'Neutralopolis' in r.call('tag_recommend',{'path':'sample_bot','world':'Neutralopolis'})['proposed_tags'] and 'Neutralopolis' not in ws.read('sample_bot/01_Options.txt'))

        check('Policy report needs manual review',lambda:r.call('policy_report',{'path':'sample_bot'})['moderation_approved'] is False)
        check('Neutral avatar placeholder present',lambda:r.call('avatar_status',{'path':'sample_bot'})['status']=='placeholder')
        check('One bio HTML, no CSS sidecar',lambda: not any(p.endswith('/Bio.css') for p in ws.list_files()) and 'style="color:' in ws.read('sample_bot/02_Bio.html'))
        check('Validate bot folder and 2 openers',lambda:r.call('bot_folder',{'path':'sample_bot'})['ready'] and r.call('bot_folder',{'path':'sample_bot'})['openers']==2)
        check('Janitor-first unified review',lambda:r.call('janitor_review',{'path':'sample_bot','simulate':False})['local_gate']['ready'])
        check('Review explicitly not moderator-certified',lambda:r.call('janitor_review',{'path':'sample_bot','simulate':False})['public_readiness']=='NOT_CERTIFIED')
        check('First Message pairwise review',lambda:r.call('opening_matrix',{'bot':'sample_bot'})['opening_count']==2)
        ws.write('Lore/canon.md','Canonical line: the character is a court archivist.')
        ws.write('canon_contract.json',json.dumps({'schema':'jaice-canon/v1','facts':[{
            'id':'adult-status','source':'Lore/canon.md','evidence':'the character is a court archivist',
            'expected':'court archivist','required_in':['personality'],'forbidden':['a child']}]},ensure_ascii=False))
        # The template makes no claim about adulthood; absence must be reported,
        # not silently satisfied by inventing lore.
        check('Explicit canon missing from bot reported',lambda:any(f['rule']=='CANON_EXPECTED_NOT_FOUND' for f in r.call('canon_matrix',{'bot':'sample_bot','contract':'canon_contract.json'})['findings']))
        ws.write('memory.js','context.character.scenario += "\\nMemory: 1";')
        check('Scenario memory trace preserves source',lambda:r.call('memory_trace',{'paths':['memory.js'],'messages':['a','b'],'scenario':'Canon base.'})['ready'])

        check('Gate bot directory',lambda:validate_release(ws,'sample_bot',[])['ready'])
        check('Prepublication blocks demo avatar and bio',lambda:not validate_release(ws,'sample_bot',[],mode='publish')['ready'])
        check('Create legacy JSON bot',lambda:r.call('create_template',{'template_id':'bot.single','path':'sample.json'})['path']=='sample.json')
        check('Create JS template',lambda:r.call('create_template',{'template_id':'script.ure.umwc','path':'sample.js'})['path']=='sample.js')
        check('Scope: write-only variable flagged',lambda:any(x['rule']=='JS_UNUSED_BINDING' for x in analyze_text('scope.js','function f(){let x=1;x=2;}')['findings']))
        check('Scope: true implicit global flagged',lambda:any(x['rule']=='JS_IMPLICIT_GLOBAL_WRITE' for x in analyze_text('scope.js','function f(){accidental=1;}')['findings']))
        check('Scope: arrow default is not global',lambda:not any(x['rule']=='JS_IMPLICIT_GLOBAL_WRITE' for x in analyze_text('scope.js','const f=(x,n=3)=>x+n;')['findings']))
        ws.write('architecture.js','function outer(){function inner(x){if(x)return 3;return 1;}return inner(2);}outer();')
        check('Graph: complexity excludes nested function',lambda:next(x for x in r.call('js_architecture',{'path':'architecture.js'})['functions'] if x['name']=='outer')['cyclomatic_estimate']==1)
        ws.write('coupled.js','context.character.scenario = "";')
        ws.write('coupled2.js','context.character.scenario += "Y";')
        check('Context: shared writers visible',lambda:any(x['field']=='context.character.scenario' for x in r.call('context_coupling',{'paths':['coupled.js','coupled2.js']})['shared_writes']))
        check('Health: duplication density available',lambda:'total' in r.call('health')['dimensions']['duplication'])
        check('Health: context coupling dimension',lambda:'context_coupling' in r.call('health')['dimensions'])
        check('Quality tool: per-file report',lambda:'parameter_reassignments' in r.call('js_quality',{'path':'architecture.js'})['quality'])
        check('Health: quality dimension',lambda:'code_quality' in r.call('health')['dimensions'])
        check('Health: architecture per file',lambda:'architecture.js' in r.call('health')['dimensions']['architecture']['by_file'])
        check('Graph: orphan cycle candidates',lambda:len(__import__('JAICE_CORE.js_architecture',fromlist=['architecture_js']).architecture_js('function a(){return b();}function b(){return a();}', __import__('JAICE_CORE.js',fromlist=['tokenize']).tokenize('function a(){return b();}function b(){return a();}')[0])['unreachable_function_candidates'])==2)
        check('URE templates listed',lambda:len([x for x in r.call('templates')['templates'] if x['id'].startswith('script.ure.')])==4)
        for engine in ('umwc','lcse','rine','awse'):
            r.call('create_template',{'template_id':'script.ure.'+engine,'path':'URE/'+engine+'.js'})
        check('URE profile validates capsules/owner/size',lambda:r.call('ure_profile',{'paths':[x for x in ws.list_files() if x.startswith('URE/')]})['ready'])
        check('URE single engine selectable',lambda:r.call('create_template',{'template_id':'script.ure.rine','path':'RINE.js'})['path']=='RINE.js')
        check('URE order and persistence matrix',lambda:r.call('ure_matrix',{'paths':[x for x in ws.list_files() if x.startswith('URE/')], 'messages':['Hello','/memory check'], 'turns':3})['ready'])
        check('Create file',lambda:bool(ws.write('x.js','const n=1;  ')))
        original=ws.read('x.js');old=ws.hash('x.js')
        check('Preview fix',lambda:r.call('fix',{'path':'x.js'})['changed'])
        check('Apply fix',lambda:r.call('fix',{'path':'x.js','apply':True,'expected_sha':old})['applied'])
        check('Rollback',lambda:ws.rollback('x.js',expected_sha=ws.hash('x.js'))['sha256']==__import__('hashlib').sha256(original.encode()).hexdigest())
        ws.write('bot.json',json.dumps({'name':'Bot','personality':'Independent','scenario':'Meeting','first_mes':'*She waves.* "Hello."'}))
        ws.write('script.js','context.character.scenario += "X";\n')
        check('Bot/script release gate',lambda:validate_release(ws,'bot.json',['script.js'])['ready'])
        ws.write('overwrite.js','context.character.scenario = "replacement";')
        check('Cross-script overwrite warning',lambda:any(i['rule']=='SCRIPTS_FIELD_OVERWRITE' for i in validate_release(ws,'bot.json',['script.js','overwrite.js'])['integration_findings']))
        check('Tool registry',lambda:len(r.specs())>=12)
    return {'success':all(t['ok'] for t in tests),'total':len(tests),'passed':sum(t['ok'] for t in tests),'checks':tests}
