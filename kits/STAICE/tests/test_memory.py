import copy,json,unittest,tempfile,subprocess,sys
from pathlib import Path
from STAICE_CORE.memory import parse_chat,audit_chat,make_checkpoint,check_checkpoint

def chat(*messages):
    return '\n'.join(json.dumps(x) for x in [{'user_name':'Player','character_name':'NPC','chat_metadata':{'variables':{'secret':'value'}}},*messages])+'\n'
def message(text,**extra):
    return dict(name='NPC',is_user=False,mes=text,**extra)
def saved(raw,**kw):
    return make_checkpoint(raw,game='demo',branch='branch-a',revision=1,state={'hp':10},**kw)
def check(cp,raw,**kw):
    return check_checkpoint(cp,raw,game='demo',branch=kw.get('branch','branch-a'))
class Memory(unittest.TestCase):
    def test_exact(self):
        raw=chat(message('A')); self.assertEqual(check(saved(raw),raw)['status'],'exact')
    def test_extended_not_ready(self):
        raw=chat(message('A')); r=check(saved(raw),chat(message('A'),message('B'))); self.assertEqual(r['status'],'extended'); self.assertFalse(r['ready_for_review'])
    def test_edited(self):
        self.assertEqual(check(saved(chat(message('A'))),chat(message('B')))['status'],'diverged')
    def test_truncated(self):
        self.assertEqual(check(saved(chat(message('A'),message('B'))),chat(message('A')))['status'],'truncated')
    def test_truncated_and_divergent(self):
        self.assertEqual(check(saved(chat(message('A'),message('B'))),chat(message('X')))['status'],'diverged')
    def test_swipe(self):
        a=chat(message('A',swipes=['A','B'],swipe_id=0)); b=chat(message('B',swipes=['A','B'],swipe_id=1)); self.assertEqual(check(saved(a),b)['status'],'diverged')
    def test_identical_swipe_text(self):
        a=chat(message('A',swipes=['A','A'],swipe_id=0)); b=chat(message('A',swipes=['A','A'],swipe_id=1)); self.assertEqual(check(saved(a),b)['status'],'diverged')
    def test_inactive_swipe_edit(self):
        a=chat(message('A',swipes=['A','B'],swipe_id=0)); b=chat(message('A',swipes=['A','C'],swipe_id=0)); self.assertEqual(check(saved(a),b)['status'],'exact')
    def test_inconsistent_swipe_rejected(self):
        raw=chat(message('A',swipes=['B'],swipe_id=0)); self.assertFalse(audit_chat(raw)['valid']); self.assertRaises(ValueError,saved,raw)
    def test_branch_mismatch(self):
        raw=chat(message('A')); self.assertEqual(check(saved(raw),raw,branch='branch-b')['status'],'identity_mismatch')
    def test_tampering(self):
        raw=chat(message('A')); cp=saved(raw); cp['state']['hp']=99; self.assertRaises(ValueError,check,cp,raw)
    def test_privacy(self):
        raw=chat(message('secret phrase')); self.assertNotIn('secret',json.dumps(saved(raw))); self.assertNotIn('secret',json.dumps(audit_chat(raw)))
    def test_bad_json(self):
        self.assertRaises(ValueError,parse_chat,chat()+'{"mes":"A","mes":"B"}\n')
    def test_header_required(self):
        self.assertRaises(ValueError,parse_chat,'{"mes":"A","name":"NPC","is_user":false}')
    def test_nonfinite(self):
        self.assertRaises(ValueError,make_checkpoint,chat(),game='g',branch='b',revision=1,state={'hp':float('inf')})
    def test_actor_change(self):
        raw=chat(message('A')); self.assertEqual(check(saved(raw),chat(dict(name='Other',is_user=False,mes='A')))['status'],'diverged')
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'chat.jsonl').write_text(chat(message('A'))); (p/'state.json').write_text(json.dumps({'game':'demo','branch':'branch-a','revision':1,'state':{'hp':10}})); cmd=[sys.executable,'staice.py']; args=['make-checkpoint',str(p/'chat.jsonl'),str(p/'state.json'),str(p/'out.json')]; subprocess.run(cmd+args,check=True,capture_output=True); self.assertEqual(subprocess.run(cmd+args,capture_output=True).returncode,2); r=subprocess.run(cmd+['check-checkpoint',str(p/'out.json'),str(p/'chat.jsonl'),'--game','demo','--branch','branch-a'],check=True,capture_output=True,text=True); self.assertEqual(json.loads(r.stdout)['status'],'exact')
    def test_native_placeholder_header(self):
        raw=chat(message('A')).replace('"Player"','"unused"').replace('"NPC", "chat_metadata"','"unused", "chat_metadata"'); cp=saved(raw); self.assertEqual(check(cp,raw)['status'],'exact'); self.assertEqual(check(cp,raw,branch='other')['status'],'identity_mismatch')
    def test_metadata_not_checked(self):
        raw=chat(message('A')); r=check(saved(raw),raw.replace('"value"','"changed"')); self.assertEqual(r['status'],'exact'); self.assertFalse(r['native_restore']); self.assertFalse(r['native_metadata_checked'])
    def test_state_detached(self):
        state={'inventory':['a']}; cp=make_checkpoint(chat(),game='g',branch='b',revision=0,state=state);state['inventory'].append('b');self.assertEqual(cp['state'],{'inventory':['a']})
    def test_invalid_revision(self):
        self.assertRaises(ValueError,make_checkpoint,chat(),game='g',branch='b',revision=True,state={})
