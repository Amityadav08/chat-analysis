import unittest

import preprocessor


class PreprocessorTests(unittest.TestCase):
    def test_android_24_hour_export(self):
        data = "12/01/2024, 09:30 - Alice: Hello\n12/01/2024, 09:31 - Bob: Hi"
        df = preprocessor.preprocess(data)
        self.assertEqual(df["user"].tolist(), ["Alice", "Bob"])
        self.assertEqual(df["message"].tolist(), ["Hello", "Hi"])

    def test_android_ampm_export(self):
        df = preprocessor.preprocess("12/01/24, 9:30 PM - Alice: Hello")
        self.assertEqual(df.iloc[0]["hour"], 21)

    def test_iphone_export(self):
        df = preprocessor.preprocess("[12/01/2024, 09:30:00] Alice: Hello")
        self.assertEqual(df.iloc[0]["user"], "Alice")
        self.assertEqual(df.iloc[0]["message"], "Hello")

    def test_multiline_message_is_preserved(self):
        df = preprocessor.preprocess("12/01/2024, 09:30 - Alice: first line\nsecond line")
        self.assertEqual(df.iloc[0]["message"], "first line\nsecond line")

    def test_notification_is_classified(self):
        df = preprocessor.preprocess('12/01/2024, 09:30 - Alice created group "Study"')
        self.assertEqual(df.iloc[0]["user"], "group_notification")

    def test_day_first_dates_remain_day_first(self):
        df = preprocessor.preprocess("12/01/2024, 09:30 - Alice: Hello")
        self.assertEqual(df.iloc[0]["date"].month, 1)
        self.assertEqual(df.iloc[0]["date"].day, 12)

    def test_android_lrm_before_timestamp_is_supported(self):
        df = preprocessor.preprocess("\u200e12/01/2024, 09:30 - Alice: Hello")
        self.assertEqual(df.iloc[0]["user"], "Alice")

    def test_malformed_timestamp_line_is_not_merged_into_previous_message(self):
        data = (
            "12/01/2024, 09:30 - Alice: First message\n"
            "12/01/2024, 99:99 - Bob: Broken timestamp\n"
            "12/01/2024, 09:31 - Bob: Second message"
        )
        df = preprocessor.preprocess(data)
        self.assertEqual(df["message"].tolist(), ["First message", "Second message"])
        self.assertEqual(df.attrs["skipped_timestamp_lines"], 1)


if __name__ == "__main__":
    unittest.main()
