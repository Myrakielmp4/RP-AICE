"""Optional local cross-check of all example chat savestates (not platform validation)."""
from pathlib import Path
import sys,json,subprocess,tempfile
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from SPAICE_CORE.chat_adapter import adapter
from SPAICE_CORE.chat_save import row
count=0
for request in sorted((root/'templates/game-save').glob('*.chat-pack.request.json')):
    r=json.loads(request.read_text()); p=r['profile']; state=r['state']; key=r['checkpoint']; text=request.with_name(request.name.replace('.chat-pack.request.json','.chat-load.txt')).read_text()
    for domain in sorted(state):
        code=adapter({'profile':p,'domain':domain})['code']; expect=row(p,domain,state[domain],key)
        lit=lambda s:'"'+''.join('\\%03d'%b for b in s.encode())+'"'
        code+='\nlocal msg='+lit(text)+'\nlocal actual=rp_chat_load(msg)\nassert(actual and rp_chat_row(actual,'+lit(key)+')=='+lit(expect)+')\nassert(rp_chat_load(msg.."\\n")==nil)\n'
        exe='texlua'; suffix='.lua'
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/('check'+suffix);f.write_text(code);subprocess.run([exe,str(f)],check=True,timeout=30)
        count+=1
print(f'{count} owner examples passed')
