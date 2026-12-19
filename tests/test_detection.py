import unittest
import io

try:
    import cv2
    import numpy as np
    from museum360.hieroglyph.detection import canonical_code, enhance, detect, load_image, ENHANCEMENTS
except ImportError:
    cv2 = None


@unittest.skipIf(cv2 is None, "detection requirements not installed")
class DetectionTests(unittest.TestCase):
    def test_codes(self):
        self.assertEqual([canonical_code(c) for c in ("a1", "AA15", "r8a", "Cartouche")],
                         ["A1", "Aa15", "R8A", "cartouche"])

    def test_enhancement_keeps_size(self):
        img = np.random.default_rng(0).integers(0, 255, (40, 60, 3), np.uint8)
        for method in ENHANCEMENTS:
            self.assertEqual(enhance(img, method).shape, img.shape)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            load_image(b"not an image")

    def test_upright_exif_and_transparency(self):
        from PIL import Image
        original = Image.new("RGB", (30, 10), "red")
        exif = original.getexif()
        exif[274] = 6
        out = io.BytesIO()
        original.save(out, "JPEG", exif=exif)
        self.assertEqual(load_image(out.getvalue()).shape, (30, 10, 3))
        out = io.BytesIO()
        Image.new("RGBA", (4, 3), (0, 0, 0, 0)).save(out, "PNG")
        self.assertTrue((load_image(out.getvalue()) == 255).all())
        with self.assertRaises(ValueError):
            load_image(np.zeros((2, 2), np.uint8))

    def test_pixel_limit_before_decode(self):
        from PIL import Image
        out = io.BytesIO()
        Image.new("RGB", (5000, 4001), "white").save(out, "PNG")
        with self.assertRaisesRegex(ValueError, "20 megapixels"):
            load_image(out.getvalue())

    def test_output_contract(self):
        class Box:                       # stand-in model: checks the format only
            cls, conf, xyxy = 0, 0.95, np.array([[10.2, 5.0, 30.0, 25.6]])

        class Model:
            def predict(self, img, **kw):
                return [type("R", (), {"names": {0: "a1"}, "boxes": [Box()]})()]

        out = detect(np.zeros((48, 64, 3), np.uint8), Model())
        self.assertEqual(out, {"detections": [{"code": "A1", "confidence": 0.95, "box": [10, 5, 30, 26]}],
                               "image_width": 64, "image_height": 48})
