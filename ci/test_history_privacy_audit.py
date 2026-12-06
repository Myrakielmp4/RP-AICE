import io
import unittest
import zipfile
from collections import Counter
from history_privacy_audit import inspect


def packed(name, data):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, data)
    return buffer.getvalue()


class HistoryPrivacyTests(unittest.TestCase):
    def examine(self, content):
        counts, unique = Counter(), {}
        inspect(content, counts, unique)
        return counts, unique

    def test_detects_drive_link_inside_compressed_archive(self):
        url = b"https://" + b"drive.google.com/drive/folders/" + b"syntheticFolder123"
        counts, unique = self.examine(packed("guide.md", url))
        self.assertEqual(counts["drive_resource_matches"], 1)
        self.assertEqual(counts["archive_members"], 1)
        self.assertEqual(len(unique["drive_resource"]), 1)
        self.assertNotIn(url, unique["drive_resource"])

    def test_nested_archive(self):
        key = b"gh" + b"p_" + b"A" * 36
        counts, _ = self.examine(packed("inner.zip", packed("fixture.txt", key)))
        self.assertEqual(counts["zip_containers"], 2)
        self.assertEqual(counts["github_token_shape_matches"], 1)

    def test_export_path_is_candidate_not_content_claim(self):
        counts, _ = self.examine(packed("exports/example.txt", b"synthetic"))
        self.assertEqual(counts["archive_export_path_candidates"], 1)

    def test_malformed_archive_reports_gap(self):
        counts, _ = self.examine(b"PK\x03\x04invalid")
        self.assertEqual(counts["unexamined"], 1)

    def test_empty_benign_text(self):
        counts, unique = self.examine(b"Generic platform manual.")
        self.assertEqual(counts["items_examined"], 1)
        self.assertEqual(unique, {})
