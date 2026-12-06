import unittest,json
from bridge_core.reverse import reverse_companion,build_janitor,partition_lore

def source():
    return {'name':'Mara','display_name':'Mara the Guide','card':'A careful adult guide.','example_dialogue':'"Wait."','advanced_prompt':'Preserve continuity.','formatting_instructions':'Quote dialogue.','full_description':'A journey through the forest.','short_description':'A journey.','starting_scenarios':[{'title':'At dawn','message':'The door opens.','portrait_id':None},{'title':'At night','message':'The lamp glows.','portrait_id':None}], 'tags':['oc','fantasy'],'fandom_tags':[],'sus':False,'very_sus':False}
class Reverse(unittest.TestCase):
    def test_all_openings_and_fields_retained(self):
        r=reverse_companion({'source':source(),'universe':'Forest'});d=r['draft'];self.assertEqual(d['name'],'Mara the Guide');self.assertEqual(d['chat_name'],'Mara');self.assertEqual(d['first_mes'],'The door opens.');self.assertEqual(d['alternate_greetings'],['The lamp glows.']);self.assertEqual(r['starting_titles'],['At dawn','At night']);self.assertIn('Preserve continuity.',d['personality']);self.assertEqual(d['tags'][0],'Forest');self.assertFalse(r['native_verified'])
    def test_explicit_review(self):
        p=reverse_companion({'source':source(),'universe':'Forest'});self.assertFalse(build_janitor({'plan':p,'reviewed':False})['ready']);p['draft']['scenario']='The forest.';p['draft']['description']='Public copy.';r=build_janitor({'plan':p,'reviewed':True,'classification_reviewed':True});self.assertTrue(r['ready']);self.assertEqual(r['payload']['data']['alternate_greetings'],['The lamp glows.']);self.assertFalse(r['native_verified'])
    def test_overflow_blocks_until_resolved(self):
        d=source();d['tags']=['tag'+str(i) for i in range(12)];p=reverse_companion({'source':d,'universe':'Forest'});self.assertFalse(build_janitor({'plan':p,'reviewed':True,'classification_reviewed':True})['ready'])
    def test_no_universe(self):
        p=reverse_companion({'source':source()});self.assertFalse(build_janitor({'plan':p,'reviewed':True,'classification_reviewed':True})['ready'])
    def test_malformed_opener(self):
        d=source();d['starting_scenarios'][1]['message']=None
        with self.assertRaises(ValueError):reverse_companion({'source':d,'universe':'Forest'})
    def test_lore_weight_and_utf8(self):
        req={'name':'Forest','max_bytes':900,'reviewed':True,'entries':[{'source_id':str(i),'title':'Place','text':'é'*100,'keys':['Forest']} for i in range(4)]};r=partition_lore(req);self.assertTrue(r['ready']);self.assertGreater(len(r['parts']),1);self.assertEqual(sum(len(p['payload']['entries']) for p in r['parts']),4)
        for p in r['parts']:self.assertLessEqual(len(json.dumps(p['payload'],ensure_ascii=False,indent=2,allow_nan=False).encode()),900)
    def test_oversize_does_not_truncate(self):
        r=partition_lore({'name':'Forest','max_bytes':300,'reviewed':True,'entries':[{'source_id':'a','title':'Place','text':'x'*1000,'keys':['Forest']}]});self.assertFalse(r['ready']);self.assertEqual(r['parts'],[])
    def test_missing_keys_and_unreviewed(self):
        with self.assertRaises(ValueError):partition_lore({'name':'Forest','max_bytes':900,'reviewed':True,'entries':[{'source_id':'a','title':'Place','text':'x','keys':[]}]})
        self.assertFalse(partition_lore({'reviewed':False})['ready'])
    def test_reviewed_omission_preserves_warning(self):
        d=source();d['tags']=['tag'+str(i) for i in range(12)]+['warning'];chosen=['Forest']+['tag'+str(i) for i in range(8)]+['warning']
        r=reverse_companion({'source':d,'universe':'Forest','cw_tags':['warning'],'selected_tags':chosen,'omitted_tags':['tag8','tag9','tag10','tag11']})
        self.assertTrue(r['tag_plan']['ready']);self.assertEqual(r['draft']['tags'],chosen)
    def test_warning_cannot_be_omitted(self):
        d=source();d['tags']=['oc','warning']
        with self.assertRaises(ValueError):reverse_companion({'source':d,'universe':'Forest','cw_tags':['warning'],'selected_tags':['Forest','oc'],'omitted_tags':['warning']})
    def test_unacknowledged_omission_rejected(self):
        with self.assertRaises(ValueError):reverse_companion({'source':source(),'universe':'Forest','selected_tags':['Forest','oc'],'omitted_tags':[]})
    def test_strict_overflow_rejected(self):
        from bridge_core.native import strict_load
        with self.assertRaises(ValueError):strict_load('{"x":1e9999}')

class ReverseCLI(unittest.TestCase):
    def test_parts_files_are_exact_and_not_overwritten(self):
        import tempfile,subprocess,sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);inp=t/'request.json';dest=t/'parts';inp.write_text(json.dumps({'name':'Forest','max_bytes':900,'reviewed':True,'entries':[{'source_id':str(i),'title':'Place','text':'é'*100,'keys':['Forest']} for i in range(3)]}))
            cmd=[sys.executable,str(Path(__file__).resolve().parents[1]/'bridge.py'),'partition-lore',str(inp),'--parts-dir',str(dest)]
            r=subprocess.run(cmd,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);report=json.loads(r.stdout)
            for i,p in enumerate(report['parts'],1):self.assertEqual((dest/f'part-{i:03d}.json').stat().st_size,p['bytes'])
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
    def test_build_card_and_editor_report(self):
        import tempfile,subprocess,sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);inp=t/'request.json';report=t/'report.json';card=t/'card.json';p=reverse_companion({'source':source(),'universe':'Forest'});inp.write_text(json.dumps({'plan':p,'reviewed':True,'classification_reviewed':True}))
            r=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'bridge.py'),'build-janitor',str(inp),'--output',str(report),'--card-out',str(card)],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(json.loads(card.read_text())['spec'],'chara_card_v2');self.assertEqual(json.loads(report.read_text())['editor_fields']['bio'],source()['full_description'])
