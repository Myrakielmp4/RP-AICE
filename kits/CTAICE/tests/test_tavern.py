import unittest
from native import create
from tavern import build_book, build_card, audit_card, plan_import, compare_observed, publication, lore_probe, context_budget

def card(**kw):
    return create(dict(name='Ada',description='Cartographer',first_mes='The bell rings.',alternate_greetings=['The door opens.'],**kw))
def book():
    return build_book({'entries':[{'id':1,'name':'Port','keys':['port'],'content':'A harbor.','enabled':True,'insertion_order':1},{'id':2,'name':'Secret','keys':['key'],'content':'A locked chest.','enabled':False,'insertion_order':2}]})
class TavernTests(unittest.TestCase):
    def test_book_preserves_disabled(self):
        b=book();self.assertFalse(b['entries'][1]['enabled']);self.assertEqual(b['entries'][0]['keys'],['port'])
    def test_book_rejects_duplicate_id(self):
        e=book()['entries'][0]
        with self.assertRaises(ValueError):build_book({'entries':[e,e]})
    def test_book_rejects_opaque(self):
        e=book()['entries'][0];e['extensions']={'unknown':True}
        with self.assertRaises(ValueError):build_book({'entries':[e]})
    def test_book_requires_trigger(self):
        e=book()['entries'][0];e['keys']=[]
        with self.assertRaises(ValueError):build_book({'entries':[e]})
    def test_card_v3_preserves_group_openings(self):
        c=build_card({'fields':card()['data'],'version':'3.0','group_only_greetings':['Group opening'],'book':book()});self.assertEqual(c['data']['group_only_greetings'],['Group opening']);self.assertFalse(c['data']['character_book']['entries'][0]['use_regex'])
    def test_card_rejects_regex(self):
        b=book();b['entries'][0]['use_regex']=True
        with self.assertRaises(ValueError):build_card({'fields':card()['data'],'book':b,'version':'3.0'})
    def test_card_v2_unchanged(self):
        self.assertEqual(build_card({'fields':card()['data']}),card())
    def test_audit_duplicate_opening(self):
        c=card();c['data']['alternate_greetings']=[c['data']['first_mes']];self.assertIn('duplicate_openings',audit_card(c)['warnings'])
    def test_import_private(self):
        r=plan_import({'card':card(),'container':'json'});self.assertEqual(r['defaults']['visibility'],'Private');self.assertFalse(r['defaults']['original_content']);self.assertTrue(r['portrait_required'])
    def test_import_stale(self):
        r=plan_import({'card':card(),'container':'png','existing_fields':['public_description','lorebook','greeting']});self.assertIn('lorebook',r['possible_stale_fields']);self.assertFalse(r['portrait_required'])
    def test_import_legacy(self):
        r=plan_import({'card':card(personality='Curious',scenario='Port'),'container':'json'});self.assertIn('personality',r['review_legacy_fields']);self.assertTrue(r['recommend_legacy_checkbox'])
    def test_notes_not_public_by_default(self):
        r=plan_import({'card':card(creator_notes='Private note'),'container':'json'});self.assertNotIn('Private note',str(r['editor_fields']));self.assertIn('creator_notes',r['review_only_fields'])
    def test_publication_requires_rights(self):
        r=publication({'card':card(),'visibility':'Public','tagline':'Meet Ada','rights':'unknown','classification_reviewed':True,'warnings':[],'portrait':{'width':200,'height':300,'bytes':1000}});self.assertFalse(r['ready'])
    def test_publication_requires_classification(self):
        r=publication({'card':card(),'visibility':'Public','tagline':'Meet Ada','rights':'own','warnings':[],'portrait':{'width':200,'height':300,'bytes':1000}});self.assertFalse(r['ready'])
    def test_publication_reviewed(self):
        r=publication({'card':card(),'visibility':'Public','tagline':'Meet Ada','rights':'own','classification_reviewed':True,'warnings':[],'portrait':{'width':200,'height':300,'bytes':1000},'fresh_editor_confirmed':True,'content_reviewed':True});self.assertTrue(r['ready']);self.assertTrue(r['original_content'])
    def test_publication_permission_evidence(self):
        q={'card':card(),'visibility':'Public','tagline':'Meet Ada','rights':'permission','classification_reviewed':True,'warnings':[],'portrait':{'width':200,'height':300,'bytes':1000},'fresh_editor_confirmed':True,'content_reviewed':True};self.assertFalse(publication(q)['ready']);q['permission_reference']='Permission record 42';self.assertTrue(publication(q)['ready']);self.assertFalse(publication(q)['original_content'])
    def test_publication_bad_image(self):
        r=publication({'card':card(),'visibility':'Public','tagline':'Meet Ada','rights':'own','classification_reviewed':True,'warnings':[],'portrait':{'width':300,'height':300,'bytes':21000000},'fresh_editor_confirmed':True,'content_reviewed':True});self.assertFalse(r['ready'])
    def test_probe_only_sent_history(self):
        r=lore_probe({'book':book(),'history':['port','key','Elsewhere'],'sent_from':1});self.assertEqual(r['candidates'],[])
    def test_probe_disabled(self):
        r=lore_probe({'book':book(),'history':['PORT and key'],'sent_from':0});self.assertEqual(r['candidates'],[1]);self.assertEqual(r['disabled'],[2]);self.assertFalse(r['native_verified'])
    def test_probe_word_vs_substring(self):
        q={'book':book(),'history':['airport'],'sent_from':0};self.assertEqual(lore_probe(q)['candidates'],[]);q['matching']='substring';self.assertEqual(lore_probe(q)['candidates'],[1])
    def test_observation_missing_and_extra(self):
        r=compare_observed({'expected':[1,2],'observed':[2,3]});self.assertEqual(r['missing'],[1]);self.assertEqual(r['unexpected'],[3])
    def test_budget_bounds(self):
        r=context_budget({'capacity':1000,'fixed':200,'reserve':100,'confirmed':{'a':100},'possible':{'b':300}});self.assertEqual(r['history_max'],600);self.assertEqual(r['history_min'],300)
    def test_budget_no_double_count(self):
        with self.assertRaises(ValueError):context_budget({'capacity':1000,'fixed':200,'reserve':100,'confirmed':{'a':100},'possible':{'a':300}})

