"""show: the page of a day, that it's right and that what you write in it stays. Weeks and months: test_report.py."""

import dataclasses
import datetime
import difflib
import itertools
import json
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from unittest import mock

from harness import dice
from test_track import QUESTION, STOPWATCH, FOLDER, Track

LOG = "journal/log"
PAGE = f"{LOG}/2026/11/13th_NOV_2026.md"
DAY = datetime.date(2026, 11, 13)
MODULES = "main/neetcode_250"
TWO_SUM = f"{MODULES}/m_01_arrays_and_hashing/q_04_two_sum"
PALINDROME = "neetcode_250/m_02_two_pointers/q_02_valid_palindrome"
REVERSE = "neetcode_250/m_05_linked_list/q_01_reverse_linked_list"


class Show(Track):
    def setUp(self):
        super().setUp()
        self.project.set_time("2026-11-13 22:55")

    def attempts(self, folder, *rows, notes=None):
        """[("13:45", "submit", "Solution", "✓ Accepted")], and what's under them: {number: text}"""
        lines = ["# Attempts", "", "| # | When             | What   | Code | Result | Cases | Your time | Runtime | Memory |",
                 "|---|------------------|--------|------|--------|-------|-----------|---------|--------|"]
        for number, (when, what, code, result) in reversed(list(enumerate(rows, 1))):
            lines.append(f"| {number} | {when if '-' in when else f'2026-11-13 {when}'} | {what} | {code} | {result} | 1/1 | | | |")
        for number, text in sorted((notes or {}).items(), reverse=True):
            lines += ["", f"## {number}: x", "", text]
        self.project.write(f"{folder}/attempts.md", "\n".join(lines) + "\n")

    def comment(self, text, file=f"{TWO_SUM}/Solution.java"):
        """Above the method, in the place of the one that's there"""
        code = re.sub(r"^ *// T\.C\..*\n", "", self.project.read(file), flags=re.M)
        self.project.write(file, re.sub(r"^(?=    \w.*[({;]$)", f"    // {text}\n", code, count=1, flags=re.M))

    def page(self, path=PAGE):
        return self.project.read(path)

    def visible(self, path=PAGE):
        """What GitHub shows"""
        return self.page(path).partition("<!--")[0]

    def times(self, path=PAGE):
        return self.page(path).partition("<!--")[2].splitlines()[1:-1]

    def saved(self, before=None, file=PAGE):
        """:w in nvim, without nvim. `before` is the file as you saw it, if you've changed it since. Returns what show says."""
        return self.saved_both({file: self.project.read(file) if before is None else before})

    def saved_both(self, before):
        """The same with more than one file: {file: what you saw}"""
        self.project.write("before", json.dumps({str(self.project.path(file)): text for file, text in before.items()}))
        return self.says(f"show --saved < {self.project.path('before')}", code=0)

    def open(self, command="show today", work_model=None):
        if work_model is None:
            self.says("show today", code=0)
            self.project.replace(PAGE, 'work model: ""', 'work model: "home"')
        self.command(command)
        if work_model:
            self.see("where did you work\\? Esc skips this")
            self.pick(work_model)
        self.cursor_in("13th_NOV_2026.md")

    def quit(self):
        self.type(":qa!")
        self.back()

    def save(self):
        """:w in nvim, and wait until show is done with it. Only then nvim does what you type next."""
        self.saves = getattr(self, "saves", 0) + 1
        self.type(":w")
        self.type(f":echo 'save {self.saves} is done'")
        self.see(f"^save {self.saves} is done$")


class ThePage(Show):
    def test_a_whole_day(self):
        self.book(("09:10", "solve", QUESTION), ("09:35", "stop", "09:10"), ("09:50", "solve", QUESTION), ("10:05", "stop", "09:50"),
                  ("10:05", "solve", f"{PALINDROME}/Solution"), ("10:25", "solve", f"{PALINDROME}/constant_space/Solution"),
                  ("10:55", "track", "core-java\tL28 wildcards"), ("11:40", "stop", "10:55"),
                  ("14:00", "track", "core-java\tL28 wildcards"), ("14:20", "track", "the-process\tdrafting notes"), ("15:00", "stop", "14:20"),
                  ("20:00", "track", "core-java\tL29"), ("20:03", "stop", "20:00"))
        self.attempts(TWO_SUM, ("09:30", "run", "Solution", "✗ Wrong Answer"), ("09:34", "submit", "Solution", "✗ Wrong Answer"),
                      ("10:05", "submit", "Solution", "✓ Accepted"), ("10:06", "submit", "Solution", "✓ Accepted"),
                      notes={3: "[On LeetCode](x)\n\nT.C. O(N), S.C. O(N)\n\n> Aha! The complement."})
        self.attempts(f"main/{PALINDROME}", ("10:20", "submit", "Solution", "✓ Accepted"), ("10:40", "submit", "constant_space", "✗ Wrong Answer"))
        self.project.write("journal/log/2026/11/12th_NOV_2026.md", '---\ndate: 12-11-2026\nauthor: "Some One"\nwork model: "home"\n---\n\n# 12\n')
        self.says("show today", code=0)
        self.assertEqual(self.page(), """---
date: 13-11-2026
author: "Some One"
work model: ""
---

# 13<sup>th</sup> November 2026

**3h 18m** between 09:10 and 20:03

```text
                    9   11  13  15  17  19
the-process  2h 10m  66%
  Two Sum           ██▌····················     40m
  Valid Palindrome
    solution        ··█····················     20m
    constant_space  ··▐█···················     30m
  drafting notes    ··········▐█···········     40m
core-java  1h 08m  34%
  L28 wildcards     ···▐█▌····█············  1h 05m
  L29               ······················▌      3m
```

## the-process

Arrays and Hashing: 1 question · Two Pointers: 1 question, 2 solutions

### Two Sum
Easy · ✓ 2 tries · 40m of 15m [25m, 15m] · T.C. O(N), S.C. O(N)
> Aha! The complement.

### Valid Palindrome
Easy · ✓ 1 try · 20m of 15m · T.C. ?

### Valid Palindrome / constant_space
Easy · ✗ 1 try · 30m of 15m

### drafting notes
40m

## core-java

### L28 wildcards
1h 05m [45m, 20m]

### L29
3m

## Notes

<!-- clock: the exact times. Change one here if it's wrong, and show does the rest.
09:10:00  09:35:00  solve  neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution
09:50:00  10:05:00  solve  neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution
10:05:00  10:25:00  solve  neetcode_250/m_02_two_pointers/q_02_valid_palindrome/Solution
10:25:00  10:55:00  solve  neetcode_250/m_02_two_pointers/q_02_valid_palindrome/constant_space/Solution
10:55:00  11:40:00  track  core-java  L28 wildcards
14:00:00  14:20:00  track  core-java  L28 wildcards
14:20:00  15:00:00  track  the-process  drafting notes
20:00:00  20:03:00  track  core-java  L29
-->
""")
        before = self.page()
        self.assertEqual(self.says("show today", code=0), before.partition("\n\n<!--")[0] + "\n")  # for you to read, so without the times
        self.says("show week", code=0)
        self.assertEqual(self.page(), before)  # painting it again changes nothing

    def test_questions_that_were_never_on_the_clock(self):
        """You forgot Ctrl+T, and this way you see it the same evening."""
        self.attempts(TWO_SUM, ("09:30", "submit", "Solution", "✓ Accepted"))
        self.says("show today", "**no time** on the clock", "Easy · ✓ 1 try · no time · T.C. ?", "  Two Sum  no time", code=0)
        self.book(("10:00", "track", "core-java\tL28"), ("11:00", "stop", "10:00"))
        self.says("show today", "**1h 00m** between 10:00 and 11:00", "  Two Sum  ··  no time", "  L28      █▌   1h 00m"[:12], code=0)

    def test_a_revision(self):
        self.book(("09:00", "solve", f"{REVERSE}/revise/2026_11_13_Revision"), ("09:10", "solve", f"{REVERSE}/revise/2026_02_02_Revision"),
                  ("09:30", "solve", f"{REVERSE}/stack/Solution"), ("10:00", "stop", "09:30"))
        self.project.write(f"main/{REVERSE}/revise/2026_11_13_Revision.java", "class _2026_11_13_Revision { int x; }")
        self.attempts(f"main/{REVERSE}", ("09:09", "submit", "revise 2026-11-13", "✓ Accepted"), ("09:59", "submit", "stack", "✓ Accepted"))
        self.says("show today", "Linked List: 1 question, 1 revision", "### Reverse Linked List / revision\nEasy · ✓ 1 try · 10m of 15m · T.C. ?",
                  "### Reverse Linked List / revision of 2026-02-02\nEasy · not submitted · 20m of 15m", "### Reverse Linked List / stack\n", code=0)

    def test_the_website_does_not_say_which_solution(self):
        """You were at the one that was on the clock then."""
        self.book(("09:00", "solve", f"{PALINDROME}/Solution"), ("09:20", "solve", f"{PALINDROME}/constant_space/Solution"), ("10:00", "stop", "09:20"))
        self.attempts(f"main/{PALINDROME}", ("09:15", "submit", "website", "✗ Wrong Answer"), ("09:20", "submit", "website", "✓ Accepted"),
                      ("09:40", "submit", "website", "✗ Wrong Answer"), ("09:50", "submit", "website", "✗ Wrong Answer"), ("10:00", "submit", "website", "✓ Accepted"))
        self.says("show today", "### Valid Palindrome\nEasy · ✓ 2 tries", "### Valid Palindrome / constant_space\nEasy · ✓ 3 tries", code=0)

    def test_the_complexity_comes_from_your_code_or_from_you(self):
        """What you write on the page or in attempts.md goes first. For those two, see test_notes.py."""
        self.book(("09:00", "solve", QUESTION), ("09:30", "stop", "09:00"))
        self.attempts(TWO_SUM, ("09:30", "submit", "Solution", "✓ Accepted"))
        self.says("show today", " · T.C. ?\n", code=0)
        self.project.replace(f"{TWO_SUM}/Solution.java", "    public int[]", "    // T.C. O(code), S.C. O(1)\n    public int[]")
        self.says("show today", " · T.C. O(code), S.C. O(1)\n", code=0)
        self.project.replace(f"{TWO_SUM}/Solution.java", "O(code)", "O(newer)")
        self.says("show today", " · T.C. O(newer), S.C. O(1)\n", code=0)
        self.project.replace(PAGE, "O(newer)", "O(mine)")
        self.says("show today", " · T.C. O(mine), S.C. O(1)\n", code=0)
        self.project.replace(f"{TWO_SUM}/Solution.java", "O(newer)", "O(newest)")
        self.says("show today", " · T.C. O(mine), S.C. O(1)\n", code=0)

    def test_what_is_still_going_on(self):
        self.book(("22:00", "track", "core-java\tL28"))
        self.says("show today", "**55m** between 22:00 and 22:55", code=0)
        self.assertRegex(self.times()[0], r"^22:00:00  22:55:\d\d\+ track  core-java  L28$")
        self.project.set_time("2026-11-13 23:30")
        self.says("track", code=0)
        self.says("show today", "**1h 30m** between 22:00 and 23:30", code=0)
        self.assertRegex(self.times()[0], r"^22:00:00  23:30:\d\d  track  core-java  L28$")

    def test_a_question_that_is_running_in_nvim(self):
        start = time.time() - 600
        self.project.path("python/ahead").unlink()
        self.project.write(f"{FOLDER}/{datetime.date.today():%Y-%m}", f"{start:.3f}\tsolve\t{QUESTION}\n")
        self.project.write(STOPWATCH, f"600.0 running {time.time():.1f}\n")
        self.says("show today", "10m of 15m", code=0)
        self.project.write(STOPWATCH, f"600.0 running {start + 240:.1f}\n")  # nvim was killed after 4 minutes
        self.says("show today", "4m of 15m", code=0)

    def test_nothing_yet(self):
        self.says("show today", "there's nothing for today yet. Ctrl+T starts the clock on a question, and track on everything else", code=1)
        self.says("show 5 nov", "there's nothing on 5 November 2026.", code=1)
        self.says("show week", "there's nothing in 9 to 15 November 2026 yet", code=1)
        self.says("show november", "there's nothing in November 2026 yet", code=1)
        self.assertFalse(self.project.path(LOG).exists())

    def test_seconds_do_not_count(self):
        """A Ctrl+T by mistake isn't something you did."""
        self.book(("09:00", "track", "core-java\tL28"), ("2026-11-13 09:00:20", "stop", "09:00"), ("10:00", "track", "core-java\tL29"), ("10:30", "stop", "10:00"))
        self.assertNotIn("L28", self.visible() if self.says("show today", code=0) else "")
        self.assertEqual(len(self.times()), 2)

    def test_long_names_and_strange_ones(self):
        self.book(("09:00", "track", "core-java\t" + "very long " * 20 + "end"), ("09:30", "track", "core-java\t| a | <b> *c* `d` 日本"), ("10:00", "stop", "09:30"))
        self.says("show today", "  very long very long very long very lo…  █·  30m\n  | a | <b> *c* `d` 日本                  ·█  30m\n", code=0)
        before = self.page()
        self.says("show today", code=0)
        self.assertEqual(self.page(), before)

    def test_a_question_whose_folder_is_gone(self):
        self.book(("09:00", "solve", "neetcode_250/m_01_arrays_and_hashing/q_99_not_there/Solution"), ("09:30", "stop", "09:00"),
                  ("10:00", "solve", "some/where/Else"), ("10:30", "stop", "10:00"), ("11:00", "solve", "data_structures/linked_list/singly_linked_list/MyLinkedList"),
                  ("11:30", "stop", "11:00"))
        self.says("show today", "### not there\n30m", "### Else\n30m", "### singly linked list / MyLinkedList\n30m", code=0)

    def test_two_hundred_bursts(self):
        begin = datetime.datetime(2026, 11, 13, 5)
        lines = []
        for i in range(200):
            at = begin + datetime.timedelta(minutes=5 * i)
            lines += [(f"{at:%Y-%m-%d %H:%M}", "track", f"core-java\tthing {i % 7}"), (f"{at + datetime.timedelta(minutes=4):%Y-%m-%d %H:%M}", "stop", f"{at:%Y-%m-%d %H:%M}")]
        self.book(*lines)
        self.says("show today", "**13h 20m** between 05:00 and 21:39", code=0)


