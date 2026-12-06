import unittest
from JAICE_CORE.narrative_semantics import audit_formal_narrative
from JAICE_CORE.audit import _bot_audit


def repeated(a,b):
    return [x for x in audit_formal_narrative({'personality':a,'scenario':b}) if x['rule']=='NARRATIVE_REDUNDANCY']

class RedundancyEvidence(unittest.TestCase):
    def test_distinct_numeric_values(self):
        self.assertFalse(repeated('The gate opens at 7 AM.','The gate opens at 9 AM.'))
    def test_distinct_signed_values(self):
        self.assertFalse(repeated('The temperature is -5 degrees.','The temperature is +5 degrees.'))
    def test_distinct_quoted_terms(self):
        self.assertFalse(repeated('The guard uses the code "blue".','The guard uses the code "green".'))
    def test_distinct_punctuation(self):
        self.assertFalse(repeated('Let us eat, Alice.','Let us eat Alice.'))
    def test_distinct_unicode_words(self):
        self.assertFalse(repeated('Le mur est cote.','Le mur est côté.'))
    def test_literal_evidence(self):
        s='The guard uses the code "blue".'
        f=repeated(s,s)[0]
        self.assertEqual(f['evidence'],s)
        self.assertEqual(f['related_evidence']['text'],s)
        self.assertEqual(f['detection_method'],'literal_text_match')
    def test_whitespace_only(self):
        self.assertTrue(repeated('Alice  trusts Bob.','Alice trusts Bob.'))
    def test_same_line_repeat(self):
        f=repeated('Alice trusts Bob. Alice trusts Bob.','')
        self.assertEqual(len(f),1)
        self.assertNotEqual(f[0]['col'],f[0]['related_evidence']['col'])
    def test_fenced_examples_excluded(self):
        self.assertFalse(repeated('```text\nAlice trusts Bob.\n```','Alice trusts Bob.'))
    def test_shared_vocabulary_not_shared_passage(self):
        a='Alice trusts Bob and protects the library while Carol guards the garden. Bob dislikes Carol and respects Alice. Alice enters the garden.'
        b='Bob trusts Carol and protects the garden while Alice guards the library. Carol dislikes Alice and respects Bob. Bob enters the library.'
        self.assertFalse(any(f['rule']=='BOT_DUPLICATION' for f in _bot_audit({'name':'Library','personality':a,'scenario':b,'first_mes':'The gate opens.'})))
    def test_shared_long_paragraph(self):
        p='The library opens at dawn and closes after sunset. The archivist maintains a separate ledger of all borrowed manuscripts and protects the original records.'
        a='The archivist is calm.\n\n'+p
        b='A storm approaches.\n\n'+p+'\n\nA visitor waits outside. '*12
        self.assertTrue(any(f['rule']=='BOT_DUPLICATION' for f in _bot_audit({'name':'Library','personality':a,'scenario':b,'first_mes':'The gate opens.'})))
