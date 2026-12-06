"""Execute generated original Lua only; compare exact updates to local model."""
import random,subprocess,tempfile,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from SPAICE_CORE.game_domains import pack,step,lua_code
from verify_term_controls import lit
rng=random.Random(24);lines=['local function eq(a,b) for k,v in pairs(a) do assert(b[k]==v,k) end for k,v in pairs(b) do assert(a[k]==v,k) end end'];count=0
for key in ('calendar','dice','inventory'):
 lines.append('do\nlocal function run(state,user_message)\n'+lua_code(key)+'\nend');s=pack(key)['initial_state']
 for i in range(500):
  seq=s['seq']+1
  if key=='calendar':op='advance';raw=str(rng.choice([0,1,1440,10080,10081,rng.randrange(1,1440)]))
  elif key=='dice':op='roll';raw=f'{rng.randrange(0,23)}d{rng.randrange(0,105)}'+rng.choice(['','+3','-20','+0','+1001'])
  else:op=rng.choice(['add','take']);raw=rng.choice(['apple','potion','gem','bad-id','a'*17])+':'+str(rng.randrange(0,1002))
  msg=f'[gd:{key}={seq}:{op}:{raw}]';msg=rng.choice([msg,msg,msg,'quote '+msg,msg.replace(str(seq)+':',str(seq+1)+':',1),msg+'\n'])
  u=step(key,s,msg);lines.append('eq(run('+lit(s)+','+lit(msg)+'),'+lit(u)+')');count+=1;s.update(u)
 lines.append('end')
from SPAICE_CORE.game_domains import save_portfolio
from SPAICE_CORE.chat_save import pack as save
from SPAICE_CORE.term_controls import capture_reference
p=save_portfolio();profile=p['profile'];states={k:b['initial_state'].copy() for k,b in p['packs'].items()}
states['inventory']['items']='apple:3,potion:2';states['dice']['rng']=182605794
valid=save(profile,states,'demo');bad_state={k:v.copy() for k,v in states.items()};bad_state['inventory']['items']='apple:1,apple:2';malformed=save(profile,bad_state,'demo');damaged=valid[:-1]+('0' if valid[-1]!='0' else '1')
for key,b in p['packs'].items():
 rules=b['playbook_request']['draft']['definition']['rules']['phase_1']
 lines.append('do\nlocal function load(user_message)\n'+rules[1]['actions'][0]['code']+'\nend\nlocal function capture(state,user_message)\n'+rules[2]['actions'][0]['code']+'\nend')
 for msg,want in [(valid,states[key]),(malformed,{}),(damaged,{}),(valid+'\n',{}),('quote '+valid,{})]:
  lines.append('eq(load('+lit(msg)+'),'+lit(want)+')');count+=1
 for msg in ['/save demo','/save invalid slot','/load','quote /save demo']:
  want=capture_reference({'profile':profile,'domain':key},states[key],msg)
  lines.append('eq(capture('+lit(states[key])+','+lit(msg)+'),'+lit(want)+')');count+=1
 if key=='inventory':
  lines.append('eq(capture('+lit(bad_state[key])+',"/save demo"),{rps1_export="!invalid_state"})');count+=1
 lines.append('end')
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'checks.lua';p.write_text('\n'.join(lines));subprocess.run([sys.argv[1] if len(sys.argv)>1 else 'texlua',str(p)],check=True,timeout=30)
print(f'{count} exact Python/Lua comparisons passed')
