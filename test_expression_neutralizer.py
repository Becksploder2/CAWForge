"""Bounded automatic expression preparation tests; no model accuracy claims."""
import unittest
import numpy as np
from expression_neutralizer import neutralize_mild_expression


class ExpressionPreparationTests(unittest.TestCase):
    def fixture(self):
        photo=np.full((420,420,3),(185,128,103),np.uint8)
        # Synthetic mouth whose left corner is visibly raised, right lowered.
        labels=np.zeros((420,420),np.uint8)
        for px in range(145,276):
            fraction=(px-145)/130
            center=int(255+16*(fraction-.5))
            labels[center-3:center+4,px]=12
        return photo, labels, (75,65,270,290)

    def test_missing_model_preserves_original_and_reports_limit(self):
        img,_,rect=self.fixture()
        out,report=neutralize_mild_expression(img,rect)
        self.assertFalse(report["applied"])
        self.assertTrue(np.array_equal(out,img))
        self.assertIn("not been changed",report["note"])

    def test_gentle_mouth_relaxation_is_bounded_and_repeatable(self):
        img,labels,rect=self.fixture()
        # A centerline pattern makes the warp visually measurable.
        img[235:280,135:285,:]=np.arange(45,dtype=np.uint8)[:,None,None]+70
        unchanged=img.copy()
        out,report=neutralize_mild_expression(img,rect,labels=labels)
        self.assertTrue(report["applied"],report)
        self.assertEqual(report["status"],"mild-mouth-corners-relaxed")
        self.assertLessEqual(abs(report["left_shift_px"]),.035*rect[3]+.01)
        self.assertLessEqual(abs(report["right_shift_px"]),.035*rect[3]+.01)
        self.assertFalse(np.array_equal(out[235:280,135:285],img[235:280,135:285]))
        self.assertTrue(np.array_equal(img,unchanged))
        self.assertTrue(np.array_equal(out[:80],img[:80]))
        self.assertTrue(np.array_equal(out[360:],img[360:]))

    def test_undetected_mouth_does_not_invent_new_lips(self):
        img,labels,rect=self.fixture()
        labels[:]=0
        out,report=neutralize_mild_expression(img,rect,labels=labels)
        self.assertFalse(report["applied"])
        self.assertTrue(np.array_equal(out,img))

    def test_incorrect_segmentation_dimensions_fail_explicitly(self):
        img,_,rect=self.fixture()
        with self.assertRaisesRegex(ValueError,"dimensions"):
            neutralize_mild_expression(img,rect,labels=np.zeros((300,300),np.uint8))


if __name__=="__main__":
    unittest.main()
