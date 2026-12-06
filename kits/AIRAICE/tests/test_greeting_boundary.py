import unittest
from native import create

class GreetingBoundary(unittest.TestCase):
    def test_ten_alternates_allowed(self):
        self.assertEqual(len(create({'name':'Mara','description':'Archivist','first_mes':'First.','alternate_greetings':[str(i) for i in range(10)]})['data']['alternate_greetings']),10)
    def test_eleven_alternates_refused(self):
        with self.assertRaisesRegex(ValueError,'10 alternate'):
            create({'name':'Mara','description':'Archivist','first_mes':'First.','alternate_greetings':[str(i) for i in range(11)]})
