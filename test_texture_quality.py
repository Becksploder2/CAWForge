"""Quality safeguards for fixed 820x820 RGB textures."""
import unittest
import cv2
import numpy as np
from texture_quality import resize_uv_template,warp_face_high_quality,source_quality_report

class TextureQualityTests(unittest.TestCase):
    def test_820_template_unchanged(self):
        base=np.random.default_rng(2).integers(0,256,(820,820,3),dtype=np.uint8)
        out=resize_uv_template(base)
        self.assertEqual(out.shape,(820,820,3))
        self.assertTrue(np.array_equal(out,base))
        self.assertIsNot(out,base)

    def test_high_resolution_source_reduces_without_breaking_format(self):
        src=np.full((1200,1200,3),(177,129,100),dtype=np.uint8)
        src[450:650,450:650]=(30,70,110)
        matrix=np.array([[.5,0,100],[0,.5,100]],dtype=np.float32)
        out=warp_face_high_quality(src,matrix,(820,820,3))
        self.assertEqual(out.shape,(820,820,3))
        self.assertEqual(out.dtype,np.uint8)
        np.testing.assert_allclose(out[350,350],src[500,500],atol=2)

    def test_fractional_transform_retains_edges_and_image_size(self):
        src=np.zeros((300,300,3),np.uint8)
        src[80:220,80:220]=[220,110,75]
        matrix=np.array([[1.3,0,10],[0,1.3,20]],dtype=np.float32)
        out=warp_face_high_quality(src,matrix,(820,820,3))
        self.assertTrue(out[200,200,0]>200)
        self.assertTrue(out[20,20,0]<20)

    def test_low_resolution_reports_limitation_without_fake_upscale(self):
        info=source_quality_report((20,30,125,140),(150,120,460,540))
        self.assertEqual(info["size"],[820,820])
        self.assertIn("missing detail",info["source_detail_warning"])
        self.assertEqual(info["format"],"lossless-png")
        good=source_quality_report((0,0,500,550),(0,0,450,500))
        self.assertEqual(good["source_detail_warning"],"")

    def test_bad_affine_rejected(self):
        src=np.zeros((100,100,3),np.uint8)
        with self.assertRaisesRegex(ValueError,"Invalid face transform"):
            warp_face_high_quality(src,np.zeros((2,3),np.float32),(820,820,3))

if __name__=="__main__":
    unittest.main()
