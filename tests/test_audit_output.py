"""Exercise the standalone audit without Matplotlib or project fonts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(os.environ.get("CLEANFIG_MODULE", ROOT / "skills" / "clean-research-figures" / "scripts")))
import audit_output as ao

try:
    import pymupdf as fitz
except ImportError:
    fitz = None


class AuditTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.pdf = Path(folder.name) / "trial.v1.pdf"
        self.svg = self.pdf.with_suffix(".svg")

    def test_optional_dependency_and_sidecars(self):
        self.pdf.touch()
        self.svg.write_text("<svg><path/></svg>", encoding="utf-8")
        with patch.dict(sys.modules, {"pymupdf": None}):
            report = ao.audit(self.pdf)
            self.assertEqual(report["status"], "unavailable")
            self.assertIn("pymupdf", report["reason"])
            self.assertFalse(report["markdown"])
            self.assertEqual(report["svg"], {"status": "review", "text_nodes": 0})
            self.svg.write_text("<svg>", encoding="utf-8")
            self.assertEqual(ao.audit(self.pdf)["svg"]["status"], "unavailable")
        for invalid in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                ao.audit(self.pdf, min_pt=invalid)

    @unittest.skipUnless(fitz, "optional PyMuPDF")
    def test_embedded_rotated_page_and_editable_svg(self):
        with fitz.open() as doc:
            page = doc.new_page(width=144, height=72)
            page.insert_font(fontname="sample", fontbuffer=fitz.Font("helv").buffer)
            page.insert_text((95, 36), "Test", fontname="sample", fontsize=7)
            page.set_rotation(90)
            doc.save(self.pdf)
        self.svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><text><tspan>Test</tspan>'
                            '</text><text> </text></svg>', encoding="utf-8")
        self.pdf.with_suffix(".md").write_text("Private caption", encoding="utf-8")
        result = ao.audit(self.pdf, min_pt=7)
        self.assertEqual(result["status"], "checked")
        self.assertTrue(result["markdown"])
        self.assertEqual(result["svg"]["text_nodes"], 1)
        self.assertNotIn("Private", json.dumps(result))
        page = result["pages"][0]
        self.assertTrue(page["fonts"][0]["embedded"])
        self.assertEqual(page["size_mm"], [25.4, 50.8])
        self.assertEqual(page["min_pt"], 7)
        self.assertEqual(page["issues"], {})

    @unittest.skipUnless(fitz, "optional PyMuPDF")
    def test_diagnostics_and_cli_do_not_change_pdf_or_record_labels(self):
        with fitz.open() as doc:
            page = doc.new_page(width=144, height=72)
            page.insert_text((20, 20), "Private", fontsize=6)
            page.insert_text((22, 21), "Private", fontsize=6)
            page.insert_text((-10, 40), "Clipped", fontsize=9)
            doc.new_page()
            doc.save(self.pdf)
        original = self.pdf.read_bytes()
        self.assertNotIn("below_min_pt", ao.audit(self.pdf)["pages"][0]["issues"])
        out = self.pdf.with_suffix(".json")
        cmd = [sys.executable, "-B", ao.__file__, self.pdf, "--min-pt", "7", "--json-out"]
        proc = subprocess.run([*cmd, out], capture_output=True, check=True)
        report = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(proc.stdout), report)
        self.assertNotIn("Private", str(report))
        self.assertEqual(report["status"], "review")
        first, second = report["pages"]
        self.assertFalse(first["fonts"][0]["embedded"])
        self.assertEqual(first["issues"]["below_min_pt"]["count"], 2)
        self.assertLess(first["issues"]["outside"]["examples_pt"][0][0], 0)
        self.assertEqual(first["issues"]["overlap"]["count"], 1)
        self.assertEqual(second["status"], "unavailable")
        self.assertIsNone(second["min_pt"])
        self.assertEqual(subprocess.run([*cmd, self.pdf], capture_output=True).returncode, 2)
        self.assertEqual(self.pdf.read_bytes(), original)

    @unittest.skipUnless(fitz, "optional PyMuPDF")
    def test_paths_only_do_not_count_as_checked(self):
        with fitz.open() as doc:
            page = doc.new_page()
            page.draw_rect(fitz.Rect(10, 10, 60, 30))
            doc.save(self.pdf)
        self.assertEqual(ao.audit(self.pdf)["status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