class WhichDay(Show):
    def test_it_ends_at_four_in_the_morning(self):
        self.book(("23:30", "track", "core-java\tL28"), ("2026-11-14 00:40", "stop", "23:30"), ("2026-11-14 04:05", "track", "core-java\tL29"),
                  ("2026-11-14 04:35", "stop", "2026-11-14 04:05"))
        self.project.set_time("2026-11-14 00:50")
        self.assertIn("**1h 10m** between 23:30 and 00:40", self.says("show today", code=0))
        self.assertIn("  L28  ·██▌  1h 10m\n", self.visible())
        self.project.set_time("2026-11-14 05:00")
        self.assertIn("### L29", self.says("show today", code=0))
        self.assertIn("### L28", self.says("show yesterday", code=0))

    def test_all_through_the_night(self):
        """Then both days get their part."""
        self.book(("22:00", "track", "core-java\tL28"), ("2026-11-14 06:30", "stop", "22:00"))
        self.project.set_time("2026-11-14 07:00")
        self.says("show 13 nov", "**6h 00m** between 22:00 and 04:00", code=0)
        self.says("show 14 nov", "**2h 30m** between 04:00 and 06:30", code=0)
        for day in ("13", "14"):
            before = self.page(f"{LOG}/2026/11/{day}th_NOV_2026.md")
            self.says(f"show {day} nov", code=0)
            self.assertEqual(self.page(f"{LOG}/2026/11/{day}th_NOV_2026.md"), before)

    def test_days_you_forgot(self):
        """There's no command that has to be the last one of the day."""
        self.book(("2026-11-09 09:00", "track", "core-java\tL28"), ("2026-11-09 10:00", "stop", "2026-11-09 09:00"),
                  ("2026-11-11 23:00", "track", "core-java\tL29"), ("2026-11-12 01:00", "stop", "2026-11-11 23:00"))
        self.attempts(TWO_SUM, ("2026-11-10 09:30", "submit", "Solution", "✓ Accepted"), ("2026-11-02 09:30", "submit", "Solution", "✓ Accepted"))
        self.says("show week", "9 to 15 November 2026: 3h 00m on 2 days", code=0)
        found = sorted(file.name for file in self.project.path(LOG).rglob("*.md"))
        self.assertEqual(found, ["09th_NOV_2026.md", "10th_NOV_2026.md", "11th_NOV_2026.md"])  # not the 2nd: that was before the clock

    def test_a_page_that_is_finished_is_left_alone(self):
        self.book(("2026-11-09 09:00", "track", "core-java\tL28"), ("2026-11-09 10:00", "stop", "2026-11-09 09:00"))
        self.says("show week", code=0)
        file = self.project.path(f"{LOG}/2026/11/09th_NOV_2026.md")
        file.write_text(file.read_text().replace("## Notes\n", "##   Notes\n\n\nmine\n\n\n\n"))  # not how show would write it
        before, changed = file.read_text(), file.stat().st_mtime_ns
        for command in ("show week", "show 9 nov"):
            self.says(command, code=0)
            self.assertEqual((file.read_text(), file.stat().st_mtime_ns), (before, changed))

    def test_the_ways_to_say_it(self):
        dates = {"29feb": "2024-02-29", "old": "2024-11-13", "dec": "2025-12-31", "01": "2026-11-01", "13": "2026-11-13"}
        self.book(*(line for name, date in dates.items() for line in (
            (f"{date} 09:00", "track", f"core-java\tthing {name}"), (f"{date} 10:00", "stop", f"{date} 09:00"))))
        for typed, name in (("13 nov", "13"), ("13 NOV 26", "13"), ("13th nov", "13"), ("13 november 2026", "13"), ("13th_NOV_2026", "13"),
                            ("13th_NOV_2026.md", "13"), ("01 nov", "01"), ("1st_nov", "01"), ("29 feb", "29feb"), ("31 dec", "dec"), ("13 nov 24", "old")):
            with self.subTest(typed):
                self.assertIn(f"### thing {name}\n", self.says(f"show {typed}", code=0))

    def test_what_is_no_day(self):
        for typed, says in (("nonsense", "'nonsense' is no day, week or month. Like: show today, show 14 nov, show week, show november"), ("13", "is no day"),
                            ("nov 13 26", "is no day"), ("31 nov", "November has no day 31"), ("29 feb 25", "February 2025 has no day 29"), ("0 nov", "has no day 0"),
                            ("14 nov 26", "14 nov 26 is still to come"), ("december 26", "still to come"), ("13 no", "is no day")):
            with self.subTest(typed):
                self.says(f"show {typed}", says, code=1)
        self.book(("2025-12-24 09:00", "track", "core-java\tL2"), ("2025-12-24 10:00", "stop", "2025-12-24 09:00"),
                  ("2026-11-09 09:00", "track", "core-java\tL28"), ("2026-11-09 10:00", "stop", "2026-11-09 09:00"))
        self.says("show 24 dec 25; show 5 nov", "there's nothing on 5 November 2026. The days around it: 24 December 2025 and 9 November", code=1)

    def test_when_the_clock_changes(self):
        """In Europe an hour happens twice. The day ends at four, so that's in the same night."""
        self.project.env["TZ"] = "Europe/Berlin"
        utc = datetime.timezone.utc
        start = datetime.datetime(2026, 10, 24, 23, 30, tzinfo=utc).timestamp()  # 01:30 in summer time, and then 02:00 comes twice
        self.project.write(f"{FOLDER}/2026-10", f"{start:.3f}\ttrack\tcore-java\tL28\n{start + 7200:.3f}\tstop\t{start:.3f}\n")
        self.project.write("python/ahead", str(start + 9000 - time.time()))
        self.says("show 24 oct", "between 01:30 and 02:30", code=0)
        self.says("show 24 oct", code=0)


class WhatYouWrite(Show):
    """In a page, show only touches the lines that are its own."""

    def setUp(self):
        super().setUp()
        self.book(("09:00", "solve", QUESTION), ("09:30", "track", "core-java\tL28"), ("10:00", "stop", "09:30"))
        self.attempts(TWO_SUM, ("09:29", "submit", "Solution", "✓ Accepted"), notes={1: "> Aha! The complement was the trick."})
        self.says("show today", code=0)

    def later(self):
        """There's something new, so the page is painted again"""
        with open(self.project.path(f"{FOLDER}/2026-11"), "a") as book:
            at = datetime.datetime(2026, 11, 13, 20).timestamp()
            book.write(f"{at:.3f}\ttrack\tgym\n{at + 1800:.3f}\tstop\t{at:.3f}\n")
        self.says("show today", code=0)
        self.assertIn("## gym\n\n30m\n", self.page())

    def test_everywhere(self):
        for before, after in (("# 13<sup>th</sup> November 2026\n", "# My best day\n\nI slept well.\n"), ("```\n\n## the-process", "```\n\nSee above!\n\n## the-process"),
                              ("work model: \"\"", "work model: \"library\"\nmood: great"), ("## the-process\n", "## the-process\n\nTough one today.\n"),
                              ("> Aha! The complement was the trick.\n", "> Aha! The complement was the trick!\n\n```java\n## not a heading\n// 45m\n```\n- a list\n"),
                              ("### L28\n30m\n", "### L28\n30m\nJust started watching.\n\n30m\n"), ("## Notes\n", "## Notes\n\n### Ideas\n1h 05m\n\n## Tomorrow\n## Empty\n- sleep\n")):
            self.project.replace(PAGE, before, after)
        self.later()
        page = self.page()
        for mine in ("# My best day\n\n**1h 30m** between 09:00 and 20:30\n\n```text\n", "I slept well.\n", "See above!\n", "work model: \"library\"\nmood: great\n",
                     "## the-process\n\nArrays and Hashing: 1 question\n\nTough one today.\n\n### Two Sum\n",
                     "> Aha! The complement was the trick!\n\n```java\n## not a heading\n// 45m\n```\n- a list\n", "### L28\n30m\nJust started watching.\n\n30m\n",
                     "## gym\n\n30m\n\n## Notes\n\n### Ideas\n1h 05m\n\n## Tomorrow\n\n## Empty\n- sleep\n"):
            self.assertIn(mine, page)
        self.assertEqual(page.count("complement was the trick"), 1)
        self.assertLess(page.index("## core-java"), page.index("## gym"))
        self.assertLess(page.index("## gym"), page.index("## Notes"))

    def test_text_around_our_own_lines(self):
        """They're recognised wherever they are, so there's never a second one."""
        for before, after in (("**1h 00m**", "Before the total.\n**1h 00m**"), ("```text\n", "Before the picture.\n\n```text\n"),
                              ("### Two Sum\n", "### Two Sum\nBefore the facts.\n"), ("Arrays and Hashing: 1", "Before the count.\n\nArrays and Hashing: 1")):
            self.project.replace(PAGE, before, after)
        self.later()
        page = self.visible()
        for text, times in (("Before the total.", 1), ("Before the picture.", 1), ("Before the facts.", 1), ("Before the count.", 1), ("```text", 1),
                            (" between ", 1), ("Arrays and Hashing: 1 question", 1), ("Easy · ", 1)):
            self.assertEqual(page.count(text), times, f"{text}\n{page}")

    def test_what_you_moved(self):
        """A question that you put under a heading of your own stays there."""
        page = self.page()
        two_sum = page[page.index("### Two Sum"):page.index("## core-java")]
        l28 = page[page.index("### L28"):page.index("## Notes")]
        self.project.write(PAGE, page.replace(two_sum, "").replace(l28, "").replace("## Notes\n", f"## Highlights\n\n{l28}Hard!\n\n{two_sum}## Notes\n"))
        self.later()
        self.assertIn("## the-process\n\nArrays and Hashing: 1 question\n\n## gym\n\n30m\n\n## Highlights\n\n### L28\n30m\n\nHard!\n\n### Two Sum\nEasy · ✓ 1 try",
                      self.page().replace("## core-java\n\n", ""))
        self.assertEqual(self.page().count("### Two Sum"), 1)
        self.assertEqual(self.page().count("### L28"), 1)

    def test_what_looks_like_ours(self):
        """Your plans for tomorrow aren't what you did today."""
        for before, after in (("## Notes\n", "## Notes\nLinked List: 2 questions\nTomorrow: 3 questions\n\n45m\n"), ("### L28\n", "### L28\n45m\n"),
                              ("## the-process\n", "## the-process\n\nLinked List: 2 questions\n")):
            self.project.replace(PAGE, before, after)
        self.later()
        for mine in ("## Notes\nLinked List: 2 questions\nTomorrow: 3 questions\n\n45m\n", "### L28\n30m\n45m\n",
                     "## the-process\n\nArrays and Hashing: 1 question\n\nLinked List: 2 questions\n\n### Two Sum"):
            self.assertIn(mine, self.page())

    def test_after_the_exact_times(self):
        self.project.write(PAGE, self.page() + "\ntyped at the very end\n")
        self.later()
        self.assertIn("## Notes\n\ntyped at the very end\n\n<!-- clock", self.page())

    def test_a_note_from_attempts_md_comes_once(self):
        """Along with the question. Whatever you do with it on the page, it doesn't come back."""
        self.assertIn(" · T.C. ?\n> Aha! The complement was the trick.\n", self.page())
        for mine in ("> something else entirely\n", ""):
            text = re.sub(r"^> .*\n", mine, self.page(), flags=re.M)
            self.project.write(PAGE, text)
            self.says("show today", code=0)
            self.assertEqual(self.page(), text)
            self.project.write(PAGE, text.replace(" · T.C. ?\n", " · T.C. ?\n> x\n") if not mine else text)

    def test_anything_anywhere(self):
        """Hundreds of random things that you could type, in random places. Also what looks just like our own lines."""
        page = self.project.load("clockme.page")
        page.git = lambda *arguments: subprocess.CompletedProcess(arguments, 128, "", "")
        die, start = dice(3), self.page()
        original = page.entries_in(page.cut(start)[1], DAY)
        new = page.Entry(datetime.datetime(2026, 11, 13, 20), datetime.datetime(2026, 11, 13, 20, 30), "track", "gym")
        made = page.attempts_on(DAY)
        typed = ("text {}", "- item {}", "1. one {}", "> quote {}", "**bold {}**", "    indented {}", "a | b {} | c", "## Mine {}", "### Mine {}", "#### deep {}",
                 "\n{} after an empty line", "{}\n", "```\ncode {}\n## no heading\n```", "~~~\n### {}\n```\n~~~", "[link {}](x) 45m of 15m", "<b>{}</b>",
                 "- `abc` {}", "Linked List: {} questions", "Tomorrow: {} questions, 2 solutions", "Two Pointers: {} revisions · Trees: 1 question",
                 "{}m", "{}h 05m", "{}m [20m, 3m]", "```text\n{}m\n```", "- `{}` a commit of yours")
        for round_ in range(400):
            lines, code, places = start.split("\n"), False, []
            for i, line in enumerate(lines):
                if line.startswith("<!--"):
                    break
                code = line.startswith("```text") or code and line != "```"
                if i >= 5 and not code:
                    places.append(i + 1)
            mine = [str(1000000 + round_ * 10 + i) for i in range(die.randint(1, 5))]  # numbers that are nowhere else
            for word, place in zip(mine, sorted(die.sample(places, len(mine)), reverse=True)):
                lines[place:place] = die.choice(typed).format(word).split("\n")
            text = "\n".join(lines)
            things = lambda: page.things_of(DAY, [*original, new], made)
            once = page.paint(DAY, text, [*original, new], things(), before=original)
            for word in mine:
                self.assertEqual(once.count(word), 1, f"{word}\n{text}\n--------\n{once}")
            self.assertEqual(page.paint(DAY, once, [*original, new], things()), once, text)
            for ours in ("^the-process  30m", "^\\*\\*1h 30m\\*\\* between", "^Easy · "):
                self.assertEqual(len(re.findall(ours, once, re.M)), 1, f"{ours}\n{text}\n--------\n{once}")
            self.assertEqual(page.entries_in(page.cut(once)[1], DAY), [*original, new])


