"""Synthetic offline workflows, not native SillyTavern acceptance."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from STAICE_CORE.native import load_json,inspect,card
from STAICE_CORE.cards import convert
from STAICE_CORE.pngcard import embed,extract
from STAICE_CORE.worldinfo import embed_book,extract_book,preview
from STAICE_CORE.acceptance import compare_native,audit_acceptance
from STAICE_CORE.batch import audit_batch
from STAICE_CORE.mechanics import audit_design,audit_case
from STAICE_CORE.memory import make_checkpoint,check_checkpoint
from STAICE_CORE.prompts import audit_prompt_plan
from STAICE_CORE.automation import audit_qr
from STAICE_CORE.regex_tools import audit_regex
from test_core import png
ROOT=Path(__file__).resolve().parents[1]

def template(path):
    return load_json((ROOT/'templates'/path).read_text(encoding='utf-8'))

def agency(obj):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'card.json';p.write_text(json.dumps(obj),encoding='utf-8')
        return subprocess.run([sys.executable,str(ROOT/'staice.py'),'agency',str(p)],capture_output=True,text=True)

class WorkflowTests(unittest.TestCase):
    def test_v2_template_png_roundtrip(self):
        c=template('cards/card-v2.json');c['data']['name']='Synthetic';c['data']['extensions']['unknown']={'retained':True}
        self.assertEqual(compare_native(c,extract(embed(png(),c)))['status'],'identical')
    def test_v3_template_png_roundtrip(self):
        c=template('cards/card-v3.json')
        self.assertEqual(compare_native(c,extract(embed(png(),c)))['status'],'identical')
    def test_v2_to_dual_v3_roundtrip(self):
        c=template('cards/card-v2-embedded.json');v3=convert(c,3)['card'];self.assertEqual(extract(embed(png(),v3,dual=True)),v3)
        self.assertEqual(convert(v3,2)['card'],c)
    def test_world_template_embedding_preserves_preview(self):
        w=template('world-info/world.json');w['entries']['1']['key']=['citadel']
        b=embed_book(w,'Synthetic')['book'];c=card({'name':'Synthetic','character_book':b})
        self.assertTrue(inspect(c)['valid']);restored=extract_book(extract(embed(png(),c))['data']['character_book'])['world']
        for msgs,wanted in [(['citadel'],[0,1]),(['garden'],[0])]:
            self.assertEqual(preview(w,msgs,scan_depth=4)['candidates'],wanted)
            self.assertEqual(preview(restored,msgs,scan_depth=4)['candidates'],wanted)
    def test_batch_template(self):
        r=audit_batch(template('batch/request.json.example'));self.assertTrue(r['valid']);self.assertEqual(len(r['items']),2)
    def test_mechanics_template(self):
        d=template('mechanics/design.json.example');self.assertTrue(audit_design(d)['valid'])
        for i,c in enumerate(d['cases']):self.assertTrue(audit_case(d,i,copy.deepcopy(c['expected']))['match'])
    def test_prompt_template_unknown_not_success(self):
        r=audit_prompt_plan(template('prompts/plan.json.example'));self.assertTrue(r['valid']);self.assertEqual(r['status'],'unknown')
    def test_acceptance_template_pending_not_validated(self):
        r=audit_acceptance(template('acceptance/report.json.example'));self.assertFalse(r['native_verified']);self.assertFalse(r['stable_release_authorized']);self.assertEqual(r['status'],'invalid')
    def test_checkpoint_template(self):
        rows=[{'user_name':'Player','character_name':'Synthetic','chat_metadata':{}},{'name':'Synthetic','mes':'Hello.','is_user':False}]
        raw='\n'.join(map(json.dumps,rows));req=template('memory/checkpoint-request.json.example');cp=make_checkpoint(raw,**req)
        self.assertTrue(check_checkpoint(cp,raw,game=req['game'],branch=req['branch'])['ready_for_review'])
        rows[-1]['mes']='Changed.';changed='\n'.join(map(json.dumps,rows));self.assertEqual(check_checkpoint(cp,changed,game=req['game'],branch=req['branch'])['status'],'diverged')
    def test_qr_template_manual(self):
        q=template('stscript/quick-reply-v2.json');self.assertTrue(audit_qr(q)['valid'])
        for row in q['qrList']:
            self.assertFalse(any(v for k,v in row.items() if k.startswith('execute')));self.assertEqual(row['automationId'],'')
    def test_regex_template_disabled(self):
        q=template('regex/rule.json');self.assertTrue(audit_regex(q)['valid']);self.assertTrue(q['disabled']);self.assertTrue(q['markdownOnly']);self.assertFalse(q['promptOnly'])
    def test_agency_v2_ignores_unknown_v3_greetings(self):
        c=template('cards/card-v2.json');c['data']['group_only_greetings']=None
        r=agency(c);self.assertEqual(r.returncode,0,r.stderr);self.assertNotIn('group_only_greetings',json.dumps(json.loads(r.stdout)))
    def test_agency_v1_rejects_malformed_optional_greetings(self):
        c={k:'x' for k in ('name','description','personality','scenario','first_mes','mes_example')};c['alternate_greetings']='not an array'
        r=agency(c);self.assertEqual(r.returncode,2);self.assertNotIn('Traceback',r.stderr)
    def test_agency_v3_group_greetings(self):
        c=template('cards/card-v3.json');c['data']['group_only_greetings']=['You decide to leave.']
        r=agency(c);self.assertEqual(r.returncode,0,r.stderr);self.assertTrue(json.loads(r.stdout)['group_only_greetings[0]'])
