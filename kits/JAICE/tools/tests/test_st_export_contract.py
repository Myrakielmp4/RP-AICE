import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
# SillyTavern release/public/scripts/world-info.js newWorldInfoEntryDefinition,
# reviewed 2026-12-02. UID and displayIndex are explicit for RP-AICE exports.
ST_FIELDS=set('uid key keysecondary comment content constant vectorized selective selectiveLogic addMemo order position disable ignoreBudget excludeRecursion preventRecursion matchPersonaDescription matchCharacterDescription matchCharacterPersonality matchCharacterDepthPrompt matchScenario matchCreatorNotes delayUntilRecursion probability useProbability depth outletName group groupOverride groupWeight scanDepth caseSensitive matchWholeWords useGroupScoring automationId role sticky cooldown delay triggers displayIndex'.split())
class StaticExportContract(unittest.TestCase):
 def test_template_complete_st(self):
  book=json.loads((ROOT/'templates/lorebooks/sillytavern-reference-historical.json').read_text())
  self.assertEqual(set(book),{'entries'})
  for key,entry in book['entries'].items():
   self.assertTrue(ST_FIELDS <= set(entry))
   self.assertEqual(key,str(entry['uid']))
   self.assertTrue(entry['disable']) # example remains disabled
 def test_editor_array_not_second_attached_resource(self):
  text=(ROOT/'templates/lorebooks/README.md').read_text()
  self.assertIn('Object.values',text)
  self.assertIn('Do not attach both',text)
if __name__=='__main__':unittest.main()