class TheExactTimes(Show):
    """They're the record. You can correct them, and what can't be right is never guessed."""

    def setUp(self):
        super().setUp()
        self.book(("09:00", "track", "core-java\tL28"), ("10:00", "stop", "09:00"), ("11:00", "track", "core-java\tL29"), ("12:00", "stop", "11:00"))
        self.says("show today", "**2h 00m**", code=0)

    def test_a_correction_counts(self):
        self.project.replace(PAGE, "10:00:00  track", "9:45  track")  # without the seconds is fine
        self.says("show today", "**1h 45m** between 09:00 and 12:00", "### L28\n45m", code=0)
        self.assertEqual(self.times()[0], "09:00:00  09:45:00  track  core-java  L28")
        self.project.replace(PAGE, "11:00:00  12:00:00", "11:10:00  12:00:00")  # another start, and it's still the same one
        self.says("show today", "**1h 35m**", code=0)
        self.assertEqual(len(self.times()), 2)

    def test_a_line_of_your_own(self):
        self.project.replace(PAGE, "\n-->", "\n14:00 15:30 track gym legs\n-->")
        self.says("show today", "**3h 30m** between 09:00 and 15:30", "## gym\n\n### legs\n1h 30m", code=0)

    def test_what_cannot_be_right(self):
        good = self.page()
        for line, why in (("14:00:00  13:00:00  track  gym", "it ends before it starts, or after 4 in the morning"), ("25:00:00  26:00:00  track  gym", "there's no such time"),
                          ("02:00:00  05:00:00  track  gym", "after 4 in the morning"), ("nonsense", "it should look like: 14:10:00  14:55:00  track  core-java  L28"),
                          ("09:30:00  10:30:00  track  gym", "these overlap, and there's only one clock"), ("14:00:00  15:00:00  dance  gym", "it should look like")):
            with self.subTest(line):
                damaged = good.replace("\n-->", f"\n{line}\n-->")
                self.project.write(PAGE, damaged)
                self.says("show today", "13th_NOV_2026.md has a time I can't use, so I left the page alone", why, code=1)
                self.assertEqual(self.page(), damaged)

    def test_one_page_that_is_damaged_does_not_stop_the_others(self):
        self.project.replace(PAGE, "09:00:00", "xx:00:00")
        self.project.set_time("2026-11-14 12:00")
        with open(self.project.path(f"{FOLDER}/2026-11"), "a") as book:
            at = datetime.datetime(2026, 11, 14, 9).timestamp()
            book.write(f"{at:.3f}\ttrack\tgym\n{at + 1800:.3f}\tstop\t{at:.3f}\n")
        self.says("show today", "13th_NOV_2026.md has a time I can't use", "**30m** between 09:00 and 09:30", code=0)
        self.says("show week", "so it isn't counted here", "30m on 1 day", code=0)

    def test_a_page_from_another_computer(self):
        """Its times aren't on this clock, and they stay. Also what was still running there."""
        self.project.replace(PAGE, "09:00:00  10:00:00  track  core-java  L28", "07:00:00  08:00:00  track  gym  legs\n13:00:00  13:20:00+ track  gym  arms")
        self.says("show today", "### legs\n1h 00m", "### arms\n20m", "### L28\n1h 00m", "**3h 20m** between 07:00 and 13:20", code=0)
        self.assertEqual(len(self.times()), 4)

    def test_taking_turns_on_two_computers(self):
        """After git pull they have the same pages, but each has its own clock. What README.md says about it is true."""
        clock, page = self.project.path(FOLDER), self.project.path(PAGE)
        page.unlink()
        clocks = {"mac": [("09:00", "solve", QUESTION), ("09:30", "stop", "09:00"), ("10:00", "track", "core-java\tL28"), ("11:00", "stop", "10:00")],
                  "server": [("12:00", "track", "core-java\tL29"), ("13:00", "stop", "12:00")]}
        times = {"mac": [f"09:00:00  09:30:00  solve  {QUESTION}", "10:00:00  11:00:00  track  core-java  L28"], "server": ["12:00:00  13:00:00  track  core-java  L29"]}

        def sit_down_at(computer):
            shutil.rmtree(clock)
            self.book(*clocks[computer])
            self.says("show today", code=0)
            return self.times()

        self.assertEqual(sit_down_at("mac"), times["mac"])
        for computer in ("server", "mac", "server"):
            self.assertEqual(sit_down_at(computer), times["mac"] + times["server"])
        self.assertIn("**2h 30m** between 09:00 and 13:00", self.page())
        both = self.page()

        # You forgot to pull, and now git has put both versions in one page. show leaves that alone.
        page.unlink()
        sit_down_at("mac")
        pushed = self.page()
        page.unlink()
        sit_down_at("server")
        mine = self.page()
        for conflict in (f"<<<<<<< HEAD\n{pushed}=======\n{mine}>>>>>>> a day\n",  # all of it, or only your own words
                         both.replace("## Notes\n", "## Notes\n<<<<<<< HEAD\ntired\n||||||| base\n=======\nhungry\n>>>>>>> a day\n")):
            page.write_text(conflict)
            for command in ("show today", "show 13 nov"):
                self.says(command, "git left a conflict in 13th_NOV_2026.md, so I left the page alone", "On two computers", code=1)
            self.says("show week", "git left a conflict in 13th_NOV_2026.md")
            self.assertEqual(self.page(), conflict)
        page.write_text(pushed)  # git checkout origin/main -- journal
        self.assertEqual(sit_down_at("server"), times["mac"] + times["server"])
        self.assertEqual(self.page(), both)

    def test_a_time_you_corrected_with_time(self):
        """:Time in nvim writes another stop. The page follows, also if it was painted before that, on that day or later."""
        now, later = "2026-11-13 22:55", "2026-11-15 12:00"
        lines = ("11:37:47", "solve", QUESTION), ("11:57:39", "stop", "11:37:47"), ("12:00:32", "solve", QUESTION), ("12:03:59", "stop", "12:00:32")
        times = [f"11:37:47  {end}  solve  {QUESTION}" for end in ("11:57:39", "11:42:47")]
        last = f"12:00:32  12:03:59  solve  {QUESTION}"
        for painted in (None, now, later):
            for moment, command in ((now, "show today"), (later, "show 13 nov"), (later, "show today; show 13 nov"), (later, "show week; show 13 nov")):
                with self.subTest(command, painted=painted):
                    self.project.path(PAGE).unlink(missing_ok=True)
                    self.book(*lines)
                    if painted:
                        self.project.set_time(painted)
                        self.says("show 13 nov", "**23m** between 11:37 and 12:03", "Easy · not submitted · 23m of 15m [20m, 3m]", code=0)
                        self.project.replace(PAGE, "[20m, 3m]", "[20m, 3m]\n> mine")
                    self.book(*lines, ("11:42:47", "stop", "11:37:47"))
                    self.project.set_time(moment)
                    self.says(command, "**8m** between 11:37 and 12:03", "Easy · not submitted · 8m of 15m [5m, 3m]\n" + "> mine\n" * bool(painted))
                    self.assertEqual(self.times(), [times[1], last])
                    self.says("show week; show month")
                    for report in self.project.path("journal/report").rglob("*NOV_2026.md"):
                        self.assertIn("**8m** on 1 day", report.read_text())
                    self.book(*lines, ("11:42:47", "stop", "11:37:47"), ("11:37:47", "stop", "11:37:47"))  # no, nothing at all
                    self.says(command, "**3m** between 12:00 and 12:03", "Easy · not submitted · 3m of 15m\n")
                    self.assertEqual(self.times(), [last])

    def test_you_do_not_agree_with_time(self):
        """What you type on the page yourself counts, also if it's exactly what the clock said before. Like with u, after :w."""
        lines = ("11:37:47", "solve", QUESTION), ("11:57:39", "stop", "11:37:47"), ("11:42:47", "stop", "11:37:47")
        self.project.path(PAGE).unlink()
        self.book(*lines[:2])
        self.says("show today", "**20m**", code=0)
        opened = self.page()
        self.book(*lines)
        self.saved(opened)  # :w on a page that was still open, without changing anything
        self.assertIn("**5m** between 11:37 and 11:42\n", self.page())
        saved = self.page()
        self.project.write(PAGE, opened)
        self.saved(saved)
        for command in ("show today", "show week", "show today"):
            self.assertIn("**20m** between 11:37 and 11:57\n", self.page())
            self.says(command, code=0)
        self.project.replace(PAGE, "11:57:39", "11:50:00")
        self.saved(opened)
        self.assertIn("**12m** between 11:37 and 11:50\n", self.page())

    def test_corrected_around_four_in_the_morning(self):
        """One burst, on two pages. Each of them follows."""
        next_page = PAGE.replace("13th", "14th")
        lines = ("2026-11-14 03:50", "track", "core-java\tL30"), ("2026-11-14 04:30", "stop", "2026-11-14 03:50")
        for stop, days in (("03:55", ("5m", None)), ("04:10", ("10m", "10m"))):
            with self.subTest(stop):
                for page in (PAGE, next_page):
                    self.project.path(page).unlink(missing_ok=True)
                self.book(*lines)
                self.project.set_time("2026-11-14 12:00")
                self.says("show 13 nov; show today", "**10m** between 03:50 and 04:00", "**30m** between 04:00 and 04:30", code=0)
                self.book(*lines, (f"2026-11-14 {stop}", "stop", "2026-11-14 03:50"))
                self.says("show today; show 13 nov")
                for page, said in zip((PAGE, next_page), days):
                    if said:
                        self.assertIn(f"**{said}** between", self.page(page))
                    else:
                        self.assertEqual((self.times(page), "L30" in self.page(page)), ([], False))

    def test_a_page_that_git_threw_away(self):
        """What's on the clock comes back."""
        before = self.page()
        self.project.path(PAGE).unlink()
        self.says("show week", code=0)
        self.assertEqual(self.page(), before)
        self.project.write(PAGE, before.replace("11:00:00  12:00:00  track  core-java  L29\n", ""))
        self.says("show today", "**2h 00m**", code=0)

    def test_merging(self):
        """(on the page, on the clock, what it becomes). A letter for what you did, in hours. + is still going on, and ! is what the clock
        said before you corrected it"""
        page = self.project.load("clockme.page")

        def entries(text):
            found = []
            for part in text.split():
                what, start, end = re.fullmatch(r"([a-z])([\d.]+)-([\d.]+)[+!]?", part).groups()
                at = [datetime.datetime(2026, 11, 13) + datetime.timedelta(hours=float(hour)) for hour in (start, end)]
                found.append(page.Entry(*at, "track", what, part.endswith("+"), part.endswith("!")))
            return found
        for there, new, becomes in (
            ("", "a9-10", "a9-10"), ("a9-10", "", "a9-10"), ("a9-10", "a9-10 b11-12", "a9-10 b11-12"),
            ("a9-9.5", "a9-10", "a9-9.5"), ("a9.1-10", "a9-10", "a9.1-10"), ("a18-19", "a10-19", "a18-19"),  # you corrected it
            ("a9-10+", "a9-11", "a9-11"), ("a9-10+", "a9-12+", "a9-12+"), ("a9-10+", "", "a9-10+"), ("a9-10+", "b9.5-11", "b9.5-11"),
            ("a9-11.5", "a9-11 b11-12", "a9-11.5 b11.5-12"), ("a9-11", "b10-10.5", "a9-11"), ("a10-11", "b9-12", "b9-10 a10-11"),
            ("a9-10 c12-13", "b9.5-12.5", "a9-10 b10-12 c12-13"), ("b11-12", "a9-10 b11-12 a13-14", "a9-10 b11-12 a13-14"),
            ("a9-11.3", "a9-11 a11.2-12", "a9-11.3 a11.3-12"),
            ("a9-10", "a9-10! a9-9.5", "a9-9.5"), ("a9-9.5", "a9-10! a9-9.5", "a9-9.5"), ("", "a9-10! a9-9.5", "a9-9.5"), ("a9-10", "a9-10!", ""),
            ("a9-10 b10-11", "a9-10! a9-9.5 b10-11", "a9-9.5 b10-11"), ("a9-9.8", "a9-10! a9-9.8! a9-9.5", "a9-9.5"),
            ("a9-9.7", "a9-10! a9-9.5", "a9-9.7"), ("a9.1-10", "a9-10! a9-9.5", "a9.1-10"),  # you corrected that yourself
            ("a9-9.9+", "a9-10! a9-9.5", "a9-9.5"), ("a9-9.9+", "a9-10!", ""), ("b9-9.9+", "a10-11!", "b9-9.9+"),
            ("c8-9 a9-10 b11-12", "a9-10! a9-9.5 d9.6-12", "c8-9 a9-9.5 d9.6-11 b11-12"),
        ):
            with self.subTest(f"{there} + {new}"):
                self.assertEqual(page.merge(entries(there), entries(new)), entries(becomes))
                self.assertEqual(page.merge(entries(becomes), entries(new)), entries(becomes))  # and that's it

    def test_merging_random_days(self):
        page, die = self.project.load("clockme.page"), dice(4)

        def random_day():
            found, at = [], datetime.datetime(2026, 11, 13, 5)
            for _ in range(die.randint(0, 8)):
                at += datetime.timedelta(minutes=die.choice((0, 0, 1, 30, 90)))
                end = at + datetime.timedelta(minutes=die.choice((1, 20, 60, 120)))
                found.append(page.Entry(at, end, "track", die.choice("abc")))
                at = end
            if found and die.random() < 0.3:
                found[-1].goes_on = True
            return found
        for _ in range(3000):
            there, new = random_day(), random_day()
            merged = page.merge(there, new)
            for one, after in zip(merged, merged[1:]):
                self.assertLessEqual(one.end, after.start)
            for entry in there:
                self.assertTrue(entry.goes_on or entry in merged)
            self.assertEqual(page.merge(merged, new), merged)

            # Now you say with :Time that some of it was shorter, or nothing at all. It's the same as if the clock had said so from the start.
            corrected, before = [], []
            for entry in new:
                if entry.goes_on or die.random() < .5:
                    corrected.append(entry)
                    continue
                before.append(dataclasses.replace(entry, old=True))
                if die.random() < .7:
                    corrected.append(dataclasses.replace(entry, end=entry.start + (entry.end - entry.start) * die.choice((.1, .5, .9))))
            painted = page.merge([], new)
            self.assertEqual(page.merge(painted, before + corrected), page.merge([], corrected))
            for entry in page.merge(merged, before + corrected):
                self.assertFalse(entry.old)


