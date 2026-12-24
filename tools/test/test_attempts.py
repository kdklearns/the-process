"""attempts.md: the file itself. The same functions write it for run -l, submit and stats."""

import datetime
import json

from harness import TestCase

WRONG, SLOW, PASSED, ACCEPTED = "✗ Wrong Answer", "✗ Time Limit Exceeded", "✓ Passed", "✓ Accepted"
FIRST = """class Solution {
    int[] twoSum(int[] nums, int target) {
        int a = 1;
        int b = 2;
        return null;
    }
}
"""
SECOND = FIRST.replace("null", "nums")
THIRD = SECOND.replace("a = 1", "a = 0")
LONG = "class Solution {\n    void f() {\n%s    }\n}\n" % "".join(f"        int a{i} = {i};\n" for i in range(30))


class Attempts(TestCase):
    def setUp(self):
        super().setUp()
        self.module = self.project.load("leet.attempts")
        self.problems = {p.slug: p for p in self.project.load("neetcode.problems").load_problems()}
        self.use("two-sum")

    def use(self, slug):
        """The question that the rest is about, from its first attempt on"""
        self.problem = self.problems[slug]
        self.problem.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.problem.dir / "attempts.md"
        self.path.unlink(missing_ok=True)
        self.minute = 0

    def add(self, result, code="", when=None, what="submit", label="Solution", details="", cases="1/3", **more):
        """Record one, a minute after the one before. Returns its number."""
        self.minute += 1
        when = when or f"2026-12-01 10:{self.minute:02}"
        return self.module.add(self.problem, [self.module.Attempt(when, what, label, result, cases, details=details, sent=code, **more)])

    @property
    def file(self):
        return self.path.read_text()

    @property
    def details(self):
        """What's under each attempt, oldest first"""
        return [attempt.details for attempt in self.module.load(self.problem)[2]]


