"""Self-contained original challenge cases. This is a regression benchmark, NOT ESLint certification.
A future comparator may ingest externally measured ESLint/Desloppify results separately.
"""
from .audit import analyze_text

CORPUS=[
  # v0.20 independent quality fixtures, informed by ESLint 10.15.0
  # no-param-reassign, max-depth, prefer-const, eqeqeq and no-var contracts.
  ('quality.param-direct','x.js','function f(x){x+=1;return x;}','JS_PARAM_REASSIGN',True),
  ('quality.param-object-property','x.js','function f(x){x.value+=1;return x;}','JS_PARAM_REASSIGN',False),
  ('quality.param-shadow','x.js','function f(x){{let x=3;x++;}return x;}','JS_PARAM_REASSIGN',False),
  ('quality.param-method','x.js','class C{f(x){x=3;return x;}}','JS_PARAM_REASSIGN',True),
  ('quality.nest-five','x.js','function f(a){if(a){if(a){if(a){if(a){if(a){return 1;}}}}}}','JS_CONTROL_NESTING',True),
  ('quality.nest-four','x.js','function f(a){if(a){if(a){if(a){if(a){return 1;}}}}}','JS_CONTROL_NESTING',False),
  ('quality.nest-sibling','x.js','function f(a){if(a){x();}if(a){x();}if(a){x();}if(a){x();}if(a){x();}}','JS_CONTROL_NESTING',False),
  ('quality.prefer-const','x.js','function f(){let x=1;return x;}','JS_PREFER_CONST',True),
  ('quality.prefer-const-write','x.js','function f(x){let v=1;({v}=x);return v;}','JS_PREFER_CONST',False),
  ('quality.loose-eq','x.js','const match = 2 == 2;','JS_LOOSE_EQUALITY',True),
  ('quality.strict-eq','x.js','const match = 2 === 2;','JS_LOOSE_EQUALITY',False),
  ('quality.var','x.js','var count=1;','JS_VAR',True),
  ('quality.const','x.js','const count=1;','JS_VAR',False),
  ('js.syntax','x.js','const = ;','JS_SYNTAX',True),
  ('js.import','x.js','import fs from "fs";','JS_EXTERNAL',True),
  ('js.fetch','x.js','fetch("https://example.com");','JS_EXTERNAL',True),
  ('js.context','x.js','context.chat.last_message="no";','JS_READONLY',True),
  ('js.context-read','x.js','const msg=context.chat.last_message;','JS_READONLY',False),
  ('js.context-dynamic','x.js','context.character[k]=0;','JS_DYNAMIC_CONTEXT_WRITE',True),
  ('js.debugger','x.js','debugger;','JS_DEBUGGER',True),
  ('js.unreachable','x.js','function f(){return 1; f();}','JS_UNREACHABLE',True),
  ('js.reachable','x.js','function f(x){if(x) return 1; f();}','JS_UNREACHABLE',False),
  ('js.case','x.js','switch(x){case 2:break;case 2:break;}','JS_DUPLICATE_CASE',True),
  ('js.typeof','x.js','if(typeof x==="strng"){}','JS_INVALID_TYPEOF',True),
  ('js.typeof-safe','x.js','if(typeof x==="string"){}','JS_INVALID_TYPEOF',False),
  ('js.self-assignment','x.js','let n=2;n=n;','JS_SELF_ASSIGN',True),
  ('js.self-comparison','x.js','if(n===n) foo();','JS_SELF_COMPARE',True),
  ('js.nan','x.js','if(n===NaN) foo();','JS_NAN_COMPARE',True),
  ('js.sparse','x.js','let a=[1,,3];','JS_SPARSE_ARRAY',True),
  ('js.boolean','x.js','if(false){foo();}','JS_CONSTANT_CONDITION',True),
  ('js.finally','x.js','try{foo();}finally{return 1;}','JS_UNSAFE_FINALLY',True),
  ('js.param','x.js','function f(a,a){return a;}','JS_DUPLICATE_PARAMS',True),
  ('js.regexp','x.js','const p=/(?:)/;','JS_EMPTY_REGEX',True),
  ('js.array-readonly','x.js','context.chat.messages.push(5);','JS_INDIRECT_WRITE',True),
  ('html.alt','x.html','<img src="a.png">','HTML_IMG_ALT',True),
  ('html.id','x.html','<p id="a"></p><p id="a"></p>','HTML_DUPLICATE_ID',True),
  ('html.label','x.html','<label for="a">A</label><input id="b">','HTML_LABEL_TARGET',True),
  ('html.label-valid','x.html','<label for="a">A</label><input id="a">','HTML_LABEL_TARGET',False),
  ('html.script-url','x.html','<a href="javascript:foo()">x</a>','HTML_UNSAFE_URL',True),
  ('html.button','x.html','<button><span></span></button>','HTML_BUTTON_NAME',True),
  ('html.button-valid','x.html','<button aria-label="Help"><span></span></button>','HTML_BUTTON_NAME',False),
  ('css.braces','x.css','a{color:red;','CSS_BRACES',True),
  ('css.duplicate','x.css','a{color:red;color:blue;}','CSS_DUPLICATE_DECLARATION',True),
  ('css.media','x.css','@media (min-width:500px){a{color:red;color:blue;}}','CSS_DUPLICATE_DECLARATION',True),
  ('css.expression','x.css','p{width:expression(a)}','CSS_UNSAFE_VALUE',True),
  ('css.value-valid','x.css','p{content:"a;b";}','CSS_DECLARATION',False),
  ('css.custom-valid','x.css',':root{--accent:red; color:var(--accent)}','CSS_DECLARATION',False),
  ('markdown.fence','x.md','```js\nlet a=1;','MD_FENCE',True),
  ('markdown.anchor','x.md','# Hi\n[go](#lost)','MD_ANCHOR',True),
  ('markdown.anchor-safe','x.md','# Hi\n[go](#hi)','MD_ANCHOR',False),
  ('markdown.unsafe','x.md','[x](javascript:foo())','MD_UNSAFE_URL',True),
  ('markdown.table','x.md','| a | b |\n| --- | --- |\n| 1 |','MD_TABLE_COLUMNS',True),
  ('bot.agency','x.json','{"name":"K","personality":"P","scenario":"S","first_mes":"You nod."}','BOT_PLAYER_AGENCY',True),
  ('bot.safe','x.json','{"name":"K","personality":"P","scenario":"S","first_mes":"*She nods.*"}','BOT_PLAYER_AGENCY',False),
  ('js.unused-binding','x.js','function f(){const unused = 1;return 10;}','JS_UNUSED_BINDING',True),
  ('js.used-binding','x.js','const used=1;context.character.scenario+=String(used);','JS_UNUSED_BINDING',False),
  ('js.template-binding','x.js','const used=1;context.character.scenario+=`${used}`;','JS_UNUSED_BINDING',False),
  ('js.throw-literal','x.js','function f(){throw "err";}','JS_THROW_LITERAL',True),
  ('js.throw-error','x.js','function f(){throw new Error("err");}','JS_THROW_LITERAL',False),
  ('js.empty-statement','x.js','if(true){ ; }','JS_EMPTY_STATEMENT',True),
  ('js.nonempty-block','x.js','if(true){ log(); }','JS_EMPTY_STATEMENT',False),
  ('bot.inappropriate-term','x.json','{"name":"incest","personality":"Adult","scenario":"Meeting","first_mes":"Hello"}','POLICY_INCEST_MENTION',True),
  ('bot.minor-main','x.json','{"name":"A","personality":"Age: 17","scenario":"School","first_mes":"Hello"}','POLICY_MINOR_CHARACTER',True),
  ('bot.adult-main','x.json','{"name":"A","personality":"Age: 27","scenario":"School","first_mes":"Hello"}','POLICY_MINOR_CHARACTER',False),
  ('bot.war-cw-required','x.json','{"name":"A","personality":"Adult","scenario":"A fictional war is ongoing","first_mes":"Hello","tags":[]}','POLICY_DEAD_DOVE_TAG',True),
  ('bot.war-cw-present','x.json','{"name":"A","personality":"Adult","scenario":"A fictional war is ongoing","first_mes":"Hello","tags":["Dead Dove","war"]}','POLICY_DEAD_DOVE_TAG',False),
  ('bot.no-war','x.json','{"name":"A","personality":"Adult","scenario":"There is no war in this region","first_mes":"Hello","tags":[]}','POLICY_DEAD_DOVE_TAG',False),

  ('tag.limited-smut','x.json','{"name":"A","personality":"Adult","scenario":"Meeting","first_mes":"Hello","content_rating":"Limited","tags":["Smut"]}','TAG_RATING_MISMATCH',True),
  ('tag.limitless-smut','x.json','{"name":"A","personality":"Adult","scenario":"Meeting","first_mes":"Hello","content_rating":"Limitless","tags":["Smut"]}','TAG_RATING_MISMATCH',False),
  ('tag.pov-conflict','x.json','{"name":"A","personality":"Adult","scenario":"Meeting","first_mes":"Hello","content_rating":"Limited","tags":["AnyPOV","MalePOV"]}','TAG_POV_CONFLICT',True),
  ('tag.pov-valid','x.json','{"name":"A","personality":"Adult","scenario":"Meeting","first_mes":"Hello","content_rating":"Limited","tags":["AnyPOV"]}','TAG_POV_CONFLICT',False),
  ('tag.furry-demi','x.json','{"name":"A","personality":"Adult","scenario":"Meeting","first_mes":"Hello","content_rating":"Limited","tags":["Furry","Demi-Human"]}','TAG_SPECIES_REVIEW',True),
  ('tag.furry-only','x.json','{"name":"A","personality":"Adult","scenario":"Meeting","first_mes":"Hello","content_rating":"Limited","tags":["Furry"]}','TAG_SPECIES_REVIEW',False),
  ('tag.duplicate','x.json','{"name":"A","personality":"Adult","scenario":"Meeting","first_mes":"Hello","content_rating":"Limited","tags":["Furry","furry"]}','TAG_INVALID',True),
  ('tag.rating-migrates','x.json','{"name":"A","personality":"Adult","scenario":"Meeting","first_mes":"Hello","content_rating":"Limited","tags":["Limited","OC"]}','TAG_RATING_IN_TAGS',True),


  # Cases independently written after inspecting ESLint 10.15.0 rule sources/tests.
  ('eslint.write-only-local','x.js','function f(){let value=1;value=3;}','JS_UNUSED_BINDING',True),
  ('eslint.written-and-read','x.js','function f(){let value=1;value=3;return value;}','JS_UNUSED_BINDING',False),
  ('eslint.implicit-global','x.js','function f(){forgotten=42;}','JS_IMPLICIT_GLOBAL_WRITE',True),
  ('eslint.local-write','x.js','function f(){let defined=1;defined=42;return defined;}','JS_IMPLICIT_GLOBAL_WRITE',False),
  ('eslint.shadowed-binding','x.js','function f(){let x=1;{let x=2;}return x;}','JS_SHADOW_CANDIDATE',True),
  ('eslint.sibling-same-name','x.js','function f(){if(true){let x=2;}else{let x=3;}}','JS_SHADOW_CANDIDATE',False),
  ('eslint.arrow-default','x.js','const f=(x,limit=5)=>x+limit;','JS_IMPLICIT_GLOBAL_WRITE',False),
  ('eslint.const-property','x.js','const store={x:1};store.x=2;','JS_CONST_REASSIGN',False),
  ('eslint.const-reassign','x.js','const size=1;size=3;','JS_CONST_REASSIGN',True),



  # JS Mastery adapted cases: async callbacks and Promise semantics.
  ('mastery.async-foreach-arrow','x.js','[1].forEach(async x => work(x));','JS_ASYNC_FOREACH',True),
  ('mastery.async-foreach-function','x.js','[1].forEach(async function(x){await work(x);});','JS_ASYNC_FOREACH',True),
  ('mastery.foreach-sync','x.js','[1].forEach(x => work(x));','JS_ASYNC_FOREACH',False),
  ('mastery.async-filter','x.js','[1].filter(async x => check(x));','JS_ASYNC_PREDICATE',True),
  ('mastery.async-find','x.js','[1].find(async x => check(x));','JS_ASYNC_PREDICATE',True),
  ('mastery.async-map-valid','x.js','const jobs=[1].map(async x => work(x));','JS_ASYNC_PREDICATE',False),
  ('mastery.promise-executor-async','x.js','new Promise(async resolve => {resolve(await work());});','JS_ASYNC_PROMISE_EXECUTOR',True),
  ('mastery.promise-executor-sync','x.js','new Promise(resolve => resolve(1));','JS_ASYNC_PROMISE_EXECUTOR',False),
  ('mastery.promise-parenthesized','x.js','new Promise(((((async () => {})))));','JS_ASYNC_PROMISE_EXECUTOR',True),
  ('mastery.promise-shadowed','x.js','let Promise; new Promise(async resolve => resolve(1));','JS_ASYNC_PROMISE_EXECUTOR',False),
  ('mastery.finally-nested-arrow','x.js','function f(){try{work();}finally{const h=()=>{return 1;};h();}}','JS_UNSAFE_FINALLY',False),
  ('mastery.finally-local-break','x.js','function f(){try{work();}finally{while(a){break;}clean();}}','JS_UNSAFE_FINALLY',False),
  ('mastery.finally-direct-return','x.js','function f(){try{work();}finally{return 1;}}','JS_UNSAFE_FINALLY',True),

  # v0.16: positive/negative cases adapted from ESLint no-unreachable source/tests.
  ('eslint.flow.return','x.js','function f(){return 1; after();}','JS_UNREACHABLE',True),
  ('eslint.flow.hoisted-function','x.js','function f(){return g(); function g(){return 1;}}','JS_UNREACHABLE',False),
  ('eslint.flow.hoisted-var','x.js','function f(){return value; var value;}','JS_UNREACHABLE',False),
  ('eslint.flow.var-initializer','x.js','function f(){return 1; var value=3;}','JS_UNREACHABLE',True),
  ('eslint.flow.both-branches','x.js','function f(x){if(x)return 1;else throw Error();next();}','JS_UNREACHABLE',True),
  ('eslint.flow.one-branch','x.js','function f(x){if(x)return 1;next();}','JS_UNREACHABLE',False),
  ('eslint.flow.try-finally','x.js','function f(){try{return 1;}finally{clean();}next();}','JS_UNREACHABLE',True),
  ('eslint.flow.try-catch-reachable','x.js','function f(){try{work();}catch(e){return 1;}next();}','JS_UNREACHABLE',False),
  ('eslint.flow.return-asi','x.js','function f(){return\nnext();}','JS_UNREACHABLE',True),
  ('eslint.flow.loop-uncertain','x.js','function f(x){while(x){return 1;}next();}','JS_UNREACHABLE',False),

  # v0.17: independent switch/loop completion fixtures, calibrated against
  # ESLint's no-unreachable rule source and valid/invalid tests. Not a full CFG.
  ('eslint.switch.all-return','x.js','function f(x){switch(x){case 1:return 1;default:return 2;}after();}','JS_UNREACHABLE',True),
  ('eslint.switch.no-default','x.js','function f(x){switch(x){case 1:return 1;}after();}','JS_UNREACHABLE',False),
  ('eslint.switch.break','x.js','function f(x){switch(x){case 1:break;default:return 2;}after();}','JS_UNREACHABLE',False),
  ('eslint.switch.fallthrough','x.js','function f(x){switch(x){case 1:log();case 2:return 2;default:return 3;}after();}','JS_UNREACHABLE',True),
  ('eslint.switch.empty-label','x.js','function f(x){switch(x){case 1:case 2:return 2;default:throw Error();}after();}','JS_UNREACHABLE',True),
  ('eslint.switch.if-branch','x.js','function f(x,y){switch(x){case 1:if(y)return 1;default:return 2;}after();}','JS_UNREACHABLE',True),
  ('eslint.switch.last-falls-off','x.js','function f(x){switch(x){case 1:return 1;default:work();}after();}','JS_UNREACHABLE',False),
  ('eslint.switch.ternary-label','x.js','function f(x){switch(x){case true?1:2:return 1;default:return 2;}after();}','JS_UNREACHABLE',True),
  ('eslint.switch.arm-unreachable','x.js','function f(x){switch(x){case 1:return 1;after();default:return 2;}}','JS_UNREACHABLE',True),
  ('eslint.loop.while-true','x.js','function f(){while(true){tick();}after();}','JS_UNREACHABLE',True),
  ('eslint.loop.for-ever','x.js','function f(){for(;;){tick();}after();}','JS_UNREACHABLE',True),
  ('eslint.loop.for-true','x.js','function f(){for(let i=0;true;i++){tick();}after();}','JS_UNREACHABLE',True),
  ('eslint.loop.break','x.js','function f(x){while(true){if(x)break;}after();}','JS_UNREACHABLE',False),
  ('eslint.loop.continue-infinite','x.js','function f(){for(;;){continue;}after();}','JS_UNREACHABLE',True),
  ('eslint.loop.while-unknown','x.js','function f(x){while(x){return 1;}after();}','JS_UNREACHABLE',False),
  ('eslint.loop.do-return','x.js','function f(x){do{return 1;}while(x);after();}','JS_UNREACHABLE',True),
  ('eslint.loop.do-continue','x.js','function f(){do{continue;}while(false);after();}','JS_UNREACHABLE',False),
  ('eslint.loop.for-of','x.js','function f(xs){for(const x of xs){return x;}after();}','JS_UNREACHABLE',False),
  ('eslint.loop.do-conditional-continue','x.js','function f(x){do{if(x)continue;return 1;}while(false);after();}','JS_UNREACHABLE',False),
  # v0.18: scope resolution and class fields. Independently authored after
  # consulting ESLint no-unused-vars/no-shadow/no-undef source tests.
  ('eslint.scope.arrow-shadow','x.js','function f(){const x=4;return [1].map(x=>x+1)+x;}','JS_SHADOW_CANDIDATE',True),
  ('eslint.scope.arrow-no-shadow','x.js','const values=[1].map(x=>x+1).filter(x=>x>2);','JS_SHADOW_CANDIDATE',False),
  ('eslint.scope.arrow-write','x.js','const update=x=>(x+=1);update(3);','JS_IMPLICIT_GLOBAL_WRITE',False),
  ('eslint.scope.arrow-default','x.js','const fn=(x,limit=5)=>x+limit;fn(2);','JS_IMPLICIT_GLOBAL_WRITE',False),
  ('eslint.scope.nested-destructure','x.js','function f(input){const {meta:{name}}=input;return name;}','JS_UNUSED_BINDING',False),
  ('eslint.scope.nested-unused','x.js','function f(input){const {meta:{unused}}=input;return 1;}','JS_UNUSED_BINDING',True),
  ('eslint.scope.class-field','x.js','class A{count=0;inc(){return ++this.count;}}','JS_IMPLICIT_GLOBAL_WRITE',False),
  ('eslint.scope.method-argument','x.js','class A{use(value){return value+1;}}','JS_IMPLICIT_GLOBAL_WRITE',False),

  # v0.19: independent cases extending the documented ESLint no-undef contract.
  ('eslint.undef.read','x.js','function f(){return missingRef+1;}','JS_UNDEFINED_REFERENCE',True),
  ('eslint.undef.call','x.js','function f(){return missingCall();}','JS_UNDEFINED_REFERENCE',True),
  ('eslint.undef.computed','x.js','function f(obj){return obj[missingKey];}','JS_UNDEFINED_REFERENCE',True),
  ('eslint.undef.template','x.js','const x=`${missingValue}`;','JS_UNDEFINED_REFERENCE',True),
  ('eslint.undef.short-object','x.js','function f(){return {missingValue};}','JS_UNDEFINED_REFERENCE',True),
  ('eslint.undef.method-param','x.js','const obj={m(value){return value+1;}};','JS_UNDEFINED_REFERENCE',False),
  ('eslint.undef.typeof-safe','x.js','const enabled=typeof optionalFlag;','JS_UNDEFINED_REFERENCE',False),
  ('eslint.undef.builtin-safe','x.js','const n=Math.max(2,3);','JS_UNDEFINED_REFERENCE',False),
  ('eslint.undef.destruct-safe','x.js','function f(arg){const {real: alias}=arg;return alias;}','JS_UNDEFINED_REFERENCE',False),
  ('eslint.undef.closure-safe','x.js','function f(a){let k=a;return ()=>k+a;}','JS_UNDEFINED_REFERENCE',False),
  ('eslint.undef.loop-else-safe','x.js','function f(xs){for(const x of xs)if(x)break;else if(xs.length)continue;return xs.length;}','JS_UNDEFINED_REFERENCE',False),
  ('eslint.undef.class-fields-safe','x.js','class Thing{count=1;read(){return this.count;}}','JS_UNDEFINED_REFERENCE',False),

]