class AnOlderDay(Show):
    """Opening it adds what came later, and that's all. Your code, its folder and attempts.md are those of now: they can't tell what
    was right that day, and the page can. Most complexities on the first pages were nowhere else."""

    TIMES = "30m of 15m [20m, 10m]"
    HASHSET = f"{MODULES}/m_01_arrays_and_hashing/q_09_design_hashset"

    def setUp(self):
        super().setUp()
        self.book(("08:40", "solve", QUESTION), ("09:00", "track", "core-java\tL28"), ("09:20", "solve", QUESTION), ("09:30", "stop", "09:20"))
        self.tries("✗ Wrong Answer", "✓ Accepted")
        self.says("show today", self.facts("✓ 2 tries", "T.C. ?"), code=0)
        self.project.write(PAGE, self.page().replace("## Notes\n", "## Notes\n\n\nmine  \n\n\n\n"))  # not how show would write it
        self.project.set_time("2026-12-24 20:00")

    def tries(self, *results, notes=None):
        self.attempts(TWO_SUM, *((f"09:{number:02}", "submit", "Solution", result) for number, result in enumerate(results, 10)), notes=notes)

    def facts(self, tries, complexity=""):
        return f"### Two Sum\nEasy · {tries} · {self.TIMES}{complexity and ' · '}{complexity}\n"

    def opened(self, command="show 13 nov"):
        """[(what was there, what is there now)], for the lines that this changed. The second time, it writes nothing in the whole journal."""
        before = self.page()
        self.says(command, code=0)
        after, written = self.page(), self.written()
        self.says(command, code=0)
        self.assertEqual([file.name for file, moment in self.written().items() if written.get(file) != moment], [])
        old, new = before.split("\n"), after.split("\n")
        return [("\n".join(old[a:b]), "\n".join(new[c:d])) for what, a, b, c, d in difflib.SequenceMatcher(None, old, new, False).get_opcodes() if what != "equal"]

    def written(self):
        return {file: file.stat().st_ctime_ns for file in self.project.path("journal").rglob("*")}

    def test_a_complexity_that_you_wrote_down_later(self):
        line = f"Easy · ✓ 2 tries · {self.TIMES} · T.C. "
        self.comment("T.C. O(N), S.C. O(N)")
        before = self.page()
        self.says("show week", code=1)  # that only looks at your times
        self.assertEqual(self.page(), before)
        self.assertEqual(self.opened(), [(f"{line}?", f"{line}O(N), S.C. O(N)")])
        self.assertIn("## Notes\n\n\nmine  \n\n\n\n\n<!-- clock", self.page())

    def test_a_complexity_under_the_attempt(self):
        """That's where submit puts it, so it's the one that counts."""
        self.comment("T.C. O(code), S.C. O(1)")
        self.tries("✗ Wrong Answer", "✓ Accepted", notes={2: "T.C. O(attempt), S.C. O(1)"})
        self.assertEqual([new for _, new in self.opened()], [f"Easy · ✓ 2 tries · {self.TIMES} · T.C. O(attempt), S.C. O(1)"])
        self.tries("✗ Wrong Answer", "✓ Accepted", notes={2: "T.C. O(corrected), S.C. O(1)"})
        self.assertEqual([new for _, new in self.opened()], [f"Easy · ✓ 2 tries · {self.TIMES} · T.C. O(corrected), S.C. O(1)"])

    def test_half_a_complexity(self):
        """The other half comes from whoever says the same about the first."""
        for there, code, becomes in (("O(N), S.C. ?", "O(N), S.C. O(1)", "O(N), S.C. O(1)"), ("O(N), S.C. ?", "O(N^2), S.C. O(1)", "O(N), S.C. ?"),
                                     ("O(N), S.C. ?", "O(N)", "O(N), S.C. ?"), ("?", "O(N)", "O(N), S.C. ?")):
            for where in ("on the page", "under the attempt"):
                with self.subTest(there=there, code=code, where=where):
                    self.project.write(PAGE, re.sub(r"T\.C\. .*", "T.C. ?" if where != "on the page" else f"T.C. {there}", self.page()))
                    self.tries("✗ Wrong Answer", "✓ Accepted", notes={2: f"T.C. {there}"} if where != "on the page" and there != "?" else None)
                    self.comment(f"T.C. {code}")
                    self.opened()
                    self.assertIn(self.facts("✓ 2 tries", f"T.C. {becomes}"), self.page())

    def test_a_complexity_that_it_has(self):
        """The solution in that file could be a better one by now. Whatever makes show look at the page, it stays, also if you corrected it."""
        self.comment("T.C. O(N), S.C. O(N)")
        for hour, there in enumerate(("T.C. O(N^2), S.C. O(1)", "T.C. O(M + N) expected, S.C. O(min(M, K))", "T.C. O(1) amortised?, S.C. O(1)"), 15):
            with self.subTest(there):
                self.project.write(PAGE, re.sub(r"T\.C\. .*", there, self.page()))
                self.assertEqual(self.opened(), [])
                self.saved()
                self.assertIn(self.facts("✓ 2 tries", there), self.page())
                self.book((f"{hour}:00", "track", f"gym\tat {hour}"), (f"{hour}:30", "stop", f"{hour}:00"))  # the clock of your other computer
                self.says("show 13 nov", f"### at {hour}\n30m\n", self.facts("✓ 2 tries", there), code=0)

    def test_today_your_code_goes_first(self):
        self.project.set_time("2026-11-13 23:00")
        for complexity in ("T.C. O(N^2), S.C. O(1)", "T.C. O(N), S.C. O(N)"):
            self.comment(complexity)
            self.says("show today", self.facts("✓ 2 tries", complexity), code=0)

    def test_another_try(self):
        """From the website, which stats only asks later"""
        for results, tries in ((["✗ Wrong Answer"] * 2 + ["✓ Accepted"], "✓ 3 tries"), (["✗ Wrong Answer"] * 3 + ["✓ Accepted"] * 2, "✓ 4 tries")):
            self.tries(*results)
            self.assertEqual([new for _, new in self.opened()], [f"Easy · {tries} · {self.TIMES} · T.C. ?"])
        self.project.write(PAGE, self.page().replace("✓ 4 tries", "✗ 1 try").replace(" · T.C. ?", ""))
        self.assertEqual([new for _, new in self.opened()], [f"Easy · ✓ 4 tries · {self.TIMES} · T.C. ?"])

    def test_another_question(self):
        self.attempts(f"main/{PALINDROME}", ("21:00", "submit", "website", "✓ Accepted"))
        self.opened()
        self.assertIn("### Valid Palindrome\nEasy · ✓ 1 try · no time · T.C. ?\n", self.page())
        self.assertRegex(self.page(), r"(?m)^  Valid Palindrome +·+ +no time$")
        self.assertIn(self.facts("✓ 2 tries", "T.C. ?"), self.page())

    def test_a_question_whose_name_is_part_of_another(self):
        """Reverse Linked List isn't there yet, if the page only has Reverse Linked List II. That's so for 29 of the 250."""
        self.attempts(f"{MODULES}/m_05_linked_list/q_09_reverse_linked_list_ii", ("20:00", "submit", "website", "✓ Accepted"))
        self.says("show 13 nov", "### Reverse Linked List II\n", code=0)
        self.attempts(f"main/{REVERSE}", ("21:00", "submit", "website", "✓ Accepted"))
        self.says("show 13 nov", "### Reverse Linked List\nEasy · ✓ 1 try · no time · T.C. ?\n", "### Reverse Linked List II\n", code=0)
        self.assertEqual(self.opened(), [])

    def test_a_heading_with_your_own_words(self):
        """That's still the same question, so it doesn't come a second time."""
        self.project.write(PAGE, self.page().replace("### Two Sum\n", "### Two Sum, with my eyes closed\n"))
        self.assertEqual(self.opened(), [])

    def test_spaces_behind_a_line(self):
        self.project.write(PAGE, self.page().replace("T.C. ?\n", "T.C. ?  \n").replace("15m\n", "15m  \n"))
        self.assertEqual(self.opened(), [])

    def test_a_time_you_corrected_in_another_editor(self):
        """Or an agent did it for you. The comment on the page says that show does the rest."""
        self.comment("T.C. O(N^2), S.C. O(1)")
        self.says("show 13 nov", code=0)
        self.comment("T.C. O(N), S.C. O(N)")
        for old, new, total, two_sum, java in (("09:20:00  track", "09:15:00  track", "**45m** between 08:40 and 09:30", "30m of 15m [20m, 10m]", "15m"),
                                               ("08:40:00  09:00:00", "08:35:00  08:55:00", "**45m** between 08:35 and 09:30", "30m of 15m [20m, 10m]", "15m"),
                                               ("09:20:00  09:30:00", "09:15:00  09:30:00", "**50m** between 08:35 and 09:30", "35m of 15m [20m, 15m]", "15m"),
                                               ("09:15:00  track  core-java  L28\n09:15:00", "09:10:00  track  core-java  L28\n09:10:00",
                                                "**50m** between 08:35 and 09:30", "40m of 15m [20m, 20m]", "10m")):  # and now the total stays the same
            with self.subTest(new):
                self.project.replace(PAGE, old, new)
                self.says("show 13 nov", total, f"### Two Sum\nEasy · ✓ 2 tries · {two_sum} · T.C. O(N^2), S.C. O(1)\n", f"### L28\n{java}\n\n", code=0)
                self.assertEqual(self.opened(), [])

    def test_times_that_are_gone(self):
        """Without the comment, what's painted is all that's left of them. And a question that nobody here knows would get lost."""
        self.project.path(f"{FOLDER}/2026-11").unlink()  # it was on the clock of another computer
        good = self.page()
        self.project.write(PAGE, good.partition("<!-- clock")[0])
        self.assertEqual(self.opened(), [])
        self.attempts(f"main/{PALINDROME}", ("21:00", "submit", "website", "✓ Accepted"))
        self.project.write(PAGE, good.replace("09:20:00  track", "09:10:00  track").replace("## Notes\n", "### Coin Change\nMedium · ✓ 1 try · no time · T.C. ?\n\n## Notes\n"))
        self.comment("T.C. O(N), S.C. O(N)")
        self.assertEqual([new for _, new in self.opened()], [f"Easy · ✓ 2 tries · {self.TIMES} · T.C. O(N), S.C. O(N)"])

    def test_a_line_like_ours_in_a_block_of_code(self):
        """You can quote one, also above ours. That's yours, so it stays."""
        self.comment("T.C. O(N), S.C. O(N)")
        ours, quoted = f"Easy · ✓ 2 tries · {self.TIMES} · T.C. ?", f"```\nEasy · ✓ 9 tries · {self.TIMES} · T.C. ?\n```\n"
        self.project.write(PAGE, self.page().replace(ours, quoted + ours))
        self.assertEqual(self.opened(), [(ours, ours.replace("?", "O(N), S.C. O(N)"))])
        self.project.write(PAGE, re.sub("\nEasy · ✓ 2 tries.*", "", self.page()))
        self.assertEqual(self.opened(), [])

    def test_a_few_seconds(self):
        """That's nothing on the clock, so there's no picture either."""
        self.project.path(f"{TWO_SUM}/attempts.md").unlink()
        self.project.path(PAGE).unlink()
        self.project.set_time("2026-11-13 22:55")
        self.book(("08:40", "track", "gym"), ("08:40:10", "stop", "08:40"))
        self.says("show today", "**no time** on the clock", code=0)
        self.project.set_time("2026-12-24 20:00")
        self.assertEqual(self.opened(), [])

    def test_a_total_that_you_deleted(self):
        """Reading a page is no reason to paint it. Saving it is."""
        total = "**50m** between 08:40 and 09:30\n\n"
        self.project.write(PAGE, self.page().replace(total, ""))
        self.assertEqual(self.opened(), [])
        self.comment("T.C. O(N), S.C. O(N)")
        self.assertEqual(len(self.opened()), 1)
        self.assertNotIn(total, self.page())
        self.saved()
        self.assertIn(total, self.page())

    def test_a_page_of_your_own(self):
        """Without a line of ours, there's nothing to fill in. A question that you handed in does get its place, and your words stay."""
        for mine in ("# 13\n\nTwo Sum was fun\n", "Two Sum was fun, **1h 00m** well spent", "## Two Sum\n### Notes\n"):
            with self.subTest(mine):
                self.project.path(f"{FOLDER}/2026-11").unlink(missing_ok=True)
                self.project.path(f"{TWO_SUM}/attempts.md").unlink()
                self.project.write(PAGE, mine)
                self.assertEqual(self.opened(), [])
                self.tries("✓ Accepted")
                self.opened()
                self.assertIn("### Two Sum\nEasy · ✓ 1 try · no time · T.C. ?\n", self.page())
                self.assertIn(mine.strip().split("\n")[-1], self.page().split("\n"))

    def test_an_error_is_said_once(self):
        self.project.replace(f"{TWO_SUM}/attempts.md", "| 1 |", "<<<<<<< HEAD\n| 1 | x |")
        self.assertEqual(self.says("show 13 nov", code=0).count("has a table row I can't read"), 1)

    def test_an_activity_with_the_name_of_a_question(self):
        self.book(("08:40", "solve", QUESTION), ("09:00", "track", "the-process\tTwo Sum"), ("09:20", "solve", QUESTION), ("09:30", "stop", "09:20"))
        self.project.set_time("2026-11-13 22:55")
        self.project.path(PAGE).unlink()
        self.says("show today", self.facts("✓ 2 tries", "T.C. ?"), "### Two Sum\n20m\n", code=0)
        self.project.set_time("2026-12-24 20:00")
        self.comment("T.C. O(N), S.C. O(N)")
        self.assertEqual(len(self.opened()), 1)
        self.assertIn(self.facts("✓ 2 tries", "T.C. O(N), S.C. O(N)"), self.page())

    def test_what_this_computer_does_not_know(self):
        """You didn't push attempts.md from the other one, or it's damaged, or you've moved things around since. Then the page knows better."""
        self.project.set_time("2026-11-13 22:55")
        self.attempts(f"main/{PALINDROME}", ("21:00", "submit", "Solution", "✓ Accepted"))  # never on the clock
        self.book(("08:40", "solve", QUESTION), ("09:00", "track", "core-java\tL28"), ("09:20", "solve", QUESTION), ("09:30", "stop", "09:20"),
                  ("11:00", "solve", "data_structures/linked_list/singly_linked_list/MyLinkedList"), ("11:30", "stop", "11:00"))
        self.says("show today", self.facts("✓ 2 tries", "T.C. ?"), "### Valid Palindrome\nEasy · ✓ 1 try · no time", "### singly linked list / MyLinkedList\n30m", code=0)
        self.project.set_time("2026-12-24 20:00")

        attempts, folder = f"{TWO_SUM}/attempts.md", f"{MODULES}/m_01_arrays_and_hashing"
        for name, change in {
            "one row less": lambda: self.tries("✓ Accepted"),
            "a conflict": lambda: self.project.replace(attempts, "| 1 |", "<<<<<<< HEAD\n| 1 | x |"),
            "no rows": lambda: self.project.write(attempts, "# Attempts\n"),
            "no attempts.md": lambda: self.project.path(attempts).unlink(),
            "also not of the other": lambda: self.project.path(f"main/{PALINDROME}/attempts.md").unlink(),
            "another limit": lambda: self.project.replace("tools/lib/stopwatch.py", '"Easy": 15', '"Easy": 20'),
            "no code": lambda: self.project.path(f"{TWO_SUM}/Solution.java").unlink(),
            "your own package moved": lambda: self.project.path("main/data_structures/linked_list").rename(self.project.path("main/data_structures/lists")),
            "the module moved": lambda: (self.project.path(folder).rename(self.project.path(folder.replace("_and_hashing", ""))),
                                         self.project.replace("tools/lib/neetcode/problems.tsv", "m_01_arrays_and_hashing", "m_01_arrays")),
            "nothing is left": lambda: shutil.rmtree(self.project.root / "src"),
        }.items():
            change()
            with self.subTest(name):
                self.assertEqual(self.opened(), [])

    def test_a_second_solution(self):
        """Then the name of a class like MyHashSet is in the title too. But the heading on a page stays, and with it your note and the complexity."""
        code, other = f"{self.HASHSET}/MyHashSet.java", f"{self.HASHSET}/with_lists/MyHashSet.java"
        for moment, command in (("2026-11-13 23:00", "show today"), ("2026-12-24 20:00", "show 13 nov")):
            for heading, before, after in (("Design HashSet", [], [other]), ("Design HashSet / MyHashSet", [other], [])):
                with self.subTest(heading, command=command):
                    for file in (code, *before):
                        self.project.write(file, "public class MyHashSet {\n    void add(int key) {\n    }\n}\n")
                    self.attempts(self.HASHSET, ("12:00", "submit", "MyHashSet", "✓ Accepted"))
                    self.project.path(PAGE).unlink()
                    self.project.set_time("2026-11-13 22:55")
                    question = f"### {heading}\nEasy · ✓ 1 try · no time · T.C. "
                    self.says("show today", f"{question}?\n", code=0)

                    self.project.replace(PAGE, f"{question}?\n", f"{question}?\n> buckets\n")
                    self.comment("T.C. O(1), S.C. O(N)", code)
                    for file in after:
                        self.project.write(file, self.project.read(code))
                    for file in before:
                        shutil.rmtree(self.project.path(file).parent)
                    self.project.set_time(moment)
                    self.says(command, code=0)
                    self.assertEqual(re.findall(r"^### Design.*\n.*\n.*", self.page(), re.M), [f"{question}O(1), S.C. O(N)\n> buckets"])
                    self.assertIn("\n> buckets\n", self.project.read(f"{self.HASHSET}/attempts.md"))
                    shutil.rmtree(self.project.path(other).parent, ignore_errors=True)

    def test_whatever_happened_since(self):
        """Hundreds of pages that you wrote in. Then attempts.md, your code, its folder, the limit and git change at random. The page gets
        exactly what it should, and every other line is still what it was."""
        page, die, count = self.project.load("clockme.page"), dice(13), itertools.count(1)
        original, foreign = page.entries_in(page.cut(self.page())[1], DAY), "- `1234567` from core-java {}"
        folder, away = self.project.path(TWO_SUM), self.project.path("away")
        morning = int(self.project.load("clockme.clock").morning(DAY).timestamp())
        log, dates = [], {}  # [(number, date, words)] as git log says them, the last one first. And the dates of all the numbers that git knows

        def git(what, *arguments):
            old = "".join(f"{number} {dates[number]}\n" for number in arguments if number in dates)
            said = {"log": old if "--ignore-missing" in arguments else "".join("\t".join(row) + "\n" for row in log), "rev-list": "".join(f"{row[0]}\n" for row in log)}
            return subprocess.CompletedProcess(arguments, 0, said.get(what, ""), "")

        def commit(date=None, words="solve(x): q{}"):
            number = f"{next(count):07x}"
            dates[number] = date or f"{morning + int(number, 16)}"  # git dates it in seconds
            return number, dates[number], words.format(number)

        def complexity():
            return die.choice(("", f"T.C. O(N^{next(count)}), S.C. O(1)"))

        def hand_in():
            """((accepted, tries), complexity), which is in attempts.md from then on"""
            results, words = [die.choice(("✗ Wrong Answer", "✓ Accepted")) for _ in range(die.randint(0, 4))], complexity()
            passed = [number for number, result in enumerate(results, 1) if "✓" in result]
            self.tries(*results, notes={passed[-1]: words} if passed and words else None)
            return (bool(passed), passed[0] if passed else len(results)), words if passed else ""

        def facts(tries, words):
            said = f"{'✓' if tries[0] else '✗'} {tries[1]} {'try' if tries[1] == 1 else 'tries'}" if tries[1] else "not submitted"
            return f"Easy · {said} · {self.TIMES}" + f" · {words or 'T.C. ?'}" * tries[0]

        def commits_on(lines):
            """Which lines those are"""
            section = range(lines.index("## Commits"), lines.index("## Notes")) if "## Commits" in lines else ()
            return [i for i in section if lines[i].startswith("- `")]

        def others(lines):
            return [line for line in lines if line and not line.startswith(("Easy · ", "- `", "## Commits"))]

        page.git = git
        for round_ in range(600):  # in half of them, the commits are shuffled
            # That day, and what you wrote on the page
            page.clock.today, page.stopwatch.LIMITS["Easy"], log[:] = lambda: DAY, 15, [commit() for _ in range(die.randint(0, 3))]
            (tries, words), code = hand_in(), complexity()
            words = (words or code) * tries[0]  # it's only on the page if a try was accepted
            self.comment(code or "T.C. ?")
            self.project.path(PAGE).unlink(missing_ok=True)
            page.update(DAY, original)
            lines = self.page().split("\n")
            self.assertIn(facts(tries, words), lines)
            for place in sorted(die.sample(range(lines.index("## the-process") + 1, lines.index("## Notes") + 2), die.randint(0, 3)), reverse=True):
                lines.insert(place, die.choice(("text {}  ", "> quote {}", "- item {}", "**45m** {}", "", foreign)).format(next(count)))
            if shuffled := die.random() < .5:
                where = commits_on(lines)
                for i, line in zip(where, die.sample([lines[i] for i in where], len(where))):
                    lines[i] = line
            before = "\n".join(lines)
            self.project.write(PAGE, before)

            # Months later, on whichever computer
            page.clock.today = lambda: DAY + datetime.timedelta(days=60)
            since = {what for what in ("attempts", "conflict", "code", "limit", "folder", "amended", "rebased", "commit") if die.random() < .3}
            now, now_words = hand_in() if "attempts" in since else (tries, "")
            if "conflict" in since:
                self.project.write(f"{TWO_SUM}/attempts.md", "<<<<<<< HEAD\n| 1 | 2026-11-13 09:10 | x |\n")
            if "code" in since:
                self.comment((code := complexity()) or "T.C. ?")
            if "folder" in since:
                folder.rename(away)
            if since & {"conflict", "folder"}:
                now, now_words = (False, 0), ""
            if "limit" in since:
                page.stopwatch.LIMITS["Easy"] = 20
            if log and since & {"amended", "rebased"}:
                at = die.randrange(len(log))
                number, date, said = log[at]
                log[at] = commit(date, said)
                if "rebased" in since:  # on the other one, so here nobody has heard of the old number
                    del dates[number]
            if "commit" in since:
                log.insert(0, commit())

            with self.subTest(round=round_, since=since, before=before), mock.patch.object(page, "say"):
                changed = page.fill_in(DAY, page.attempts_on(DAY))
                after = self.page().split("\n")
                self.assertEqual([line for line in after if line.startswith("Easy · ")], [facts(max(tries, now), now_words or words or code * ("folder" not in since))])
                self.assertCountEqual([line for line in after if line.startswith("- `")],
                                      [*(line for line in lines if line.startswith("- `1234567`")), *(f"- `{number}` {said}" for number, _, said in log)])
                self.assertEqual(others(after), others(lines))
                self.assertEqual(changed, after != lines)
                self.assertEqual([after[i][3:10] for i in commits_on(after) if after[i][3:10] != "1234567"], [number for number, *_ in log])
                if Counter(after) == Counter(lines) and not shuffled:
                    self.assertEqual(after, lines)
                self.assertFalse(page.fill_in(DAY, page.attempts_on(DAY)))
            if away.exists():
                away.rename(folder)

    def test_you_can_always_read_it(self):
        """Also when there's something to add, and it can't be saved."""
        self.says("show 13 nov", code=0)
        self.comment("T.C. O(N), S.C. O(N)")
        before, folder = self.page(), self.project.path(PAGE).parent
        self.assertIn("mine", self.says("ulimit -f 0; show 13 nov 2>&1 | cat", "File too large", self.facts("✓ 2 tries", "T.C. ?")))
        self.addCleanup(folder.chmod, 0o700)
        folder.chmod(0o500)
        self.assertNotIn("Traceback", self.says("show 13 nov", "Permission denied", self.facts("✓ 2 tries", "T.C. ?"), code=0))
        self.assertEqual(self.page(), before)
        self.assertEqual([file.name for file in folder.iterdir()], ["13th_NOV_2026.md"])
        folder.chmod(0o700)
        self.says("show 13 nov", self.facts("✓ 2 tries", "T.C. O(N), S.C. O(N)"), code=0)

    def test_many_at_once(self):
        self.comment("T.C. O(N), S.C. O(N)")
        expected = self.page().replace("T.C. ?", "T.C. O(N), S.C. O(N)")
        self.assertNotIn("FAILED", self.says("for i in {1..12}; do (show 13 nov > /dev/null || echo FAILED) & done; wait", code=0))
        self.assertEqual(self.page(), expected)
        self.assertEqual([file.name for file in self.project.path(PAGE).parent.iterdir()], ["13th_NOV_2026.md"])


