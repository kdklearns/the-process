"""attempts.md: the file itself. The same functions write it for run -l, submit and stats."""

import datetime
import itertools
import json
import re
import subprocess
import sys
import time
from collections import Counter

from harness import REPO, TestCase, dice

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
        self.add(ACCEPTED, THIRD, cases="66/66", time="24m 10s", runtime="2 ms, beats 99%", memory="46 MB, beats 20%")
        self.assertEqual(self.file, """# Attempts: Two Sum

| # | When             | What   | Code     | Result         | Cases | Your time | Runtime         | Memory           |
|---|------------------|--------|----------|----------------|-------|-----------|-----------------|------------------|
| 4 | 2026-12-01 10:04 | submit | Solution | ✓ Accepted     | 66/66 | 24m 10s   | 2 ms, beats 99% | 46 MB, beats 20% |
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
        self.add(PASSED, when="2026-12-02 10:00", time="6m 02s", cases="3/3")
        self.assertEqual(self.file, """# Attempts: Two Sum

mine

| # | When             | What   | Code     | Result         | Cases | Your time | Runtime         | Memory           |
|---|------------------|--------|----------|----------------|-------|-----------|-----------------|------------------|
| 3 | 2026-12-02 10:00 | submit | Solution | ✓ Passed       | 3/3   | 6m 02s    |                 |                  |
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

    def test_times_from_before_the_bursts(self):
        """They looked like a clock: 24:10"""
        for old, new in (("24:10", "24m 10s"), ("0:55", "55s"), ("1:02:33", "1h 02m 33s"), ("7:06", "7m 06s"), ("10:00:01", "10h 00m 01s"),
                         ("45m 21s [15m, 20m, 10m]", "45m 21s [15m, 20m, 10m]"), ("55s", "55s"), ("", "")):
            self.use("two-sum")
            self.add(ACCEPTED, time=old)
            self.assertEqual(self.module.load(self.problem)[2][0].time, new)
            self.add(PASSED)  # and from the next attempt on, the file says so too
            self.assertIn(f"| {new:<9} |", self.file)
            if old != new:
                self.assertNotIn(old, self.file)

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
        damaged = good.encode() + b"\n\xff\xfe\n"
        self.path.write_bytes(damaged)
        for write in (lambda: self.add(PASSED), lambda: self.module.change_notes(self.problem, [])):
            with self.assertRaisesRegex(SystemExit, "attempts.md isn't text any more, so I left the file alone"):
                write()
            self.assertEqual(self.path.read_bytes(), damaged)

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


class Notes(Attempts):
    """Your own words under an attempt. submit and show both put them there, so neither may undo what the other did."""

    @property
    def made(self):
        return self.module.load(self.problem)[2]

    @property
    def notes(self):
        """Under each attempt, oldest first"""
        return [self.module.note_of(attempt) for attempt in self.made]

    def change(self, *changes):
        """[(number of an attempt, its note, the new one)]"""
        made = self.made
        self.module.change_notes(self.problem, [(made[number - 1], old, new) for number, old, new in changes])

    def from_the_tools(self, details):
        lines = details.split("\n")
        return [lines[i] for i in sorted(self.module.ours(lines)) if lines[i]]

    def test_a_note_goes_under_its_attempt(self):
        self.add(WRONG, FIRST)
        self.add(ACCEPTED, SECOND, details="[On LeetCode](https://leetcode.com/problems/two-sum/submissions/1/)")
        before = self.file
        self.change((2, [], ["Aha! 🙄 `r_max` > *l_max*"]))
        self.assertEqual(self.file, before.replace("/submissions/1/)", "/submissions/1/)\n\n> Aha! 🙄 `r_max` > *l_max*"))
        self.change((1, [], ["forgot | duplicates"]))
        self.assertEqual(self.notes, [["forgot | duplicates"], ["Aha! 🙄 `r_max` > *l_max*"]])
        self.add(PASSED)  # and it stays there
        self.assertEqual(self.notes, [["forgot | duplicates"], ["Aha! 🙄 `r_max` > *l_max*"], []])

    def test_all_your_own_words_are_your_note(self):
        """With or without > in front, but nothing that the tools put there"""
        code = "class Solution {\n/*\n> no note\n*/\n}"
        self.add(WRONG, code, details=self.module.block([("Printed", "> not this either"), ("Got", "a\n> nor this")]))
        self.assertEqual(self.notes, [[]])
        self.path.write_text(self.file + "\n>\n> mine\n>and this\n>\n>   - indented  \n>\n\nno quote\n")
        self.assertEqual(self.notes, [["mine", "and this", "", "  - indented", "", "", "no quote"]])

    def test_only_what_you_changed_is_written(self):
        """The rest stays as you wrote it, to the letter."""
        self.add(WRONG, FIRST)
        yours = "above it\n\n> one\n>\n> two\n\n- a list\n\n```java\n> int a;\n```\nbelow it"
        self.path.write_text(self.file + f"\n{yours}\n")
        before = self.file
        note = ["above it", "", "one", "", "two", "", "- a list", "", "```java", "> int a;", "```", "below it"]
        self.assertEqual(self.notes, [note])
        for was, now, written in (("two", "2", ("> two", "> 2")), ("- a list", "- a map", ("- a list", "> - a map")), ("below it", "", ("\nbelow it", "")),
                                  ("one", "one\nand a half", ("> one", "> one\n> and a half"))):
            new = "\n".join(note).replace(was, now).rstrip("\n").split("\n")
            self.change((1, note, new))
            self.assertEqual(self.notes, [new])
            self.assertEqual(self.file, before.replace(yours, yours.replace(*written)))
            self.change((1, new, note))
            self.assertEqual(self.notes, [note])
            self.path.write_text(before)
        self.change((1, note, [line.replace("int a;", "int b;") for line in note]))  # in a block of code, a > would be part of it
        self.assertEqual(self.notes, [[line.replace("int a;", "int b;") for line in note]])
        self.assertIn("\n> ```java\n> > int b;\n> ```\n", self.file)

    def test_moving_it_to_a_later_attempt(self):
        """Also between two that look the same: submitted twice within a minute."""
        for _ in range(2):
            self.add(ACCEPTED, when="2026-12-01 10:01")
        self.change((1, [], ["gist"]))
        self.assertEqual(self.notes, [["gist"], []])
        self.change((1, ["gist"], []), (2, [], ["the gist"]))
        self.assertEqual(self.notes, [[], ["the gist"]])
        self.assertNotIn("## 1:", self.file)  # nothing is left under it

    def test_what_changed_in_the_meantime_stays(self):
        """submit can wait for your answer for hours."""
        self.add(ACCEPTED)
        self.add(ACCEPTED)
        made = self.made
        change = lambda old, new: self.module.change_notes(self.problem, [(made[1], old, new)])
        self.change((2, [], ["written by hand"]))
        change([], ["typed at submit"])
        self.assertEqual(self.notes, [[], ["written by hand", "typed at submit"]])
        change(["something else"], [])  # there's nothing like that to take away
        self.assertEqual(self.notes, [[], ["written by hand", "typed at submit"]])
        self.add(PASSED, when="2026-11-30 09:00", what="run")  # an older one came in, so all numbers went up
        change(["written by hand", "typed at submit"], ["both"])
        self.assertEqual(self.notes, [[], [], ["both"]])
        self.path.write_text(re.sub(r"^\| 3 .*\n|^## 3:.*\n\n.*\n\n?", "", self.file, flags=re.M))  # you threw it out
        change([], ["still here"])
        self.assertEqual(self.notes, [[], ["still here"]])
        self.path.unlink()
        change([], ["nowhere to go"])
        self.assertFalse(self.path.exists() and "nowhere" in self.file)

    def test_many_at_once(self):
        """submit, stats and show write the same file. Whoever comes second goes on with what the first one did."""
        self.add(ACCEPTED, when="2026-12-01 09:00")
        program = ("import sys; sys.path.insert(0, sys.argv[1]); me = int(sys.argv[2])\n"
                   "from leet import attempts\nfrom neetcode import problems\n"
                   "problem = next(p for p in problems.load_problems() if p.slug == 'two-sum')\n"
                   "for i in range(12):\n"
                   "    if me % 2: attempts.add(problem, [attempts.Attempt(f'2026-12-01 1{me}:{i:02}', 'submit', 'Solution', '✗ Wrong Answer', '1/3')])\n"
                   "    else: attempts.change_notes(problem, [(attempts.load(problem)[2][0], [], [f'{me} says {i}'])])\n")
        lib = str(self.project.root / "tools/lib")
        running = [subprocess.Popen([sys.executable, "-B", "-c", program, lib, str(i)], env=self.project.env) for i in range(8)]
        self.assertEqual([process.wait(60) for process in running], [0] * 8)
        self.assertEqual(len(self.made), 1 + 4 * 12)
        self.assertEqual(sorted(self.notes[0]), sorted(f"{me} says {i}" for me in (0, 2, 4, 6) for i in range(12)))
        self.assertEqual([file.name for file in self.path.parent.iterdir() if "attempts" in file.name], ["attempts.md"])

    def test_any_note_under_any_attempt(self):
        """Hundreds of random ones, between everything that can stand under an attempt"""
        die = dice(11)
        words = ("text {}", "- item {}", "> quote {}", "    code {};", "", "", "```", "```java", "~~~", "## {}: heading", "| {} | b |", "日本語 🙄 {}", "T.C. O({})",
                 "**The code that failed**", "\ttab {}  ", "<b>{}</b>", "---")
        tools = ("[On LeetCode](https://leetcode.com/problems/two-sum/submissions/{}/)", "T.C. O({})", "*Same code as the next attempt.*", "**What fixed it**\n\n```diff\n-a\n+{}\n```",
                 "**The code that failed**\n\n````java\n> {}\n```\n````", "```text\nInput: {}\n\n> no note\n```")
        def some(most, of=words):
            return [die.choice(of).format(die.randrange(100)) for _ in range(die.randrange(most))]
        for _ in range(8):
            self.add(die.choice((WRONG, ACCEPTED, PASSED)), die.choice(("", FIRST, SECOND)))
        for turn in range(400):
            number, new = die.randrange(1, 9), self.module.trimmed(some(5))
            if turn % 5 == 0:  # something else of yours under it, with its fences closed
                above, below, made = self.module.load(self.problem)
                text = [line for line in some(8) if not line.startswith(("```", "~~~", "##", "T.C."))] + die.choice(([], ["```java", "> in a block", "```"]))
                parts = ["\n".join(text), *some(4, of=tools)]
                die.shuffle(parts)
                made[number - 1].details = "\n\n".join(parts).strip("\n")
                self.module.save(self.problem, above, below, made)
            before, old = self.made, self.notes
            self.change((number, old[number - 1], new))
            after = self.made
            with self.subTest(turn=turn, old=before[number - 1].details, new=new):
                self.assertEqual(self.notes, [new if i == number else note for i, note in enumerate(old, 1)])
                self.assertEqual(*(self.from_the_tools(attempt.details) for attempt in (before[number - 1], after[number - 1])))
                self.assertEqual([a.details for i, a in enumerate(after, 1) if i != number], [a.details for i, a in enumerate(before, 1) if i != number])
                self.assertEqual([(a.when, a.result, a.cases) for a in after], [(a.when, a.result, a.cases) for a in before])


class Following(Attempts):
    """A note changed in one file, and the other one follows. Here `notes` are those under the attempts, or the one on the page."""

    def some(self, die, lines, most):
        return self.module.trimmed(die.choice(lines) for _ in range(die.randint(0, most)))

    def test_every_change_there_is(self):
        """Thousands of notes from a few words, so the same line is in there twice, in one file or in both. What only this file had
        stays, and no line goes to another attempt."""
        die, count = dice(21), lambda lines: Counter(filter(None, lines))
        for _ in range(20000):
            notes = [self.some(die, ["a", "b", "c", "  d", ""], 4) for _ in range(die.randint(1, 3))]
            flat = sum(notes, [])
            was = flat if die.random() < 0.6 else self.module.trimmed(line for line in flat if die.random() < 0.8) if die.random() < 0.6 else self.some(die, ["a", "b", "e", ""], 4)
            here = list(was)
            for _ in range(die.randint(0, 3)):
                at = die.randint(0, len(here))
                here[at:at + die.randint(0, 2)] = self.some(die, ["a", "b", "new", "newer", ""], 2)
            here, best = self.module.trimmed(here), die.randrange(len(notes))
            after = self.module.follow(notes, was, here, best)
            there, before, now, then = map(count, (flat, was, here, sum(after, [])))
            with self.subTest(notes=notes, was=was, here=here, best=best, after=after):
                self.assertEqual(after, [self.module.trimmed(note) for note in after])
                if here == was:
                    self.assertEqual(after, notes)
                if len(notes) == 1 and was == flat:
                    self.assertEqual(after, [here])  # to the letter
                for line in {*there, *before, *now}:
                    if there[line] >= before[line]:  # less than that: you took it out of this file too
                        gone, new = max(0, before[line] - now[line]), max(0, now[line] - before[line])
                        self.assertEqual(then[line], there[line] - gone + max(0, new - (there[line] - before[line])), line)
                for i, (note, new) in enumerate(zip(notes, after)):
                    for line in {*note} & {*here} - {""}:
                        if there[line] >= before[line] and not any(line in other for j, other in enumerate(notes) if j != i):
                            self.assertIn(line, new)

    def test_one_change_is_the_same_change_there(self):
        """With notes under a few attempts, one line that you change, add, move or take out does just that in its own note."""
        die = dice(22)
        for _ in range(5000):
            count = itertools.count()
            notes = [[f"line {next(count)}" for _ in range(die.randint(0, 4))] for _ in range(die.randint(1, 4))]
            if not (full := [i for i, note in enumerate(notes) if note]):
                continue
            wanted, mine = [list(note) for note in notes], die.choice(full)
            at, change = die.randrange(len(notes[mine])), die.choice(("change", "add below", "take out", "move"))
            if change == "change":  # into one or more, and maybe the next line too
                wanted[mine][at:at + die.randint(1, 2)] = ["new", "", "and more", "and the end"][:die.choice((1, 3, 4))]
            elif change == "add below":
                wanted[mine][at + 1:at + 1] = ["new", "", "and more"][:die.choice((1, 3))]
            elif change == "take out":
                del wanted[mine][at]
            else:
                wanted[mine].insert(die.randint(0, len(wanted[mine]) - 1), wanted[mine].pop(at))
            with self.subTest(change=change, notes=notes, wanted=wanted):
                self.assertEqual(self.module.follow(notes, sum(notes, []), sum(wanted, []), die.randrange(len(notes))), wanted)

    def test_an_empty_line_says_nothing(self):
        """This note has nothing in common with the other file, except that empty line. Then a new one doesn't go into the middle of it."""
        self.assertEqual(self.module.follow([["mine", "", "and more"], []], ["theirs", "", "too"], ["theirs", "", "too", "new"], 1), [["mine", "", "and more"], ["new"]])

    def test_a_line_that_is_there_often(self):
        """3000 lines, all the same. That's the slowest there is."""
        for lines in (["same"] * 3000, [f"line {i % 700}" for i in range(3000)]):
            start = time.monotonic()
            self.assertEqual(self.module.follow([lines[:1500], lines[1500:]], lines, [*lines, "new"]), [lines[:1500], [*lines[1500:], "new"]])
            self.assertLess(time.monotonic() - start, 5)


class Complexity(Attempts):
    def says(self, *comment, methods=("twoSum",)):
        code = "import java.util.*;\n\nclass Solution {\n" + "\n".join(f"    {line}" for line in comment) \
            + "\n    public int[] twoSum(int[] nums, int target) {\n        // T.C. O(no), because it's inside\n        return null;\n    }\n}\n"
        return self.module.complexity(code, methods)

    def test_the_ways_to_write_it(self):
        for comment, said in (
            (["// T.C. O(N), S.C. O(1)"], "T.C. O(N), S.C. O(1)"),
            (["// T.C. O(N * K * logK), S.C. O(N * K), where 'K' is length of longest string"],
             "T.C. O(N * K * logK), S.C. O(N * K), where 'K' is length of longest string"),
            (["// T.C. - O(nlogn)"], "T.C. O(nlogn), S.C. ?"),
            (["// TC: O(n), SC: O(1)."], "T.C. O(n), S.C. O(1)"),
            (["// tc = O(n^2); sc = O(n)"], "T.C. O(n^2), S.C. O(n)"),
            (["// Time complexity: O(M + N) expected, space complexity: O(min(M, K))"], "T.C. O(M + N) expected, S.C. O(min(M, K))"),
            (["/* T.C. O(N), S.C. O(1) */"], "T.C. O(N), S.C. O(1)"),
            (["/**", " * Two pointers.", " * T.C. O(N)", " * S.C. O(1)", " */"], "T.C. O(N), S.C. O(1)"),
            (["// T.C. O(N)", "// S.C. O(1)", "// uses Boyer-Moore"], "T.C. O(N), S.C. O(1)"),
            (["// two pointers. T.C. O(N), S.C. O(1)", "@SuppressWarnings(\"x\")", ""], "T.C. O(N), S.C. O(1)"),
            (["// T.C. O(N + (N − K)K), S.C. O(N)"], "T.C. O(N + (N − K)K), S.C. O(N)"),
        ):
            with self.subTest(comment[0]):
                self.assertEqual(self.says(*comment), said)

    def test_what_says_nothing_about_it(self):
        for comment in ([], ["// etc. O(n)"], ["// T.C. to be done"], ["// S.C. O(1)"], ["// T.C. O(N), S.C. O(1)", "int helper = 1;"], ["/* open"]):
            with self.subTest(comment):
                self.assertEqual(self.says(*comment), "")

    def test_which_one_if_there_are_several(self):
        code = """class Solution {
    // T.C. O(helper), S.C. O(1)
    int helper(int x) { return x; }

    // T.C. O(asked), S.C. O(1)
    public int answer(int[] nums) { return helper(1); }
}"""
        self.assertEqual(self.module.complexity(code, ["answer"]), "T.C. O(asked), S.C. O(1)")
        self.assertEqual(self.module.complexity(code, ["Solution", "nothing"]), "T.C. O(helper), S.C. O(1)")
        design = "// T.C. O(1), S.C. O(N)\nclass MyHashSet {\n    // T.C. O(add), S.C. O(1)\n    public void add(int key) { }\n}"
        self.assertEqual(self.module.complexity(design, ["MyHashSet", "add"]), "T.C. O(1), S.C. O(N)")

    def test_your_own_code(self):
        """Whatever is in src, it never stumbles, and finds what is there."""
        found = {}
        for file in (REPO / "src/main/java").rglob("*.java"):
            text = file.read_text()
            found[file.name] = self.module.complexity(text)
            if not re.search(r"\bT\.? ?C\b|time complexity", text, re.I):
                self.assertEqual(found[file.name], "", file)
        self.assertTrue(all(re.fullmatch(r"(T\.C\. O.*, S\.C\. .*)?", said) for said in found.values()), found)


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
                self.add(result, when=f"{day} {hour}:00", time=f"{hour}m 30s" if slug == "two-sum" else "")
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
| arrays_and_hashing/two_sum        | Easy       | 40 days ago   | 13m 30s   | 4                    | 4           | 2x Wrong Answer, 1x Time Limit Exceeded |
| arrays_and_hashing/design_hashset | Easy       | today         |           | 1                    | 1           |                                         |""")

    def test_your_times_from_the_first_solution_to_the_last_revision(self):
        for label, result, time in (("Solution", WRONG, "30m 00s"), ("Solution", ACCEPTED, "41m 10s [20m, 21m]"),
                                    ("Solution", ACCEPTED, "55m 00s"),  # polishing says nothing about solving
                                    ("website", ACCEPTED, ""), ("revise 2026-12-02", ACCEPTED, "12m 30s"),
                                    ("revise 2026-12-03", PASSED, "9m 00s"), ("revise 2026-12-04", ACCEPTED, "8m 05s")):
            self.add(result, label=label, time=time, what="run" if result == PASSED else "submit")
        self.assertIn("| 41m 10s → 12m 30s → 8m 05s |", self.module.statistics(self.problems.values()))

    def test_without_submissions(self):
        self.add(PASSED, what="run")
        self.assertEqual(self.module.statistics(self.problems.values()), "No submissions recorded yet, only 1 run.")
