"""Genuine face-parser integration tests with a deterministic fake ONNX session.

These test class-label masking and API plumbing, NOT model accuracy. Actual
ONNX model weights must be supplied and checked separately for WWE quality.
"""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import cv2

from face_parsing_backend import make_face_detail_mask, masked_composite


class Session:
    def get_inputs(self):
        return [SimpleNamespace(name="input", shape=[1,3,512,512])]

    def run(self, unused, payload):
        self.input_shape = payload["input"].shape
        labels = np.ones((512,512),np.uint8)
        labels[:100,:] = 17  # hair
        labels[400:,:] = 14  # neck
        labels[175:210,215:295] = 4  # eyes must survive
        logits = np.full((1,19,512,512),-10.,np.float32)
        for i in range(19):
            logits[0,i][labels==i] = 10.
        return [logits]


class FaceParserTests(unittest.TestCase):
    def test_missing_real_model_errors_instead_of_fake_segmentation(self):
        img=np.zeros((512,512,3),np.uint8)
        with self.assertRaisesRegex(RuntimeError, "requires an installed"):
            make_face_detail_mask(img,(64,64,380,380),"nonexistent-model.onnx")

    def test_real_class_output_removes_hair_and_neck_but_keeps_eyes(self):
        with tempfile.TemporaryDirectory() as folder:
            model=Path(folder)/"face_parsing.onnx"
            model.write_bytes(b"test double - not real weights")
            backend=Session()
            img=np.full((512,512,3),175,np.uint8)
            mask=make_face_detail_mask(img,(64,64,380,380),model,
                                       session_factory=lambda path:backend)
            self.assertEqual(backend.input_shape,(1,3,512,512))
            self.assertLess(float(mask[35,245]),0.05)
            self.assertLess(float(mask[470,245]),0.05)
            self.assertGreater(float(mask[190,245]),0.9)

    def test_below_chin_accessory_is_outside_face_mask(self):
        class AllSkinSession(Session):
            def run(self, unused, payload):
                logits=np.full((1,19,512,512),-10.,np.float32)
                logits[:,1,:,:]=10.0
                return [logits]
        with tempfile.TemporaryDirectory() as folder:
            model=Path(folder)/"face_parsing.onnx"
            model.write_bytes(b"test model stub")
            photo=np.full((512,512,3),(185,124,100),np.uint8)
            # Simulates the small colored source-photo fragment visible below
            # the chin in an exported skin UV. Model may call it skin.
            photo[445:482,195:255]=(36,205,154)
            mask=make_face_detail_mask(photo,(64,64,380,380),model,
                session_factory=lambda path:AllSkinSession())
            self.assertLess(float(mask[460,220]),.02)
            self.assertGreater(float(mask[320,220]),.95)

    def test_alignment_warps_real_mask_not_source_hair(self):
        photo=np.full((512,512,3),(196,135,98),np.uint8)
        photo[0:120,:]=[240,210,110]  # blonde hair
        base=np.full((820,820,3),(100,100,100),np.uint8)
        mask=np.ones((512,512),np.float32)
        mask[:120,:]=0
        output=masked_composite(photo,base,(64,64,380,380),(200,200,430,430),mask)
        self.assertTrue(np.array_equal(output[220,415],base[220,415]))
        self.assertGreater(int(output[400,415,0]),140)

    def test_segmented_silhouette_has_soft_edge_without_losing_face_center(self):
        photo=np.full((400,400,3),(220,170,130),np.uint8)
        base=np.full((820,820,3),(145,108,87),np.uint8)
        mask=np.zeros((400,400),np.float32)
        mask[80:320,80:320]=1
        out=masked_composite(photo,base,(0,0,400,400),(210,210,400,400),mask)
        # Fully protected facial skin stays intact away from the border.
        self.assertTrue(np.array_equal(out[410,410],photo[200,200]))
        # Non-face UV pixels remain the unchanged skin base.
        self.assertTrue(np.array_equal(out[50,50],base[50,50]))
        # The alpha boundary must contain smoothly mixed pixels, not jump
        # directly from the unmodified photograph to the under-skin base.
        # The face-fit stage maps the segmentation's leftmost visible skin
        # edge (source x=80) onto target x=210. x=290 lies inside the face.
        boundary=out[410,210]
        self.assertGreater(int(boundary[0]),int(base[410,210,0]))
        self.assertLess(int(boundary[0]),int(photo[200,200,0]))

    def test_incompatible_model_output_fails(self):
        class BadSession(Session):
            def run(self, *_):
                return [np.zeros((1,3,512,512),np.float32)]
        with tempfile.TemporaryDirectory() as folder:
            model=Path(folder)/"bad.onnx"
            model.write_bytes(b"x")
            with self.assertRaisesRegex(RuntimeError, "19-channel"):
                make_face_detail_mask(np.zeros((512,512,3),np.uint8),
                                      (30,30,400,400),model,
                                      session_factory=lambda p:BadSession())


if __name__ == "__main__":
    unittest.main()