class WhenSomethingIsWrong(Show):
    """Whatever happens around it, a page is whole or it isn't changed."""

    def setUp(self):
        super().setUp()
        self.book(("09:00", "track", "core-java\tL28"), ("10:00", "stop", "09:00"))
        self.says("show today", code=0)
        self.project.replace(PAGE, "## Notes\n", "## Notes\n" + "mine\n" * 400)
        self.before = self.page()

    def something_new(self):
        with open(self.project.path(f"{FOLDER}/2026-11"), "a") as book:
            at = datetime.datetime(2026, 11, 13, 20).timestamp()
            book.write(f"{at:.3f}\ttrack\tgym\n{at + 1800:.3f}\tstop\t{at:.3f}\n")

    def test_the_disk_is_full(self):
        self.something_new()
        printed = self.says("ulimit -f 1; show today", "show: File too large", code=1)  # as if there's room for 1 KB
        self.assertNotIn("Traceback", printed)
        self.assertEqual(self.page(), self.before)
        self.assertEqual([file.name for file in self.project.path(PAGE).parent.iterdir()], ["13th_NOV_2026.md"])  # nothing left behind
        printed = self.says("ulimit -f 0; track core-java L29", "track: can't write to", "File too large", code=1)
        self.assertNotIn("Traceback", printed)
        self.assertNotIn("●", printed)
        self.says("show today", "## gym", "mine\nmine\n", code=0)  # and when there's room again, nothing is missing

    def test_a_folder_you_cannot_write_to(self):
        self.something_new()
        folder = self.project.path(PAGE).parent
        folder.chmod(0o500)
        self.addCleanup(folder.chmod, 0o700)
        self.assertNotIn("Traceback", self.says("show today", "show: Permission denied: ", code=1))
        self.assertEqual(self.page(), self.before)

    def test_many_at_once(self):
        for _ in range(3):
            self.project.write(PAGE, self.before)  # so all of them have something to write
            self.something_new()
            printed = self.says("for i in {1..12}; do (show today > /dev/null || echo FAILED) & done; "
                                "for i in {1..6}; do (track core-java x$i > /dev/null || echo FAILED) & done; wait; track; show today",
                                "## gym", "mine\nmine\n", code=0)
            self.assertNotRegex(printed, "FAILED|No such file")
        self.assertEqual(self.page().count("mine\n"), 400)
        self.assertEqual(self.page().count("<!-- clock"), 1)
        self.assertEqual([file.name for file in self.project.path(PAGE).parent.iterdir()], ["13th_NOV_2026.md"])

    def test_writing_at_the_same_moment(self):
        """Six programs, 200 times each. In the end there's one whole page, and nobody stumbled."""
        program = """
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from clockme import page
for i in range(200):
    page.write(Path(sys.argv[2]), f"{sys.argv[3]} {i}\\n" * 300)
"""
        path, lib = self.project.path("journal/x.md"), str(self.project.root / "tools/lib")
        running = [subprocess.Popen([sys.executable, "-c", program, lib, str(path), str(i)], env=self.project.env) for i in range(6)]
        self.assertEqual([p.wait(60) for p in running], [0] * 6)
        lines = path.read_text().splitlines()
        self.assertEqual((len(lines), len(set(lines))), (300, 1))
        self.assertEqual([file.name for file in path.parent.glob("x*")], ["x.md"])

    def test_who_stops_reading(self):
        for command in ("show week", "show today"):
            self.assertNotRegex(self.says(f"{command} | head -1; {command} | true", code=0), "Traceback|BrokenPipe|ignored")

    def test_it_is_killed_while_it_paints(self):
        """A hundred times, each a little later"""
        self.something_new()
        self.says("for i in {0..99}; do show today > /dev/null 2>&1 & sleep 0.00$((i % 10)); sleep 0.0$((i / 10 % 10)); kill -9 $!; wait $!; done 2> /dev/null; true", code=0)
        self.assertIn(self.page().count("mine\n"), [400])
        self.assertTrue(self.page().endswith("-->\n"))
        self.says("show today", "## gym", code=0)

    def test_a_merge_conflict(self):
        self.project.replace(PAGE, "09:00:00  10:00:00", "<<<<<<< HEAD\n09:00:00  10:00:00")
        self.says("show today", "has a time I can't use, so I left the page alone:\n  <<<<<<< HEAD", code=1)


