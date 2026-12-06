import unittest, json
from pathlib import Path
from copy import deepcopy
from SPAICE_CORE.builder import build
from SPAICE_CORE.native import audit, strict_load
from SPAICE_CORE.maintenance import repair_backup, digest
from SPAICE_CORE.corpus import plan_candidate

class NativeTemperature(unittest.TestCase):
    def request(self):
        q=json.loads((Path(__file__).resolve().parents[2]/'templates/builder/companion.request.json').read_text())
        q['reviewed']=True
        q['metadata'].pop('temperature_offset_percentage',None)
        q['draft'].pop('temperature_offset_percentage',None)
        return q
    def test_default_zero(self):
        r=build(self.request()); self.assertTrue(r['ready']); self.assertEqual(r['payload']['temperature_offset_percentage'],0)
    def test_explicit_numeric_setting(self):
        q=self.request(); q['metadata']['temperature_offset_percentage']=-5.5
        self.assertEqual(build(q)['payload']['temperature_offset_percentage'],-5.5)
    def test_draft_setting_preserved(self):
        q=self.request(); q['draft']['temperature_offset_percentage']=5
        self.assertEqual(build(q)['payload']['temperature_offset_percentage'],5)
    def test_invalid_values_block(self):
        for v in (True,None,'0',{},float('nan'),float('inf'),10**500):
            with self.subTest(value=v):
                q=self.request();q['metadata']['temperature_offset_percentage']=v
                self.assertFalse(build(q)['ready'])
    def test_missing_required_field_blocks(self):
        p=build(self.request())['payload'];p.pop('temperature_offset_percentage',None)
        self.assertFalse(audit(p)['structure_ok'])
        self.assertTrue(any(f['location']=='temperature_offset_percentage' for f in audit(p)['findings']))
    def test_audit_rejects_boolean(self):
        p=build(self.request())['payload'];p['temperature_offset_percentage']=False
        self.assertFalse(audit(p)['structure_ok'])
    def test_reviewed_repair_missing_only(self):
        p=build(self.request())['payload'];p.pop('temperature_offset_percentage',None)
        r=repair_backup({'source':p,'source_sha256':digest(p),'reviewed':True,'edits':[{'path':['temperature_offset_percentage'],'missing':True,'new':0}]})
        self.assertTrue(r['ready'],r['errors']); self.assertNotIn('temperature_offset_percentage',p)
    def test_policy_explicit_missing_only(self):
        p=build(self.request())['payload'];p.pop('temperature_offset_percentage',None)
        self.assertEqual(plan_candidate(p,{'temperature_offset_percentage':0})['edits'],[{'path':['temperature_offset_percentage'],'missing':True,'new':0}])
        p['temperature_offset_percentage']=5
        self.assertEqual(plan_candidate(p,{'temperature_offset_percentage':0})['edits'],[])
