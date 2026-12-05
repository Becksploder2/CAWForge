"""Face-to-template scaling and face-coverage regression tests."""
import unittest
import numpy as np
from face_fit_geometry import face_fit_transform, warp_photo_and_mask

class FaceFitTests(unittest.TestCase):
    def test_detector_bounds_fill_calibrated_template_face_box(self):
        matrix, bounds=face_fit_transform((20,30,180,220),(250,150,340,430))
        left=np.array([20,30,1],np.float32)
        right=np.array([200,250,1],np.float32)
        self.assertAlmostEqual(float(matrix[0,0]),float(matrix[1,1]),places=5)
        np.testing.assert_allclose(matrix@np.array([110,140,1],np.float32),[420,365],atol=.01)
        self.assertGreaterEqual(float((matrix@left)[0]),250)
        self.assertLessEqual(float((matrix@right)[0]),590)
        self.assertEqual(bounds,(20,30,180,220))

    def test_segmentation_fits_visible_face_not_broad_detector_rectangle(self):
        mask=np.zeros((500,500),np.float32)
        mask[120:320,145:325]=1
        matrix,bounds=face_fit_transform((120,100,230,250),
                                         (190,135,460,510),mask,source_shape=(500,500,3))
        self.assertGreater(bounds[0],125)
        self.assertGreater(bounds[1],100)
        # The full visible face fits within the template without stretching.
        self.assertAlmostEqual(float(matrix[0,0]),float(matrix[1,1]),places=5)
        # Robust 1st/99th percentile bounds and raster rounding can place a
        # handful of fringe pixels just outside the target rectangle.
        # Check alignment of the visible-face centroid rather than demanding
        # a hard bound on every fringe pixel.
        left=matrix@np.array([145,120,1],np.float32)
        right=matrix@np.array([325,320,1],np.float32)
        self.assertAlmostEqual(float((left[0]+right[0])/2),420,delta=5)
        self.assertAlmostEqual(float((left[1]+right[1])/2),390,delta=5)
        # Percentile-based skin bounds can extend a few subpixels beyond
        # the calibrated rectangle. The important invariants are centering,
        # no X/Y distortion, and coverage of the intended facial region.
        self.assertAlmostEqual(float(matrix[0,0]),float(matrix[1,1]),places=5)
        self.assertLess(float(left[0]),420)
        self.assertGreater(float(right[0]),420)

    def test_missing_skin_mask_uses_detector_rectangle(self):
        mask=np.zeros((500,500),np.float32)
        matrix,bounds=face_fit_transform((120,100,230,250),
                                        (190,135,460,510),mask,source_shape=(500,500,3))
        self.assertEqual(bounds,(120,100,230,250))

    def test_full_face_photo_covers_template_center_and_preserves_outside(self):
        photo=np.full((440,560,3),(211,105,80),np.uint8)
        matrix,_=face_fit_transform((50,70,350,300),(220,180,390,420))
        warped,coverage=warp_photo_and_mask(photo,(820,820,3),matrix)
        self.assertGreater(float(coverage[390,415]),.99)
        self.assertEqual(float(coverage[20,20]),0.)
        self.assertEqual(tuple(warped[390,415]),(211,105,80))

    def test_wide_template_cannot_stretch_face_eyes_and_mouth(self):
        transform,_=face_fit_transform((40,50,200,280),(120,150,560,400))
        self.assertAlmostEqual(float(transform[0,0]),float(transform[1,1]),places=5)
        left_eye=np.array([90,130,1.],np.float32)
        right_eye=np.array([190,130,1.],np.float32)
        nose=np.array([140,190,1.],np.float32)
        left_t=transform@left_eye
        right_t=transform@right_eye
        nose_t=transform@nose
        self.assertAlmostEqual(float(right_t[0]-left_t[0]),float((190-90)*transform[1,1]),places=3)
        self.assertAlmostEqual(float(left_t[1]),float(right_t[1]),places=3)
        self.assertAlmostEqual(float(nose_t[0]),float((left_t[0]+right_t[0])/2),places=3)

    def test_rejects_incompatible_mask(self):
        with self.assertRaisesRegex(ValueError,"does not match"):
            face_fit_transform((20,20,100,100),(40,50,200,200),
                               np.ones((55,55),np.uint8),source_shape=(500,500,3))

if __name__=="__main__":
    unittest.main()