class MaintenanceTests(unittest.TestCase):
    def test_import_observation_detects_stale(self):
        from tavern import reconcile_import
        q={'card':card(),'container':'json'};p=plan_import(q)
        observed=dict(p['editor_fields'],lorebook={'entries':[{'name':'Old world'}]})
        r=reconcile_import({'request':q,'source_sha256':p['source_sha256'],'observed':observed})
        self.assertIn('lorebook',r['unexpected_fields']);self.assertFalse(r['same'])
    def test_import_observation_detects_order(self):
        from tavern import reconcile_import
        c=card();c['data']['alternate_greetings']=['B','C'];q={'card':c,'container':'json'};p=plan_import(q);o=dict(p['editor_fields'],alternate_greetings=['C','B'])
        self.assertEqual(reconcile_import({'request':q,'source_sha256':p['source_sha256'],'observed':o})['changed_fields'],['alternate_greetings'])
    def test_import_observation_stale_hash(self):
        from tavern import reconcile_import
        with self.assertRaises(ValueError):reconcile_import({'request':{'card':card(),'container':'json'},'source_sha256':'invalid','observed':{}})
    def test_cam_missing_summary(self):
        from tavern import audit_chat_settings
        r=audit_chat_settings({'auto_memory':True,'custom_main_prompt':'{{char}}','difficulty':'Fair','story_drive':'Living world'});self.assertIn('cam_summary_macro_missing',r['warnings'])
    def test_cam_summary_present(self):
        from tavern import audit_chat_settings
        r=audit_chat_settings({'auto_memory':True,'custom_main_prompt':'{{summary}}','difficulty':'Fair','story_drive':'You lead'});self.assertNotIn('cam_summary_macro_missing',r['warnings'])
    def test_chat_invalid_difficulty(self):
        from tavern import audit_chat_settings
        with self.assertRaises(ValueError):audit_chat_settings({'auto_memory':False,'difficulty':'Extreme','story_drive':'You lead'})
    def test_minimum_name(self):
        c=card();c['data']['name']='A';self.assertIn('name_below_documented_minimum',audit_card(c)['warnings'])
    def test_permission_requires_text(self):
        q={'card':card(),'visibility':'Unlisted','tagline':'Meet Ada','rights':'permission','permission_reference':None,'classification_reviewed':True,'warnings':[],'portrait':{'width':200,'height':300,'bytes':1000},'fresh_editor_confirmed':True,'content_reviewed':True};self.assertFalse(publication(q)['ready'])
    def test_public_bio_explicit_not_from_notes(self):
        q={'card':card(creator_notes='INTERNAL'),'visibility':'Public','tagline':'Meet Ada','public_description':'Explore the harbor.','rights':'own','classification_reviewed':True,'warnings':[],'portrait':{'width':200,'height':300,'bytes':1000},'fresh_editor_confirmed':True,'content_reviewed':True}
        p=publication(q);self.assertEqual(p['public_fields']['public_description'],'Explore the harbor.');self.assertNotIn('INTERNAL',str(p))
    def test_private_marker_in_public_field(self):
        q={'card':card(creator_notes='INTERNAL'),'visibility':'Public','tagline':'Meet Ada','public_description':'This contains INTERNAL','private_markers':['INTERNAL'],'rights':'own','classification_reviewed':True,'warnings':[],'portrait':{'width':200,'height':300,'bytes':1000},'fresh_editor_confirmed':True,'content_reviewed':True}
        p=publication(q);self.assertFalse(p['ready']);self.assertIn('private_marker_in_public_metadata',p['blockers']);self.assertNotIn('public_fields',p)
    def test_public_marker_in_greeting(self):
        c=card();c['data']['first_mes']='INTERNAL';q={'card':c,'visibility':'Public','tagline':'Meet Ada','private_markers':['internal'],'rights':'own','classification_reviewed':True,'warnings':[],'portrait':{'width':200,'height':300,'bytes':1000},'fresh_editor_confirmed':True,'content_reviewed':True};self.assertIn('private_marker_in_public_metadata',publication(q)['blockers'])

