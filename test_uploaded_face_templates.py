"""Synthetic smoke tests for replacing gray template slots with user ZIP references."""
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from PIL import Image

from install_uploaded_face_templates import MAPPING, PREFIX, install


class UploadedFaceTemplateTests(unittest.TestCase):
    def make_archive(self, base):
        archive = Path(base) / "supplied.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for slot, (name, _label, _box) in MAPPING.items():
                img = Image.new("RGB", (820, 820), (71, 82, int(slot[1])*20))
                buffer = io.BytesIO()
                img.save(buffer, format="PNG")
                z.writestr(PREFIX + name, buffer.getvalue())
            z.writestr(PREFIX + "Female/pixnova-raw_6bb556f09a0b2a8fd6e711a8009c86d6.png",
                       b"should-not-be-installed")
        return archive

    def test_ten_bases_installed_and_extra_excluded(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            archive = self.make_archive(base)
            app = base / "CAWForge"
            install(archive, app)
            pngs = sorted((app / "assets" / "templates").glob("*/*.png"))
            self.assertEqual(len(pngs), 10)
            manifest = json.loads((app / "assets" / "templates" /
                                   "face_template_manifest.json").read_text())
            self.assertEqual(len(manifest["entries"]), 10)
            self.assertFalse(any("pixnova" in p.name for p in pngs))
            for slot in MAPPING:
                group = "Female" if slot[0] == "F" else "Male"
                image = app / "assets" / "templates" / group / (slot + ".png")
                anchors = image.with_suffix(".anchors.json")
                self.assertTrue(image.exists())
                box = json.loads(anchors.read_text())["face_rect"]
                self.assertEqual(len(box), 4)
                self.assertGreater(box[2], 0)
                self.assertLessEqual(box[0] + box[2], 1)
            self.assertTrue(archive.exists())

    def test_existing_gray_template_backed_up(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            app = base / "CAWForge"
            dest = app / "assets" / "templates" / "Female"
            dest.mkdir(parents=True)
            (dest / "F1.png").write_bytes(b"previous gray template")
            install(self.make_archive(base), app)
            backups = list((app / "assets" / "templates" / "backups").glob("*/Female/F1.png"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), b"previous gray template")

    def test_missing_zip_entry_does_not_modify_app(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            archive = base / "incomplete.zip"
            with zipfile.ZipFile(archive, "w") as z:
                image = Image.new("RGB", (820, 820), (90, 100, 110))
                buf = io.BytesIO()
                image.save(buf, format="PNG")
                z.writestr(PREFIX + "Female/Female Template 1.png", buf.getvalue())
            app = base / "CAWForge"
            with self.assertRaises(KeyError):
                install(archive, app)
            self.assertFalse((app / "assets").exists())


if __name__ == "__main__":
    unittest.main()