class Commits(Show):
    """The last one is on top. What's right is what git log says, on every page."""

    WAYS = (("2026-11-13 22:55", "show today"), ("2026-12-24 20:00", "show 13 nov"), ("2026-11-13 22:55", ":w"), ("2026-12-24 20:00", ":w"))

    def git(self, *arguments, at="2026-11-13 21:00"):
        dates = {"GIT_AUTHOR_DATE": at, "GIT_COMMITTER_DATE": at} if at else {"GIT_COMMITTER_DATE": "2026-11-14 11:00"}  # that's what git does by itself
        done = subprocess.run(["git", "-C", self.project.root, "-c", "user.name=x", "-c", "user.email=x@x", *arguments], capture_output=True, text=True, env=self.project.env | dates)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def commit(self, message, *files, at="2026-11-13 21:00"):
        for file in files:
            self.project.write(file, f"{message}\n")
        self.git("add", *files)
        self.git("commit", "-q", "-m", message, at=at)
        return self.git("rev-parse", "--short", "HEAD")

    def setUp(self):
        super().setUp()
        self.git("init", "-q")
        self.commit("the day before", "a", at="2026-11-13 03:59:59")
        self.book(("09:00", "track", "core-java\tL28"), ("10:00", "stop", "09:00"))

    def lines(self):
        return re.search(r"^## Commits\n(.*?)\n\n## Notes", self.page(), re.M | re.S)[1].split("\n")

    def solved(self, *times):
        """A commit at each of these times, and what show then says about them"""
        numbers = [self.commit(f"solve(x): q{i}", f"b{i}", at=at if "-" in at else f"2026-11-13 {at}") for i, at in enumerate(times)]
        self.says("show today", code=0)
        return [f"- `{number}` solve(x): q{i}" for i, number in enumerate(numbers)]

    def with_lines(self, lines):
        """This page, with these lines under Commits"""
        return re.sub(r"^## Commits\n.*?(?=^## Notes)", lambda _: "\n".join(["## Commits", *lines, "", ""]), self.page(), flags=re.M | re.S)

    def become(self, before, after):
        """These lines under Commits become those, when you open the page or save it: that day, or weeks later. Every other line of the
        page stays, and the next time nothing is written."""
        for moment, command in self.WAYS:
            with self.subTest(command, moment=moment, before=before):
                self.project.set_time(moment)
                self.project.write(PAGE, self.with_lines(before))
                expected, written = self.with_lines(after), []
                for _ in range(2):
                    self.saved() if command == ":w" else self.says(command, code=0)
                    self.assertEqual(self.lines(), after)
                    self.assertEqual(self.page(), expected)
                    written.append(self.project.path(PAGE).stat().st_ctime_ns)
                self.assertEqual(*written)

    def test_those_of_the_day(self):
        one = self.commit("solve(x): `a` & <b> [c](d) *e*", "b", at="2026-11-13 04:00")
        two = self.commit("last one", "c", at="2026-11-14 03:59:59")
        self.commit("the next day", "d", at="2026-11-14 04:00")
        self.commit("log: only the journal", "journal/x", at="2026-11-13 22:00")
        self.says("show today", code=0)
        self.assertEqual(self.lines(), [f"- `{two}` last one", f"- `{one}` solve(x): `a` & <b> [c](d) *e*"])

    def test_amended_and_from_another_repo(self):
        one = self.commit("first", "b")
        self.says("show today", code=0)
        self.git("checkout", "-q", "-b", "other")
        branch = self.commit("on another branch", "x", at="2026-11-13 12:00")
        self.git("checkout", "-q", "-")
        self.project.replace(PAGE, f"- `{one}` first\n", f"- `{one}` first, my words\n- `1234567` from core-java\n- `{branch}` my branch\n\nmine\n")
        self.git("commit", "-q", "--amend", "-m", "second")
        two = self.git("rev-parse", "--short", "HEAD")
        self.says("show today", code=0)
        self.assertEqual(self.lines(), [f"- `{two}` second", "- `1234567` from core-java", f"- `{branch}` my branch", "", "mine"])
        before = self.page()
        self.says("show today", code=0)
        self.assertEqual(self.page(), before)

    def test_one_that_came_later(self):
        """You ran show before you committed, or it was on the other computer. Opening that day is enough, and nothing else changes."""
        notes = "## Notes\n\n\nmine  \n\n\n\n"
        java = "- `1234567` from core-java\n- `1234567` and why\n"
        for section, mine in (("", ""), (f"## Commits\n{java}my words\n\n", "\nmy words\n"), ("## Commits\n\n", "")):
            with self.subTest(section):
                self.project.set_time("2026-11-13 22:55")
                self.project.path(PAGE).unlink(missing_ok=True)
                self.git("checkout", "-q", "--orphan", f"branch{len(section)}")  # so nothing was committed that day
                self.says("show today", code=0)
                self.assertNotIn("Commits", self.page())
                before = self.page().replace("## Notes\n", section + notes)
                self.project.write(PAGE, before)
                self.project.set_time("2026-12-24 20:00")
                self.says("show 13 nov", code=0)
                self.assertEqual(self.page(), before)
                one, two = (self.commit(f"solve(x): q{i}", f"b{i}{len(section)}", at=f"2026-11-13 21:0{i}") for i in (1, 2))
                self.commit("log: only the journal", f"journal/x{len(section)}", at="2026-11-13 22:00")
                self.says("show week; show month", code=1)
                self.assertEqual(self.page(), before)
                self.says("show 13 nov", code=0)
                self.assertEqual(self.page(), before.replace(section + notes, f"## Commits\n- `{two}` solve(x): q2\n- `{one}` solve(x): q1\n{java * bool(mine)}{mine}\n{notes}"))
                once = self.page()
                self.says("show 13 nov", code=0)
                self.assertEqual(self.page(), once)

    def test_rebased_on_another_computer(self):
        """git pull --rebase gives a commit another number. Here nobody has heard of the old one, so only its words tell that it's the same."""
        one, other = self.commit("revise(x): q4", "b", at="2026-11-13 09:30"), "- `1234567` solve(y): from core-java"
        self.says("show today", code=0)
        self.project.replace(PAGE, f"- `{one}` revise(x): q4\n", f"{other}\n- `{one}` revise(x): q4\n")
        self.git("commit", "-q", "--amend", "--no-edit", at="2026-11-13 09:31")
        self.git("reflog", "expire", "--expire=now", "--all")
        self.git("gc", "-q", "--prune=now")
        two = self.git("rev-parse", "--short", "HEAD")
        self.assertNotEqual(one, two)
        for moment, command in (("2026-12-24 20:00", "show 13 nov"), ("2026-11-13 22:55", "show today")):
            before = self.page()
            self.project.set_time(moment)
            self.says(command, code=0)
            self.assertEqual(self.lines(), [other, f"- `{two}` revise(x): q4"])
            self.project.write(PAGE, before)

    def test_your_words_behind_a_commit(self):
        """Also when the git of your other computer writes longer numbers."""
        one = self.commit("solve(x): q1", "b")
        self.says("show today", code=0)
        for length in (40, 12, 7):
            number = self.git("rev-parse", f"--short={length}", one)
            self.project.write(PAGE, re.sub(f"- `{one}.*", f"- `{number}` solve(x): q1, finally!", self.page()))
            two = self.commit(f"solve(x): q{length}", f"c{length}", at=f"2026-11-13 21:{length}")
            for moment, command in (("2026-12-24 20:00", "show 13 nov"), ("2026-11-13 22:55", "show today")):
                with self.subTest(command, length=length):
                    self.project.set_time(moment)
                    self.says(command, code=0)
                    self.assertEqual((self.lines()[-1], self.lines().count(f"- `{two}` solve(x): q{length}")), (f"- `{number}` solve(x): q1, finally!", 1))

    def test_a_page_from_before(self):
        """show used to paint the oldest one first. That turns around when you look at the page, and not when you look at something else."""
        a, b, c, d = self.solved("09:00", "10:00", "11:00", "12:00")
        self.assertEqual(self.lines(), [d, c, b, a])
        for before in ([a, b, c, d], [d, c, b, a], [b, d, a, c]):
            self.become(before, [d, c, b, a])
        before = self.with_lines([a, b, c, d])
        self.project.write(PAGE, before)
        self.says("show week; show today; show 14 nov", code=1)
        self.assertEqual(self.page(), before)

    def test_git_log_decides(self):
        """Not the dates. A rebase gives many commits the same second, and the clock of your other computer can be wrong."""
        lines, die = self.solved("21:00:05", "21:00:05", "21:00:05", "20:00", "22:00", "21:30")[::-1], dice(31)
        log = [line.split()[0] for line in self.git("log", "--oneline", "--abbrev=7").split("\n")]
        self.assertEqual([line[3:10] for line in self.lines()], log[:-1])
        self.assertEqual(self.lines(), lines)
        for before in (lines[::-1], *(die.sample(lines, len(lines)) for _ in range(3))):
            self.become(before, lines)

    def test_from_another_day(self):
        """You put them there yourself, or they only changed the journal. git log knows their place too."""
        a, b, c, d = self.solved("2026-11-12 21:00", "2026-11-13 21:00", "2026-11-15 21:00", "2026-11-20 21:00")
        e = f"- `{self.commit('log: this day', 'journal/x', at='2026-11-20 21:01')}` log: this day"
        for before in ([a, b, c, d, e], [e, d, c, b, a], [c, e, a, d, b]):
            self.become(before, [e, d, c, b, a])
        self.become([a, c, e], [e, c, b, a])  # show adds the one of that day, at its own place

    def test_from_another_repo(self):
        """Nobody can tell when that was. So it stays next to the commit it was next to, whichever way the page was painted."""
        a, b, c, d = self.solved("09:00", "10:00", "11:00", "12:00")
        x, y = "- `1234567` (core-java)", "- `7654321` from core-java too"
        for before, after in (([a, x, b, c, d], [d, c, b, x, a]), ([d, c, b, x, a], [d, c, b, x, a]),
                              ([x, a, b, c, d], [d, c, b, a, x]), ([a, b, c, d, x], [x, d, c, b, a]),
                              ([a, b, x, y, c, d], [d, c, y, x, b, a]), ([d, x, c, y, b, a], [d, x, c, y, b, a]),
                              ([b, c, x, a, d], [d, x, c, b, a]),  # as on 27 October 2026
                              ([c, x, a], [d, c, b, x, a]), ([x, y], [d, c, b, a, x, y])):  # and those of that day are added
            self.become(before, after)

    def test_what_git_log_misses(self):
        """You haven't pulled it yet, or you're in the middle of a rebase. It stays where it is, or two computers would undo each other's pages."""
        a, b, c, d = self.solved("09:00", "10:00", "11:00", "12:00")
        other = self.project.path("other")
        self.git("clone", "-q", "--bare", ".", other)
        self.git("reset", "-q", "--hard", "HEAD~2")
        for git_knows_them in (True, False):
            if not git_knows_them:
                self.project.path(".git/ORIG_HEAD").unlink()
                self.git("reflog", "expire", "--expire=now", "--all")
                self.git("gc", "-q", "--prune=now")
            found = subprocess.run(["git", "-C", self.project.root, "cat-file", "-e", d[3:10]], capture_output=True, env=self.project.env)
            self.assertEqual(found.returncode == 0, git_knows_them)
            self.become([d, c, b, a], [d, c, b, a])
            self.become([a, b, c, d], [d, c, b, a])
        self.git("fetch", "-q", other)
        self.git("reset", "-q", "--hard", "FETCH_HEAD")
        self.become([a, c, b, d], [d, c, b, a])

    def test_what_you_typed_between_them(self):
        """What you indent under a commit goes along with it. Anything else goes below them."""
        a, b, c = self.solved("09:00", "10:00", "11:00")
        under = ["  - took all evening", "    ", "  - and a night"]
        for before, after in (([a, under[0], under[2], b, c], [c, b, a, under[0], under[2]]), ([c, b, "\tone tab", a], [c, b, "\tone tab", a]),
                              ([f"{a}, finally!", b, c], [c, b, f"{a}, finally!"]),
                              (["above", a, "my words", b, "", "more", c], [c, b, a, "", "above", "my words", "", "more"]),
                              ([a, b, c, "", "```", b, c, "```"], [c, b, a, "", "```", b, c, "```"])):  # that's no list of commits
            self.become(before, after)
        self.project.set_time("2026-12-24 20:00")
        self.project.write(PAGE, before := self.with_lines(["above", c, "", "between", b, a, "", "", "below"]))
        self.says("show 13 nov", code=0)  # nothing is wrong with the order, so it has nothing to do here
        self.assertEqual(self.page(), before)

    def test_amended_with_your_words_under_it(self):
        """The new number takes the place of the old one, and what you wrote under it stays there."""
        a, b, c = self.solved("09:00", "10:00", "11:00")
        x, under = "- `1234567` (core-java)", "  - took all evening"
        self.git("commit", "-q", "--amend", "-m", "solve(x): q2, faster", at="2026-11-13 11:30")
        new = f"- `{self.git('rev-parse', '--short', 'HEAD')}` solve(x): q2, faster"
        self.become([x, c, under, b, a], [x, new, under, b, a])
        self.become([a, b, c, under, x], [x, new, under, b, a])
        self.become([c, under, c, b, a], [new, under, new, b, a])  # git had put it there twice, and what you wrote under one isn't lost

    def test_both_numbers_are_there(self):
        """The old one and the new one, after you solved a merge conflict by keeping both. It's the same commit, so one is enough."""
        a, b, c = self.solved("09:00", "10:00", "11:00")
        self.git("commit", "-q", "--amend", "-m", "solve(x): q2, faster", at="2026-11-13 11:30")
        new = f"- `{self.git('rev-parse', '--short', 'HEAD')}` solve(x): q2, faster"
        for before in ([new, c, b, a], [c, new, b, a], [a, c, b, new]):
            self.become(before, [new, b, a])
        longer = new.replace(new[3:10], self.git("rev-parse", "HEAD"))
        self.become([longer, c, b, a], [longer, b, a])
        other = "- `1234567` solve(x): q1"  # the same words, but nobody here knows it. It could be from core-java, so it stays
        self.become([new, other, b, a], [new, other, b, a])

    def test_rebased_with_your_words_behind_it(self):
        """That's what git pull does with your commits. They all get another number and the same second, and your words stay."""
        said = ("solve(x): q1", "solve(x): q12", "solve(x): q123")
        old = [self.commit(words, f"b{i}", at="2026-11-13 21:00:05") for i, words in enumerate(said)]
        self.says("show today", code=0)
        self.git("rebase", "-q", "--force-rebase", "HEAD~3", at="2026-11-13 22:00:05")
        new = self.git("log", "-3", "--format=%h").split("\n")[::-1]
        self.assertFalse({*old} & {*new})
        mine = (", finally!", "", " and one more")
        before, after = ([f"- `{number}` {words}{word}" for number, words, word in zip(numbers, said, mine)] for numbers in (old, new))
        for page in (before, before[::-1], [before[1], before[2], before[0]]):
            self.become(page, after[::-1])

    def test_you_change_it_the_next_day(self):
        """Late at night you made two commits, and after you got up you amended the last one and rebased the other, as git pull does. git
        dates them anew, but it still knows when you first made them. So they stay on the page of that night, once."""
        NEXT = PAGE.replace("13th", "14th")
        self.commit("solve(x): the evening", "b", at="2026-11-13 22:00")
        first = self.git("rev-parse", "HEAD")
        self.commit("solve(x): past midnight", "c", at="2026-11-14 00:30")
        self.commit("solve(x): almost four", "d", at="2026-11-14 03:59:59")
        self.project.set_time("2026-11-14 03:59:59")
        self.says("show today", code=0)
        self.assertEqual([line.partition(": ")[2] for line in self.lines()], ["almost four", "past midnight", "the evening"])
        before = self.lines()

        self.git("commit", "--amend", "-q", "--no-edit", at=None)
        self.git("rebase", "-q", "--force-rebase", first, at=None)
        self.commit("solve(x): at four", "e", at="2026-11-14 04:00")
        self.book(("2026-11-14 09:00", "track", "core-java\tL28"), ("2026-11-14 10:00", "stop", "2026-11-14 09:00"))
        self.project.set_time("2026-11-14 12:00")
        self.says("show today", code=0)
        self.assertEqual(re.findall(r"^- `\w+` solve\(x\): (.*)", self.page(NEXT), re.M), ["at four"])
        self.says("show 13 nov", code=0)
        now = self.git("log", "--format=- `%h` %s", "-3", "--skip=1").split("\n")
        self.assertEqual(self.lines(), now)
        self.assertEqual([one == other for one, other in zip(before, now)], [False, False, True])  # their numbers did change

    def test_you_commit_at_the_same_moment(self):
        """In another terminal, between two questions that show asks git. Then the page is right the next time."""
        page = self.project.load("clockme.page")
        rows, history = [("aaaaaaa", "1", "new"), ("bbbbbbb", "2", "old")], ["b" * 40, "c" * 40]
        page.git = lambda what, *arguments: subprocess.CompletedProcess(arguments, 0, "\n".join(history) if what == "rev-list" else "", "")
        there, right = ["- `ccccccc` another day"], ["- `aaaaaaa` new", "- `bbbbbbb` old", "- `ccccccc` another day"]
        self.assertEqual(page.with_commits(there, rows), right)
        history.insert(0, "a" * 40)
        self.assertEqual(page.with_commits(right, rows), right)

    def test_two_that_begin_the_same(self):
        """After thousands of commits, two of them can have the same first seven digits. git then writes one more."""
        page = self.project.load("clockme.page")
        a, b, c = "abcdef1" + "1" * 33, "abcdef1" + "2" * 33, "c" * 40
        history = [c, a, b]
        page.git = lambda what, *arguments: subprocess.CompletedProcess(arguments, 0, "\n".join(history) if what == "rev-list" else "", "")
        for number, right in ((a, [c, a]), (b, [c, b])):
            for lines in (right, right[::-1]):
                self.assertEqual(page.with_commits([f"- `{one[:8]}` x" for one in lines], []), [f"- `{one[:8]}` x" for one in right])
        history[:] = [a, c, b]
        self.assertEqual(page.with_commits([f"- `{c[:7]}` x", f"- `{a[:8]}` x"], []), [f"- `{a[:8]}` x", f"- `{c[:7]}` x"])
        self.assertEqual(page.with_commits([f"- `{b[:8]}` x", f"- `{c[:7]}` x"], []), [f"- `{c[:7]}` x", f"- `{b[:8]}` x"])

    def test_the_same_commit_twice(self):
        """git can do that when it puts two versions of a page together. One is enough, unless you wrote something behind it."""
        a, b = self.solved("09:00", "10:00")
        longer = a.replace(a[3:10], self.git("rev-parse", a[3:10]))  # the git of your other computer can write it like that
        for before, after in (([b, a, a], [b, a]), ([a, a, b, b], [b, a]), ([a, f"{a}, finally!", b], [b, f"{a}, finally!", a]), ([b, longer, a], [b, longer])):
            self.become(before, after)

    def test_git_does_not_answer(self):
        """Or it left a conflict in the page. Then the page stays as it is."""
        a, b, c = self.solved("09:00", "10:00", "11:00")
        for moment, command in self.WAYS:
            with self.subTest(command, moment=moment):
                self.project.set_time(moment)
                self.project.write(PAGE, before := self.with_lines(["<<<<<<< HEAD", a, b, "=======", a, c, ">>>>>>> theirs"]))
                self.project.write("before", json.dumps({str(self.project.path(PAGE)): before}))
                self.says(command.replace(":w", f"show --saved < {self.project.path('before')}"), "git left a conflict in 13th_NOV_2026.md", code=1)
                self.assertEqual(self.page(), before)
        self.project.fake_program("git", "exit 1")
        self.become([a, b, c], [a, b, c])

    def test_how_often_it_asks_git(self):
        """That takes a few milliseconds every time, so it doesn't do that for each commit on its own."""
        page, asked = self.project.load("clockme.page"), []
        ask, page.clock.today = page.git, lambda: DAY + datetime.timedelta(days=60)
        page.git = lambda *arguments: asked.append(arguments) or ask(*arguments)
        a, b, c = self.solved("09:00", "10:00", "2026-11-20 21:00")
        for lines, times in (([a, b], 1), ([b, a], 1), ([a, b, c], 2), ([c, b, a, *(f"- `{number}` (core-java)" for number in range(1000000, 1000050))], 3)):
            for look in (lambda: page.fill_in(DAY, {}), lambda: page.update(DAY, [])):
                self.project.write(PAGE, self.with_lines(lines))
                asked.clear()
                look()
                self.assertEqual(len(asked), times, asked)

    def test_in_any_order(self):
        """Hundreds of pages with commits from everywhere, and your words between them. Here git log is made up, so it's fast."""
        page, die, count = self.project.load("clockme.page"), dice(41), itertools.count(1)
        words = lambda: die.choice(("", ", finally! {}", "\n  - under it {}", "\n\t{}\n    {}")).replace("{}", f"{next(count)}")
        morning = int(self.project.load("clockme.clock").morning(DAY).timestamp())
        made = lambda number: morning + 60 * (9 - log.index(number)) + 86400 * (number not in day)  # that day, or the next one

        def git(what, *arguments):
            if "--ignore-missing" in arguments:
                return subprocess.CompletedProcess(arguments, 0, "".join(f"{was} {made(number)}\n" for number, was in amended.items()), "")
            return subprocess.CompletedProcess(arguments, 0, {"log": "".join(f"{number[:7]}\t{made(number)}\tq{number}\n" for number in log),
                                                              "rev-list": "".join(f"{number}\n" for number in log)}[what], "")
        page.git = git
        for round_ in range(600):
            log, foreign = ([f"{die.getrandbits(160):040x}" for _ in range(die.randint(0, most))] for most in (9, 4))  # the last commit first
            day = [number for number in log if die.random() < .7]
            right = [*log]
            for number in foreign:
                right.insert(die.randint(0, len(right)), number)
            missing = {number for above, number in zip(["", *right], right) if number in day and above not in foreign and die.random() < .3}
            amended = {number: f"{die.getrandbits(160):040x}" for number in day if number not in missing and die.random() < .2}
            shown = {number: number[:7 if number in amended else die.randint(7, 40)] for number in right}
            said = {number: f"q{number}{words()}" for number in right}
            there = [f"- `{amended.get(number, shown[number])}` {said[number]}" for number in right if number not in missing]
            known = [number for number in right if number not in missing and number in log]
            right = [f"- `{shown[number]}` {said[number]}" if number not in missing else f"- `{number[:7]}` q{number}" for number in right]
            split = lambda blocks: "\n".join(blocks).split("\n") if blocks else []
            with self.subTest(round=round_, there=there, log=log):
                rows = page.commits(DAY)
                self.assertEqual(page.with_commits(split(there), rows), split(right))
                if len(known) > 1:  # with one, nobody can tell which way it was painted
                    self.assertEqual(page.with_commits(split(there[::-1]), rows), split(right))
                mixed = page.with_commits(split(die.sample(there, len(there))), rows)
                self.assertCountEqual(mixed, split(right))
                self.assertEqual([line for line in mixed if line[:2] == "- " and line.split("q")[1][:40] in log],
                                 [line for line in split(right) if line[:2] == "- " and line.split("q")[1][:40] in log])
                self.assertEqual(page.with_commits(mixed, rows), mixed)

    def test_in_nvim(self):
        """An older page is right as soon as it opens. If you move a commit yourself, :w puts it back."""
        a, b, c = self.solved("09:00", "10:00", "11:00")
        self.project.replace(PAGE, 'work model: ""', 'work model: "home"')
        self.project.write(PAGE, self.with_lines([a, b, c]))
        self.project.set_time("2026-12-24 20:00")
        self.command("show 13 nov")
        self.cursor_in("13th_NOV_2026.md")
        order = r"solve\(x\): q2\n.*solve\(x\): q1\n.*solve\(x\): q0\n"
        self.see(order)
        self.type("/q2$")
        self.type("ddjp", enter=False)
        self.see(r"solve\(x\): q1\n.*solve\(x\): q0\n.*solve\(x\): q2\n")
        self.save()
        self.see(order)
        self.assertEqual(self.lines(), [c, b, a])
        self.quit()

    def test_a_git_that_writes_short_numbers(self):
        """You can set that. Then show wouldn't know its own lines any more, and add them every time."""
        self.commit("solve(x): q1", "b")
        self.git("config", "core.abbrev", "4")
        for moment, command in (("2026-11-13 22:55", "show today"), ("2026-12-24 20:00", "show 13 nov")):
            self.project.set_time(moment)
            self.says(f"{command}; {command}", code=0)
            self.assertEqual(len(self.lines()), 1)

    def test_none_and_no_git(self):
        self.says("show today", code=0)
        self.assertNotIn("Commits", self.page())
        self.project.fake_program("git", "exit 1")
        self.says("show today", code=0)


