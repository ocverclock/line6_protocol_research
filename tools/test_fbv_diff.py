#!/usr/bin/env python3
import tempfile
import unittest
from pathlib import Path

import fbv_diff


class TestFbvDiff(unittest.TestCase):
    def test_new_button_frame(self):
        baseline = [[0xF0, 0x02, 0x01, 0x00]]
        action = baseline + [[0xF0, 0x03, 0x81, 0x01, 0x01]]
        rows = fbv_diff.analyze(baseline, action, "fbv3")
        new = [r for r in rows if r["status"] == "new"]
        self.assertEqual(len(new), 1)
        self.assertEqual(new[0]["command"], "BUTTON")
        self.assertIn("Function", new[0]["description"])

    def test_count_increase(self):
        frame = [0xF0, 0x02, 0x01, 0x00]
        rows = fbv_diff.analyze([frame], [frame, frame], "generic")
        inc = [r for r in rows if r["status"] == "increased"]
        self.assertEqual(len(inc), 1)
        self.assertEqual(inc[0]["delta"], 1)

    def test_closest_frame_reports_value_byte(self):
        baseline = [[0xF0, 0x03, 0x81, 0x01, 0x00]]
        action = [[0xF0, 0x03, 0x81, 0x01, 0x01]]
        rows = fbv_diff.analyze(baseline, action, "fbv3")
        new = [r for r in rows if r["status"] == "new"][0]
        self.assertEqual(new["changed_bytes"], [4])
        self.assertIn("payload[1]/value", new["relation"])

    def test_text_loader_multiple_frames(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "cap.txt"
            p.write_text("F0 02 90 00 F0 02 30 08\n", encoding="utf-8")
            frames = fbv_diff.load_capture(p)
            self.assertEqual(len(frames), 2)

    def test_csv_loader(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "cap.csv"
            p.write_text(
                "timestamp,direction,action,hex,command,id,value,notes\n"
                "0.0,RX,test,F0 03 81 20 01,,,,\n",
                encoding="utf-8",
            )
            frames = fbv_diff.load_capture(p)
            self.assertEqual(frames, [[0xF0, 0x03, 0x81, 0x20, 0x01]])


if __name__ == "__main__":
    unittest.main()
