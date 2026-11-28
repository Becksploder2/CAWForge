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

if __name__ == "__main__":
    unittest.main()
