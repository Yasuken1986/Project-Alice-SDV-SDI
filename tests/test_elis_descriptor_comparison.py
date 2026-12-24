"""Focused tests for descriptive comparison of saved M3 observations."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from alice_sdv_sdi.elis_descriptor_comparison import _matrix, compare_descriptors
from alice_sdv_sdi.elis_mata_import import import_elis
from test_elis_mata_import import INPUTS


class DescriptorComparisonTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = import_elis(*INPUTS)

    def compare(self, saved):
        with patch("alice_sdv_sdi.elis_descriptor_comparison._json",
                   return_value=(saved, {"path": "fixture.json", "sha256": "f" * 64})):
            return compare_descriptors(Path("fixture.json"))

    def test_published_sources_and_no_audio_execution_or_selection(self):
        with (patch.object(Path, "open", side_effect=AssertionError("file open")),
              patch("mata.streaming.read_audio", side_effect=AssertionError("audio")),
              patch("mata.observers.analyze", side_effect=AssertionError("M3")),
              patch("mata.correspondence.verify_correspondence", side_effect=AssertionError("M2")),
              patch("mata.comparisons.compare", side_effect=AssertionError("M4")),
              patch("alice_sdv_sdi.compatibility_gate.evaluate", side_effect=AssertionError("S06"))):
            report = self.compare(self.saved)
        self.assertFalse(report["execution_authorized"] or report["generation_authorized"] or report["audio_written"])
        for branch, sid, role in (("SDV", "rr_b", "instrumental"), ("SDI", "k_e", "vocals")):
            row = report["branches"][branch]
            self.assertEqual(row["reference"]["source_id"], sid)
            self.assertEqual(row["decision"], "ABSTAIN")
            self.assertFalse({"ranking", "selected", "winner"} & row.keys())
            self.assertEqual(row["auxiliaries"]["mt_81"]["status"], "NOT_AVAILABLE")
            for key in ("mt_171", "mt_4", "mt_163", "mt_189"):
                aux = row["auxiliaries"][key]
                self.assertEqual(aux["role"], role)
                self.assertEqual(aux["provenance"]["status"], "PARTIAL")
                self.assertEqual(aux["counts"], {"DESCRIPTIVE_ONLY": 15, "NOT_COMPARABLE": 2})
                for item in aux["matrix"]:
                    if item["status"] == "DESCRIPTIVE_ONLY":
                        reference = self.saved["sources"][sid]["analysis"]["observations"]
                        candidate = self.saved["sources"][aux["source_id"]]["analysis"]["observations"]
                        a = reference[item["reference"]["observation_index"]]["value"]
                        b = candidate[item["auxiliary"]["observation_index"]]["value"]
                        self.assertEqual((item["reference_value"], item["auxiliary_value"],
                                          item["auxiliary_minus_reference"]), (a, b, b - a))
                    else:
                        self.assertIn("vector comparison omitted", item["reason"])
                        self.assertNotIn("frequencies_hz", item["reference"]["grid"])
                        self.assertNotIn("auxiliary_minus_reference", item)

    def test_each_measurement_field_must_match(self):
        from alice_sdv_sdi.elis_descriptor_comparison import _key

        a = {"method": "rms", "version": "1", "unit": "amplitude", "channel": "L",
             "region": {"name": "song", "start": 0, "end": 8}, "grid": None, "band": None,
             "state": "OK", "value": 0.25}
        for field, value in (("method", "sample_peak"), ("version", "2"), ("unit", "dBFS"),
                             ("channel", "R"), ("region", dict(a["region"], end=7)),
                             ("grid", {"config": {"window": "sine"}}),
                             ("band", {"name": "other"})):
            with self.subTest(field=field):
                b = dict(a, **{field: value})
                left = {(a["method"], a["channel"]): {_key(a): (0, a)}}
                right = {(b["method"], b["channel"]): {_key(b): (0, b)}}
                rows = _matrix(left, right)
                self.assertTrue(rows)
                self.assertTrue(all(row["status"] == "NOT_COMPARABLE" and row["reason"]
                                    for row in rows))

    def test_missing_sdv_reference_does_not_affect_sdi(self):
        expected = self.compare(self.saved)["branches"]["SDI"]
        data = deepcopy(self.saved)
        data["sources"]["rr_b"].update(analysis=None, read=None)
        branches = self.compare(data)["branches"]
        self.assertEqual(branches["SDI"], expected)
        self.assertEqual(branches["SDV"]["auxiliaries"]["mt_171"]["status"], "NOT_COMPARABLE")

    def test_crossed_reference_or_candidate_is_rejected(self):
        for changed in ("reference", "candidate"):
            data = deepcopy(self.saved)
            if changed == "reference":
                data["branches"]["SDV"]["reference_id"] = "k_e"
            else:
                data["sources"]["bs-roformer-124:instrumental"]["context"]["branch"] = "SDI"
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.compare(data)
