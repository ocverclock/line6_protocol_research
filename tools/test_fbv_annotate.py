#!/usr/bin/env python3
import unittest

import fbv_annotate


def frame(index, timestamp, action=""):
    return fbv_annotate.FrameRow(
        row={
            "timestamp": f"{timestamp:.6f}",
            "direction": "FBV->HOST",
            "action": action,
            "hex": "F0 03 A1 10 01",
            "command": "0xA1",
            "id": "",
            "value": "",
            "notes": "",
        },
        timestamp=timestamp,
        index=index,
    )


class TestHelpers(unittest.TestCase):
    def test_append_action_empty(self):
        self.assertEqual(
            fbv_annotate.append_action("", "LEFT_PRESS"),
            "LEFT_PRESS",
        )

    def test_append_action_no_duplicate(self):
        self.assertEqual(
            fbv_annotate.append_action(
                "LEFT_PRESS",
                "LEFT_PRESS",
            ),
            "LEFT_PRESS",
        )

    def test_append_action_multiple(self):
        self.assertEqual(
            fbv_annotate.append_action(
                "LEFT_PRESS",
                "RIGHT_PRESS",
            ),
            "LEFT_PRESS | RIGHT_PRESS",
        )


class TestNearest(unittest.TestCase):
    def test_find_nearest(self):
        frames = [
            frame(0, 1.0),
            frame(1, 1.2),
            frame(2, 1.5),
        ]

        found = fbv_annotate.find_nearest_frame(
            frames,
            target_time=1.18,
            window=0.5,
        )

        self.assertIsNotNone(found)
        self.assertEqual(found.index, 1)

    def test_outside_window(self):
        frames = [frame(0, 1.0)]

        found = fbv_annotate.find_nearest_frame(
            frames,
            target_time=2.0,
            window=0.2,
        )

        self.assertIsNone(found)

    def test_negative_offset(self):
        frames = [frame(0, 1.00)]
        markers = [
            fbv_annotate.Marker(
                timestamp=1.20,
                action="LEFT_PRESS",
            )
        ]

        result = fbv_annotate.annotate_nearest(
            frames,
            markers,
            window=0.1,
            offset=-0.20,
            reuse_frames=False,
        )

        self.assertIsNotNone(result[0][1])
        self.assertEqual(
            frames[0].row["action"],
            "LEFT_PRESS",
        )

    def test_no_reuse_by_default(self):
        frames = [frame(0, 1.0), frame(1, 1.2)]
        markers = [
            fbv_annotate.Marker(
                timestamp=1.01,
                action="A",
            ),
            fbv_annotate.Marker(
                timestamp=1.02,
                action="B",
            ),
        ]

        result = fbv_annotate.annotate_nearest(
            frames,
            markers,
            window=0.5,
            offset=0.0,
            reuse_frames=False,
        )

        self.assertEqual(result[0][1].index, 0)
        self.assertEqual(result[1][1].index, 1)

    def test_reuse_enabled(self):
        frames = [frame(0, 1.0), frame(1, 1.3)]
        markers = [
            fbv_annotate.Marker(
                timestamp=1.01,
                action="A",
            ),
            fbv_annotate.Marker(
                timestamp=1.02,
                action="B",
            ),
        ]

        result = fbv_annotate.annotate_nearest(
            frames,
            markers,
            window=0.5,
            offset=0.0,
            reuse_frames=True,
        )

        self.assertEqual(result[0][1].index, 0)
        self.assertEqual(result[1][1].index, 0)
        self.assertEqual(
            frames[0].row["action"],
            "A | B",
        )


class TestWindow(unittest.TestCase):
    def test_window_annotation(self):
        frames = [
            frame(0, 1.0),
            frame(1, 1.1),
            frame(2, 2.0),
        ]
        markers = [
            fbv_annotate.Marker(
                timestamp=1.05,
                action="PRESS",
            )
        ]

        result = fbv_annotate.annotate_window(
            frames,
            markers,
            window=0.1,
            offset=0.0,
        )

        self.assertEqual(len(result[0][1]), 2)
        self.assertEqual(
            frames[0].row["action"],
            "PRESS",
        )
        self.assertEqual(
            frames[1].row["action"],
            "PRESS",
        )
        self.assertEqual(
            frames[2].row["action"],
            "",
        )


if __name__ == "__main__":
    unittest.main()
