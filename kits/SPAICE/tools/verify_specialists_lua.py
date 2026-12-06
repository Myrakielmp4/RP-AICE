"""Run only bundled generated Lua with an optional local interpreter, against reference state."""
import json, random, shutil, subprocess, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from SPAICE_CORE.specialists import catalog,pack,step

def verify(executable):
    rng=random.Random(19); keys=catalog(); packs={k:pack(k) for k in keys};states={k:p['initial_state'] for k,p in packs.items()}
    lit=lambda x:json.dumps(x,ensure_ascii=True)
    lines=[]
    for k,p in packs.items():
        lines.append('local '+k+'={'+','.join(f'{n}={lit(v)}' for n,v in states[k].items())+'}')
        lines.append('local function run_'+k+'(user_message)\nlocal state='+k+'\n'+p['portfolio_row']['plan']['rules']['before'][0]['code']+'\nend')
    checks=accepted=0
    messages=['[sp:stats=1:train_strength:5]','[sp:relations=1:trust_gain:5]','[sp:combat=1:damage:200]','[sp:techniques=1:learn:1]','[sp:tournament=1:win:1]','[sp:evolution=1:advance:1]']
    for i in range(300):
        if i<len(messages):m=messages[i]
        else:
            k=rng.choice(keys);op=rng.choice(list(packs[k]['operation_limits']));cap=packs[k]['operation_limits'][op];n=rng.randint(0,min(cap+1,150));seq=max(0,states[k]['seq']+rng.choice([0,1,1,1,2]));m=f'[sp:{k}={seq}:{op}:{n}]'
            if i%17==0:m='quote '+m
        for k in keys:
            d=step(k,states[k],m);accepted+=bool(d);checks+=1
            lines.append(f'do local u=run_{k}({lit(m)}); local count=0; for n,v in pairs(u) do count=count+1; {k}[n]=v end; assert(count=={len(d)})')
            for n,v in d.items():lines.append(f'assert(u.{n}=={lit(v)})')
            lines.append('end');states[k].update(d)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'check.lua';path.write_text('\n'.join(lines));r=subprocess.run([executable,str(path)],capture_output=True,text=True,timeout=15)
        if r.returncode:raise RuntimeError(r.stdout+r.stderr)
    return {'domains':len(keys),'messages':300,'comparisons':checks,'accepted_updates':accepted}
if __name__=='__main__':
    exe=sys.argv[1] if len(sys.argv)>1 else shutil.which('lua5.4') or shutil.which('texlua')
    if not exe:raise SystemExit('Local Lua interpreter needed')
    print(json.dumps(verify(exe)))