# v0.21: original cases inspired by ESLint array-callback-return and
# no-useless-catch source tests (not copied from upstream).
CORPUS.extend([
  ('eslint.callback.map-missing','x.js','const r=[1].map(x=>{ x*2; });','JS_ARRAY_CALLBACK_RETURN',True),
  ('eslint.callback.map-ok','x.js','const r=[1].map(x=>x*2);','JS_ARRAY_CALLBACK_RETURN',False),
  ('eslint.callback.map-branch','x.js','const r=[1].map(x=>{if(x)return x;});','JS_ARRAY_CALLBACK_RETURN',True),
  ('eslint.callback.map-branch-ok','x.js','const r=[1].map(x=>{if(x)return x;else return 0;});','JS_ARRAY_CALLBACK_RETURN',False),
  ('eslint.callback.map-throw','x.js','const r=[1].map(x=>{throw Error("x");});','JS_ARRAY_CALLBACK_RETURN',False),
  ('eslint.callback.foreach-no-return','x.js','[1].forEach(x=>{console.log(x);});','JS_ARRAY_CALLBACK_RETURN',False),
  ('eslint.callback.map-nested','x.js','const r=[1].map(x=>{function other(){return x;}other();});','JS_ARRAY_CALLBACK_RETURN',True),
  ('eslint.catch-useless','x.js','try {f();} catch (err) {throw err;}','JS_USELESS_CATCH',True),
  ('eslint.catch-handle','x.js','try {f();} catch (err) {log(err);throw err;}','JS_USELESS_CATCH',False),
  ('eslint.catch-other','x.js','try {f();} catch (err) {throw err.message;}','JS_USELESS_CATCH',False),
])

