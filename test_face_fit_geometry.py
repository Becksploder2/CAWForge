"""Face-to-template scaling and face-coverage regression tests."""
import unittest
import numpy as np
from face_fit_geometry import face_fit_transform, warp_photo_and_mask

class FaceFitTests(unittest.TestCase):
    def test_detector_bounds_fill_calibrated_template_face_box(self):
        matrix, bounds=face_fit_transform((20,30,180,220),(250,150,340,430))
        left=np.array([20,30,1],np.float32)
        right=np.array([200,250,1],np.float32)
        np.testing.assert_allclose(matrix@left,[250,150],atol=.01)
        np.testing.assert_allclose(matrix@right,[590,580],atol=.01)
        self.assertEqual(bounds,(20,30,180,220))

    def test_segmentation_fits_visible_face_not_broad_detector_rectangle(self):
        mask=np.zeros((500,500),np.float32)
        mask[120:320,145:325]=1
        matrix,bounds=face_fit_transform((120,100,230,250),
                                         (190,135,460,510),mask,source_shape=(500,500,3))
        self.assertGreater(bounds[0],125)
        self.assertGreater(bounds[1],100)
        # The *visible mask* spans almost the entire template face.
        self.assertLess(abs((matrix@np.array([145,120,1]))[0]-190),15)
        self.assertLess(abs((matrix@np.array([325,320,1]))[0]-650),15)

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

    def test_rejects_incompatible_mask(self):
        with self.assertRaisesRegex(ValueError,"does not match"):
            face_fit_transform((20,20,100,100),(40,50,200,200),
                               np.ones((55,55),np.uint8),source_shape=(500,500,3))

if __name__=="__main__":
    unittest.main()
