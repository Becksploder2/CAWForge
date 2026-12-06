"""Offline rotation and edge-preservation regression tests."""
import unittest
import numpy as np
from face_rotation import eye_roll_degrees, auto_level_face
from face_parsing_backend import soften_face_cutout_edge


class FakeEyeDetector:
    def __init__(self, detections):
        self.detections=np.asarray(detections,dtype=np.int32).reshape(-1,4)
    def detectMultiScale(self, *_args, **_kwargs):
        return self.detections


class FaceRotationTests(unittest.TestCase):
    def test_eye_line_estimates_mild_roll(self):
        rect=(60,60,240,240)
        eyes=[(105,130,40,33),(205,143,40,33)]
        angle=eye_roll_degrees(eyes,rect)
        self.assertIsNotNone(angle)
        self.assertGreater(angle,6)
        self.assertLess(angle,9)

    def test_oversized_or_ambiguous_eye_detection_preserves_original(self):
        img=np.full((400,400,3),128,np.uint8)
        rect=(60,60,240,240)
        # Crop starts at 60,60. These two detections are near each other,
        # therefore not a credible left/right eye pair.
        result,report=auto_level_face(img,rect,
                          eye_detector=FakeEyeDetector([(50,70,30,30),
                                                        (65,72,30,30)]))
        self.assertFalse(report["applied"])
        self.assertTrue(np.array_equal(result,img))

    def test_auto_rotation_levels_a_mild_tilt_without_resizing_canvas(self):
        img=np.zeros((400,400,3),np.uint8)
        img[135:145,122:132]=[210,100,50]
        before=img.copy()
        rect=(60,60,240,240)
        # Relative boxes become photo centers (125,141), (225,154).
        result,report=auto_level_face(img,rect,
                     eye_detector=FakeEyeDetector([(45,65,40,32),
                                                   (145,78,40,32)]))
        self.assertTrue(report["applied"],report)
        self.assertGreater(report["degrees"],5)
        self.assertEqual(result.shape,img.shape)
        self.assertTrue(np.array_equal(img,before))

    def test_nearly_level_eyes_not_resampled(self):
        img=np.full((400,400,3),110,np.uint8)
        result,report=auto_level_face(img,(60,60,240,240),
                 eye_detector=FakeEyeDetector([(45,65,40,32),
                                               (145,65,40,32)]))
        self.assertFalse(report["applied"])
        self.assertEqual(report["status"],"already-level")
        self.assertTrue(np.array_equal(result,img))


class EdgeFadeTests(unittest.TestCase):
    def test_cutout_edge_erased_center_stays_crisp(self):
        mask=np.zeros((300,300),np.float32)
        mask[40:260,40:260]=1
        alpha=soften_face_cutout_edge(mask,220)
        self.assertEqual(float(alpha[40,150]),0.0)
        self.assertEqual(float(alpha[20,150]),0.0)
        self.assertAlmostEqual(float(alpha[150,150]),1,places=5)
        self.assertGreater(float(alpha[53,150]),0)
        self.assertLess(float(alpha[53,150]),1)

    def test_no_mask_never_creates_phantom_face(self):
        alpha=soften_face_cutout_edge(np.zeros((100,100),np.float32),220)
        self.assertFalse(alpha.any())


if __name__=="__main__":
    unittest.main()
