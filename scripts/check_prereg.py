"""乙丙草案的离线回查和构造测试。不会选题、写文件或打开留验材料。"""

from collections import Counter
from fractions import Fraction
import unittest
from unittest.mock import patch

import study

LABELS = {
    "乙T": ("支撑", "反向支撑", "竞争", "共同", "分开"),
    "丙T": ("A带B", "B带A", "共同", "分开"),
    "乙F": ("同向", "反向", "混合", "无往返"),
    "丙F": ("A先", "B先", "同格", "仅A", "仅B", "均无"),
}
SKIP, MISSING, CONFLICT = "弃答", "缺证", "冲突"
COSTS = (0, Fraction(1, 2), 1)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def transcript(cut, evidence):
    """同一段的 (末行号, 角色, 已含老师答案) 由编题人先标注。"""
    return bool(evidence) and all(
        type(line) is int and 0 < line <= cut and role in ("老师", "群友", "用户")
        and exposed is False for line, role, exposed in evidence
    )


def visible(start, fields):
    """当日分钟号。发生时、首次可见时都须已知，且早于本场。"""
    return start in (570, 780) and bool(fields) and all(
        kind in ("对象", "方向", "价量", "消息")
        and type(at) is int and type(seen) is int and 0 <= at <= seen < start
        for kind, at, seen in fields
    )


def steps(grid):
    """固定 11 格。每格为若干来源给的闭区间，单位千分之一个百分点。"""
    require(len(grid) == 11, "须显式保留 0 至 10 格")
    levels = []
    for reports in grid:
        if not reports:
            levels.append(None)
            continue
        for lo, hi in reports:
            require(type(lo) is int and type(hi) is int and lo <= hi, "区间错误")
        left = max(lo for lo, _ in reports)
        right = min(hi for _, hi in reports)
        if left > right:
            return CONFLICT
        levels.append((left, right))
    if None in levels:
        return MISSING

    def direction(x):
        return int(x >= 1000) - int(x <= -1000)

    changes = {}
    for i, (before, after) in enumerate(zip(levels, levels[1:]), 1):
        low = direction(after[0] - before[1])
        high = direction(after[1] - before[0])
        if low != high:
            return MISSING
        changes[i] = low
    return changes


def first_up(changes):
    return next((i for i, s in changes.items() if s > 0), None)


def sequence(a, b):
    """返回乙 F、丙 F 两个判据。同一条序列只在事先选定的卡上计分。"""
    x, y = steps(a), steps(b)
    for reason in (CONFLICT, MISSING):
        if reason in (x, y):
            return reason, reason
    i = next((k for k in range(1, 10) if x[k]), None)
    j = next((k for k in range(i + 2, 10) if x[k] == -x[i]), None) if i else None
    response = "无往返"
    if j:
        signs = (x[i] * y[i + 1], x[j] * y[j + 1])
        response = {(1, 1): "同向", (-1, -1): "反向"}.get(signs, "混合")
    u, v = first_up(x), first_up(y)
    if not u or not v:
        order = "仅A" if u else "仅B" if v else "均无"
    else:
        order = "A先" if u < v else "B先" if v < u else "同格"
    return response, order


def common(c_seconds, a, b, d):
    """C 相对开场的秒数。只评三者同格或相邻格的共同响应假设。"""
    if c_seconds is None or d is None:
        return MISSING
    changes = [steps(series) for series in (a, b, d)]
    for reason in (CONFLICT, MISSING):
        if reason in changes:
            return reason
    starts = list(map(first_up, changes))
    if None in starts or max(starts) - min(starts) > 1:
        return "撤回窄窗"
    end = min(starts) * 60
    if c_seconds > end:
        return "已有先动"
    return "相容" if c_seconds <= end - 60 else "先后不明"


def freeze(track, predictions):
    """仅收同卡同一行的封卷记录。首标签是固定基准，与答案无关。"""
    labels = LABELS[track]
    roster = {}
    for key, guess in predictions:
        require(key and key not in roster, "缺案号或同案重复")
        require(guess in (*labels, SKIP), "预测必须是本卡标签或弃答")
        roster[key] = (guess, labels[0], SKIP)
    return roster


