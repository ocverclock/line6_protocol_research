#!/usr/bin/env python3
import unittest

import fbv_logger


class TestChannelSpec(unittest.TestCase):
    def test_parse_linux(self):
        spec = fbv_logger.parse_channel_spec(
            "FBV->HOST:/dev/ttyUSB0:31250"
        )
        self.assertEqual(spec.name, "FBV->HOST")
        self.assertEqual(spec.port, "/dev/ttyUSB0")
        self.assertEqual(spec.baud, 31250)

    def test_parse_windows_style(self):
        spec = fbv_logger.parse_channel_spec(
            "RX:COM4:32150"
        )
        self.assertEqual(spec.port, "COM4")
        self.assertEqual(spec.baud, 32150)

    def test_invalid_baud(self):
        with self.assertRaises(ValueError):
            fbv_logger.parse_channel_spec(
                "RX:/dev/ttyUSB0:nope"
            )


class TestFrameStreamParser(unittest.TestCase):
    def test_single_frame(self):
        parser = fbv_logger.FrameStreamParser()
        frames = parser.feed(
            bytes.fromhex("F0 03 81 20 01")
        )
        self.assertEqual(
            frames,
            [bytes.fromhex("F0 03 81 20 01")],
        )

    def test_fragmented_frame(self):
        parser = fbv_logger.FrameStreamParser()

        self.assertEqual(
            parser.feed(bytes.fromhex("F0 03")),
            [],
        )

        self.assertEqual(
            parser.feed(bytes.fromhex("81 20 01")),
            [bytes.fromhex("F0 03 81 20 01")],
        )

    def test_multiple_frames_one_chunk(self):
        parser = fbv_logger.FrameStreamParser()
        frames = parser.feed(
            bytes.fromhex(
                "F0 02 90 00 F0 02 30 08"
            )
        )
        self.assertEqual(len(frames), 2)

    def test_noise_before_frame(self):
        parser = fbv_logger.FrameStreamParser()
        frames = parser.feed(
            bytes.fromhex(
                "AA BB CC F0 02 90 00"
            )
        )
        self.assertEqual(len(frames), 1)
        self.assertEqual(parser.discarded_bytes, 3)

    def test_noise_without_f0(self):
        parser = fbv_logger.FrameStreamParser()

        self.assertEqual(
            parser.feed(bytes.fromhex("AA BB CC")),
            [],
        )
        self.assertEqual(parser.discarded_bytes, 3)

    def test_incomplete_flush(self):
        parser = fbv_logger.FrameStreamParser()
        parser.feed(
            bytes.fromhex("F0 03 81 20")
        )

        self.assertEqual(
            parser.flush_incomplete(),
            bytes.fromhex("F0 03 81 20"),
        )

    def test_resync_after_invalid_length_zero(self):
        parser = fbv_logger.FrameStreamParser()
        frames = parser.feed(
            bytes.fromhex(
                "F0 00 AA F0 02 90 00"
            )
        )

        self.assertEqual(
            frames,
            [bytes.fromhex("F0 02 90 00")],
        )
        self.assertGreaterEqual(
            parser.invalid_headers,
            1,
        )


class TestHelpers(unittest.TestCase):
    def test_safe_name(self):
        self.assertEqual(
            fbv_logger.safe_name("FBV->HOST"),
            "FBV-_HOST",
        )


class TestMarkerAliases(unittest.TestCase):
    def test_parse_alias(self):
        short, action = fbv_logger.parse_alias(
            "lp=LEFT_PRESS"
        )
        self.assertEqual(short, "lp")
        self.assertEqual(action, "LEFT_PRESS")

    def test_invalid_alias(self):
        with self.assertRaises(ValueError):
            fbv_logger.parse_alias("LEFT_PRESS")


if __name__ == "__main__":
    unittest.main()
