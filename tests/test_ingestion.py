import io
import unittest
import zipfile

import ingestion


class IngestionTests(unittest.TestCase):
    def test_plain_text_decodes(self):
        self.assertIn("Alice", ingestion.read_text_upload(b"12/01/2024, 09:30 - Alice: Hello"))

    def test_valid_zip_lists_and_reads_text(self):
        raw = self._zip({"WhatsApp Chat.txt": b"12/01/2024, 09:30 - Alice: Hello"})
        contents = ingestion.inspect_zip(raw)
        self.assertEqual(contents.text_files, ("WhatsApp Chat.txt",))
        self.assertIn("Alice", ingestion.read_zip_text(raw, contents.text_files[0]))

    def test_corrupt_zip_has_user_facing_error(self):
        with self.assertRaisesRegex(ingestion.UploadValidationError, "corrupted"):
            ingestion.inspect_zip(b"not a zip")

    def test_zip_without_text_has_user_facing_error(self):
        with self.assertRaisesRegex(ingestion.UploadValidationError, "No .txt"):
            ingestion.inspect_zip(self._zip({"image.jpg": b"image"}))

    @staticmethod
    def _zip(entries):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            for name, content in entries.items():
                archive.writestr(name, content)
        return output.getvalue()


if __name__ == "__main__":
    unittest.main()