def score(track, roster, answers):
    """完整并表。无证、冲突与弃答三者分开，两基准共用可判案号。"""
    labels = LABELS[track]
    require(roster.keys() == answers.keys(), "错配或漏交案号")
    counts = Counter({MISSING: 0, CONFLICT: 0, "答对": 0, "答错": 0, SKIP: 0})
    for key, (guess, fixed, empty) in roster.items():
        require(guess in (*labels, SKIP) and (fixed, empty) == (labels[0], SKIP),
                "跨卡预测或基准改变")
        truth = answers[key]
        if truth in (MISSING, CONFLICT):
            counts[truth] += 1
            continue
        require(truth in labels, "裁判标签越界")
        counts[SKIP if guess == SKIP else "答对" if guess == truth else "答错"] += 1
        counts["固定错"] += fixed != truth
    n = len(answers) - counts[MISSING] - counts[CONFLICT]
    attempted = counts["答对"] + counts["答错"]
    losses = [(counts["答错"] + c * counts[SKIP], counts["固定错"], c * n)
              for c in COSTS] if n else []
    return dict(N=n, counts=counts, losses=losses,
                gain=[x < min(y, z) for x, y, z in losses],
                coverage=Fraction(attempted, n) if n else None,
                error=Fraction(counts["答错"], attempted) if attempted else None)


def training(ref):
    """只允许三个已读会话中的指定消息，先检查再加载。"""
    scope = {"18.1": "study", "18.2": "study", "28.1": "oct", "28.2": "oct",
             "30.1": "oct", "30.2": "oct"}.get(ref)
    require(scope is not None, "超出回查清单")
    _, msg = study.selected(ref, scope)
    require(msg["role"] == ("user" if ref.endswith(".1") else "assistant"), "记录角色改变")
    return dict(enumerate(msg["text"].splitlines(), 1))


def grid(*moves):
    """构造十个单分钟变化，未指定的跳明确设为零。"""
    require(len(moves) <= 10, "超过十分钟")
    level, result = 0, [[(0, 0)]]
    for delta in (*moves, *([0] * (10 - len(moves)))):
        level += delta
        result.append([(level, level)])
    return result