class TheFile(Attempts):
    def test_what_it_looks_like(self):
        self.add(WRONG, FIRST, details=self.module.block([("Input", "nums = [3,3]\ntarget = 6"), ("Got", "null")]))
        self.add(PASSED, SECOND, what="run", cases="3/3")
        self.add(WRONG, SECOND)
        self.add(ACCEPTED, THIRD, cases="66/66", time="24:10", runtime="2 ms, beats 99%", memory="46 MB, beats 20%")
        self.assertEqual(self.file, """# Attempts: Two Sum

| # | When             | What   | Code     | Result         | Cases | Your time | Runtime         | Memory           |
|---|------------------|--------|----------|----------------|-------|-----------|-----------------|------------------|
| 4 | 2026-12-01 10:04 | submit | Solution | ✓ Accepted     | 66/66 | 24:10     | 2 ms, beats 99% | 46 MB, beats 20% |
| 3 | 2026-12-01 10:03 | submit | Solution | ✗ Wrong Answer | 1/3   |           |                 |                  |
| 2 | 2026-12-01 10:02 | run    | Solution | ✓ Passed       | 3/3   |           |                 |                  |
| 1 | 2026-12-01 10:01 | submit | Solution | ✗ Wrong Answer | 1/3   |           |                 |                  |

## 3: Wrong Answer

**What fixed it**

```diff
 class Solution {
     int[] twoSum(int[] nums, int target) {
-        int a = 1;
+        int a = 0;
         int b = 2;
         return nums;
     }
 }
```

## 1: Wrong Answer

```text
Input: nums = [3,3]
       target = 6
Got:   null
```

**What you changed next**

```diff
 class Solution {
     int[] twoSum(int[] nums, int target) {
         int a = 1;
         int b = 2;
-        return null;
+        return nums;
     }
 }
```
""")

    def test_a_file_from_before_the_stopwatch(self):
        old = """# Attempts: Two Sum

mine

| # | When             | What   | Code     | Result         | Cases | Runtime         | Memory           |
|---|------------------|--------|----------|----------------|-------|-----------------|------------------|
| 2 | 2026-12-01 10:02 | submit | website  | ✓ Accepted     | 66/66 | 2 ms, beats 99% | 46 MB, beats 20% |
| 1 | 2026-12-01 10:01 | submit | Solution | ✗ Wrong Answer | 1/3   |                 |                  |

## 1: Wrong Answer

also mine
"""
        self.path.write_text(old)
        first, second = self.module.load(self.problem)[2]
        self.assertEqual((first.time, first.runtime, first.memory), ("", "", ""))
        self.assertEqual((second.time, second.runtime, second.memory), ("", "2 ms, beats 99%", "46 MB, beats 20%"))
        self.assertEqual(self.file, old)  # reading it changes nothing
        self.add(PASSED, when="2026-12-02 10:00", time="6:02", cases="3/3")
        self.assertEqual(self.file, """# Attempts: Two Sum

mine

| # | When             | What   | Code     | Result         | Cases | Your time | Runtime         | Memory           |
|---|------------------|--------|----------|----------------|-------|-----------|-----------------|------------------|
| 3 | 2026-12-02 10:00 | submit | Solution | ✓ Passed       | 3/3   | 6:02      |                 |                  |
| 2 | 2026-12-01 10:02 | submit | website  | ✓ Accepted     | 66/66 |           | 2 ms, beats 99% | 46 MB, beats 20% |
| 1 | 2026-12-01 10:01 | submit | Solution | ✗ Wrong Answer | 1/3   |           |                 |                  |

## 1: Wrong Answer

also mine
""")
        for damaged in (old.replace("| website ", "| website | extra "), old.replace("| 66/66 ", "")):
            self.path.write_text(damaged)
            with self.assertRaisesRegex(SystemExit, "so I left the file alone"):
                self.add(PASSED)
            self.assertEqual(self.file, damaged)

    def test_attempts_are_sorted_by_time(self):
        self.assertEqual(self.add(WRONG, when="2026-12-01 10:00", details="one"), 1)
        self.assertEqual(self.add(PASSED, when="2026-12-02 10:00"), 2)
        self.assertEqual(self.add(WRONG, when="2026-12-01 12:00", details="between"), 2)  # from the website
        self.assertEqual(self.add(WRONG, when="2026-12-02 10:00", details="same minute"), 4)
        self.assertEqual(self.details, ["one", "between", "", "same minute"])

    def test_what_you_write_in_it_stays(self):
        self.add(WRONG, FIRST)
        self.add(WRONG, SECOND)
        self.path.write_text(self.file.replace("# Attempts: Two Sum\n", "# Attempts: Two Sum\n\nabove the table\n")
                             .replace("\n## 2:", "\nbelow the table\n\n## 2:") + "\nforgot duplicates\n\n### Why\n- too fast\n")
        self.add(ACCEPTED, THIRD)
        self.assertRegex(self.file, r"^# Attempts: Two Sum\n\nabove the table\n\n\|")
        self.assertIn("|\n\nbelow the table\n\n## 2:", self.file)
        self.assertTrue(self.file.endswith("```\n\nforgot duplicates\n\n### Why\n- too fast\n"), self.file)
        self.assertEqual(self.file.count("above the table"), 1)

    def test_a_damaged_file_is_left_alone(self):
        for _ in range(3):
            self.add(WRONG, details="why")
        good = self.file
        for name, damaged in (("a strange row", good.replace("| 2026-12-01 10:02", "| yesterday       ")),
                              ("a number twice", good.replace("| 3 |", "| 2 |")),
                              ("a row is gone", "\n".join(line for line in good.split("\n") if "| 1 |" not in line))):
            with self.subTest(name):
                self.path.write_text(damaged)
                with self.assertRaisesRegex(SystemExit, "so I left the file alone"):
                    self.add(PASSED)
                self.assertEqual(self.file, damaged)

    def test_text_that_looks_like_the_file_itself(self):
        nasty = self.module.block([("Input", "## 3: not a heading\n```\n| 1 | not | a row |"), ("Got", "9" * 5000)])
        code = "class Solution {\n/*\n## 1: not a heading\n```\n**What fixed it**\n*/\n    int x;\n}"
        self.add(WRONG, code, details=nasty)
        self.add(WRONG, code.replace("int x", "int y"))
        self.add(ACCEPTED, code.replace("int x", "int z"))
        details = self.details
        self.assertEqual(len(details), 3)
        self.assertTrue(details[0].startswith(nasty))
        self.assertIn("(5,000 characters)", details[0])
        self.assertIn("````diff\n", details[0])  # a longer fence than the one in the code
        self.assertIn("-    int x;\n+    int y;", details[0])
        self.assertIn("-    int y;\n+    int z;", details[1])


