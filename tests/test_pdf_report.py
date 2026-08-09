import unittest

import pandas as pd

import helper
import preprocessor


class PdfReportTests(unittest.TestCase):
    def test_build_report_pdf_returns_a_valid_pdf(self):
        df = preprocessor.preprocess(
            "12/01/2024, 09:30 - Alice: Hello friend\n"
            "12/01/2024, 09:31 - Bob: Hello Alice"
        )
        pdf_data = helper.build_report_pdf("Overall", df)
        self.assertTrue(pdf_data.startswith(b"%PDF"))
        self.assertGreater(len(pdf_data), 1_000)


if __name__ == "__main__":
    unittest.main()
