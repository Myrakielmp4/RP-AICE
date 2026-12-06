import json
import unittest
from JAICE_CORE.audit import analyze_text
from JAICE_CORE.js import audit_js


def js_rules(text):
    return [f['rule'] for f in audit_js(text)['findings']]


def lore_rules(entries):
    return [f['rule'] for f in analyze_text('world.lorebook.json', json.dumps({'entries': entries}))['findings']]


class ScriptContextReview(unittest.TestCase):
    def test_compound_readonly_writes(self):
        for op in ('&=', '|=', '^=', '<<=', '>>=', '>>>=', '**='):
            with self.subTest(op=op):
                self.assertIn('JS_READONLY', js_rules(f'context.chat.message_count {op} 1;\n'))

    def test_prefix_readonly_write(self):
        self.assertIn('JS_READONLY', js_rules('++context.chat.message_count;\n'))

    def test_optional_computed_delete(self):
        self.assertIn('JS_READONLY', js_rules('delete context.chat?.["last_message"];\n'))

    def test_delete_reports_once(self):
        self.assertEqual(js_rules('delete context.chat.last_message;\n').count('JS_READONLY'), 1)

    def test_alias_mutating_method(self):
        self.assertIn('JS_INDIRECT_WRITE', js_rules('const c = context.chat; c.messages.push(1);\n'))

    def test_object_keys_not_import_or_export(self):
        self.assertNotIn('JS_EXTERNAL', js_rules('const data = {import: 1, export: 2};\n'))

    def test_writable_scenario_and_read_only_access(self):
        r=js_rules('const c = context.character; c.scenario += "x"; const n = context.chat?.["message_count"];\n')
        self.assertIn('JS_CONTEXT_GROWTH',r)
        self.assertNotIn('JS_READONLY',r)
        self.assertNotIn('JS_DYNAMIC_CONTEXT_WRITE',r)


class LoreReview(unittest.TestCase):
    def test_missing_and_blank_content(self):
        r=lore_rules([{'uid':1,'key':['castle']},{'uid':2,'key':['forest'],'content':'  '}])
        self.assertEqual(r.count('LOREBOOK_EMPTY_CONTENT'),2)

    def test_disabled_placeholder_not_empty_warning(self):
        self.assertNotIn('LOREBOOK_EMPTY_CONTENT', lore_rules([{'uid':1,'disable':True,'content':'','key':[]}]))

    def test_empty_and_repeated_triggers(self):
        r=lore_rules([{'uid':1,'key':['castle',' ', 'castle'],'content':'Lore'}])
        self.assertIn('LOREBOOK_BLANK_TRIGGER',r)
        self.assertIn('LOREBOOK_DUPLICATE_TRIGGER',r)

    def test_invalid_flags_and_uid(self):
        r=lore_rules([{'uid':False,'constant':'false','disable':0,'content':'Lore'}])
        self.assertIn('LOREBOOK_UID_TYPE',r)
        self.assertEqual(r.count('LOREBOOK_FLAG_TYPE'),2)

    def test_identical_active_content(self):
        r=lore_rules([{'uid':1,'key':['castle'],'content':'A castle stands on the hill.'},{'uid':2,'key':['fortress'],'content':'A castle stands on the hill.'}])
        self.assertIn('LOREBOOK_DUPLICATE_CONTENT',r)

    def test_duplicate_disabled_content_not_flagged(self):
        r=lore_rules([{'uid':1,'key':['castle'],'content':'A castle stands on the hill.'},{'uid':2,'disable':True,'key':['fortress'],'content':'A castle stands on the hill.'}])
        self.assertNotIn('LOREBOOK_DUPLICATE_CONTENT',r)

    def test_constant_without_keywords(self):
        r=lore_rules([{'uid':1,'constant':True,'key':[],'content':'Lore'}])
        self.assertNotIn('LOREBOOK_NO_PRIMARY_TRIGGER',r)

    def test_conditional_without_keywords(self):
        r=lore_rules([{'uid':1,'constant':False,'key':[],'content':'Lore'}])
        self.assertIn('LOREBOOK_NO_PRIMARY_TRIGGER',r)

    def test_arbitrary_entries_not_lore(self):
        r=analyze_text('inventory.json',json.dumps({'entries':[{'uid':1,'quantity':3}]}))
        self.assertFalse(any(f['rule'].startswith('LOREBOOK_') for f in r['findings']))

    def test_lorebook_classification(self):
        result=analyze_text('world.json',json.dumps({'entries':[{'uid':1,'key':['x'],'content':5}]}))
        f=next(f for f in result['findings'] if f['rule']=='LOREBOOK_CONTENT_TYPE')
        self.assertEqual(f['category'],'lorebook')
        self.assertEqual(f['source_field'],'entries[0].content')

if __name__=='__main__': unittest.main()