class CodeUnderAFailure(Attempts):
    def test_it_is_kept_until_the_next_attempt(self):
        self.add(WRONG, FIRST)
        self.assertEqual(self.details, [f"**The code that failed**\n\n```java\n{FIRST}```"])

    def test_passing_the_examples_is_not_a_fix_yet(self):
        self.add(WRONG, FIRST)
        self.add(PASSED, SECOND, what="run")
        self.assertTrue(self.details[0].startswith("**What you changed next**"))
        self.add(ACCEPTED, THIRD)  # and now it is, from the failure to here
        self.assertTrue(self.details[0].startswith("**What fixed it**"))
        self.assertIn("-        int a = 1;\n+        int a = 0;\n", self.details[0])
        self.assertIn("-        return null;\n+        return nums;\n", self.details[0])
        fixed = self.file.partition("## 1:")[2]
        self.add(ACCEPTED, FIRST)  # what you polish afterwards says nothing about the failure
        self.assertEqual(self.file.partition("## 1:")[2], fixed)

    def test_the_same_code_again_is_kept_once(self):
        self.add(WRONG, FIRST, what="run")
        self.add(WRONG, FIRST)
        self.assertEqual(self.details[0], "*Same code as the next attempt.*")
        self.assertIn(FIRST, self.details[1])

    def test_a_rewrite_is_not_shown_as_a_diff(self):
        self.add(WRONG, FIRST)
        self.add(ACCEPTED, LONG)
        self.assertEqual(self.details[0], f"**The code that failed, before a rewrite**\n\n```java\n{FIRST}```")

    def test_other_spacing_is_not_a_change(self):
        self.add(WRONG, FIRST)
        self.add(ACCEPTED, FIRST.replace("    ", "\t").replace("\n", "\n\n"))
        self.assertTrue(self.details[0].startswith("**The code that failed**"))

    def test_variants_and_revisions_are_not_mixed_up(self):
        self.add(WRONG, FIRST, label="hashmap")
        self.add(ACCEPTED, SECOND, label="stack")
        self.assertTrue(self.details[0].startswith("**The code that failed**"))
        self.add(ACCEPTED, SECOND, label="hashmap")
        self.assertTrue(self.details[0].startswith("**What fixed it**"))

    def test_leetcodes_comment_is_left_out(self):
        self.add(WRONG, "/**\n * Definition for singly-linked list.\n * public class ListNode { }\n */\n" + FIRST)
        self.assertEqual(self.details, [f"**The code that failed**\n\n```java\n{FIRST}```"])

    def test_long_code_that_failed_again_is_folded(self):
        self.add(WRONG, LONG)
        self.add(WRONG, LONG.replace("a5 = 5", "a5 = 0"))
        self.assertEqual(self.details[0], """**What you changed next**

```diff
@@ 4 unchanged lines @@
         int a2 = 2;
         int a3 = 3;
         int a4 = 4;
-        int a5 = 5;
+        int a5 = 0;
         int a6 = 6;
         int a7 = 7;
         int a8 = 8;
@@ 23 unchanged lines @@
```""")
        self.add(ACCEPTED, LONG.replace("a5 = 5", "a5 = 1"))
        self.assertNotIn("unchanged", self.details[1])  # the last one shows all of it
        self.assertIn("@@ 4 unchanged lines @@", self.details[0])


