import copy,json,subprocess,sys,unittest
from VFAICE_CORE.canon import audit_canon
from VFAICE_CORE.revision import fingerprint

def plan():
    p={'schema':'vflip_character_v1','schema_version':1,'avatar':{'name':'Fictional scribe','personality':'A court scribe.','greeting':'The court scribe opens the door.'}}
    s='The character is a court scribe.'
    return {'schema':'vfaice.canon/v1','sources':{'canon':{'text':s,'sha256':fingerprint(s)}},'resources':{'char':{'package':p,'sha256':fingerprint(p)}},'facts':[{'id':'profession','source':'canon','quote':s,'expected':'court scribe','targets':[{'resource':'char','path':['avatar','personality'],'mode':'require'},{'resource':'char','path':['avatar','greeting'],'mode':'avoid','phrase':'reigning monarch'}]}]}

def refresh(p):
    r=p['resources']['char'];r['sha256']=fingerprint(r['package'])
    return p

class Canon(unittest.TestCase):
    def test_literal_match(self):
        r=audit_canon(plan());self.assertEqual(r['status'],'reviewable');self.assertEqual([x['result'] for x in r['checks']],['mentioned','not_detected']);self.assertFalse(r['semantic_verified'])
    def test_missing_is_candidate(self):
        p=plan();p['resources']['char']['package']['avatar']['personality']='A royal clerk.';r=audit_canon(refresh(p));self.assertEqual(r['checks'][0]['result'],'not_mentioned');self.assertEqual(r['status'],'reviewable')
    def test_negation_not_certified(self):
        p=plan();p['resources']['char']['package']['avatar']['personality']='Not a court scribe.';r=audit_canon(refresh(p));self.assertEqual(r['checks'][0]['result'],'mentioned');self.assertFalse(r['semantic_verified'])
    def test_forbidden_candidate(self):
        p=plan();p['resources']['char']['package']['avatar']['greeting']='The reigning monarch opens the door.';self.assertEqual(audit_canon(refresh(p))['checks'][1]['result'],'conflict_candidate')
    def test_stale_resource(self):
        p=plan();p['resources']['char']['package']['avatar']['personality']='Changed';self.assertEqual(audit_canon(p)['status'],'blocked')
    def test_stale_source(self):
        p=plan();p['sources']['canon']['text']='Changed';self.assertEqual(audit_canon(p)['status'],'blocked')
    def test_quote_not_source(self):
        p=plan();p['facts'][0]['quote']='A court scribe lives elsewhere.';self.assertEqual(audit_canon(p)['status'],'blocked')
    def test_expected_not_quote(self):
        p=plan();p['facts'][0]['expected']='baron';self.assertEqual(audit_canon(p)['status'],'blocked')
    def test_unknown_path(self):
        p=plan();p['facts'][0]['targets'][0]['path']=['avatar','missing'];self.assertEqual(audit_canon(p)['checks'][0]['result'],'unknown_target')
    def test_array_index_and_unicode(self):
        p=plan();p['resources']['char']['package']['avatar']['alternativeGreetings']=['COURT SCRIBE'];p['facts'][0]['targets'][0]['path']=['avatar','alternativeGreetings',0];self.assertEqual(audit_canon(refresh(p))['checks'][0]['result'],'mentioned')
    def test_bool_index_invalid(self):
        p=plan();p['facts'][0]['targets'][0]['path']=['avatar',True];self.assertEqual(audit_canon(p)['status'],'blocked')
    def test_duplicate_fact(self):
        p=plan();p['facts'].append(copy.deepcopy(p['facts'][0]));self.assertEqual(audit_canon(p)['status'],'blocked')
    def test_duplicate_target(self):
        p=plan();p['facts'][0]['targets'].append(copy.deepcopy(p['facts'][0]['targets'][0]));self.assertEqual(audit_canon(p)['status'],'blocked')
    def test_foreign_payload(self):
        p=plan();p['resources']['char']['package']['schema']='foreign';self.assertEqual(audit_canon(refresh(p))['status'],'blocked')
    def test_no_mutation_or_source_leak(self):
        p=plan();q=copy.deepcopy(p);r=audit_canon(p);self.assertEqual(p,q);self.assertNotIn('court scribe',json.dumps(r));self.assertNotIn('reigning monarch',json.dumps(r))
    def test_invalid_empty(self):
        p=plan();p['facts']=[];self.assertEqual(audit_canon(p)['status'],'blocked')
    def test_nontext_target(self):
        p=plan();p['facts'][0]['targets'][0]['path']=['avatar'];self.assertEqual(audit_canon(p)['checks'][0]['result'],'unknown_target')
    def test_cli_template(self):
        r=subprocess.run([sys.executable,'vfaice.py','audit-canon','templates/requests/canon.json.example'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['status'],'reviewable')
