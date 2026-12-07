"""Focused preview and conservative obstacle removal regression tests."""
import unittest
import numpy as np
from face_template_scan import focus_face_preview
from face_obstruction_cleanup import clean_visible_obstructions

class FacePreparationTests(unittest.TestCase):
    def setUp(self):
        self.img=np.full((600,900,3),(181,140,110),np.uint8)
        self.box=(320,100,240,260)
        self.labels=np.zeros((600,900),np.uint8)

    def test_preview_zooms_without_distorting_source(self):
        original=self.img.copy()
        crop,rect=focus_face_preview(self.img,self.box)
        self.assertLess(crop.shape[0],600)
        self.assertLess(crop.shape[1],900)
        self.assertGreater(rect[2]/crop.shape[1],.60)
        self.assertEqual(tuple(rect[2:]),(240,260))
        self.assertTrue(np.array_equal(original,self.img))

    def test_glasses_mask_locally_cleaned(self):
        src=self.img.copy()
        self.labels[175:180,375:495]=6
        src[175:180,375:495]=[12,12,12]
        result,report=clean_visible_obstructions(src,self.box,labels=self.labels)
        self.assertEqual(report["glasses"],"local-inpaint-applied")
        self.assertGreater(int(result[177,435,0]),int(src[177,435,0]))
        self.assertTrue(np.array_equal(src[250,440],result[250,440]))
        self.assertTrue(np.array_equal(src[177,435],[12,12,12]))

    def test_large_eye_occlusion_not_fabricated(self):
        self.labels[150:245,360:510]=6
        result,report=clean_visible_obstructions(self.img,self.box,labels=self.labels)
        self.assertEqual(report["glasses"],"too-much-occlusion-review-needed")
        self.assertTrue(np.array_equal(result,self.img))

    def test_small_fringe_inpaint_but_not_large_bangs(self):
        src=self.img.copy()
        self.labels[120:125,385:415]=17
        src[120:125,385:415]=[9,9,9]
        result,report=clean_visible_obstructions(src,self.box,labels=self.labels)
        self.assertEqual(report["bangs"],"thin-strands-inpainted")
        self.assertGreater(int(result[122,400,0]),int(src[122,400,0]))
        labels=np.zeros_like(self.labels)
        labels[111:185,370:510]=17
        out,large=clean_visible_obstructions(src,self.box,labels=labels)
        self.assertEqual(large["bangs"],"too-much-occlusion-review-needed")
        self.assertTrue(np.array_equal(out,src))

    def test_piercings_reported_unsupported(self):
        result,report=clean_visible_obstructions(self.img,self.box,labels=self.labels)
        self.assertEqual(report["piercings"],"unsupported-no-detector")
        self.assertTrue(np.array_equal(result,self.img))

if __name__=="__main__":
    unittest.main()
