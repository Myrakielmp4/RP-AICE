"""Compare generated bundled script to host reference. Never execute input scripts."""
import json,random,subprocess,tempfile,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from SPAICE_CORE.reply_events import lua_code,step
from verify_term_controls import lit
r=json.loads((root/'templates/reply-events/quest.request.json').read_text());rng=random.Random(23)
lines=['local function eq(a,b) for k,v in pairs(a) do assert(b[k]==v,k) end for k,v in pairs(b) do assert(a[k]==v,k) end end']
for phase in ('pre','post'):
 lines.append('local function '+phase+'(state,user_message,generated_message)\n'+lua_code(r,phase)+'\nend')
for i in range(600):
 seq=rng.randrange(0,100);wanted=seq+1
 u='/resolve quest '+str(wanted);g='[rp-result:quest:'+str(wanted)+':found]'
 s={'rp_seq':seq,'rp_pending':rng.choice([0,wanted,wanted+1]),'xp':rng.randrange(0,101),'found':False,'place':'unknown'}
 user=rng.choice([u,u,'quote '+u,'/load\n'+u,'/resolve other '+str(wanted)])
 reply=rng.choice([g,g,'Story\r\n'+g,g+'\n'+g,'quote '+g,g.replace('found','failed'),g.replace('quest','other'),''])
 for phase in ('pre','post'):
  expect=step(r,s,phase,user,reply)
  lines.append('eq('+phase+'('+lit(s)+','+lit(user)+','+lit(reply)+'),'+lit(expect)+')')
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'checks.lua';p.write_text('\n'.join(lines));subprocess.run([sys.argv[1] if len(sys.argv)>1 else 'texlua',str(p)],check=True,timeout=30)
print('1200 Python/Lua exact update comparisons passed')
