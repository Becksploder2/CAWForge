"""Deterministic, non-generative face/template harmonization regression."""
import unittest
import numpy as np
import cv2
from face_harmonization import harmonize_aligned_face,composite_harmonized

class HarmonizationTests(unittest.TestCase):
    def setUp(self):
        self.base=np.full((820,820,3),(185,138,111),np.uint8)
        self.photo=np.full((820,820,3),(155,116,91),np.uint8)
        self.alpha=np.zeros((820,820),np.float32)
        cv2.ellipse(self.alpha,(410,420),(225,300),0,0,360,1,-1)
        self.alpha=cv2.GaussianBlur(self.alpha,(0,0),sigmaX=10)
        self.rect=(185,120,450,600)

    def test_outer_face_moves_toward_template_without_erasing_identity(self):
        original=self.photo.copy()
        modified=harmonize_aligned_face(self.photo,self.base,self.alpha,self.rect)
        # Inside far cheek the original face tone should move toward skin base.
        yy,xx=420,600
        self.assertLess(np.linalg.norm(modified[yy,xx].astype(float)-self.base[yy,xx]),
                        np.linalg.norm(original[yy,xx].astype(float)-self.base[yy,xx]))
        # Central region stays exactly original.
        np.testing.assert_array_equal(modified[420,410],original[420,410])
        np.testing.assert_array_equal(original,self.photo)

    def test_dark_eye_detail_preserved(self):
        src=self.photo.copy()
        src[340:365,355:390]=(20,16,22)
        modified=harmonize_aligned_face(src,self.base,self.alpha,self.rect)
        np.testing.assert_array_equal(modified[352,370],src[352,370])

    def test_820_export_and_surround_untouched(self):
        result=composite_harmonized(self.photo,self.base,self.alpha,self.rect)
        self.assertEqual(result.shape,(820,820,3))
        self.assertEqual(result.dtype,np.uint8)
        np.testing.assert_array_equal(result[0,0],self.base[0,0])
        np.testing.assert_array_equal(result[420,410],self.photo[420,410])

    def test_bad_mask_fails_without_corrupting_source(self):
        with self.assertRaisesRegex(ValueError,"alpha"):
            harmonize_aligned_face(self.photo,self.base,
                np.zeros((400,400),np.float32),self.rect)
        np.testing.assert_array_equal(self.photo[0,0],[155,116,91])

    def test_no_mask_no_repainting(self):
        changed=harmonize_aligned_face(self.photo,self.base,
                    np.zeros((820,820),np.float32),self.rect)
        np.testing.assert_array_equal(changed,self.photo)

if __name__=="__main__":
    unittest.main()
