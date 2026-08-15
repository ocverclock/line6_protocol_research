#!/usr/bin/env python3
import unittest

import fbv_analyze


def obs(*frames):
    return [
        fbv_analyze.Observation(frame=list(frame))
        for frame in frames
    ]


class TestFbvAnalyze(unittest.TestCase):
    def test_grouping_by_command_and_length(self):
        observations = obs(
            (0xF0, 0x03, 0xA1, 0x10, 0x00),
            (0xF0, 0x03, 0xA1, 0x10, 0x01),
            (0xF0, 0x03, 0xA2, 0x00, 0x20),
        )
        groups = fbv_analyze.group_observations(
            observations,
            merge_directions=True,
        )
        self.assertEqual(len(groups), 2)

    def test_binary_state_detection(self):
        self.assertEqual(
            fbv_analyze.classify_values([0, 1, 0, 1, 1]),
            "binary/state-like",
        )

    def test_wide_7bit_detection(self):
        self.assertEqual(
            fbv_analyze.classify_values(
                [0, 8, 16, 24, 32, 48, 64, 96, 127]
            ),
            "wide-range/7-bit-like",
        )

    def test_counter_detection(self):
        self.assertEqual(
            fbv_analyze.classify_values([10, 11, 12, 13, 14, 15]),
            "counter-like",
        )

    def test_unknown_button_style_hypothesis(self):
        observations = obs(
            (0xF0, 0x03, 0xA1, 0x10, 0x00),
            (0xF0, 0x03, 0xA1, 0x10, 0x01),
            (0xF0, 0x03, 0xA1, 0x20, 0x00),
            (0xF0, 0x03, 0xA1, 0x20, 0x01),
        )
        analysis = fbv_analyze.analyze_group(
            ("", 0x03, 0xA1),
            observations,
        )
        joined = " ".join(analysis.hypotheses)
        self.assertIn("candidate selector/physical ID", joined)
        self.assertIn("press/release", joined)
        self.assertEqual(
            analysis.pattern,
            "F0 03 A1 ?? {00|01}",
        )

    def test_action_annotations(self):
        observations = [
            fbv_analyze.Observation(
                frame=[0xF0, 0x03, 0xA1, 0x10, 0x00],
                action="left release",
            ),
            fbv_analyze.Observation(
                frame=[0xF0, 0x03, 0xA1, 0x10, 0x01],
                action="left press",
            ),
        ]

        item = fbv_analyze.analyze_byte_position(
            observations,
            4,
        )

        self.assertEqual(
            item.action_hints["00"],
            ["left release"],
        )
        self.assertEqual(
            item.action_hints["01"],
            ["left press"],
        )

    def test_only_unknown(self):
        observations = obs(
            (0xF0, 0x03, 0x81, 0x20, 0x01),
            (0xF0, 0x03, 0xA1, 0x20, 0x01),
        )

        analyses = fbv_analyze.analyze_capture(
            observations,
            merge_directions=True,
            only_unknown=True,
        )

        self.assertEqual(len(analyses), 1)
        self.assertEqual(analyses[0].command, 0xA1)

    def test_direction_separation(self):
        observations = [
            fbv_analyze.Observation(
                frame=[0xF0, 0x02, 0xA0, 0x00],
                direction="RX",
            ),
            fbv_analyze.Observation(
                frame=[0xF0, 0x02, 0xA0, 0x00],
                direction="TX",
            ),
        ]

        groups = fbv_analyze.group_observations(
            observations,
            merge_directions=False,
        )

        self.assertEqual(len(groups), 2)

    def test_text_multiple_frames(self):
        observations = fbv_analyze.load_text(
            ["RX F0 02 A0 00 F0 02 A1 01"]
        )
        self.assertEqual(len(observations), 2)


if __name__ == "__main__":
    unittest.main()