class TheCurve(Attempts):
    """How everyone's runtimes are spread, with a mark under your own"""

    def curve(self, points, mine):
        shares = {"distribution": [[str(ms), share] for ms, share in points]}
        return "\n" + self.module.curve(json.dumps(shares), mine)

    def test_a_bar_for_each_value(self):
        self.assertEqual(self.curve([(0, 80), (1, 5), (2, 0.05), (4, 40)], 2), """
██
██
██          ▄▄
██          ██
██ ▂▂ ▁▁    ██
0  1  2  3  4 ms
      ▲ you""")

    def test_many_values_share_bars(self):
        chart = self.curve([(20 + i, 30 / (1 + abs(i - 14))) for i in range(75)], 58)
        rows = chart.strip("\n").split("\n")
        self.assertEqual(len(rows), 7)
        self.assertLessEqual(max(map(len, rows)), 48)
        self.assertRegex(rows[5], "^20 ms +94 ms$")
        self.assertEqual(rows[6], " " * 19 + "▲ you")

    def test_a_runtime_outside_of_it(self):
        points = [(20 + i, 1) for i in range(60)]
        self.assertTrue(self.curve(points, 2400).endswith("▲ you (off the chart)"))
        self.assertTrue(self.curve(points, 3).endswith("\n▲ you (off the chart)"))

    def test_little_to_show(self):
        self.assertEqual(self.curve([(0, 99.9)], 0), "\n██\n██\n██\n██\n██\n0 ms\n▲ you")
        self.assertEqual([self.module.curve(nothing, 3) for nothing in ("", None, '{"distribution": []}')], [""] * 3)


class Statistics(Attempts):
    def test_all_of_it(self):
        today = datetime.date.today()
        long_ago = today - datetime.timedelta(days=40)
        for slug, day, results in (("two-sum", long_ago, [WRONG, SLOW, WRONG, ACCEPTED]), ("design-hashset", today, [ACCEPTED]),
                                   ("reverse-linked-list", today, [WRONG])):
            self.use(slug)
            self.add(PASSED, what="run", when=f"{day} 09:00")
            for hour, result in enumerate(results, 10):
                self.add(result, when=f"{day} {hour}:00", time=f"{hour}:30" if slug == "two-sum" else "")
        self.assertEqual(self.module.statistics(self.problems.values()), """# Statistics

- 3 questions submitted, 2 accepted, 1 of them on the first try
- 6 submissions, 2 accepted (33%)
- 3 runs on the example cases

## Why submissions failed

| Result              | Times | Share |
|---------------------|-------|-------|
| Wrong Answer        | 3     | 75%   |
| Time Limit Exceeded | 1     | 25%   |

## By module

| Module             | Questions | First try | Tries until accepted, on average |
|--------------------|-----------|-----------|----------------------------------|
| arrays_and_hashing | 2         | 1         | 2.5                              |
| linked_list        | 1         | 0         |                                  |

## By question, longest since accepted first

| Question                          | Difficulty | Last accepted | Your time | Tries until accepted | Submissions | Failed with                             |
|-----------------------------------|------------|---------------|-----------|----------------------|-------------|-----------------------------------------|
| linked_list/reverse_linked_list   | Easy       | not yet       |           | -                    | 1           | 1x Wrong Answer                         |
| arrays_and_hashing/two_sum        | Easy       | 40 days ago   | 13:30     | 4                    | 4           | 2x Wrong Answer, 1x Time Limit Exceeded |
| arrays_and_hashing/design_hashset | Easy       | today         |           | 1                    | 1           |                                         |""")

    def test_your_times_from_the_first_solution_to_the_last_revision(self):
        for label, result, time in (("Solution", WRONG, "30:00"), ("Solution", ACCEPTED, "41:10"),
                                    ("Solution", ACCEPTED, "55:00"),  # polishing says nothing about solving
                                    ("website", ACCEPTED, ""), ("revise 2026-12-02", ACCEPTED, "12:30"),
                                    ("revise 2026-12-03", PASSED, "9:00"), ("revise 2026-12-04", ACCEPTED, "8:05")):
            self.add(result, label=label, time=time, what="run" if result == PASSED else "submit")
        self.assertIn("| 41:10 → 12:30 → 8:05 |", self.module.statistics(self.problems.values()))

    def test_without_submissions(self):
        self.add(PASSED, what="run")
        self.assertEqual(self.module.statistics(self.problems.values()), "No submissions recorded yet, only 1 run.")
