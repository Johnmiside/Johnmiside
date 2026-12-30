"""在仓库根目录运行 python -m unittest discover -s examples -v"""

import unittest
from graphlib import CycleError

from cuts import inspect, timecode
from plan import STEPS, Step, evaluate
from search import CUES, SubtitleIndex


class SubtitleTests(unittest.TestCase):
    def setUp(self):
        self.index = SubtitleIndex(CUES)

    def test_synonyms_are_optional(self):
        self.assertEqual(self.index.find("迟到 376", expand=False), [])
        self.assertEqual(self.index.find("迟到 376"), [CUES[1]])

    def test_number_boundaries_and_fullwidth_input(self):
        self.assertEqual(self.index.find("３７６"), list(CUES[:2]))

    def test_empty_or_unknown_query(self):
        for query in ("", " ", "不存在", "迟到 377"):
            self.assertEqual(self.index.find(query), [])

    def test_exact_match_first(self):
        self.assertEqual(self.index.find("迟到"), [CUES[2], CUES[1]])

    def test_timestamp_does_not_count(self):
        self.assertEqual(self.index.find("16"), [])

    def test_phrase_must_be_contiguous(self):
        index = SubtitleIndex(["00:01  白日有光，日光很亮。"])
        self.assertEqual(index.find("白日光"), [])


class PlanTests(unittest.TestCase):
    def test_pause_is_local(self):
        states = evaluate(STEPS, paused={"配音"})
        self.assertEqual(states, {"配音": "暂停", "混音": "等待配音",
                                  "校对字幕": "可执行", "导出": "等待校对字幕、混音"})

    def test_resume_keeps_done_steps(self):
        states = evaluate(STEPS, done={"校对字幕"})
        self.assertEqual(states["校对字幕"], "已完成")
        self.assertEqual(states["配音"], "可执行")
        self.assertEqual(states["导出"], "等待混音")

    def test_dependencies_must_finish(self):
        self.assertEqual(evaluate(STEPS, done={"配音"})["混音"], "可执行")
        with self.assertRaises(ValueError):
            evaluate(STEPS, done={"混音"})

    def test_invalid_plans(self):
        for plan in ([Step("x"), Step("x")], [Step("x", ("y",))]):
            with self.assertRaises(ValueError):
                evaluate(plan)
        with self.assertRaises(CycleError):
            evaluate([Step("x", ("y",)), Step("y", ("x",))])
        with self.assertRaises(ValueError):
            evaluate(STEPS, paused={"配音"}, done={"配音"})


class CutTests(unittest.TestCase):
    def test_missing_frame(self):
        self.assertEqual(inspect([(0, 47), (49, 95)], 96), [("缺帧", 48, 48)])
        self.assertEqual(timecode(48), "00:00:02:00")

    def test_order_does_not_matter(self):
        self.assertEqual(inspect([(48, 95), (0, 47)], 96), [])

    def test_nested_overlaps(self):
        self.assertEqual(inspect([(0, 12), (4, 7), (6, 9)], 13), [("重叠", 4, 9)])

    def test_first_and_last_frames(self):
        self.assertEqual(inspect([(1, 4)], 6), [("缺帧", 0, 0), ("缺帧", 5, 5)])
        self.assertEqual(inspect([], 10), [("缺帧", 0, 9)])

    def test_invalid_range(self):
        for cut in [(-1, 4), (3, 1), (4, 6)]:
            with self.assertRaises(ValueError):
                inspect([cut], 6)


if __name__ == "__main__":
    unittest.main()
