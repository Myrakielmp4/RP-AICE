"""Optional local cross-check of all example chat savestates (not platform validation)."""
from pathlib import Path
import sys,json,subprocess,tempfile
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from JAICE_CORE.chat_adapter import adapter
from JAICE_CORE.chat_save import row
count=0
for request in sorted((root/'templates/game-save').glob('*.chat-pack.request.json')):
    r=json.loads(request.read_text()); p=r['profile']; state=r['state']; key=r['checkpoint']; text=request.with_name(request.name.replace('.chat-pack.request.json','.chat-load.txt')).read_text()
    for domain in sorted(state):
        code=adapter({'profile':p,'domain':domain})['code']; expect=row(p,domain,state[domain],key)
        code+='\nconst assert=require("node:assert/strict");\nconst expected='+json.dumps(state[domain],ensure_ascii=True)+';\nconst msg='+json.dumps(text,ensure_ascii=True)+';\nassert.deepEqual({...rpChatLoad(msg)},expected);assert.equal(rpChatRow(expected,'+json.dumps(key)+'),'+json.dumps(expect,ensure_ascii=True)+');assert.equal(rpChatLoad(msg+"\\n"),null);'
        exe='node'; suffix='.js'
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/('check'+suffix);f.write_text(code);subprocess.run([exe,str(f)],check=True,timeout=30)
        count+=1
print(f'{count} owner examples passed')
