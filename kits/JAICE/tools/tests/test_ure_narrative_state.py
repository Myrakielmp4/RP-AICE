import json, shutil, subprocess, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SCRIPT=next((ROOT/'templates/scripts').glob('03_*.js'))
KEY='ure_integrity_v06'

def block(key,data):
    return f'\n\n[[URE::{key}::BEGIN]]\n{json.dumps(data)}\n[[URE::{key}::END]]'

@unittest.skipUnless(shutil.which('node'),'Node unavailable')
class NarrativeState(unittest.TestCase):
    def run_history(self,history,scenario='Canon.',diagnostic=False,source=None):
        src=source or SCRIPT.read_text()
        # Expose intermediate derived diagnostics in a test-only copy; the real packet stays bounded.
        if diagnostic:
            src=src.replace('const newHint=', 'context.character.debug=source; const newHint=',1)
        js='''const fs=require('fs'),vm=require('vm');const r=JSON.parse(fs.readFileSync(0,'utf8'));const character={scenario:r.scenario,name:'Mira'};let result=[];for(let i=0;i<r.history.length;i++){let m=r.history[i];if(m.role!=='user')continue;let chat={last_message:m.content,last_messages:r.history.slice(0,i+1),message_count:i+1};vm.runInNewContext(r.src,{context:{character,chat}},{timeout:1000});result.push({scenario:character.scenario,debug:character.debug});}console.log(JSON.stringify(result));'''
        p=subprocess.run(['node','-e',js],input=json.dumps(dict(src=src,history=history,scenario=scenario)),text=True,capture_output=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)
        return json.loads(p.stdout)
    def user(self,s):return {'role':'user','content':s}
    def bot(self,s):return {'role':'assistant','content':s}
    def packet(self,r):return json.loads(r['scenario'].split(f'[[URE::{KEY}::BEGIN]]')[1].split(f'[[URE::{KEY}::END]]')[0])
    def test_hold_reaches_final_hint(self):
        p=self.packet(self.run_history([self.user('/pace hold'),self.user('Continue.')])[-1]); self.assertIn('Preserve stillness',p['g'])
    def test_dynamic_reaches_final_hint(self):
        p=self.packet(self.run_history([self.user('/pace dynamic'),self.user('Continue.')])[-1]); self.assertIn('grounded NPC initiative',p['g'])
    def test_quote_not_pause(self):
        r=self.run_history([self.user('The sign reads "wait a while".')],diagnostic=True)[-1];self.assertEqual(r['debug']['pacing_core']['live']['mode'],'balanced')
    def test_blockquote_not_player_agency(self):
        r=self.run_history([self.user('Read the sign.'),self.bot('The notice says:\n> You decide to leave.\nMira folds the notice.'),self.user('Continue.')],diagnostic=True)[-1];self.assertFalse(r['debug']['validation_core']['findings'])
    def test_absent_npc_mere_mention(self):
        r=self.run_history([self.user('Continue.'),self.bot('Mira wonders where Nora is.'),self.user('Continue.')],block('npc_participation',{'absent':['nora']}),True)[-1];self.assertFalse(any(x['id'].startswith('absent_npc') for x in r['debug']['continuity_check']['live']['issues']))
    def test_reality_persists(self):
        r=self.run_history([self.user('/worldsim reality: screen'),self.user('Continue.')])[-1];self.assertIn('Virtual visuals',self.packet(r)['g'])
    def test_repeat_distinct_replies(self):
        r=self.run_history([self.user('Start.'),self.bot('Mira closes the book.'),self.user('Continue.'),self.bot('Mira closes the book.'),self.user('Continue.'),self.bot('Mira closes the book.'),self.user('Continue.')],diagnostic=True)[-1];self.assertIn('identical_response_pattern',r['debug']['quality_core']['tics']);self.assertEqual(len(r['debug']['style_integrity']['recent']),3)
    def test_no_default_markdown_advice(self):
        text='Mira describes the room and the old furniture. '*12
        r=self.run_history([self.user('Start.'),self.bot(text),self.user('Continue.')],diagnostic=True)[-1];self.assertFalse(any(x['code']=='narration_unformatted' for x in r['debug']['style_integrity']['findings']))