class ImportConservationTests(unittest.TestCase):
    def test_legacy_not_imported_blocks_complete_content(self):
        c=card(personality='Keeps a promise to her sister.',scenario='A storm closes the port.')
        p=plan_import({'card':c,'container':'json'})
        self.assertEqual(p['content_blockers'],['legacy_fields_not_mapped'])
        self.assertFalse(p['content_ready'])
        self.assertEqual(p['unmapped_legacy_fields'],['personality','scenario'])
    def test_exact_partial_readback_does_not_establish_content_completeness(self):
        from tavern import reconcile_import
        q={'card':card(personality='Protects her sister.'),'container':'json'};p=plan_import(q)
        r=reconcile_import({'request':q,'source_sha256':p['source_sha256'],'observed':p['editor_fields']})
        self.assertTrue(r['same']);self.assertFalse(r['content_ready']);self.assertEqual(r['content_blockers'],['legacy_fields_not_mapped'])
    def test_empty_definition_blocks_even_with_legacy_enabled(self):
        c=card(personality='Keeps a promise to her sister.');c['data']['description']='  '
        p=plan_import({'card':c,'container':'json','legacy_checkbox':True})
        self.assertEqual(p['editor_fields']['personality'],c['data']['personality'])
        self.assertIn('empty_core_definition',p['content_blockers']);self.assertFalse(p['content_ready'])
    def test_empty_definition_blocks_publication(self):
        c=card(personality='Keeps a promise to her sister.');c['data']['description']=''
        q={'card':c,'visibility':'Private','tagline':'Meet Ada','rights':'own','classification_reviewed':True,'warnings':[],'portrait':{'width':200,'height':300,'bytes':1000},'fresh_editor_confirmed':True,'content_reviewed':True}
        self.assertFalse(publication(q)['ready']);self.assertIn('empty_core_definition',publication(q)['blockers'])
    def test_complete_plan_and_readback(self):
        from tavern import reconcile_import
        c=card(personality='Keeps a promise to her sister.',scenario='A storm closes the port.');q={'card':c,'container':'json','legacy_checkbox':True};p=plan_import(q)
        self.assertTrue(p['content_ready']);self.assertEqual(p['content_blockers'],[])
        self.assertEqual(p['editor_fields']['personality'],c['data']['personality'])
        self.assertTrue(reconcile_import({'request':q,'source_sha256':p['source_sha256'],'observed':p['editor_fields']})['content_ready'])
        wrong=dict(p['editor_fields'],personality='Different');self.assertFalse(reconcile_import({'request':q,'source_sha256':p['source_sha256'],'observed':wrong})['content_ready'])
    def test_nonlegacy_model_fields_remain_unresolved(self):
        c=build_card({'fields':card(system_prompt='Maintain the coastal dialect.')['data'],'version':'3.0','nickname':'Ada of the harbor','group_only_greetings':['The crew gathers.']})
        p=plan_import({'card':c,'container':'json','legacy_checkbox':True})
        self.assertFalse(p['content_ready']);self.assertEqual(p['unmapped_model_fields'],['system_prompt','nickname','group_only_greetings'])
        self.assertIn('model_fields_require_manual_review',p['content_blockers'])


