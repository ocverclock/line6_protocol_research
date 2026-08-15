#!/usr/bin/env python3
import unittest

import fbv_decode


class TestFbvDecode(unittest.TestCase):
    def test_button_fbv3(self):
        items = fbv_decode.decode_line("F0 03 81 01 01", "fbv3")
        self.assertEqual(len(items), 1)
        f = items[0]
        self.assertTrue(f.valid_length)
        self.assertEqual(f.command, "BUTTON")
        self.assertEqual(f.id_name, "Function")
        self.assertEqual(f.value, 1)

    def test_button_release(self):
        f = fbv_decode.decode_line("F0 03 81 61 00", "legacy")[0]
        self.assertIn("Tap Tempo", f.description)
        self.assertIn("RELEASED", f.description)

    def test_rgb(self):
        f = fbv_decode.decode_line("F0 03 05 20 02", "fbv3")[0]
        self.assertEqual(f.command, "LED_COLOR")
        self.assertIn("red", f.description)

    def test_expression(self):
        f = fbv_decode.decode_line("F0 03 82 00 7F", "generic")[0]
        self.assertEqual(f.value, 127)
        self.assertIn("127/127", f.description)

    def test_short_display(self):
        f = fbv_decode.decode_line("F0 05 08 20 46 42 56", "fbv3")[0]
        self.assertEqual(f.command, "SHORT_DISPLAY")
        self.assertIn(" FBV", f.description)

    def test_fb3_startup(self):
        f = fbv_decode.decode_line("F0 02 90 01", "fbv3")[0]
        self.assertIn("FBV3 initial startup", f.description)

    def test_multiple_frames(self):
        items = fbv_decode.decode_line(
            "F0 02 90 00 F0 02 30 08",
            "generic"
        )
        self.assertEqual(len(items), 2)

    def test_prefix_ignored(self):
        items = fbv_decode.decode_line(
            "12:34:56.789 RX: F0 03 81 20 01",
            "fbv3"
        )
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].direction, "RX")
        self.assertEqual(items[0].id_name, "A")

    def test_incomplete(self):
        f = fbv_decode.decode_line("F0 03 81 20", "generic")[0]
        self.assertFalse(f.valid_length)
        self.assertEqual(f.command, "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
