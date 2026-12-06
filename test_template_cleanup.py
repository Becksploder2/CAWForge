"""Non-destructive ear cleanup regression tests on synthetic UV layouts."""
import unittest
import numpy as np
from template_cleanup import remove_template_ears

class TemplateEarCleanupTests(unittest.TestCase):
    def setUp(self):
        self.base=np.full((820,820,3),(178,126,106),np.uint8)
        self.original=self.base.copy()
        self.labels=np.zeros((820,820),np.uint8)
        # Synthetic ears sit on the lateral strips of a normal face UV.
        self.labels[310:430,125:205]=7
        self.labels[310:430,615:695]=8
        self.base[310:430,125:205]=(112,68,64)
        self.base[310:430,615:695]=(112,68,64)
        # central makeup remains intact
        self.base[270:300,350:470]=(10,12,30)

    def test_earless_uv_preserves_central_face_and_originals(self):
        before=self.base.copy()
        result,report=remove_template_ears(
            self.base,(200,180,420,475),labels=self.labels)
        self.assertTrue(report["applied"],report)
        self.assertTrue(np.array_equal(self.base,before))
        self.assertTrue(np.array_equal(result[270:300,350:470],
                                       before[270:300,350:470]))
        self.assertTrue(np.array_equal(result[0:100,0:100],
                                       before[0:100,0:100]))
        self.assertGreater(int(result[365,160,0]),int(before[365,160,0]))
        self.assertGreater(int(result[365,660,0]),int(before[365,660,0]))

    def test_absent_classes_leave_template_identical(self):
        cleaned,report=remove_template_ears(self.base,(200,180,420,475),
                                   labels=np.zeros((820,820),np.uint8))
        self.assertFalse(report["applied"])
        self.assertTrue(np.array_equal(cleaned,self.base))

    def test_cannot_erase_central_eyes_or_mouth_if_parser_calls_them_ears(self):
        labels=self.labels.copy()
        labels[260:320,355:470]=8
        result,report=remove_template_ears(self.base,(200,180,420,475),
                                            labels=labels)
        self.assertTrue(np.array_equal(result[270:300,355:470],
                                       self.base[270:300,355:470]))

    def test_invalid_label_size_fails(self):
        with self.assertRaisesRegex(ValueError,"dimensions"):
            remove_template_ears(self.base,(200,180,420,475),
                                 labels=np.zeros((200,200),np.uint8))

if __name__=="__main__":
    unittest.main()
