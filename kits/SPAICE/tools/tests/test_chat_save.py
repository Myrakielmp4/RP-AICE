import unittest,copy
from test_game_save import P,S
from SPAICE_CORE.chat_save import pack,unpack,row,header
class ChatTests(unittest.TestCase):
 def test_roundtrip(self):
  text=pack(P,S,'slot1');self.assertEqual(unpack(P,text)['state'],S);self.assertIn('Évoli 🐾:',text)
 def test_parts(self):
  text='/load\n'+header(P,'slot1')+'\n'+'\n'.join(row(P,d,S[d],'slot1') for d in sorted(S));self.assertEqual(text,pack(P,S,'slot1'))
 def test_escaping(self):
  state=copy.deepcopy(S);state['party']['name']='|%\n\r\t-é';self.assertEqual(unpack(P,pack(P,state,'s'))['state'],state)
 def test_invalid(self):
  text=pack(P,S,'s');lines=text.split('\n')
  for bad in [text.replace('Évoli','Pika'),text+'\n', '\n'.join(lines[:-1]), '\n'.join(lines+[lines[-1]]),text.replace('|s\n','|t\n'), 'quoted '+text,'\n'.join(lines[:2]+lines[2:][::-1])]:
   with self.subTest(bad=bad),self.assertRaises(ValueError):unpack(P,bad)
 def test_profile(self):
  other=copy.deepcopy(P);other['ruleset']='r2'
  with self.assertRaises(ValueError):unpack(other,pack(P,S,'s'))
 def test_empty(self):
  state=copy.deepcopy(S);state['party']['name']='';self.assertEqual(unpack(P,pack(P,state,'s'))['state'],state)
