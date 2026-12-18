"""Tests unitaires sur données artificielles, sans installation du jeu."""
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import contexte_botwave
import inventaire_loadout
import loadout_local
import verifier_botwave


class DiagnosticsTests(unittest.TestCase):
    def test_exact_ascii_match(self):
        result = verifier_botwave.inspect_entry(b"fissure_botwave\x00")
        self.assertIn("fissure_botwave", result["noms_exacts"])

    def test_exact_utf16_match(self):
        result = verifier_botwave.inspect_entry("fissure_botwave".encode("utf-16le"))
        self.assertIn("fissure_botwave", result["noms_exacts"])

    def test_unrelated_data(self):
        self.assertIsNone(verifier_botwave.inspect_entry(b"ordinary texture"))

    def test_context_metadata(self):
        _, markers, names = contexte_botwave.analyse(b"level_fissure_botwave_leveldataset")
        self.assertIn("fissure", names)
        self.assertIn("niveau / géométrie", markers)

    def test_archive_inventory(self):
        payload = b"DDS |\0\0\0"
        label = b"synthetic.dds"
        offset = 4 + len(payload)
        data = (struct.pack("<I", offset) + payload
                + struct.pack("<QI", 5832969526958728389, 1)
                + struct.pack("<4I", 1, 4, len(payload), 0)
                + label + b"\0" * 13)
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "synthetic.arc"
            archive.write_bytes(data)
            result = inventaire_loadout.inspect_archive(archive, [(1, 4, len(payload))])
        self.assertEqual(result["lecture_table"], "OK")
        self.assertEqual(result["hors_limites"], 0)
        self.assertEqual(result["signatures"], {"DDS": 1})

    def test_api_metadata_validation(self):
        responses = [{"ServiceInfo": {"ServiceName": "UberNet"}},
                     {"Data": {"CurrentBuild": 485174}}]
        with patch.object(loadout_local, "read_endpoint", side_effect=responses):
            self.assertEqual(loadout_local.verify_api(), "485174")

    def test_empty_api_response_rejected(self):
        with patch.object(loadout_local, "read_endpoint", return_value={}):
            with self.assertRaises(RuntimeError):
                loadout_local.verify_api()


if __name__ == "__main__":
    unittest.main()
