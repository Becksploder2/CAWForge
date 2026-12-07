"""Offline face-template compositor regression tests (synthetic images)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
from face_template_scan import composite, parse_anchors, generate, emit_progress, match_template_skin, select_best_skin_base


class FaceTemplateScanTests(unittest.TestCase):
    def test_source_maps_to_selected_target_not_image_center(self):
        source = np.full((600, 800, 3), 20, np.uint8)
        source[100:300, 50:250] = (220, 90, 60)
        template = np.full((820, 820, 3), 70, np.uint8)
        actual = composite(source, template, (50, 100, 200, 200),
                           (360, 250, 240, 260))
        self.assertTrue(np.all(actual[0, 0] == 70))
        self.assertTrue(actual[375, 480, 0] > 160)

    def test_auto_skin_base_prefers_closest_cheek_tone(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            female = root/"Female"
            female.mkdir()
            photo = np.full((650,650,3),(185,121,95),dtype=np.uint8)
            for idx,rgb in enumerate([(185,121,95),(55,40,35),(235,180,135),
                                      (90,65,45),(170,90,65)],start=1):
                dest=female/f"F{idx}.png"
                Image.new("RGB",(820,820),rgb).save(dest)
                dest.with_suffix(".anchors.json").write_text(json.dumps({
                    "face_rect":[.2,.2,.6,.6]
                }))
            best,details=select_best_skin_base(photo,(100,80,440,440),root,"F")
            self.assertEqual(best.name,"F1.png")
            self.assertEqual(details["candidate_count"],5)
            self.assertFalse(details["low_confidence"])

    def test_auto_base_requires_valid_library(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError,"No usable"):
                select_best_skin_base(np.full((300,300,3),120,np.uint8),
                                      (30,30,240,240),folder,"F")

    def test_under_skin_matches_reference_cheeks_not_flat_paint(self):
        source = np.full((400,400,3), (186, 118, 91), np.uint8)
        template = np.full((400,400,3), (115, 90, 78), np.uint8)
        # Dark makeup is chromatically distinct from template cheek and
        # must not be completely re-painted as plain skin.
        template[100:122, 80:320] = (12, 10, 28)
        template[300:320, 140:260] = (70, 20, 45)
        template[0:30, :] = (115, 92, 79)
        match = match_template_skin(source, template, (30,30,330,330), (30,30,330,330))
        reference_color = source[220,200].astype(np.float32)
        before_distance = np.linalg.norm(template[220,200].astype(np.float32)-reference_color)
        after_distance = np.linalg.norm(match[220,200].astype(np.float32)-reference_color)
        self.assertLess(after_distance, before_distance)
        self.assertLess(np.linalg.norm(match[110,150].astype(float)-template[110,150].astype(float)), 14)
        # Two nearby skin tones should retain their texture difference.
        self.assertGreater(np.linalg.norm(match[5,20].astype(float)-match[40,20].astype(float)), 0)

    def test_underskin_large_tone_difference_matches_reference_across_uv(self):
        # Regression for a pale reference on a much darker skin base:
        # the old fixed LAB +/-35 limit left an obvious rectangular/oval
        # boundary. Check center and four exposed UV corners.
        reference = np.full((480, 480, 3), (212, 162, 138), np.uint8)
        base = np.full((820, 820, 3), (96, 63, 49), np.uint8)
        # Template skin has its own minor shading/texture.
        base[60:130, :] = (103, 69, 55)
        base[340:390, 120:700] = (104, 70, 55)
        # This eye/makeup area must retain its dark appearance.
        base[270:310, 270:550] = (18, 14, 22)
        matched = match_template_skin(reference, base, (70, 50, 340, 340),
                                      (120, 110, 580, 580))
        ref = reference[200, 200].astype(float)
        for y, x in ((410,410), (10,10), (10,809), (809,10), (809,809)):
            previous = np.linalg.norm(base[y,x].astype(float)-ref)
            corrected = np.linalg.norm(matched[y,x].astype(float)-ref)
            self.assertLess(corrected, previous * .45)
        # Preserve dark facial markings, not an indiscriminate repaint.
        self.assertLess(np.linalg.norm(matched[290,410].astype(float) -
                                       base[290,410].astype(float)), 10)
        self.assertNotEqual(tuple(matched[90,100]), tuple(matched[200,100]))

    def test_under_skin_rejects_face_rect_too_small(self):
        img = np.zeros((100,100,3), np.uint8)
        with self.assertRaisesRegex(ValueError, "too small"):
            match_template_skin(img,img,(1,1,20,20),(1,1,20,20))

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
                self.assertNotEqual(image.getpixel((0,0)), (95,95,95))  # background skin is recolored
                self.assertGreater(image.getpixel((405,380))[0], 125)

    def test_live_preview_tracks_real_completed_stages(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            preview = np.full((90, 100, 3), (45, 110, 205), dtype=np.uint8)
            emit_progress(folder, "Source face detected", 20, preview, (5, 10, 60, 60))
            progress = json.loads((folder/"progress.json").read_text(encoding="utf-8"))
            self.assertEqual(progress["percent"], 20)
            self.assertEqual(progress["stage"], "Source face detected")
            self.assertTrue(Path(progress["preview"]).exists())
            with Image.open(progress["preview"]) as image:
                # A detected face now deliberately zooms the live preview
                # without modifying the source image or final UV export.
                self.assertEqual(image.size, (77, 81))
            emit_progress(folder, "Face aligned and blended onto template", 80, preview)
            after = json.loads((folder/"progress.json").read_text(encoding="utf-8"))
            self.assertEqual(after["percent"], 80)
            self.assertNotEqual(progress["preview"], after["preview"])
            self.assertTrue(Path(after["preview"]).exists())

    def test_no_progress_directory_does_not_write_anything(self):
        emit_progress(None, "Source face detected", 20,
                      np.zeros((30, 30, 3), dtype=np.uint8))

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
