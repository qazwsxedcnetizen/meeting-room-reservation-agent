import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import UploadFile
from PIL import Image
from app.api import files
from app.common.exceptions import BusinessException


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.uploads = self.root / "uploads"
        self.uploads.mkdir()
        self.enterContext(patch.object(files, "UPLOAD_DIR", self.uploads))
        self.enterContext(patch.object(files, "MAX_FILE_SIZE", 1024))

    def upload(self, data, name="picture.png"):
        return files.upload(UploadFile(io.BytesIO(data), filename=name, size=1))

    def test_valid_image(self):
        image = io.BytesIO()
        Image.new("RGB", (4, 4)).save(image, "PNG")
        result = self.upload(image.getvalue(), "../picture.png").data
        self.assertEqual(result["original_name"], "picture.png")
        self.assertTrue((self.uploads / result["disk_name"]).is_file())

    def test_empty_corrupt_and_large(self):
        for data in [b"", b"not an image", bytes(1025)]:
            with self.subTest(size=len(data)), self.assertRaises(BusinessException):
                self.upload(data)
        self.assertEqual(list(self.uploads.iterdir()), [])
        self.assertEqual(list(self.root.iterdir()), [self.uploads])


if __name__ == "__main__":
    unittest.main()
