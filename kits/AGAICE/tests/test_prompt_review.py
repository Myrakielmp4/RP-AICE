import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from prompt_review import review_prompt

class PromptReviewTests(unittest.TestCase):
 def req(self, template='{{personality}} {{#each msg}}{{.msg}}{{/each}} {{post}}', **kwargs):
  return dict(template=template, resources={'personality':True,'history':True,'memory':False,'user_embed':False,'chat_embed':False,'scenario':False,'example_dialogue':False,'system_prompt':False,'ujb':False}, **kwargs)
 def codes(self,r):return {x['code'] for x in review_prompt(r)['findings']}
 def test_valid(self):
  x=review_prompt(self.req());self.assertEqual(x['findings'],[]);self.assertFalse(x['native_verified']);self.assertFalse(x['complete_native_parser'])
 def test_missing_user_embed(self):
  r=self.req();r['resources']['user_embed']=True;self.assertIn('missing-insertion',self.codes(r))
 def test_condition_not_insertion(self):
  r=self.req('{{#if user_embed}}Exists{{/if}} {{personality}} {{#each msg}}{{.msg}}{{/each}} {{post}}');r['resources']['user_embed']=True;self.assertIn('missing-insertion',self.codes(r))
 def test_valid_conditional(self):
  r=self.req('{{#if user_embed}}{{user_embed}}{{/if}} {{personality}} {{#each msg}}{{.msg}}{{/each}} {{post}}');r['resources']['user_embed']=True;self.assertEqual(self.codes(r),set())
 def test_unmatched_close(self):self.assertIn('unmatched-close',self.codes(self.req('{{personality}}{{/if}}')))
 def test_mismatch(self):self.assertIn('mismatched-close',self.codes(self.req('{{#each msg}}{{.msg}}{{/if}}')))
 def test_unclosed(self):self.assertIn('unclosed-block',self.codes(self.req('{{#if memory}}{{memory}}')))
 def test_history_condition_only(self):self.assertIn('missing-insertion',self.codes(self.req('{{#each msg}}x{{/each}}{{personality}}{{post}}')))
 def test_unknown_construct(self):self.assertIn('manual-syntax-review',self.codes(self.req('{{#custom x}}{{/custom}} {{personality}}{{#each msg}}{{.msg}}{{/each}}{{post}}')))
 def test_random_roll_not_executed(self):
  r=self.req('{{personality}} {{random a, b}} {{roll 20}} {{#each msg}}{{.msg}}{{/each}}{{post}}');x=review_prompt(r);self.assertEqual(x['random_roll_review_count'],2);self.assertFalse(x['native_verified'])
 def test_invalid_inputs(self):
  r=self.req();r['resources']['user_embed']='yes';self.assertRaises(ValueError,review_prompt,r)
  r=self.req();r['resources']['unverified']=True;self.assertRaises(ValueError,review_prompt,r)
 def test_chat_coverage(self):
  r=self.req();r['resources']['chat_embed']=True;r['loaded_history']=100;r['expected_history']=150;self.assertIn('incomplete-loaded-history',self.codes(r))
 def test_unknown_resource_state(self):
  r=self.req();r['resources']['memory']=None;self.assertIn('resource-availability-unknown',self.codes(r))
 def test_cli(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'request.json';p.write_text(json.dumps(self.req()));a=subprocess.run([sys.executable,'tool.py','review-prompt',str(p)],capture_output=True,text=True);self.assertEqual(a.returncode,0,a.stdout+a.stderr);self.assertFalse(json.loads(a.stdout)['native_verified'])
