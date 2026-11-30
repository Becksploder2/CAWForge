"""Offline face-template compositor regression tests (synthetic images)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
from face_template_scan import composite, parse_anchors, generate


class FaceTemplateScanTests(unittest.TestCase):
    def test_source_maps_to_selected_target_not_image_center(self):
        source = np.full((600, 800, 3), 20, np.uint8)
        source[100:300, 50:250] = (220, 90, 60)
        template = np.full((820, 820, 3), 70, np.uint8)
        actual = composite(source, template, (50, 100, 200, 200),
                           (360, 250, 240, 260))
        self.assertTrue(np.all(actual[0, 0] == 70))
        self.assertTrue(actual[375, 480, 0] > 160)

    def test_template_sidecar_rect_is_used(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "F10.anchors.json"
            path.write_text(json.dumps({"face_rect": [0.2, 0.1, 0.5, 0.7]}))
            self.assertEqual(parse_anchors(path, (820,820,3)), (164,82,410,574))

    def test_sidecar_rejects_unbounded_coordinates(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text('{"face_rect":[0.9,0.1,0.5,0.6]}')
            with self.assertRaises(ValueError):
                parse_anchors(path, (820,820,3))

    def test_no_detected_face_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            src,tmpl,out = (folder / name for name in ("source.png","F10.png","output.png"))
            Image.new("RGB",(1000,1000),(125,125,125)).save(src)
            Image.new("RGB",(820,820),(120,120,120)).save(tmpl)
            with self.assertRaisesRegex(ValueError,"No face detected"):
                generate(src,tmpl,out)
            self.assertFalse(out.exists())

    def test_end_to_end_with_detected_source_and_template_faces(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            src, tmpl, out = folder/"source.png", folder/"F10.png", folder/"output.png"
            photo = np.full((700, 900, 3), 28, dtype=np.uint8)
            photo[60:360, 70:370] = [200, 105, 85]
            Image.fromarray(photo).save(src)
            Image.new("RGB", (820,820), (95, 95, 95)).save(tmpl)
            with patch("face_template_scan.detect_face",
                       side_effect=[(70,60,300,300),(230,180,350,400)]):
                result = generate(src,tmpl,out)
            self.assertEqual(result["size"], [820,820])
            with Image.open(out) as image:
                self.assertEqual(image.size, (820,820))
                self.assertEqual(image.getpixel((0,0)), (95,95,95))
                self.assertGreater(image.getpixel((405,380))[0], 125)

    def test_refuses_overwrite_source(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            src,tmpl = folder/"reference.png",folder/"F10.png"
            Image.new("RGB",(1000,1000),(125,125,125)).save(src)
            Image.new("RGB",(820,820),(120,120,120)).save(tmpl)
            with self.assertRaisesRegex(ValueError,"overwrite"):
                generate(src,tmpl,src)


if __name__ == "__main__":
    unittest.main()
