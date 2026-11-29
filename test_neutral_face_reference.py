"""Unit tests: source neutralizer preserves geometry and fine detail."""
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from neutral_face_reference import prepare_reference

class NeutralReferenceTests(unittest.TestCase):
    def test_preserves_dimensions_and_small_features(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "face.png"
            image = Image.new("RGB", (640, 800), (120, 105, 90))
            image.putpixel((320, 400), (255, 0, 0))
            image.save(source)
            report = prepare_reference(source, root / "processed.png")
            with Image.open(root / "processed.png") as result:
                self.assertEqual(result.size, (640, 800))
                self.assertEqual(result.format, "PNG")
                self.assertNotEqual(result.getpixel((320, 400)), result.getpixel((320, 401)))
            self.assertEqual(report["size"], [640, 800])

    def test_rejects_too_small_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "small.png"
            Image.new("RGB", (320, 320)).save(source)
            with self.assertRaisesRegex(ValueError, "too small"):
                prepare_reference(source, root / "output.png")

    def test_invalid_strength(self):
        with self.assertRaises(ValueError):
            prepare_reference("missing.png", "out.png", strength=2)


    def test_source_aliases_are_rejected_without_modification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "face.png"
            Image.new("RGB", (640, 640)).save(source)
            before = source.read_bytes()
            alias = root / "hardlink.png"
            alias.hardlink_to(source)
            for destination in (source, alias):
                with self.subTest(destination=destination):
                    with self.assertRaisesRegex(ValueError, "distinct"):
                        prepare_reference(source, destination)
                    self.assertEqual(source.read_bytes(), before)

    def test_symbolic_link_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "face.png"
            Image.new("RGB", (640, 640)).save(source)
            before = source.read_bytes()
            alias = root / "symlink.png"
            try:
                alias.symlink_to(source)
            except (OSError, NotImplementedError):
                self.skipTest("Symbolic links unavailable")
            with self.assertRaisesRegex(ValueError, "distinct"):
                prepare_reference(source, alias)
            self.assertEqual(source.read_bytes(), before)

    def test_report_collision_is_rejected_before_output(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "face.png"
            output = root / "processed.png"
            Image.new("RGB", (640, 640)).save(source)
            before = source.read_bytes()
            script = Path(__file__).with_name("neutral_face_reference.py")
            for report in (source, output):
                with self.subTest(report=report):
                    result = subprocess.run(
                        [sys.executable, str(script), str(source), str(output),
                         "--report", str(report)], capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("distinct", result.stderr)
                    self.assertFalse(output.exists())
                    self.assertEqual(source.read_bytes(), before)

if __name__ == "__main__":
    unittest.main()