# v0.22: Janitor-specific content integrity fixtures, not generic ESLint rules.
import json
CORPUS.extend([
  ('janitor.opening-forced-player-voice','05_First_messages/first.md','{{user}}: "I agree."','BOT_PLAYER_VOICE_OPENING',True),
  ('janitor.opening-npc-only','05_First_messages/first.md','*She waits.* "Hello."','BOT_PLAYER_VOICE_OPENING',False),
  ('janitor.opening-json-alias-diverges','character.json',json.dumps({'name':'Hero','personality':'Independent','scenario':'A room.','first_mes':'A','first_messages':['B']}),'BOT_INCONSISTENT_OPENING_ALIAS',True),
  ('janitor.opening-json-alias-matches','character.json',json.dumps({'name':'Hero','personality':'Independent','scenario':'A room.','first_mes':'A','first_messages':['A']}),'BOT_INCONSISTENT_OPENING_ALIAS',False),
])

def run_benchmark():
    results=[];tp=fp=fn=tn=0
    for label,filename,source,rule,should_fire in CORPUS:
        report=analyze_text(filename,source)
        got=rule in {f['rule'] for f in report['findings']}
        result={'case':label,'rule':rule,'expected':should_fire,'detected':got,'ok':got==should_fire}
        results.append(result)
        if should_fire and got:tp+=1
        elif should_fire and not got:fn+=1
        elif not should_fire and got:fp+=1
        else:tn+=1
    return {'cases':len(CORPUS),'passed':tp+tn,'failed':fn+fp,'true_positive':tp,'false_positive':fp,
        'false_negative':fn,'true_negative':tn,'precision':round(tp/(tp+fp),4) if tp+fp else None,
        'recall':round(tp/(tp+fn),4) if tp+fn else None,
        'cases_detail':results,
        'limitations':'Benchmark original, synthétique et ciblé. Ce score n’est PAS une comparaison expérimentale avec ESLint/Desloppify ni une mesure de leurs règles complètes.',
        'status':'regression_only'}
