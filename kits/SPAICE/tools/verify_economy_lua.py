"""Optional local runtime check of bundled trusted generated Lua only. Run from SPAICE root."""
import itertools, json, shutil, subprocess, tempfile
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from SPAICE_CORE.mechanics import compose,ORDER
from SPAICE_CORE.builder import build
from SPAICE_CORE.economy import transact


def verify(executable):
    cases=accepted=refused=checks=builds=0
    for clock in (False,True):
        required={'economy','needs'} if clock else {'economy'}
        others=[k for k in ORDER if k not in required]
        for bits in itertools.product((False,True),repeat=len(others)):
            ids=[k for k in ORDER if k in required or k in [x for x,b in zip(others,bits) if b]]
            p=compose({'modules':ids,'transactions':True,'initial_balance':100,'clock':clock});cases+=1
            if not p['ready']:
                assert p['playbook_request'] is None;refused+=1;continue
            accepted+=1
            for req in [p['playbook_request'],*p['lorebook_requests']]:
                req['reviewed']=True;assert build(req)['ready'];builds+=1
            code=p['plan']['rules']['before'][0]['code']
            # Trusted generated code only. Verify full sequence against Python and other dispatch paths.
            steps=['[ure:tx=1:debit:35]','[ure:tx=1:debit:35]','[ure:tx=3:credit:5]','[ure:tx=2:debit:66]','[ure:tx=2:credit:50]','[ure:tx=3:credit:999999]','[ure:tx=3:debit:115]','[ure:tx=4:credit:1000000]','[ure:tx=5:credit:1]','[ure:tx=5:credit:01]','[ure:balance=999]','[ure:transaction_seq=999]','[ure:transaction=example]','[ure:currency=other]']
            if clock:steps+=['[ure:hour=8]','[ure:hour=8]','[ure:thirst=0]','[ure:tx=5:debit:1]']
            defaults={v['id']:v['default'] for v in p['plan']['variables']}
            def literal(v):return json.dumps(v,ensure_ascii=False) if not isinstance(v,bool) else str(v).lower()
            src=['local state={'+','.join(f'{k}={literal(v)}' for k,v in defaults.items())+'}', 'local function run(user_message)\n'+code+'\nend']
            for msg in steps:
                expected=transact(defaults,msg)
                if clock and msg=='[ure:hour=8]' and defaults['story_hour']==0:expected={'story_hour':8,'hunger':16,'thirst':24,'fatigue':8}
                if clock and msg=='[ure:thirst=0]':expected={'thirst':0}
                src.append('do local u=run('+literal(msg)+'); local n=0; for k,v in pairs(u) do n=n+1; state[k]=v end; assert(n=='+str(len(expected))+')')
                for k,v in expected.items():src.append('assert(u.'+k+'=='+literal(v)+')')
                src.append('end');defaults.update(expected);checks+=1
            with tempfile.TemporaryDirectory() as tmp:
                f=Path(tmp)/'test.lua';f.write_text('\n'.join(src));r=subprocess.run([executable,str(f)],capture_output=True,text=True,timeout=10)
                if r.returncode:raise RuntimeError(str(ids)+r.stdout+r.stderr)
    return {'cases':cases,'accepted':accepted,'refused':refused,'candidate_builds':builds,'lua_steps':checks}
if __name__=='__main__':
    executable=sys.argv[1] if len(sys.argv)>1 else shutil.which('lua5.4') or shutil.which('texlua')
    if not executable:raise SystemExit('Install a compatible local Lua interpreter for this optional check')
    print(json.dumps(verify(executable)))
