import unittest
from copy import deepcopy
from native import audit, PROFILE_FIELDS, TARGETS

def opening():
    return {'hook':'A storm isolates the harbor while a missing report leaves two keepers questioning whether the ferry can safely depart tonight alone.',
            'scene':'The bell rings. Mara waits beside the ledger.'}

def story():
    return {'kind':'story','name':'Harbor','fields':{'prompt_plot':'The ferry is moored.','guidelines':'Preserve player agency.','reminder':'No clearance without evidence.','output':'Use prose.','openings':[opening()]},'rating':'SFW','involves_minors':False}

def character():
    return {'kind':'character','name':'Mara','fields':{'profile':dict.fromkeys(PROFILE_FIELDS,'Not specified'), 'summary':'A keeper.', 'example_dialogues':'Mara: Ask the engineer.', 'openings':[opening()]},'rating':'SFW','involves_minors':False,'character_type':'character'}

class RedLineContractTests(unittest.TestCase):
    def test_universe_three_fields(self):
        data={'kind':'universe','name':'Coast','fields':{'world_overview':'Coastal settlements.','guidelines':'Respect agency.','reminder':'The tide changes.'}}
        self.assertTrue(audit(data)['structure_valid'])
        data['fields']['output']='Unsupported'
        self.assertFalse(audit(data)['structure_valid'])
    def test_story_opening_pairs_and_preservation(self):
        d=story();d['fields']['openings'].append({'hook':'Another start','scene':'A second scene.'})
        before=deepcopy(d);r=audit(d)
        self.assertTrue(r['structure_valid']);self.assertEqual(d,before)
        self.assertEqual(len(r['openings']),2);self.assertIsNone(r['selected_opening'])
        self.assertEqual(r['openings'][0]['hook_words'],20)
        self.assertFalse(r['native_verified']);self.assertIsNone(r['native_context_limit'])
    def test_no_concatenated_openings(self):
        d=story();d['fields']['openings']=['Scene without hook']
        self.assertFalse(audit(d)['structure_valid'])
    def test_character_profile_fields_and_separate_dialogue(self):
        d=character();r=audit(d)
        self.assertTrue(r['structure_valid'])
        self.assertEqual(r['token_budgets']['profile']['limit'],2000)
        self.assertEqual(r['token_budgets']['example_dialogues']['limit'],1000)
        self.assertIsNone(r['token_budgets']['profile']['count'])
        self.assertIsNone(r['token_budgets']['example_dialogues']['count'])
        self.assertEqual(len(PROFILE_FIELDS),9)
        del d['fields']['profile']['appearance']
        self.assertFalse(audit(d)['structure_valid'])
    def test_native_counter_observations(self):
        d=character()
        r=audit(d,{'profile':2001,'example_dialogues':1000})
        self.assertEqual(r['token_budgets']['profile']['status'],'over')
        self.assertEqual(r['token_budgets']['example_dialogues']['status'],'within_reported_limit')
        self.assertFalse(r['native_verified']);self.assertFalse(r['release_verified'])
    def test_no_fake_tokens_or_bool(self):
        for value in (True,-1,1.5,'100'):
            with self.assertRaises(ValueError):audit(character(),{'profile':value})
        with self.assertRaises(ValueError):audit(character(),{'unknown':10})
    def test_output_is_separate_and_100(self):
        d=story();r=audit(d,{'output':101})
        self.assertEqual(r['token_budgets']['output']['status'],'over')
        self.assertEqual(r['token_budgets']['output']['limit'],100)
        self.assertIsNone(r['token_budgets']['prompt_plot']['count'])
    def test_rating_and_minor_gate(self):
        d=story();d['rating']='M17';d['involves_minors']=True
        self.assertFalse(audit(d)['structure_valid'])
        d['rating']='SFW';self.assertTrue(audit(d)['structure_valid'])
        del d['rating'];self.assertFalse(audit(d)['structure_valid'])
    def test_secret_limit_owner_and_reveal(self):
        d=character();d['secrets']=[{'text':'Own hidden fact','reveal_when':'Evidence appears'}]*21
        self.assertFalse(audit(d)['structure_valid'])
        d['secrets']=d['secrets'][:1]
        self.assertTrue(audit(d)['structure_valid'])
        d['secrets'][0]['owner']='Someone else';self.assertFalse(audit(d)['structure_valid'])
    def test_codex_title_unique_and_no_person_type(self):
        d={'kind':'codex','name':'Harbor codex','scope':'story','owner':'Harbor','entries':[{'title':'Pier','type':'location','description':'The pier.','keywords':['pier'],'links':[],'options':[]}]}
        self.assertTrue(audit(d)['structure_valid'])
        d['entries'].append(deepcopy(d['entries'][0]));self.assertFalse(audit(d)['structure_valid'])
        d['entries'].pop();d['entries'][0]['type']='person';self.assertFalse(audit(d)['structure_valid'])
    def test_system_is_association_not_runtime(self):
        d={'kind':'system','name':'Weather','fields':{'category':'Narrative','target':'Guidelines','template':'Respect visibility in fog.'},'stories':['Harbor']}
        self.assertTrue(audit(d)['structure_valid'])
        self.assertIn('Direct chat only',TARGETS)
        self.assertFalse(audit(d)['native_verified'])
        d['fields']['target']='JavaScript';self.assertFalse(audit(d)['structure_valid'])
    def test_media_no_unverified_execution(self):
        d={'kind':'media','name':'Harbor art','fields':{'role':'chat background','asset':'pier.webp','keywords':['pier']}}
        self.assertTrue(audit(d)['structure_valid'])
        d['fields']['execute']='true';self.assertFalse(audit(d)['structure_valid'])
    def test_persona_route_separate(self):
        d=character();d['character_type']='oc_player'
        self.assertTrue(audit(d)['structure_valid'])
        d['character_type']='unknown';self.assertFalse(audit(d)['structure_valid'])
    def test_non_mutating_unknown_source(self):
        d=story();d['opaque']={'native_source':'preserve'}
        original=deepcopy(d);self.assertFalse(audit(d)['structure_valid']);self.assertEqual(d,original)