class ContextReviewTests(unittest.TestCase):
    def test_scan_depth_preserved_across_card_versions_and_import(self):
        from copy import deepcopy
        from tavern import read_card
        b=book();b['scan_depth']=4;b['entries'][1]['constant']=True
        snapshot=deepcopy(b)
        for version in ('2.0','3.0'):
            c=build_card({'fields':card()['data'],'version':version,'book':b})
            self.assertEqual(read_card(c),c)
            placed=plan_import({'card':c,'container':'json'})['editor_fields']['lorebook']
            self.assertEqual(placed['scan_depth'],4)
            self.assertFalse(placed['entries'][1]['enabled'])
            self.assertTrue(placed['entries'][1]['constant'])
        self.assertEqual(b,snapshot)
    def test_depth_zero_preserved_invalid_rejected(self):
        b=book();b['scan_depth']=0;self.assertEqual(build_book(b)['scan_depth'],0)
        for invalid in (-1,True,'4'):
            b['scan_depth']=invalid
            with self.assertRaises(ValueError):build_book(b)
    def test_novel_writing_style_length(self):
        from tavern import audit_chat_settings
        r=audit_chat_settings({'auto_memory':True,'difficulty':'Fair','story_drive':'Living world','response_length':'Novel'})
        self.assertFalse(r['native_verified'])
    def test_manual_summary_missing_custom_macro(self):
        from tavern import audit_chat_settings
        r=audit_chat_settings({'auto_memory':False,'difficulty':'Fair','story_drive':'You lead','custom_main_prompt':'{{char}}','manual_summary':'Ada met Sam.'})
        self.assertIn('manual_summary_macro_missing',r['warnings'])
    def test_exact_and_normalized_body_and_opening_matches(self):
        b=book();b['entries'][0]['content']='US';b['entries'][1]['content']='us'
        c=build_card({'fields':card()['data'],'book':b});c['data']['first_mes']='US';c['data']['alternate_greetings']=['us']
        r=audit_card(c)
        self.assertEqual(r['duplicate_content_count'],0);self.assertEqual(r['normalized_content_match_count'],1)
        self.assertNotIn('duplicate_openings',r['warnings']);self.assertIn('normalized_opening_match',r['warnings'])
    def test_stored_disabled_and_candidate_volumes(self):
        b=book();b['entries'][0]['content']='é';b['entries'][1]['content']='水';b['entries'][0]['constant']=True
        c=build_card({'fields':card()['data'],'book':b});v=audit_card(c)['lore_inventory']
        self.assertEqual(v['stored'],{'entries':2,'body_chars':2,'body_utf8_bytes':5})
        self.assertEqual(v['disabled']['entries'],1);self.assertEqual(v['enabled_constant']['entries'],1)
        self.assertEqual(v['enabled_conditional']['entries'],0)
        r=lore_probe({'book':b,'history':['quiet'],'sent_from':0})
        self.assertEqual(r['context_volume']['candidate_bodies']['entries'],1)
        self.assertEqual(r['context_volume']['disabled']['entries'],1)
    def test_probe_depth_is_preserved_not_assumed_native(self):
        b=book();b['scan_depth']=1
        r=lore_probe({'book':b,'history':['port','quiet'],'sent_from':0})
        self.assertEqual(r['candidates'],[1]);self.assertEqual(r['declared_scan_depth'],1)
        self.assertEqual(r['sent_message_count'],2);self.assertEqual(r['context_volume']['enabled_unmatched']['entries'],0)
    def test_budget_zero_costs_are_qualified(self):
        r=context_budget({'capacity':1000,'fixed':200,'reserve':100,'confirmed':{'a':0},'possible':{'b':0}})
        self.assertEqual(r['history_max'],700);self.assertEqual(r['zero_cost_confirmed'],['a']);self.assertEqual(r['zero_cost_possible'],['b'])
        self.assertFalse(r['complete_prompt_budget'])
    def test_existing_book_no_new_fields(self):
        self.assertEqual(build_book(book()),book())
