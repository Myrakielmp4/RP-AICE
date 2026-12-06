import unittest, tempfile
from pathlib import Path
from SPAICE_CORE.avatar_review import inspect_avatar
try:
    from PIL import Image
except ImportError:
    Image=None

class AvatarReviewTests(unittest.TestCase):
    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertRaises(ValueError,inspect_avatar,Path(d),{'file':'missing.webp'})
    def test_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertRaises(ValueError,inspect_avatar,Path(d),{'file':'../other.webp'})
    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'link.webp').symlink_to(p/'missing.webp')
            self.assertRaises(ValueError,inspect_avatar,p,{'file':'link.webp'})
    def test_invalid_image(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'bad.webp').write_bytes(b'not an image')
            self.assertFalse(inspect_avatar(p,{'file':'bad.webp'})['valid'])
    @unittest.skipUnless(Image,'optional Pillow dependency not installed')
    def test_webp_dimensions_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);Image.new('RGB',(120,160),'navy').save(p/'a.webp')
            r=inspect_avatar(p,{'file':'a.webp','preferred_width':120,'preferred_ratio':[3,4]})
            self.assertTrue(r['valid']);self.assertEqual(r['format'],'WEBP');self.assertEqual(r['width'],120);self.assertEqual(r['warnings'],[]);self.assertFalse(r['visually_verified'])
    @unittest.skipUnless(Image,'optional Pillow dependency not installed')
    def test_wrong_extension_and_preference_warning(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);Image.new('RGB',(100,100)).save(p/'a.webp',format='PNG')
            r=inspect_avatar(p,{'file':'a.webp','preferred_width':120,'preferred_ratio':[3,4]})
            self.assertTrue(r['valid']);self.assertEqual(set(r['warnings']),{'EXTENSION_MISMATCH','PREFERRED_WIDTH','PREFERRED_RATIO','PREFERRED_WEBP'})
    @unittest.skipUnless(Image,'optional Pillow dependency not installed')
    def test_truncated_png(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);Image.new('RGB',(120,160)).save(p/'a.png');f=p/'a.png';f.write_bytes(f.read_bytes()[:40]);self.assertFalse(inspect_avatar(p,{'file':'a.png'})['valid'])
    def test_invalid_preferences(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'a.webp').write_bytes(b'not an image');self.assertRaises(ValueError,inspect_avatar,p,{'file':'a.webp','preferred_ratio':[0,4]})
