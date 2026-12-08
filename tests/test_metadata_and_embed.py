#!/usr/bin/env python3
"""Verify v1.1.0 Zenodo metadata, Croissant SHA-256 checksums, JSON-LD, and standalone embed widget."""

import hashlib
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestMetadataAndEmbed(unittest.TestCase):
    def test_zenodo_json_valid(self):
        z = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
        self.assertEqual(z["upload_type"], "dataset")
        self.assertEqual(z["license"], "MIT")
        self.assertEqual(z["version"], "1.2.0")
        self.assertTrue(len(z["related_identifiers"]) >= 3)

    def test_croissant_sha256_integrity(self):
        c = json.loads((ROOT / "metadata" / "croissant_metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(c["dct:conformsTo"], "http://mlcommons.org/croissant/1.0")
        self.assertEqual(len(c["distribution"]), 5)
        for item in c["distribution"]:
            fp = ROOT / item["@id"]
            self.assertTrue(fp.exists(), f"Missing {fp}")
            actual = hashlib.sha256(fp.read_bytes()).hexdigest()
            self.assertEqual(actual, item["sha256"], f"SHA256 mismatch on {item['@id']}")

    def test_dataset_jsonld_valid(self):
        s = json.loads((ROOT / "embed" / "dataset_schema_oxxring_size_guide.jsonld").read_text(encoding="utf-8"))
        self.assertEqual(s["@type"], "Dataset")
        self.assertTrue(s["isAccessibleForFree"])
        self.assertEqual(s["url"], "https://oxxring.com/pages/size-guide")

    def test_embed_widget_standalone_structure(self):
        html = (ROOT / "embed" / "oxxring-size-converter-widget.html").read_text(encoding="utf-8")
        self.assertIn("https://oxxring.com/pages/size-guide", html)
        self.assertIn('rel="noopener"', html)
        self.assertIn('["001",0.74,1.02]', html)
        self.assertIn('["932",', html)
        self.assertIn("AS568", html)

    def test_citation_cff_version(self):
        cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn('version: "1.2.0"', cff)


if __name__ == "__main__":
    unittest.main()