class InNvim(Show):
    def setUp(self):
        super().setUp()
        self.book(("09:00", "solve", QUESTION), ("09:30", "stop", "09:00"), ("10:00", "track", "core-java\tL28"), ("11:00", "stop", "10:00"))
        self.attempts(TWO_SUM, ("09:29", "submit", "Solution", "✓ Accepted"))

    def coloured(self, text):
        """The colour of the first block in the row with this text, or of the text itself"""
        for row in self.terminal.screen(colours=True).split("\n"):
            plain = re.sub(r"\x1b\[[\d;:]*m", "", row)
            if text in plain:
                found = re.findall(r"\x1b\[([\d;:]*)m(?=[█▌▐])", row) or re.findall(rf"\x1b\[([\d;:]*)m{re.escape(text)}", row)
                return re.sub(r"[;:]+", ";", found[0]) if found else ""
        return None

    def test_it_is_painted(self):
        self.open()
        self.see(r"^the-process  30m  33%")
        self.assertRegex(self.coloured("  Two Sum"), "166;209;137|38;5;1[45]")
        self.assertRegex(self.coloured("  L28"), "229;200;144|38;5;1[78]")
        self.assertNotIn("38;2", self.coloured("## Notes") or "")
        self.see(r"^… the exact times\. To open them: e, on the picture")
        self.assertNotIn("09:00:00", self.terminal.screen())
        self.see("^# 13th November 2026$")  # without the <sup> that GitHub needs
        self.see("^Revise next  Two Sum, Design HashSet, Design HashMap$")
        self.assertNotIn("Revise next", self.page())  # GitHub doesn't have to know
        self.assertNotIn("```", self.terminal.screen())
        self.quit()

    def test_an_older_day(self):
        """What came later is there as soon as it opens. Then you write in it as on any other page, and what it says about that day stays."""
        self.says("show today", code=0)
        self.project.replace(PAGE, 'work model: ""', 'work model: "home"')
        self.project.set_time("2026-12-24 20:00")
        self.comment("T.C. O(N), S.C. O(N)")
        self.command("show 13 nov")
        self.cursor_in("13th_NOV_2026.md")
        self.see(r"^Easy · ✓ 1 try · 30m of 15m · T\.C\. O\(N\), S\.C\. O\(N\)$")
        self.comment("T.C. O(N^2), S.C. O(1)")
        self.type("/^Easy")
        self.type("o> Of course, a map", enter=False)
        self.press("Escape")
        self.save()
        self.see("O\\(N\\)$\n(.*\n)?.*Of course, a map$")
        self.assertIn("\n> Of course, a map\n", self.project.read(f"{TWO_SUM}/attempts.md"))
        self.assertIn("### Two Sum\nEasy · ✓ 1 try · 30m of 15m · T.C. O(N), S.C. O(N)\n> Of course, a map\n", self.page())
        self.quit()

    def test_brackets_that_are_no_link(self):
        """nvim would hide them, and then you can't tell your bursts from the limit."""
        self.book(("09:00", "solve", QUESTION), ("09:10", "stop", "09:00"), ("09:20", "solve", QUESTION), ("09:25", "stop", "09:20"))
        self.says("show today", code=0)
        self.project.replace(PAGE, "## Notes\n", "## Notes\n[a link](https://x.example) and Q[1, 2]\n")
        self.open()
        self.see(r"^Easy · ✓ 1 try · 15m of 15m \[10m, 5m\] · T\.C\. \?$")
        self.see(r"^a link and Q\[1, 2\]$")
        self.quit()

    def test_the_time_against_the_limit(self):
        for minutes, group in ((30, "Error"), (15, "Ok")):
            self.book(("09:00", "solve", QUESTION), (f"09:{minutes}", "stop", "09:00"))
            self.project.path(PAGE).unlink(missing_ok=True)
            self.open()
            self.see(f"{minutes}m of 15m")
            found = self.nvim(f"luaeval(\"(function() vim.fn.search('{minutes}m of 15m') local p = vim.fn.getcurpos() local r = vim.inspect_pos(0, p[2]-1, p[3]-1).extmarks"
                              " return #r > 0 and r[1].opts.hl_group or '' end)()\")")
            self.assertEqual(found, f"Diagnostic{group}")
            self.quit()

    def test_your_notes(self):
        self.open()
        self.type("/## Notes")
        self.type("ogood day, see you tomorrow", enter=False)
        self.press("Escape")
        self.type("0ea!", enter=False)  # e goes to the end of a word, as always
        self.press("Escape")
        self.type(":w")
        self.see("^good! day, see you tomorrow$")
        self.terminal.wait(lambda: "good! day, see you tomorrow\n\n<!--" in self.page(), "it should be saved")
        self.quit()

    def test_a_time_that_was_wrong_when_it_was_loaded(self):
        """Someone else changed the page while it was open here. Once you've corrected it, all is well again."""
        self.open()
        good = self.page()
        self.project.write(PAGE, good.replace("10:00:00  11:00:00", "10:00:00  09:10:00"))
        self.type(":checktime")
        self.terminal.wait(lambda: "09:10:00" in self.nvim("join(getline(1, '$'))"), "nvim should have loaded it again")
        self.type(":echo 'and closed the times'")
        self.see("^and closed the times$")
        self.press("e")
        self.see("^10:00:00  09:10:00")
        self.type(":%s/09:10:00/10:30:00/")
        self.type(":w")
        self.see(r"1h 00m\*?\*? between 09:00 and 10:30")
        self.assertIn("### L28\n30m\n", self.page())
        self.quit()

    def test_correcting_a_time(self):
        self.open()
        self.press("e")
        self.see("^10:00:00  11:00:00  track  core-java  L28")
        self.type("/11:00:00")
        self.type("cW10:20:00", enter=False)
        self.press("Escape")
        self.type(":w")
        self.see(r"^\*?\*?50m\*?\*? between 09:00 and 10:20")
        self.see("^  L28 .*20m$")
        self.assertIn("### L28\n20m\n", self.page())
        self.see(r"… the exact times")  # closed again
        self.quit()

    def test_what_you_take_away_does_not_come_back(self):
        self.open()
        self.press("e")
        self.type("/L28$")
        self.type("dd:w")
        self.see(r"30m\*?\*? between 09:00 and 09:30")
        self.quit()
        for command in ("show today", "show week"):
            self.assertNotIn("core-java", self.says(command, code=0))

    def test_another_name(self):
        """The heading comes along, unless there's something of yours under it."""
        for mine in (False, True):
            self.open()
            if mine:
                self.type("/### L28")
                self.type("jomy words", enter=False)
                self.press("Escape")
                self.type("gg/^core-java")
            self.press("e")
            self.see("^10:00:00  11:00:00  track  core-java  L28")
            self.type(":%s/core-java  L28$/core-java  L28 wildcards/")
            self.type(":w")
            self.see("^### L28 wildcards")
            self.assertEqual(re.findall(r"^### L28.*\n.*", self.page(), re.M), ["### L28\nmy words"] * mine + ["### L28 wildcards\n1h 00m"])
            self.assertIn("## core-java\n", self.page())
            self.quit()
            self.project.path(PAGE).unlink()

    def test_a_time_that_cannot_be_right(self):
        self.open()
        self.press("e")
        self.type("/11:00:00")
        self.type("cW09:10:00", enter=False)
        self.press("Escape")
        self.type("/## Notes")
        self.type("omine", enter=False)
        self.press("Escape")
        self.type(":w")
        self.see("a time I can't use, so I left the page alone")
        self.press("Enter")
        self.assertIn("## Notes\nmine\n", self.page())  # what you wrote is saved
        self.assertIn("10:00:00  09:10:00", self.page())
        self.type(":%s/09:10:00/10:30:00/")
        self.type(":w")
        self.see(r"1h 00m\*?\*? between 09:00 and 10:30")
        self.quit()

    def test_where_you_worked(self):
        self.open(work_model="library")
        self.assertIn('work model: "library"\n', self.page())
        self.quit()
        self.command("show today")  # it asks once
        self.cursor_in("13th_NOV_2026.md")
        self.quit()

    def test_not_saying_where(self):
        self.command("show today")
        self.see("where did you work")
        self.press("Escape")
        self.cursor_in("13th_NOV_2026.md")
        self.assertIn('work model: ""\n', self.page())
        self.quit()

    def test_from_the_terminal_below_your_code(self):
        self.open()
        self.quit()
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("show today")
        self.cursor_in("13th_NOV_2026.md")
        self.see(r"^ +\d .* 13th_NOV_2026\.md +X$")  # in a tab of its own
        self.assertRegex(self.coloured("  Two Sum"), "166;209;137|38;5;1[45]")
        self.type(":q")
        self.cursor_in("terminal")
        self.type("track core-java L29; track; show today")  # it's painted again, and that's what you see
        self.cursor_in("13th_NOV_2026.md")
        self.quit()

    def test_going_below_saves_and_paints(self):
        self.open()
        self.press("e")
        self.type(":%s/11:00:00/10:20:00/")
        self.type("/## Notes")
        self.type("omine", enter=False)
        self.press("Escape")
        self.press("C-_")
        self.cursor_in("terminal")
        self.terminal.wait(lambda: "## Notes\nmine\n" in self.page(), "it should be saved")
        self.terminal.wait(lambda: "**50m** between 09:00 and 10:20\n" in self.page(), "it should be painted again")
        self.see(r"^  L28 .* 20m$")
        self.type("track core-java L29 since 21:00; track; show today")
        self.cursor_in("13th_NOV_2026.md")
        self.see("^  L29 ")
        self.assertIn("## Notes\nmine\n", self.page())
        self.quit()

    def test_going_below_when_it_cannot_be_saved(self):
        """Then nothing is painted, and once it can, what you took away stays away."""
        self.open()
        self.press("e")
        self.type(":g/^10:.*L28$/d")
        mode = self.project.path(PAGE).stat().st_mode
        self.project.path(PAGE).chmod(0o400)
        self.press("C-_")
        self.cursor_in("terminal")
        self.assertIn("### L28\n1h 00m\n", self.page())
        self.project.path(PAGE).chmod(mode)
        self.press("C-_")
        self.cursor_in("13th_NOV_2026.md")
        self.save()
        self.assertNotIn("L28", self.page())
        self.quit()

    def test_a_very_narrow_window(self):
        self.columns, self.rows = 60, 20
        self.open()
        self.assertNotIn("Press ENTER", self.terminal.screen())
        self.quit()