class Checks(unittest.TestCase):
    def test_training(self):
        # 人工选定的两种读法，只校验来源位置和算分，不从关键词认定发言人。
        q = training("30.1")
        self.assertIn("华瓷", q[36])
        self.assertIn("文轩", q[36])
        self.assertIn("竞争关系", q[39])
        self.assertIn("压制", q[44])
        self.assertIn("13:07", training("30.2")[555])
        self.assertIn("被动", training("18.1")[23])
        self.assertIn("13:44", training("18.2")[215])
        self.assertIn("主动", training("28.1")[71])
        t = training("28.2")
        self.assertTrue("13:17" in t[1064] and "13:17左右" in t[1087])
        key = "1014午后华瓷文轩"
        for guess, loss in (("竞争", 0), ("支撑", 1), (SKIP, COSTS[1])):
            trials = freeze("乙T", [(key, guess)])
            self.assertEqual(score("乙T", trials, {key: "竞争"})["losses"][1],
                             (loss, 1, COSTS[1]))

    def test_leaks(self):
        with patch.object(study, "selected") as read:
            with self.assertRaises(ValueError):
                training("99.1")
            read.assert_not_called()
        self.assertTrue(transcript(37, [(37, "群友", False)]))
        for row in [(38, "老师", False), (36, "旧答", False), (36, "老师", True)]:
            self.assertFalse(transcript(37, [row]))
        self.assertFalse(transcript(45, [(44, "老师", True), (45, "群友", False)]))
        for at in (570, 780):
            self.assertTrue(visible(at, [("价量", at-2, at-1)]))
            for row in [("价量", at, at), ("消息", at-1, at), ("消息", at-2, None),
                        ("价量", at, at-1), ("收盘", 1, 2), ("旧解", 1, 2)]:
                self.assertFalse(visible(at, [row]))

    def test_windows(self):
        flat = grid(999, -999)
        x = grid(1000, 0, -1000)
        self.assertEqual(sequence(x, grid(0, 1000, 0, -1000)), ("同向", "A先"))
        self.assertEqual(sequence(x, grid(0, -1000, 0, 1000)), ("反向", "A先"))
        self.assertEqual(sequence(x, flat), ("混合", "仅A"))
        self.assertEqual(sequence(flat, flat), ("无往返", "均无"))
        self.assertEqual(sequence(grid(1000, -1000), grid(1000)), ("无往返", "同格"))
        self.assertEqual(sequence(flat, x), ("无往返", "仅B"))
        self.assertEqual(sequence(grid(-1000, 0, 1000), grid(0, -1000, 0, -1000)),
                         ("混合", "仅A"))
        last = grid(*([0]*6), -1000, 0, 1000)
        self.assertEqual(sequence(last, grid(1000, *([0]*6), 1000, 0, -1000)),
                         ("反向", "B先"))
        self.assertEqual(sequence(grid(1000, *([0]*8), -1000), flat)[0], "无往返")

    def test_same_observations(self):
        # 人造路径，以距各自上界的差表示。两条只在第 6 格不同。
        def levels(points):
            return [[(x * 1000, x * 1000)] for x in points]

        b = levels([0] * 7 + [-2, -2, -1, 0])
        for sixth, expected in [(-3, "同向"), (-1, "反向")]:
            a = levels([-2] * 6 + [sixth, 0, -1, 0, 0])
            self.assertEqual(sequence(a, b)[0], expected)
        # 另两条前十分钟人造路径在第 2 至 10 格相同，随后可接相同尾段。
        early, late = grid(1000), grid(0, 1000)
        self.assertEqual(early[2:], late[2:])
        self.assertEqual(sequence(early, late)[1], "A先")
        self.assertEqual(sequence(late, early)[1], "B先")

    def test_precision(self):
        a, b = grid(), grid()
        a[1] = [(995, 1005)]
        self.assertEqual(sequence(a, b), (MISSING, MISSING))
        a[1].append((1000, 1005))
        self.assertEqual(sequence(a, b)[1], "仅A")
        a[0] = []
        b[10] = [(0, 10), (11, 20)]
        self.assertEqual(sequence(a, b), (CONFLICT, CONFLICT))
        with self.assertRaises(ValueError):
            sequence(a[1:], grid())

    def test_common(self):
        a, b, d = grid(0, 1000), grid(0, 0, 1000), grid(0, 1000)
        self.assertEqual(sequence(a, b)[1], "A先")
        for c, expected in [(60, "相容"), (61, "先后不明"), (120, "先后不明"),
                            (121, "已有先动"), (None, MISSING)]:
            self.assertEqual(common(c, a, b, d), expected)
        self.assertEqual(common(0, a, b, None), MISSING)
        self.assertEqual(common(0, a, b, grid(0, 0, 0, 1000)), "撤回窄窗")

    def test_baselines(self):
        for track, labels in LABELS.items():
            for i, answer in enumerate(labels):
                one = freeze(track, [("a", answer)])
                self.assertEqual(score(track, one, {"a": answer})["losses"][1],
                                 (0, int(i != 0), COSTS[1]))
            both = freeze(track, [("a", SKIP), ("b", SKIP)])
            self.assertEqual(score(track, both, {"a": MISSING, "b": CONFLICT})["gain"], [])
            abstain = score(track, both, {"a": labels[0], "b": labels[1]})
            self.assertIsNone(abstain["error"])
            self.assertFalse(abstain["gain"][1])
        empty = score("丙F", {}, {})
        self.assertIsNone(empty["coverage"])
        self.assertEqual(empty["losses"], [])

    def test_sign_change(self):
        predictions = ["反向", "混合", SKIP, SKIP, SKIP, "反向", SKIP]
        answers = ["反向", "混合", "同向", "同向", "同向", MISSING, CONFLICT]
        result = score("乙F", freeze("乙F", enumerate(predictions, 1)),
                       dict(enumerate(answers, 1)))
        self.assertEqual(result["losses"], [(0, 2, 0), (1.5, 2, 2.5), (3, 2, 5)])
        self.assertEqual(result["gain"], [False, True, False])
        self.assertEqual(result["coverage"], Fraction(2, 5))

    def test_paired_errors(self):
        guesses = [("a", "支撑"), ("b", "竞争"), ("c", "反向支撑"), ("d", "分开")]
        y = {"a": "支撑", "b": "支撑", "c": "反向支撑", "d": "竞争"}
        result = score("乙T", freeze("乙T", guesses), y)
        self.assertEqual(result["error"], Fraction(1, 2))
        self.assertEqual(result["losses"][1], (2, 2, 2))
        self.assertFalse(result["gain"][1])

    def test_bad_rows(self):
        for bad in [[("a", SKIP)] * 2, [("a", MISSING)], [("a", "同格")]]:
            with self.assertRaises(ValueError):
                freeze("乙T", bad)
        for wrong in [{}, {"a": SKIP}, {"b": "竞争"}, {"a": "同格"}]:
            with self.assertRaises(ValueError):
                score("乙T", freeze("乙T", [("a", SKIP)]), wrong)


if __name__ == "__main__":
    unittest.main(verbosity=2)
