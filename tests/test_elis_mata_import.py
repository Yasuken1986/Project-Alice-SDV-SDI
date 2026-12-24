"""Use published metadata only; media opens and analyzer calls must never occur."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from alice_sdv_sdi.elis_mata_import import import_elis

DATA = Path(__file__).resolve().parents[1]
ELIS = DATA / "evidencia" / "elis"
INPUTS = (
    DATA / "docs/validacion/elis-prueba-b/dossier-integrado.json",
    ELIS / "elis-prueba-b-revision-tecnica.json", ELIS / "inventario_tecnico_elis.json",
    ELIS / "MATA_caracterizacion_Elis.json", ELIS / "MATA_RESUMEN_Elis.json",
    ELIS / "MATA_tramos_Elis.csv",
)


class ElisImportTest(TestCase):
    def test_published_full_report_without_audio(self):
        read = Path.read_bytes

        def documents_only(path):
            self.assertIn(path, INPUTS)
            return read(path)

        with (patch.object(Path, "read_bytes", documents_only),
              patch("mata.observers.analyze", side_effect=AssertionError("analysis attempted")),
              patch("mata.streaming.read_audio", side_effect=AssertionError("read attempted")),
              patch("mata.correspondence.verify_correspondence", side_effect=AssertionError("M2 attempted")),
              patch("mata.comparisons.compare", side_effect=AssertionError("M4 attempted"))):
            result = import_elis(*INPUTS)
        self.assertEqual(result["origin"], "declared_real")
        self.assertEqual(result["diagnosis"], "incomplete")
        self.assertEqual(len(result["sources"]), 15)
        self.assertTrue(all(len(s["analysis"]["observations"]) == 17 for s in result["sources"].values()))
        historical = result["historical_mix_profile"]
        self.assertEqual(len(historical["characterization"]["windows"]), 259)
        self.assertEqual(historical["csv_matched_windows"], 259)
        self.assertEqual(historical["characterization"]["fft_size"], 65536)
        self.assertEqual({o["grid"]["config"]["window"]
                          for o in result["sources"]["mix"]["analysis"]["observations"] if o["grid"]}, {"sine"})
        self.assertEqual(result["evidence_domains"]["synthetic"], "NOT_IMPORTED")
        self.assertEqual(result["s06"], "NOT_ACCREDITED")
        self.assertFalse(result["generation_authorized"] or result["execution_authorized"] or result["audio_written"])
        self.assertTrue(all(v is None for v in result["comparisons"].values()))
        for name, ref, role in (("SDV", "rr_b", "instrumental"), ("SDI", "k_e", "vocals")):
            branch = result["branches"][name]
            self.assertEqual((branch["decision"], branch["reference_id"]), ("ABSTAIN", ref))
            self.assertEqual(len(branch["candidates"]), 4)
            self.assertTrue(all(k.endswith(":" + role) and v["M4"] == "ABSTAINED"
                                for k, v in branch["candidates"].items()))

    def altered(self, directory, index, change):
        doc = json.loads(INPUTS[index].read_bytes())
        change(doc)
        path = Path(directory) / f"altered-{index}.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        return (*INPUTS[:index], path, *INPUTS[index + 1:])

    def test_missing_reference_preserves_other_branch_and_does_not_infer(self):
        original = import_elis(*INPUTS)
        with TemporaryDirectory() as directory:
            result = import_elis(*self.altered(directory, 0, lambda d:
                d["base"]["SDV"]["stems"]["B"].update(saved_mata=None)))
        self.assertIsNone(result["sources"]["rr_b"]["analysis"])
        self.assertIsNone(result["sources"]["rr_b"]["read"])
        self.assertIsNone(result["branches"]["SDV"]["reference_levels"])
        self.assertEqual(result["branches"]["SDI"], original["branches"]["SDI"])

    def test_reject_inconsistent_records(self):
        changes = (
            (2, lambda d: d["archivos"][1].update(sha256=d["archivos"][0]["sha256"]), "ambiguous"),
            (0, lambda d: d["mix"]["m1"].update(sha256="a"*64), "hash"),
            (0, lambda d: d["base"]["SDV"]["stems"]["B"].update(source_id="k_e"), "identity"),
            (0, lambda d: d["mix"]["m1"]["info"].update(channels=1), "geometry"),
            (0, lambda d: d["mix"]["observations"][0].update(value=float("inf")), "invalid JSON number"),
            (0, lambda d: d["mix"]["observations"][0].update(measured_frames=3), "coverage"),
            (0, lambda d: d["mix"].update(path="/outside/track.wav"), "outside"),
            (0, lambda d: d["mix"].update(path="../track.wav"), "outside"),
            (1, lambda d: d["mix"].update(sha256="a"*64), "review Mix"),
            (3, lambda d: d["windows"][0].update(spectral_flux=5), "window identity"),
        )
        with TemporaryDirectory() as directory:
            for index, change, message in changes:
                with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                    import_elis(*self.altered(directory, index, change))

    def test_reject_memory_fixture_even_with_matching_inventory(self):
        with TemporaryDirectory() as directory:
            args = self.altered(directory, 0, lambda d: d["mix"]["m1"]["info"].update(container="MEMORY"))
            inventory = self.altered(directory, 2, lambda d: d["archivos"][0].update(formato="MEMORY"))[2]
            with self.assertRaisesRegex(ValueError, "real-file"):
                import_elis(*args[:2], inventory, *args[3:])
