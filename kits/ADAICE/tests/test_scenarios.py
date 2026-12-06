import unittest,copy
from scenarios import placeholder_inventory, preview_scenario, plan_branches

def scenario():return {'title':'Archive','public_description':'Explore the archive.','opening':'The guard calls ${character.name}.','ai_instructions':'Let ${character.name} choose.','plot_essentials':'Class: ${Class}','authors_note':'Mystery.','story_cards':[{'keys':'Archive','value':'The archive awaits ${character.name}.','type':'location'}]}
class ScenarioTests(unittest.TestCase):
 def test_repeated_case_sensitive_questions(self):
  s=scenario();s['plot_essentials']+=' and ${class}';p=placeholder_inventory(s);self.assertEqual(set(p['questions']),{'character.name','Class','class'});self.assertEqual(len(p['questions']['character.name']),3)
 def test_preview_requires_all(self):
  s=scenario();old=copy.deepcopy(s);p=preview_scenario(s,{'character.name':'Ada','Class':'Scout'});self.assertIn('Ada',p['preview']['opening']);self.assertIn('Ada',p['preview']['story_cards'][0]['value']);self.assertEqual(s,old)
  with self.assertRaises(ValueError):preview_scenario(s,{'Class':'Scout'})
 def test_literal_no_recursive_substitution(self):
  p=preview_scenario(scenario(),{'character.name':'${Class}','Class':'Scout'});self.assertIn('${Class}',p['preview']['opening']);self.assertIn('Scout',p['preview']['plot_essentials'])
 def test_invalid_placeholders(self):
  s=scenario();s['story_cards'][0]['type']='${Class}';p=placeholder_inventory(s);self.assertIn('unsupported_field',{f['code'] for f in p['findings']});s=scenario();s['opening']='${oops';self.assertIn('malformed_placeholder',{f['code'] for f in placeholder_inventory(s)['findings']})
 def test_branch_inheritance(self):
  s=scenario();leaf=copy.deepcopy(s);leaf['story_cards']=[];leaf['opening']='A ship arrives.';leaf['plot_essentials']='Ship facts.';r=plan_branches({'id':'root','scenario':s,'children':[{'id':'port','scenario':leaf,'children':[]}]});self.assertEqual(r['leaves'][0]['effective_story_cards'],s['story_cards']);self.assertEqual(r['leaves'][0]['scenario']['plot_essentials'],'Ship facts.');self.assertEqual(r['leaves'][0]['lore_source'],'root')
 def test_branch_override_and_duplicate_id(self):
  s=scenario();leaf=copy.deepcopy(s);leaf['story_cards']=[{'keys':'Port','value':'A port.'}];tree={'id':'root','scenario':s,'children':[{'id':'port','scenario':leaf,'children':[]}]};r=plan_branches(tree);self.assertEqual(r['leaves'][0]['lore_source'],'port');tree['children'][0]['id']='root';self.assertRaises(ValueError,plan_branches,tree)