class OneDay(Show):
    """All of it together, the way you'd use it: Ctrl+T, submit, a note, track, and then your page"""

    online = True

    def test_from_ctrl_t_to_the_page(self):
        self.project.path("python/ahead").unlink()
        self.project.sign_in()
        self.project.replace(f"{TWO_SUM}/Solution.java", "    public int[]", "    // T.C. O(N), S.C. O(N)\n    public int[]")
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.type(":Time 12")  # you forgot to start it
        self.see(r"  12:0\d$")
        self.press("C-t")
        self.see(r"  12:0\d paused$")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type(f"track core-java L28 since {datetime.datetime.now():%H:%M}")
        self.see("^● core-java · L28, since")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.press("C-t")
        self.see(r"  12:0\d$")
        self.press("C-_")
        self.cursor_in("terminal")
        self.leetcode.answers("Wrong Answer")
        self.type("clear; submit")
        self.see("attempt 1 after 12m")
        self.leetcode.answers("Accepted")
        self.type("clear; submit")
        self.see("^A note for this one\\? Enter skips it:")
        self.type("The complement, of course!")
        self.see(r"  ✓ 12:\d\d$")
        self.type("clear; show today")
        self.see("where did you work")
        self.pick("home")
        self.see("^  Two Sum .* 12m$")
        (path,) = self.project.path(LOG).rglob("*.md")
        text = path.read_text()
        self.assertRegex(text, r"\*\*12m\*\* between \d\d:\d\d and \d\d:\d\d\n")
        self.assertIn("### Two Sum\nEasy · ✓ 2 tries · 12m of 15m · T.C. O(N), S.C. O(N)\n> The complement, of course!\n", text)
        self.assertIn('work model: "home"\n', text)
        self.assertRegex(self.project.read(f"{TWO_SUM}/attempts.md"), r"\| ✓ Accepted +\| 66/66 \| 12m \d\ds +\|")
        self.assertIn("> The complement, of course!", self.project.read(f"{TWO_SUM}/attempts.md"))

        # Once more from the terminal below, with the page still open. The note is the same one, and you add to it.
        self.type(":q")
        self.cursor_in("terminal")
        self.type("clear; submit two sum")
        self.see("^Your note, Enter keeps it: The complement, of course!$")
        self.type(" In a map.")
        self.see(r"^BELOW \d+>$")
        for file in (path, self.project.path(f"{TWO_SUM}/attempts.md")):
            self.assertEqual(re.findall(r"^>.*", file.read_text(), re.M), ["> The complement, of course! In a map."])
        self.type("clear; show today")
        self.cursor_in(path.name)
        self.see("The complement, of course! In a map.$")
        self.type(":qa!")
        self.back()

    def test_you_forgot_to_pause_it(self):
        """The morning of 31 December 2026: 20 minutes on the clock, and 5 of them were real. attempts.md got that, and the page didn't."""
        self.project.path("python/ahead").unlink()
        self.project.sign_in()
        hour = (datetime.datetime.now().hour - 12) % 24  # today began half a day ago, whenever you run this
        self.project.replace("tools/lib/clockme/clock.py", "NIGHT = 4 ", f"NIGHT = {hour} ")
        began = time.time() - 1371
        self.project.write(f"{FOLDER}/{datetime.date.today():%Y-%m}", f"{began:.3f}\tsolve\t{QUESTION}\n{began + 1191.4:.3f}\tstop\t{began:.3f}\n")
        self.project.write(f"home/.config/the-process/stopwatch/{QUESTION.replace('/', '.')}", "1191.4 paused\n")
        self.assertIn("**20m** between", self.says("show today", code=0))  # and you've already looked at your day
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.see(r"  19:51 paused$")
        self.type(":Time 5")
        self.see("^15m off your day too")
        self.see(r"  5:0\d$")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("clear; submit")
        self.see("^A note for this one\\? Enter skips it:")
        self.type("with my eyes closed")
        self.see(r"  ✓ 5:\d\d$")
        self.type(":qa!", enter=False)
        self.press("C-u")
        self.type("clear; show today | cat")
        self.see(r"^Easy · ✓ 1 try · 5m of 15m · ")
        (path,) = self.project.path(LOG).rglob("*.md")
        text = path.read_text()
        self.assertRegex(text, r"\*\*5m\*\* between \d\d:\d\d and \d\d:\d\d\n")
        self.assertRegex(self.project.read(f"{TWO_SUM}/attempts.md"), r"\| ✓ Accepted +\| 66/66 \| 5m \d\ds +\|")
        for file in (path, self.project.path(f"{TWO_SUM}/attempts.md")):
            self.assertIn("> with my eyes closed\n", file.read_text())
        self.press("C-_")
        self.type(":qa!")
        self.back()

    def test_submitting_with_the_page_above(self):
        """The page changes while it's open, and nvim shows that without a word."""
        self.project.path("python/ahead").unlink()
        self.project.sign_in()
        self.says("submit two sum; show today", code=0)
        (page,) = self.project.path(LOG).rglob("*.md")
        self.command("show today")
        self.see("where did you work")
        self.press("Escape")
        self.cursor_in(page.name)
        for typed, had in (("first", ""), (" and second", "first")):
            self.press("C-_")
            self.cursor_in("terminal")
            self.type("clear; submit two sum")
            self.see(f"^Your note, Enter keeps it: {had}$" if had else "^A note for this one")
            self.type(typed)
            self.see(r"^BELOW \d+>$")
            self.press("C-_")
            self.cursor_in(page.name)
            self.see(f"^> {had}{typed}$")
            self.assertNotRegex(self.terminal.screen(), "W1[1-6]|Press ENTER")
        self.type(":g/first and/s/$/, and mine")
        self.type(":w")
        attempts = self.project.path(f"{TWO_SUM}/attempts.md")
        self.terminal.wait(lambda: re.findall(r"^>.*", attempts.read_text(), re.M) == ["> first and second, and mine"], "attempts.md should have it")
        self.assertIn("\n> first and second, and mine\n", page.read_text())
        self.type(":qa!")
        self.back()


class YouForgotToStop(Show):
    def test_show_asks_too(self):
        self.book(("10:02", "track", "core-java\tL28"))
        self.command("show week")
        self.see("core-java · L28 has been on the clock for 12h 53m, since 10:02")
        self.see("When did you really stop\\? Like 11:00, or Enter if you're still at it:")
        self.type("11:02")
        self.assertIn("1h 00m on 1 day", self.back())
        self.command("show week")
        self.assertIn("1h 00m on 1 day", self.back())  # and not again

    def test_you_are_still_at_it(self):
        self.book(("10:02", "track", "core-java\tL28"))
        self.command("show week")
        self.see("or Enter if you're still at it:")
        self.press("Enter")
        self.assertIn("12h 53m on 1 day", self.back())
        self.says("show week", "12h 53m on 1 day", code=0)
        self.assertIn("core-java, L28", self.bursts()[-1])
        self.assertTrue(self.bursts()[-1].startswith("10:02- "))  # it goes on

    def test_nobody_is_there_to_ask(self):
        self.book(("10:02", "track", "core-java\tL28"))
        self.says("show week", "core-java · L28 was on the clock for 12h 53m. Did you forget to stop it? In a terminal, show asks", code=0)

        # The page has all of it now, and something else began. Your answer still counts.
        self.book(("10:02", "track", "core-java\tL28"), ("22:55", "track", "core-java\tL29"), ("22:58", "stop", "22:55"))
        self.project.set_time("2026-11-13 23:10")
        self.says("show today", "**12h 56m** between 10:02 and 22:58", code=0)
        self.command("show week")
        self.see("When did you really stop")
        self.type("11:02")
        self.assertIn("1h 03m on 1 day", self.back())
        self.assertIn("**1h 03m** between 10:02 and 22:58", self.page())


class Pickers(Show):
    def setUp(self):
        super().setUp()
        self.book(("2026-10-27 09:00", "track", "core-java\tL27"), ("2026-10-27 11:00", "stop", "2026-10-27 09:00"),
                  ("2026-10-31 09:00", "track", "the-process\tnotes"), ("2026-10-31 10:00", "stop", "2026-10-31 09:00"), month="2026-10")
        self.book(("2026-11-01 09:00", "track", "core-java\tL28"), ("2026-11-01 09:30", "stop", "2026-11-01 09:00"),
                  ("09:00", "track", "core-java\tL29"), ("10:00", "track", "the-process\tnotes"), ("10:30", "stop", "10:00"))

    def test_everything(self):
        self.command("show")
        self.see("Enter opens a day, and prints a week or a month")
        self.see(r"➤ today, Fri 13 November +1h 30m  ███$")
        rows = re.findall(r"^[➤ ▌]*(\S.*?)  .*?(\d.*)$", self.terminal.screen().partition("a month\n")[2].partition("╭")[0], re.M)
        self.assertEqual([name.strip() for name, _ in rows], [
            "today, Fri 13 November", "November 2026", "9 to 15 November 2026", "Fri 13 November", "1 November 2026", "Sun 1 November",
            "October 2026", "26 to 31 October 2026", "Sat 31 October", "Tue 27 October"])
        self.see(r"^[▌ ]+November 2026 +2h 00m  on 2 days$")
        self.assertRegex(self.terminal.screen(colours=True), r"38[;:]2[;:]+229[;:]200[;:]144m██")
        self.pick("27 oct")
        self.see("where did you work")
        self.press("Escape")
        self.cursor_in("27th_OCT_2026.md")
        self.type(":qa!")
        self.back()

    def test_a_month(self):
        self.command("show october")
        self.see(r"➤ October 2026 +3h 00m  on 2 days")
        self.assertNotIn("November", self.terminal.screen())
        self.press("Enter")
        self.assertRegex(self.back(), r"October 2026: 3h 00m on 2 days\n\ncore-java +2h 00m +67%  █+\nthe-process +1h 00m +33%  █+\n")
        self.command("show oct")
        self.see("➤ October 2026")
        self.press("Down", "Enter")
        self.assertIn("26 to 31 October 2026: 3h 00m on 2 days", self.back())

    def test_esc(self):
        self.command("show")
        self.see("➤ today")
        self.press("Escape")
        self.back()

    def test_without_a_terminal(self):
        printed = self.says("show", "show: Enter opens a day", "  October 2026", code=1)
        self.assertNotIn("\x1b", printed)

    def test_tab(self):
        def complete(typed, completed, tabs=1):
            self.press("C-u", "C-l")
            self.see(r"\A.*READY \d+>$")
            self.type(typed, enter=False)
            self.press(*["Tab"] * tabs)
            self.see(completed)
        self.says("show week", code=0)
        self.command("true")
        complete("show to", "show today$")
        complete("show nov", "show november$")
        complete("show 27", "show 27 oct$")
        complete("show 1", "1 nov +13 nov", tabs=2)
        self.press("C-u")
