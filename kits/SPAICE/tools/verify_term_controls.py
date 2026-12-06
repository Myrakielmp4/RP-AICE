"""Run bundled generated scripts in local Lua; no platform or input-code execution."""
import json, subprocess, tempfile, random, shutil, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from SPAICE_CORE.term_controls import compile_controls,reference_update,load_rule,save_capture_rule,capture_reference,_literal
from SPAICE_CORE.chat_save import pack,unpack

def lit(x):
    if isinstance(x,str):return _literal(x)
    if isinstance(x,dict):return '{'+','.join('['+lit(k)+']='+lit(v) for k,v in x.items())+'}'
    return str(x).lower()

def verify(exe):
    lines=[];counts={'term_updates':0,'loads':0,'captures':0,'capture_overflows':0,'capture_no_spare_variable':0};rng=random.Random(22)
    lines.append('local function eq(u,v) for k,x in pairs(u) do assert(v[k]==x,k) end; for k,x in pairs(v) do assert(u[k]==x,k) end end')
    for file in sorted((root/'templates/controls').glob('*.request.json')):
        req=json.loads(file.read_text())
        if req['mode']=='native':continue
        for mode in ('exact','contains'):
            req['mode']=mode
            code=compile_controls(req)['payload']['definition']['rules']['phase_1'][0]['actions'][0]['code'];terms=[t['term'] for t in req['terms']]
            lines.append('do\nlocal function run(user_message)\n'+code+'\nend')
            msgs=['',' '.join(terms),'/save '+terms[0],'/load\nRPS1|example\n'+terms[0],'/load\t'+terms[0],'quoted '+terms[0],terms[0].upper()]+terms
            for i in range(100):
                term=rng.choice(terms);msgs.append(rng.choice([term,term+' extra','I said '+term,term+term,'/save '+term,'unrelated','é🐾 '+term]))
            for msg in msgs:
                lines.append('eq(run('+lit(msg)+'),'+lit(reference_update(req,msg))+')');counts['term_updates']+=1
            lines.append('end')
    for file in sorted((root/'templates/game-save').glob('*.chat-pack.request.json')):
        r=json.loads(file.read_text());p=r['profile'];s=r['state'];c=r['checkpoint'];block=pack(p,s,c)
        for d in sorted(s):
            req={'profile':p,'domain':d};code=load_rule(req)['rule']['actions'][0]['code'];lines.append('do\nlocal function run(user_message)\n'+code+'\nend')
            # Alter the checksum on the final row, including for owners earlier in the block.
            corrupt=block[:-1]+('1' if block[-1]!='1' else '0')
            for msg in [block,corrupt,block+'\n','quote '+block,'/load','/load\nRPS1|invalid']:
                try:expect=unpack(p,msg)['state'][d]
                except ValueError:expect={}
                lines.append('eq(run('+lit(msg)+'),'+lit(expect)+')');counts['loads']+=1
            lines.append('end')
            try:code=save_capture_rule(req)['rule']['actions'][0]['code']
            except ValueError:counts['capture_no_spare_variable']+=1;continue
            lines.append('do\nlocal function run(state,user_message)\n'+code+'\nend')
            for state,msg in [(s[d],'/save '+c),(s[d],'/save'),(s[d],'quote /save '+c),(s[d],'/save '+('a'*49)),({},'/save '+c),(s[d],'/load '+c)]:
                expect=capture_reference(req,state,msg);lines.append('eq(run('+lit(state)+','+lit(msg)+'),'+lit(expect)+')');counts['captures']+=1;counts['capture_overflows']+=expect.get('rps1_export')=='!overflow'
            lines.append('end')
    # A long escaped text row must fail without truncation.
    req={'profile':{'game':'demo','ruleset':'r1','domains':{'test':{'a':{'type':'text','max_bytes':200}}}},'domain':'test'}
    code=save_capture_rule(req)['rule']['actions'][0]['code'];lines.append('do\nlocal function run(state,user_message)\n'+code+'\nend')
    lines.append('eq(run('+lit({'a':'|'*200})+',"/save slot1"),{rps1_export="!overflow"})\nend');counts['captures']+=1;counts['capture_overflows']+=1
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'check.lua';path.write_text('\n'.join(lines));subprocess.run([exe,str(path)],check=True,timeout=30)
    return counts
if __name__=='__main__':
    exe=sys.argv[1] if len(sys.argv)>1 else shutil.which('texlua')
    if not exe:raise SystemExit('Local Lua interpreter required')
    print(json.dumps(verify(exe)))
