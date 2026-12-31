"""How long you were at a question: that the page of the day, attempts.md and the stopwatch say the same, whichever one you change.
Your notes and complexities go both ways too, and those are in test_notes.py. :Time itself is in test_track.py."""

import contextlib
import datetime
import importlib.util
import io
import itertools
import json
import re
import subprocess
from pathlib import Path
from importlib.machinery import SourceFileLoader
from unittest import mock

from harness import TestCase, dice
from test_show import DAY, MODULES, PAGE, TWO_SUM, Show
from test_track import FOLDER, QUESTION, STOPWATCH, HowLongItReallyWas, Track, WithTheStopwatch

ATTEMPTS = f"{TWO_SUM}/attempts.md"
SEEN = "home/.config/the-process/notes.json"
DAYS = [DAY - datetime.timedelta(days=2), DAY - datetime.timedelta(days=1), DAY]
PALINDROME = f"{MODULES}/m_02_two_pointers/q_02_valid_palindrome"


def spent(seconds):
    return f"{seconds // 60}m {seconds % 60:02}s" if seconds < 3600 else f"{seconds // 3600}h {seconds // 60 % 60:02}m {seconds % 60:02}s"


class WhatATimeSays(TestCase):
    def setUp(self):
        super().setUp()
        self.times = self.project.load("clockme.times")

    def test_what_you_type(self):
        for text, said in (("8m 27s", (507, [])), ("8m", (480, [])), ("8", (480, [])), ("8 min", (480, [])), ("8 minutes", (480, [])), ("8:27", (507, [])), ("1:08:27", (4107, [])),
                           ("1h", (3600, [])), ("1h 08m 27s", (4107, [])), ("1h8m", (4080, [])), ("42s", (42, [])), ("0m", (0, [])), ("", (0, [])), ("no time", (0, [])),
                           ("8m 27s [5m, 3m]", (507, [5, 3])), ("8m[5,3]", (480, [5, 3])), ("8M [5m]", (480, [5])), ("8m []", (480, [])), ("[5m, 3m]", (0, [5, 3])),
                           ("8x", None), ("m", None), ("8:7", None), ("8m 27", None), ("-8m", None), ("eight", None), ("8m [5x, 3m]", None), ("8.5m", None)):
            with self.subTest(text):
                self.assertEqual(self.times.parse(text), said)

    def test_what_show_writes(self):
        """In the words of submit, and it can read them again."""
        for seconds, lengths, text in ((507, [300, 207], "8m 27s [5m, 3m]"), (507, [507], "8m 27s"), (42, [42], "42s"), (0.4, [0.4], ""), (0, [], ""), (4107, [3600, 507], "1h 08m 27s [60m, 8m]"),
                                       (507, [207], "8m 27s [5m, 3m]"), (310, [300, 10], "5m 10s")):  # what the clock had no room for comes first, and 10 seconds are 0m
            with self.subTest(text):
                self.assertEqual(self.times.spoken(seconds, lengths), text)
                self.assertEqual(self.times.parse(text)[0], int(seconds))


class HowLongTheBurstsAre(TestCase):
    """The sums behind it, with a day that has nothing but this"""

    def setUp(self):
        super().setUp()
        self.times = self.project.load("clockme.times")

    def test_which_burst_gets_it(self):
        """(what they were, the time it was, what you made of it): how long they are then, and what's missing"""
        for had, was, typed, found, missing in (
            ([1192, 207], "23m 19s [20m, 3m]", "8m 27s", [300, 207], 0), ([1192, 207], "23m 19s [20m, 3m]", "3m 27s", [0, 207], 0), ([1192, 207], "23m 19s [20m, 3m]", "2m", [0, 120], 0),
            ([1192, 207], "23m 19s [20m, 3m]", "23m 19s [5m, 3m]", [300, 207], 0), ([1192, 207], "23m 19s [20m, 3m]", "23m 19s [3m]", [0, 207], 0),
            ([1192, 207], "23m 19s [20m, 3m]", "21m 52s [20m, 2m]", [1192, 120], 0), ([1192, 207], "23m 19s [20m, 3m]", "30m", [1192, 207], 401),
            ([1192, 207], "23m 19s [20m, 3m]", "", [0, 0], 0), ([], "", "8m", [], 480), ([600, 5, 600], "20m 05s [10m, 10m]", "15m 05s [10m, 5m]", [600, 5, 300], 0),
            ([600], "25m [15m, 10m]", "20m", [600], 0),  # 15 minutes of it aren't on the clock, so the first ones to go are those
            ([600], "25m [15m, 10m]", "8m", [480], 0), ([600], "5m", "4m", [240], 0),  # they said something else before that too
        ):
            with self.subTest(had, typed=typed):
                right, more = self.times.share_out(had, self.times.parse(was), self.times.parse(typed))
                self.assertEqual(([round(one) for one in right], round(more)), (found, missing))

    def test_a_day_that_becomes_empty(self):
        """You take away its only burst, and say that it was 5 minutes. Then it's not that burst with 5 more."""
        clock, page = self.project.load("clockme.clock"), self.project.load("clockme.page")
        at = lambda text: datetime.datetime.fromisoformat(f"2026-11-13 {text}")
        burst = page.Entry(at("09:00"), at("09:10"), "solve", QUESTION)
        for known in (False, True):  # does the clock here know it?
            with self.subTest(known=known):
                if known:
                    self.project.write(f"{FOLDER}/2026-11", f"{at('09:00').timestamp():.3f}\tsolve\t{QUESTION}\n{at('09:10').timestamp():.3f}\tstop\t{at('09:00').timestamp():.3f}\n")
                found = self.times.resize(DAY, lambda day: [burst], [(burst, 600)], (600, []), (300, [0]), "solve", QUESTION, clock.morning(DAY), at("10:00"))
                self.assertEqual(sum((entry.end - entry.start).seconds for entry in found[DAY]), 300)


class Times(Show):
    """You had forgotten to pause it: those first 20 minutes were 5. Then you went on for 3 more. A run was wrong, and then it was accepted."""

    CLOCK = (("09:17:47", "solve", QUESTION), ("09:37:39", "stop", "09:17:47"), ("09:40:32", "solve", QUESTION), ("09:43:59", "stop", "09:40:32"),
             ("10:00", "track", "core-java\tL28"), ("10:30", "stop", "10:00"))
    MADE = (("09:41", "run", "✗ Wrong Answer", "20m 32s [20m, 1m]"), ("09:43", "submit", "✓ Accepted", "23m 19s [20m, 3m]"))
    LONG = ["09:17:47  09:37:39", "09:40:32  09:43:59"]
    RIGHT = ["09:17:47  09:22:47", "09:40:32  09:43:59"]
    ANSWER = "Two Sum differs in attempts.md. To choose: show today"

    def setUp(self):
        super().setUp()
        self.project.write(f"{TWO_SUM}/attempts.md", "")
        self.project.path(ATTEMPTS).unlink()
        self.live()

    def live(self, clock=CLOCK, made=MADE, stopwatch="1399.4 accepted"):
        for file in (PAGE, SEEN, *map(self.project.short, self.project.path(FOLDER).glob("*"))):
            self.project.path(file).unlink(missing_ok=True)
        self.book(*clock)
        self.hand_in(*made)
        self.project.write(STOPWATCH, f"{stopwatch}\n")
        self.project.set_time("2026-11-13 22:55")
        self.says("show today", code=0)
        self.project.replace(PAGE, 'work model: ""', 'work model: "home"')
        self.says("show today", code=0)

    def hand_in(self, *made):
        """[("09:43", "submit", "✓ Accepted", "8m 27s")]"""
        self.attempts(TWO_SUM, *((when, what, "Solution", result) for when, what, result, _ in made))
        text = self.project.read(ATTEMPTS)
        for when, what, result, spent in made:
            row = f"| {when if '-' in when else f'2026-11-13 {when}'} | {what} | Solution | {result} | 1/1 |"
            self.assertEqual(text.count(f"{row} |"), 1)
            text = text.replace(f"{row} |", f"{row} {spent} |")
        self.project.write(ATTEMPTS, text)
        attempts = self.project.load("leet.attempts")
        attempts.save(self.problem(), *attempts.load(self.problem()))  # with the columns as wide as it makes them

    def problem(self):
        return next(problem for problem in self.project.load("neetcode.problems").load_problems() if problem.title == "Two Sum")

    # --- what they say ---

    def exact(self, page=PAGE, what=QUESTION):
        return [line.partition("  solve")[0].strip() for line in self.times(page) if line.endswith(what)]

    def your_times(self):
        """Your time of every attempt, from old to new"""
        return [attempt.time for attempt in self.project.load("leet.attempts").load(self.problem())[2]]

    def shown(self, page=PAGE):
        """23m of 15m [20m, 3m]"""
        found = re.search(r"(?<=### Two Sum\n)\w+ · [^·\n]* · ([^·\n]*)", self.page(page))
        return found and found[1].strip()

    def stopwatch(self):
        seconds, state = self.project.read(STOPWATCH).split()[:2]
        return float(seconds), state

    def all_say(self, exact, shown, *rows, other=30):
        """The page, its total and its picture, attempts.md, the stopwatch and both reports"""
        minutes = int(shown.split("m ")[0]) if shown != "no time" else 0
        self.assertEqual((self.exact(), self.shown(), self.your_times()), (exact, shown, [*rows]))
        clock, report = self.project.load("clockme.clock"), self.project.load("clockme.report")
        total = clock.spoken(minutes + other)
        self.assertIn(f"\n**{total}** between ", self.page())
        self.assertRegex(self.page(), rf"\n  Two Sum +\S+ +{f'{minutes}m' if minutes else 'no time'}\n")
        for path in (report.week_path(report.week_of(DAY)), report.month_path(DAY.replace(day=1))):
            self.assertIn(f"\n**{total}** on 1 day", path.read_text())
        seconds = sum((datetime.datetime.strptime(end.strip("+"), "%H:%M:%S") - datetime.datetime.strptime(start, "%H:%M:%S")).seconds for start, end in map(str.split, exact))
        self.assertAlmostEqual(self.stopwatch()[0], seconds, delta=1.5)
        self.assertEqual(self.stopwatch()[1], "accepted")

    def everything(self):
        files = [file for folder in ("journal", "src", "home/.config/the-process/stopwatch") for file in self.project.path(folder).rglob("*") if file.is_file()]
        return {self.project.short(file): file.read_text() for file in files}

    def settled(self, *commands):
        """Whatever you run now, there's nothing left to do, and nobody asks you anything. Not a file is written."""
        def written():
            return {file: self.project.path(file).stat().st_mtime_ns for file in self.everything()}
        before = written()
        for file in (PAGE, ATTEMPTS):
            self.assertEqual(self.saved(file=file), "")
        for command in commands or ("show today", "stats two sum", "show week"):
            self.assertNotIn("differs", self.says(command, code=0))
        self.assertEqual({file for file, when in written().items() if before.get(file) != when}, set())

    # --- changing one ---

    def change(self, file, old, new, w=True, count=1):
        """With w that's in our nvim, so show hears of it right away. Without, it was in another editor. Returns what show said."""
        before = self.project.read(file)
        self.assertEqual(before.count(old), count, old)
        self.project.write(file, before.replace(old, new))
        return self.saved(before, file) if w else ""


class YouForgotToPauseIt(Times):
    """And you put it right in one of the three, in our nvim. After :w the others have it too."""

    def test_it_is_the_same_everywhere(self):
        self.all_say(self.LONG, "23m of 15m [20m, 3m]", *(row[3] for row in self.MADE))
        self.settled()

    def test_in_attempts_md(self):
        """The [ ] fit it again, whether you corrected them or not. Or you correct only those."""
        for typed, exact, shown, *rows in (("8m 27s [5m, 3m]", self.RIGHT, "8m of 15m [5m, 3m]", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]"),
                                           ("8:27 [20m, 3m]", self.RIGHT, "8m of 15m [5m, 3m]", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]"),
                                           ("23m 19s [5m, 3m]", self.RIGHT, "8m of 15m [5m, 3m]", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]"),
                                           ("8 min", ["09:17:47  09:22:20", self.LONG[1]], "8m of 15m [5m, 3m]", "5m 13s [5m, 1m]", "8m 00s [5m, 3m]"),
                                           ("3m", ["09:40:32  09:43:32"], "3m of 15m", "40s", "3m"),
                                           ("", [], "no time", "", "")):
            with self.subTest(typed):
                self.live()
                self.assertEqual(self.change(ATTEMPTS, "23m 19s [20m, 3m]", typed), "")
                self.all_say(exact, shown, *rows)
                self.settled()

    def test_the_one_before_it(self):
        """That was accepted at 9:10, and then you went on. Whatever you say about the next one, the first one took 10 minutes."""
        for typed, exact in (("9m 30s", "09:10:30  09:20:00"), ("7m", "09:13:00  09:20:00"), ("2m", "09:15:00  09:17:00")):
            for corrected in (False, True):  # the clock could still know a longer burst, from before you corrected that
                with self.subTest(typed, corrected=corrected):
                    self.live([("09:00:30", "solve", QUESTION), *[("09:14", "stop", "09:00:30")] * corrected, ("09:10:30", "stop", "09:00:30"), ("09:15", "solve", QUESTION),
                              ("09:20", "stop", "09:15")],
                              [("09:10", "submit", "✓ Accepted", "10m 00s"), ("09:20", "submit", "✗ Wrong Answer", "5m 00s")], "300.0 paused")
                    self.assertEqual(self.change(ATTEMPTS, "5m 00s", typed), "")
                    self.assertEqual((self.exact(), self.your_times()), (["09:00:30  09:10:30", exact], ["10m 00s", typed]))
                    self.settled()

    def test_something_begins_at_that_moment(self):
        """You correct the page, and just then you go on, or start something else. The page you saved doesn't know that yet, but it stays."""
        times, clock, page = map(self.project.load, ("clockme.times", "clockme.clock", "clockme.page"))
        entry = lambda line, what=QUESTION: page.Entry(*(datetime.datetime.fromisoformat(f"2026-11-13 {at}") for at in line.split()), "solve", what)
        others = [page.Entry(entry("10:00:00  10:30:00").start, entry("10:00:00  10:30:00").end, "track", "core-java\tL28")]
        for line in (f"solve\t{QUESTION}", "track\tcore-java\tL29"):
            with self.subTest(line):
                self.live()
                self.project.set_time("2026-11-13 22:55")
                now = datetime.datetime(2026, 11, 13, 22, 55).timestamp()
                with mock.patch.object(clock, "today", lambda: DAY), mock.patch.object(times.time, "time", lambda: now):
                    was, after = ([*map(entry, lines), *others] for lines in (self.LONG, self.RIGHT))
                    page.change_times(DAY, after)
                    with self.project.path(f"{FOLDER}/2026-11").open("a") as file:
                        file.write(f"{now - 5:.3f}\t{line}\n")
                    if line.startswith("solve"):
                        self.project.write(STOPWATCH, f"5.0 running {now:.1f}\n")
                    times.page_changed(DAY, was, after)
                    self.assertEqual(self.your_times()[1], "8m 27s [5m, 3m]")
                    last = clock.read(clock.months())[-1]
                    self.assertEqual((last.start, last.end), (round(now - 5, 3), None))
                self.assertNotIn("differs", self.says("show today", code=0))
                self.assertRegex(self.page(), rf"\n22:54:55  22:55:0\d\+ {line.partition(chr(9))[0]}  ")
                self.assertEqual(self.exact()[:2], self.RIGHT)

    def test_the_time_of_the_run(self):
        """That's in the middle of the second burst, so the rest of that one stays."""
        self.assertEqual(self.change(ATTEMPTS, "20m 32s [20m, 1m]", "5m 40s"), "")
        self.all_say(self.RIGHT, "8m of 15m [5m, 3m]", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]")
        self.settled()

    def test_where_you_read_it(self):
        """Under the heading on the page. You don't have to correct the [ ] behind it."""
        short = ["09:17:47  09:22:39", self.LONG[1]]
        for old, new, exact, shown, *rows in (("23m of 15m [20m, 3m]", "8m of 15m [20m, 3m]", short, "8m of 15m [5m, 3m]", "5m 32s [5m, 1m]", "8m 19s [5m, 3m]"),
                                              ("23m of 15m [20m, 3m]", "8m", short, "8m of 15m [5m, 3m]", "5m 32s [5m, 1m]", "8m 19s [5m, 3m]"),
                                              ("23m of 15m", "8 min of 15m", short, "8m of 15m [5m, 3m]", "5m 32s [5m, 1m]", "8m 19s [5m, 3m]"),
                                              ("[20m, 3m]", "[5m, 3m]", short, "8m of 15m [5m, 3m]", "5m 32s [5m, 1m]", "8m 19s [5m, 3m]"),
                                              ("23m of 15m [20m, 3m]", "3m of 15m", self.LONG[1:], "3m of 15m", "40s", "3m 27s"),
                                              ("23m of 15m [20m, 3m]", "0m", [], "no time", "", "")):
            with self.subTest(new):
                self.live()
                self.assertEqual(self.change(PAGE, f" · {old}" if old[0] != "[" else old, f" · {new}" if old[0] != "[" else new), "")
                self.all_say(exact, shown, *rows)
                self.settled()

    def test_the_exact_times(self):
        for old, new, exact, shown, *rows in ((self.LONG[0], self.RIGHT[0], self.RIGHT, "8m of 15m [5m, 3m]", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]"),
                                              (self.LONG[0], "09:32:39  09:37:39", ["09:32:39  09:37:39", self.LONG[1]], "8m of 15m [5m, 3m]", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]"),
                                              (f"{self.LONG[0]}  solve  {QUESTION}\n", "", self.LONG[1:], "3m of 15m", "40s", "3m 27s"),
                                              (self.LONG[1], "09:40:32  09:42:32", [self.LONG[0], "09:40:32  09:42:32"], "22m of 15m [20m, 2m]", "20m 32s [20m, 1m]", "21m 52s [20m, 2m]")):
            with self.subTest(new):
                self.live()
                self.assertEqual(self.change(PAGE, old, new), "")
                self.all_say(exact, shown, *rows)
                self.settled()

    def test_you_change_your_mind(self):
        """u and :w, and all of it is as it was, to the letter."""
        first = self.everything()
        for file, old, new in ((ATTEMPTS, "23m 19s [20m, 3m]", "8m"), (PAGE, " 23m of 15m [20m, 3m]", " 8m of 15m"), (PAGE, self.LONG[0], self.RIGHT[0]),
                               (PAGE, f"{self.LONG[0]}  solve  {QUESTION}\n", "")):
            with self.subTest(old, new=new):
                self.change(file, old, new)
                now = self.project.read(file)
                self.assertNotEqual(self.everything(), first)
                self.project.write(file, first[file])
                self.assertEqual(self.saved(now, file), "")
                self.assertEqual(self.everything(), first)
                self.settled()

    def test_it_took_longer(self):
        """The rest was right before your last burst, as far as nothing else was on the clock."""
        for file, old, new, exact, shown, *rows in ((ATTEMPTS, "23m 19s [20m, 3m]", "25m 19s", [self.LONG[0], "09:38:32  09:43:59"], "25m of 15m [20m, 5m]", "22m 32s [20m, 3m]", "25m 19s [20m, 5m]"),
                                                    (PAGE, " 23m of 15m", " 25m of 15m", [self.LONG[0], "09:38:32  09:43:59"], "25m of 15m [20m, 5m]", "22m 32s [20m, 3m]", "25m 19s [20m, 5m]"),
                                                    (PAGE, " 23m of 15m", " 30m of 15m", ["09:13:40  09:40:32", self.LONG[1]], "30m of 15m [27m, 3m]", "27m 32s [27m, 1m]", "30m 19s [27m, 3m]")):
            with self.subTest(new):
                self.live()
                self.assertEqual(self.change(file, old, new), "")
                self.all_say(exact, shown, *rows)
                self.settled()

    def test_there_was_never_so_much_time(self):
        """Something else was on the clock before that. So the page can't follow, and it says so once. What you typed in attempts.md stays."""
        busy = [("04:00", "track", "core-java\tL28"), ("09:17:47", "solve", QUESTION), *self.CLOCK[1:]]
        for file, old, new, message in ((ATTEMPTS, "23m 19s [20m, 3m]", "2h", "The page can't follow attempts.md of Two Sum: 13 November has no room for that\n"),
                                        (PAGE, " 23m of 15m", " 2h of 15m", "Two Sum stays as it was: 13 November has no room for that\n")):
            with self.subTest(new):
                self.live(busy)
                first = self.everything()
                self.assertEqual(self.change(file, old, new), message)
                now = self.everything()
                self.assertEqual({name for name in first if first[name] != now[name]}, {ATTEMPTS, STOPWATCH} if file == ATTEMPTS else set())
                self.assertEqual(self.your_times()[1], "2h" if file == ATTEMPTS else "23m 19s [20m, 3m]")
                self.settled()

    def test_a_time_that_nobody_can_read(self):
        """You hear it every time, until it's right. The others keep what they had."""
        said = "attempts.md of Two Sum has a time that I can't read: 8x. Write it like 8m, or 8m 27s\n"
        self.assertEqual(self.change(ATTEMPTS, "23m 19s [20m, 3m]", "8x"), said)
        self.assertEqual((self.exact(), self.stopwatch()), (self.LONG, (1399.4, "accepted")))
        self.says("show today", said, code=0)
        self.says("stats two sum", said, code=0)
        self.assertEqual(self.change(ATTEMPTS, " 8x ", " 8m 27s "), "")
        self.all_say(self.RIGHT, "8m of 15m [5m, 3m]", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]")
        self.settled()

        first = self.page()
        self.assertEqual(self.change(PAGE, " 8m of 15m", " 8. of 15m"), "I can't read this time: 8. [5m, 3m]. Write it like 8m\n")
        self.assertEqual(self.page(), first)

    def test_all_exact_times_at_once(self):
        """They're at the bottom, where you hardly see them, so dG under your notes takes them along. Then they come back. In another editor
        nothing else goes missing because of it. But you can delete every line."""
        for moment, w, clock in itertools.product(("2026-11-13 22:55", "2026-12-24 20:00"), (True, False), (True, False)):
            with self.subTest(moment=moment, w=w, clock=clock):
                self.live()
                self.project.set_time(moment)
                if not clock:  # it was on your other computer
                    self.project.path(f"{FOLDER}/2026-11").unlink()
                first, before = self.everything(), self.page()
                self.project.write(PAGE, before.partition("## Notes")[0] + "## Notes\n")
                said = self.saved(before) if w else self.says("show 13 nov", code=0)
                if w or clock or "12-24" in moment:
                    self.assertNotIn("differs", said)
                if w or clock:
                    self.assertEqual(self.everything(), first)
                else:  # nobody here knows them any more, and today's page is painted every time
                    self.assertEqual(self.shown(), "no time" if "11-13" in moment else "23m of 15m [20m, 3m]")
                    self.assertEqual((self.your_times(), self.stopwatch()), ([row[3] for row in self.MADE], (1399.4, "accepted")))
        self.live()
        self.assertEqual(self.change(PAGE, "".join(f"{line}  solve  {QUESTION}\n" for line in self.LONG), ""), "")
        self.all_say([], "no time", "", "")

    def test_what_began_after_it(self):
        """You went on in the same minute. The 6 seconds were 4 minutes, and so were both together, but that's not what you mean."""
        self.live([("10:49:07", "solve", QUESTION), ("10:49:13", "stop", "10:49:07"), ("10:49:59", "solve", QUESTION), ("10:53:52", "stop", "10:49:59")],
                  [("10:49", "submit", "✓ Accepted", "6s"), ("10:53", "submit", "✓ Accepted", "3m 53s")], "233.0 accepted")
        self.assertEqual(self.change(ATTEMPTS, " 6s ", " 4m "), "")
        self.assertEqual((self.exact(), self.your_times()), (["10:45:13  10:49:13", "10:49:59  10:53:52"], ["4m", "3m 53s"]))
        self.settled()

    def test_you_had_started_over(self):
        """The stopwatch is at 0:00 for the next go, whatever you correct about the one before."""
        for file, old, new in ((PAGE, self.LONG[0], self.RIGHT[0]), (PAGE, " 23m of 15m", " 8m of 15m"), (ATTEMPTS, "23m 19s [20m, 3m]", "8m 27s")):
            with self.subTest(new):
                self.live(self.CLOCK, [(when, what, "✗ Wrong Answer", spent) for when, what, _, spent in self.MADE], "0.0 paused")
                self.assertEqual(self.change(file, old, new), "")
                self.assertEqual((self.shown(), self.project.read(STOPWATCH)), ("8m of 15m [5m, 3m]", "0.0 paused\n"))
                self.settled()

    def test_still_on_the_clock(self):
        """Then nobody knows yet how long it is, and only nvim can change that."""
        self.project.set_time("2026-11-13 09:42")
        self.live(self.CLOCK[:3], self.MADE[:1], "1280.0 running 1794559320.0")
        self.project.set_time("2026-11-13 09:42")
        self.assertIn("+", self.exact()[1])
        said = self.change(ATTEMPTS, "20m 32s [20m, 1m]", "5s")
        self.assertIn("The page can't follow attempts.md of Two Sum: it's still on the clock. Pause it first, or type :Time in nvim\n", said)
        self.assertEqual(self.your_times(), ["5s"])

    def test_what_is_not_about_it(self):
        """Another question, another solution, another day. None of their files is written."""
        other = "neetcode_250/m_01_arrays_and_hashing/q_09_design_hashset/Solution"
        self.live([("2026-11-12 09:00", "solve", QUESTION), ("2026-11-12 09:30", "stop", "2026-11-12 09:00"), *self.CLOCK, ("11:00", "solve", other), ("11:10", "stop", "11:00")],
                  [("2026-11-12 09:30", "submit", "✓ Accepted", "30m 00s"), *self.MADE])
        for file, old, new in ((ATTEMPTS, "23m 19s [20m, 3m]", "8m 27s"), (PAGE, " 23m of 15m", " 8m of 15m"), (PAGE, self.LONG[0], self.RIGHT[0])):
            with self.subTest(new):
                first = self.everything()
                self.assertEqual(self.change(file, old, new), "")
                now = self.everything()
                changed = {name for name in now if first.get(name) != now[name]}
                self.assertEqual({name for name in changed if "/report/" not in name}, {PAGE, ATTEMPTS, STOPWATCH})
                self.assertEqual(self.your_times()[0], "30m 00s")
                self.assertIn("### Design HashSet\nEasy · not submitted · 10m of 15m\n", self.page())
                self.project.write(file, first[file])
                self.saved(now[file], file)
                self.assertEqual(self.everything(), first)

    def test_an_activity(self):
        """That's only on the page, but its exact times follow too."""
        self.assertEqual(self.change(PAGE, "### L28\n30m\n", "### L28\n12m\n"), "")
        self.assertIn("10:00:00  10:12:00  track  core-java  L28\n", self.page())
        self.assertIn("\n**35m** between ", self.page())
        self.settled()


class OnOtherDays(Times):
    """An attempt counts what you did since you began, or since it was accepted, also yesterday."""

    YESTERDAY = "journal/log/2026/11/12th_NOV_2026.md"
    NIGHT = (("2026-11-12 23:50", "solve", QUESTION), ("2026-11-13 04:30", "stop", "2026-11-12 23:50"))

    def two_days(self):
        self.live([("2026-11-12 21:00", "solve", QUESTION), ("2026-11-12 21:20", "stop", "2026-11-12 21:00"), ("09:00", "solve", QUESTION), ("09:03", "stop", "09:00")],
                  [("2026-11-12 21:15", "run", "✗ Wrong Answer", "15m 00s"), ("09:03", "submit", "✓ Accepted", "23m 00s [20m, 3m]")], "1380.0 accepted")
        self.assertEqual((self.exact(self.YESTERDAY), self.exact()), (["21:00:00  21:20:00"], ["09:00:00  09:03:00"]))

    def test_yesterday_and_today(self):
        """You forgot to pause it last night, and it was accepted this morning."""
        for file, old, new in ((self.YESTERDAY, "21:20:00", "21:05:00"), (self.YESTERDAY, " 20m of 15m", " 5m of 15m"), (ATTEMPTS, "23m 00s [20m, 3m]", "8m")):
            with self.subTest(file, new=new):
                self.two_days()
                first = self.everything()
                self.assertEqual(self.change(file, old, new), "")
                self.assertEqual((self.exact(self.YESTERDAY), self.exact()), (["21:00:00  21:05:00"], ["09:00:00  09:03:00"]))
                self.assertEqual((self.shown(self.YESTERDAY), self.shown(), self.your_times(), self.stopwatch()), ("5m of 15m", "3m of 15m", ["5m 00s", "8m 00s [5m, 3m]"], (480, "accepted")))
                self.settled()
                now = self.project.read(file)
                self.project.write(file, first[file])
                self.assertEqual(self.saved(now, file), "")
                self.assertEqual(self.everything(), first)

    def test_all_through_the_night(self):
        """A day ends at 4 in the morning, so that burst is on two pages. It's still one, and nothing is wrong with it."""
        self.live(self.NIGHT, [("04:30", "submit", "✓ Accepted", "4h 40m 00s")], "16800.0 accepted")
        self.settled("show 12 nov", "show today", "stats two sum")
        self.assertEqual((self.exact(self.YESTERDAY), self.exact()), (["23:50:00  04:00:00"], ["04:00:00  04:30:00"]))
        self.assertEqual(self.change(ATTEMPTS, "4h 40m 00s", "20m"), "")
        self.assertEqual((self.exact(self.YESTERDAY), self.exact(), self.your_times()), ([], ["04:00:00  04:20:00"], ["20m"]))
        self.settled("show 12 nov", "show today", "stats two sum")

    def test_weeks_later(self):
        """The rest of that page stays as it is."""
        for file, old, new, *rows in ((ATTEMPTS, "23m 19s [20m, 3m]", "8m 27s", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]"), (PAGE, self.LONG[0], self.RIGHT[0], "5m 40s [5m, 1m]", "8m 27s [5m, 3m]"),
                                      (PAGE, " 23m of 15m", " 8m of 15m", "5m 32s [5m, 1m]", "8m 19s [5m, 3m]")):
            with self.subTest(new):
                self.live()
                self.project.replace(PAGE, "## Notes\n", "## Notes\nIt was raining.\n")
                self.project.set_time("2026-12-24 20:00")
                page = self.page()
                self.assertEqual(self.change(file, old, new), "")
                self.assertEqual((self.shown(), self.your_times()), ("8m of 15m [5m, 3m]", rows))
                for one, other in ((" 23m of 15m [20m, 3m]", " 8m of 15m [5m, 3m]"), ("**53m**", "**38m**"), (self.LONG[0], self.exact()[0])):
                    page = page.replace(one, other)
                self.assertEqual(self.page().partition("```\n\n")[2], page.partition("```\n\n")[2])
                self.settled("show 13 nov", "stats two sum")

    def test_nothing_is_left_of_that_day(self):
        """It was all you did, and weeks later you take it back. The page doesn't keep saying what it was."""
        self.live(self.CLOCK[:2], [("09:37", "submit", "✓ Accepted", "19m 52s")], "1192.0 accepted")
        self.project.set_time("2026-12-24 20:00")
        self.assertEqual(self.change(ATTEMPTS, "19m 52s", "0m"), "")
        self.assertEqual((self.exact(), self.shown(), self.your_times()), ([], "no time", ["0m"]))
        self.assertIn("\n**no time** on the clock\n", self.page())
        self.assertNotIn("19m", self.page())
        self.settled("show 13 nov", "stats two sum")

    def test_before_there_was_a_clock(self):
        """attempts.md has a time and the page says no time, as on your first days. If you change either of them, both have it."""
        for file, old, new, exact, row in ((ATTEMPTS, "7m 30s", "12m", "09:32:00  09:44:00", "12m"), (PAGE, " · no time", " · 12m", "09:32:00  09:44:00", "12m 00s"),
                                           (PAGE, "does the rest.\n", f"does the rest.\n09:30:00  09:42:00  solve  {QUESTION}\n", "09:30:00  09:42:00", "12m 00s")):
            with self.subTest(file, new=new[:20]):
                self.live([], [("09:43", "submit", "✓ Accepted", "7m 30s")], "450.0 accepted")
                self.assertEqual((self.exact(), self.shown(), self.your_times()), ([], "no time", ["7m 30s"]))
                self.settled("show today", "stats two sum")
                self.assertEqual(self.change(file, old, new), "")
                self.assertEqual((self.exact(), self.shown(), self.your_times()), ([exact], "12m of 15m", [row]))
                self.settled("show today", "stats two sum")

    def test_neither_had_a_time(self):
        """You solved it on paper, and now you say how long that took."""
        for file, old, new, row in ((ATTEMPTS, None, None, "8m"), (PAGE, " · no time", " · 8m", "8m 00s")):
            with self.subTest(file):
                self.live([], [("09:43", "submit", "✓ Accepted", "")], "0.0 paused")
                before = self.project.read(ATTEMPTS)
                if file == ATTEMPTS:
                    attempts = self.project.load("leet.attempts")
                    attempts.change_times(self.problem(), [(attempts.load(self.problem())[2][0], "8m")])
                    self.assertEqual(self.saved(before, ATTEMPTS), "")
                else:
                    self.assertEqual(self.change(file, old, new), "")
                self.assertEqual((self.exact(), self.shown(), self.your_times()), (["09:36:00  09:44:00"], "8m of 15m", [row]))
                self.settled("show today", "stats two sum")

    def test_a_submission_on_the_website(self):
        """It has no time of its own. If you give it one, in whatever editor, the page has it too. And the other way round."""
        for w, file in itertools.product((True, False), (ATTEMPTS, PAGE)):
            with self.subTest(w=w, file=file):
                self.live([], [("09:43", "submit", "✓ Accepted", "")], "0.0 paused")
                self.project.replace(ATTEMPTS, "| Solution |", "| website  |")
                self.says("show today", code=0)
                self.settled("show today", "stats two sum")
                if file == ATTEMPTS:
                    attempts = self.project.load("leet.attempts")
                    before = self.project.read(ATTEMPTS)
                    attempts.change_times(self.problem(), [(attempts.load(self.problem())[2][0], "8m")])
                    self.assertEqual(self.saved(before, ATTEMPTS) if w else "", "")
                else:
                    self.assertEqual(self.change(PAGE, " · no time", " · 8m", w=w), "")
                self.assertNotIn("differs", self.says("show today", code=0))
                self.assertEqual((self.exact(), self.shown(), self.your_times()), (["09:36:00  09:44:00"], "8m of 15m", ["8m" if file == ATTEMPTS else "8m 00s"]))
                self.settled("show today", "stats two sum")

    def test_the_folder_had_another_name(self):
        """Then the page has that time under the old one, so it mustn't get it twice."""
        old = QUESTION.replace("m_01_arrays_and_hashing", "m_01_arrays")
        self.project.set_time("2026-12-24 20:00")
        self.project.write(PAGE, self.page().replace(QUESTION, old))
        self.project.write(f"{FOLDER}/2026-11", self.project.read(f"{FOLDER}/2026-11").replace(QUESTION, old))
        page = self.page()
        self.says("show 13 nov", code=0)
        self.assertEqual(self.page(), page)
        self.assertEqual((self.exact(), self.exact(what=old)), ([], self.LONG))
        self.assertEqual(self.change(ATTEMPTS, "23m 19s [20m, 3m]", "8m"), "The page of 13 November stays as it was, because the folder of Two Sum had another name then\n")
        self.assertEqual(self.page(), page)
        self.assertEqual(self.your_times()[1], "8m")
        first = self.everything()
        for command in ("show 13 nov", "stats two sum"):
            self.assertNotIn("differs", self.says(command, code=0))
        self.assertEqual(self.everything(), first)


class InAnotherEditor(Times):
    """On GitHub, or in an nvim that doesn't know about show. If a time would get lost that you haven't changed yourself, you see both first."""

    MINE, OTHER = "on the page     ", "in attempts.md  "

    def choose(self, command, *rows, pick="", key="Enter"):
        """Run show or stats, look at what you can choose, and pick one"""
        self.command(command)
        self.see(r"^ *Two Sum.*: which time do you keep, in both files\?  Esc: later")
        for row in rows:
            self.see(rf"^[ ➤▌]*{re.escape(row)} *$")
        self.see(r"^ *2/2 ")
        if pick:
            self.pick(pick)
        else:
            self.press(key)
        self.cursor_in("13th_NOV_2026.md" if command.startswith("show") else "attempts.md")
        self.quit()

    def test_as_it_was_on_31_december(self):
        """:Time 5 had only reached attempts.md and the stopwatch, and show didn't know about any times yet. attempts.md goes first."""
        for pick, exact, shown, rows in (("", self.RIGHT, "8m of 15m [5m, 3m]", ["5m 40s [5m, 1m]", "8m 27s [5m, 3m]"]),
                                         (self.MINE.strip(), self.LONG, "23m of 15m [20m, 3m]", ["21m 20s [20m, 1m]", "23m 19s [20m, 3m]"])):  # nobody knows the second of that run any more
            with self.subTest(pick=pick):
                self.live()
                self.hand_in(("09:41", "run", "✗ Wrong Answer", "5m 40s [5m, 1m]"), ("09:43", "submit", "✓ Accepted", "8m 27s [5m, 3m]"))
                self.project.write(STOPWATCH, "507.0 accepted\n")
                self.project.write(SEEN, json.dumps({"2026-11-13": {"Two Sum": {"painted": "T.C. ?", "said": "T.C. ?", "page": "", "attempts": ""}}}))
                self.assertIn(self.ANSWER, self.says("show today", code=0))
                self.assertEqual((self.exact(), self.your_times()[1]), (self.LONG, "8m 27s [5m, 3m]"))
                self.choose("show today", f"{self.OTHER}8m 27s [5m, 3m]", f"{self.MINE}23m 19s [20m, 3m]", pick=pick)
                self.all_say(exact, shown, *rows)
                self.settled()

    def test_whatever_you_change(self):
        """What you've just changed is on top, so Enter takes it. The other one brings everything back to what it was."""
        for command in ("show today", "stats two sum"):
            for file, old, new, *rows in ((PAGE, self.LONG[0], self.RIGHT[0], "8m 27s [5m, 3m]", "23m 19s [20m, 3m]"), (PAGE, " 23m of 15m", " 8m of 15m", "8m 19s [5m, 3m]", "23m 19s [20m, 3m]"),
                                          (ATTEMPTS, "23m 19s [20m, 3m]", "8m 27s [5m, 3m]", "8m 27s [5m, 3m]", "23m 19s [20m, 3m]")):
                mine, other = (self.MINE, self.OTHER) if file == PAGE else (self.OTHER, self.MINE)
                for pick in ("", other.strip()):
                    with self.subTest(command, new=new, pick=pick):
                        self.live()
                        first = self.everything()
                        self.change(file, old, new, w=False)
                        self.choose(command, f"{mine}{rows[0]}", f"{other}{rows[1]}", pick=pick)
                        if pick:
                            self.assertEqual(self.everything(), first)
                        else:
                            self.assertEqual((self.shown(), self.your_times()[1]), ("8m of 15m [5m, 3m]", rows[0]))
                        self.settled()

    def test_later(self):
        """Esc changes neither. nvim says that they're different, and the next time it asks again. So does a show that can't ask."""
        for file, old, new in ((PAGE, " 23m of 15m", " 8m of 15m"), (ATTEMPTS, "23m 19s [20m, 3m]", "8m 27s")):
            with self.subTest(new):
                self.live()
                self.change(file, old, new, w=False)
                for _ in range(2):
                    self.assertIn(self.ANSWER, self.says("show today", code=0))
                    self.command("show today")
                    self.see("^ *Two Sum: which time do you keep")
                    self.press("Escape")
                    self.cursor_in("13th_NOV_2026.md")
                    self.see(f"^{self.ANSWER}$")
                    self.quit()
                    self.assertEqual(self.your_times()[1], "23m 19s [20m, 3m]" if file == PAGE else "8m 27s")
                    self.assertEqual(self.shown(), "8m of 15m [5m, 3m]" if file == PAGE else "23m of 15m [20m, 3m]")
                self.choose("show today")
                self.assertEqual((self.shown(), self.your_times()[1][:2]), ("8m of 15m [5m, 3m]", "8m"))
                self.settled()

    def test_nothing_gets_lost(self):
        """Then nobody asks: less than a minute, a time where there was none, the same in both, and what you said with :Time."""
        def in_both():
            self.change(PAGE, self.LONG[0], self.RIGHT[0], w=False)
            self.change(ATTEMPTS, "23m 19s [20m, 3m]", "8m 27s [5m, 3m]", w=False)

        def with_time():
            start = datetime.datetime(2026, 11, 13, 9, 17, 47).timestamp()
            with self.project.path(f"{FOLDER}/2026-11").open("a") as file:
                file.write(f"{start + 300:.3f}\tstop\t{start:.3f}\n")

        def with_time_after_typing():
            self.change(PAGE, " 23m of 15m", " 20m of 15m", w=False)
            self.command("show today")
            self.see("which time do you keep")
            self.press("Enter")
            self.cursor_in("13th_NOV_2026.md")
            self.quit()
            with_time()

        for name, change, shown, row in (("less than a minute", lambda: self.change(PAGE, "09:37:39", "09:37:09", w=False), "22m of 15m [19m, 3m]", "22m 49s [19m, 3m]"),
                                         ("the same in both", in_both, "8m of 15m [5m, 3m]", "8m 27s [5m, 3m]"),
                                         ("with :Time", with_time, "8m of 15m [5m, 3m]", "8m 27s [5m, 3m]"),
                                         ("with :Time, and you had typed over it before", with_time_after_typing, "8m of 15m [5m, 3m]", "8m 27s [5m, 3m]")):
            with self.subTest(name):
                self.live()
                change()
                self.assertNotIn("differs", self.says("show today", code=0))
                self.assertEqual((self.shown(), self.your_times()[1]), (shown, row))
                self.settled()

    def test_a_line_that_is_gone(self):
        """From another editor that could be an older page, out of git. So the clock brings it back. In our nvim it's gone."""
        self.change(PAGE, f"{self.LONG[0]}  solve  {QUESTION}\n", "", w=False)
        self.assertNotIn("differs", self.says("show today", code=0))
        self.all_say(self.LONG, "23m of 15m [20m, 3m]", *(row[3] for row in self.MADE))

    def test_from_the_other_computer(self):
        """git brings the page and attempts.md. The clock, the stopwatch and what show remembers aren't in there, so here nothing differs."""
        first = self.everything()
        for file in (SEEN, STOPWATCH, f"{FOLDER}/2026-11"):
            self.project.path(file).unlink()
        for command in ("show today", "stats two sum", "show today"):
            self.assertNotIn("differs", self.says(command, code=0))
        self.assertEqual(self.everything(), {file: text for file, text in first.items() if file != STOPWATCH})

    def test_you_solved_it_again_over_there(self):
        """A burst and an attempt that nobody here has seen. They come together, so they agree."""
        page, attempts = self.page(), self.project.read(ATTEMPTS)
        self.live([*self.CLOCK, ("12:00", "solve", QUESTION), ("12:09", "stop", "12:00")], [*self.MADE, ("12:09", "submit", "✓ Accepted", "9m 00s")], "540.0 accepted")
        there = {file: self.project.read(file) for file in (PAGE, ATTEMPTS)}
        self.live()
        self.assertEqual((self.page(), self.project.read(ATTEMPTS)), (page, attempts))
        for file, text in there.items():
            self.project.write(file, text)
        self.assertNotIn("differs", self.says("show today", code=0))
        self.assertEqual({file: self.project.read(file) for file in there}, there)
        self.settled()

    def test_an_older_page(self):
        """Not even opened. It gets what you typed, its total and its picture too."""
        self.project.set_time("2026-12-24 20:00")
        self.change(PAGE, "### L28\n30m\n", "### L28\n12m\n", w=False)
        self.says("show today", "there's nothing for today yet")
        self.assertIn("10:00:00  10:12:00  track  core-java  L28\n", self.page())
        self.assertIn("\n**35m** between ", self.page())
        self.change(PAGE, " 23m of 15m", " 2x of 15m", w=False)
        self.assertIn("I can't read this time: 2x [20m, 3m]. Write it like 8m\n", self.says("show 13 nov", code=0))
        self.assertEqual(self.shown(), "23m of 15m [20m, 3m]")


class InNvim(Times):
    def test_from_the_page(self):
        """You type over it, and you see the rest of the page follow. u brings all of it back."""
        first = {file: text for file, text in self.everything().items() if "/report/" not in file}
        self.command("show today")
        self.cursor_in("13th_NOV_2026.md")
        for typed, shown, row in ((":s/x/x/e", None, None), (":%s/23m of 15m .20m, 3m./8m/", "8m of 15m [5m, 3m]", "8m 19s [5m, 3m]"), ("u", "23m of 15m [20m, 3m]", "23m 19s [20m, 3m]"),
                                  (":%s/09:37:39/09:22:47/", "8m of 15m [5m, 3m]", "8m 27s [5m, 3m]"), ("u", "23m of 15m [20m, 3m]", "23m 19s [20m, 3m]")):
            self.type(typed, enter=typed[0] == ":")
            if shown:
                self.save()
                self.see(rf"^Easy · ✓ 1 try · {re.escape(shown)}")
                self.assertEqual((self.shown(), self.your_times()[1]), (shown, row), typed)
        self.quit()
        self.assertEqual({file: text for file, text in self.everything().items() if "/report/" not in file}, first)

    def test_from_attempts_md(self):
        self.command("stats two sum")
        self.cursor_in("attempts.md")
        self.type(":%s/23m 19s .20m, 3m./8m 27s/")
        self.save()
        self.see(r"8m 27s \[5m, 3m\]")  # nvim has what show made of it
        self.see(r"5m 40s \[5m, 1m\]")
        self.quit()
        self.all_say(self.RIGHT, "8m of 15m [5m, 3m]", "5m 40s [5m, 1m]", "8m 27s [5m, 3m]")


class TheStopwatch(Track):
    """It counts the same minutes. You correct them on the page, in the window next to your solution, and it says so too."""

    shows, quit = WithTheStopwatch.shows, WithTheStopwatch.quit
    was_at_it, day, becomes = HowLongItReallyWas.was_at_it, HowLongItReallyWas.day, HowLongItReallyWas.becomes

    def setUp(self):
        super().setUp()
        self.project.path("python/ahead").unlink()
        hour = (datetime.datetime.now().hour - 12) % 24  # today began half a day ago, whenever you run this
        self.project.replace("tools/lib/clockme/clock.py", "NIGHT = 4 ", f"NIGHT = {hour} ")
        self.project.replace("tools/lib/stopwatch.lua", "local SAVE = 30 ", "local SAVE = 3 ")
        self.was_at_it((60, 40), (30, 27))
        self.says("show today", "23m of 15m [20m, 3m]", code=0)
        self.command("solve two sum")
        self.cursor_in("Solution.java")

    def correct(self, old, new):
        clock, page = self.project.load("clockme.clock"), self.project.load("clockme.page")
        path = page.path_of(clock.today())
        self.type(f":vsplit {path}")
        self.cursor_in(path.name)
        self.type(f":%s/{old}/{new}/")
        self.type(":w")

    def test_while_it_is_paused(self):
        self.correct("23m of", "8m of")
        self.becomes(5, 3)
        self.assertEqual(self.project.read(STOPWATCH).split()[1], "paused")
        self.press("C-w", "w")
        self.cursor_in("Solution.java")
        self.press("C-t")
        self.shows(r"8:0\d")
        self.quit()

    def test_while_it_runs(self):
        """It goes on from there, and not from what nvim remembered."""
        self.press("C-t")
        self.shows(r"23:0\d")
        self.correct("23m of", "8m of")
        self.becomes(5, 3, 0)
        self.press("C-w", "w")
        self.shows(r"8:[0-3]\d")
        self.press("C-t")
        self.shows(r"8:[0-3]\d paused")
        self.assertAlmostEqual(float(self.project.read(STOPWATCH).split()[0]), 500, delta=25)
        self.quit()
        self.says("show today", "8m of 15m [5m, 3m]", code=0)

    def test_while_it_saves(self):
        """It writes its file every 30 seconds, here every 3, and one of those can fall between what show reads and what it writes."""
        self.press("C-t")
        self.shows(r"23:0\d")
        first = self.project.read(STOPWATCH)
        self.terminal.wait(lambda: self.project.read(STOPWATCH) != first, "it should have saved again")
        seconds, state, moment = first.split()
        self.project.write(STOPWATCH, f"{float(seconds) - 900:.1f} {state} {moment}\n")
        self.shows(r"8:[0-3]\d")
        self.press("C-t")
        self.shows(r"8:[0-3]\d paused")
        self.quit()

    def test_another_question(self):
        """Then this one stays as it is."""
        other = "neetcode_250/m_01_arrays_and_hashing/q_09_design_hashset/Solution"
        text = self.project.read(f"{FOLDER}/{datetime.date.today():%Y-%m}")
        self.project.write(f"{FOLDER}/{datetime.date.today():%Y-%m}", text.replace(QUESTION, other, 1))
        self.project.write(STOPWATCH, "180.0 paused\n")
        page = self.project.load("clockme.page").path_of(self.project.load("clockme.clock").today())
        page.unlink()
        self.says("show today", "20m of", "3m of", code=0)
        self.correct("20m of", "5m of")
        self.becomes(5, 3)
        self.assertEqual(self.project.read(STOPWATCH), "180.0 paused\n")
        self.quit()


class RandomDays(Show):
    """Three days as you could have them, with bursts at two questions and at something else, with runs and submits in between. Then you
    change a time somewhere, again and again. The sums in here are separate ones, which know to the second when you handed something in."""

    def setUp(self):
        super().setUp()
        load = self.project.load
        self.clock, self.pages, self.notes, self.stopwatch, self.attempts_md = map(load, ("clockme.clock", "clockme.page", "clockme.notes", "stopwatch", "leet.attempts"))
        loader = SourceFileLoader("show", str(self.project.path("tools/bin/show")))
        self.show = importlib.util.module_from_spec(importlib.util.spec_from_loader("show", loader))
        loader.exec_module(self.show)
        look_around = self.notes.look_around
        for module, name, instead in ((self.clock, "today", lambda: DAY), (self.pages, "git", lambda *arguments: subprocess.CompletedProcess(arguments, 128, "", "")),
                                      (self.show.report, "refresh", lambda: None), (self.notes, "pick", self.pick),
                                      (self.notes, "look_around", lambda opened, ask: look_around(opened, ask=True))):  # as in a terminal
            patched = mock.patch.object(module, name, instead)
            patched.start()
            self.addCleanup(patched.stop)
        problems = {problem.title: problem for problem in load("neetcode.problems").load_problems()}
        self.questions = {title: problems[title] for title in ("Two Sum", "Valid Palindrome")}
        for problem in self.questions.values():
            if not (problem.dir / "Solution.java").exists():
                self.project.write(problem.dir.relative_to(self.project.root) / "Solution.java", "class Solution {}\n")
        self.answer, self.first, self.asked = None, None, []

    def pick(self, header, rows, below=False):
        self.asked.append((header, [row for row, _ in rows]))
        self.assertIsNotNone(self.answer, f"it asked this, but nothing differs: {self.asked}")
        self.assertTrue(rows[0][0].startswith(self.first), f"what you've just changed isn't on top: {self.asked}")
        if self.answer == "Esc":
            raise SystemExit
        return [next(i for i, (row, _) in enumerate(rows) if row.startswith(self.answer))]

    def what(self, title):
        return self.stopwatch.name_of(self.questions[title].dir / "Solution.java")

    # --- days as you could have them ---

    def live(self, die, starting_over=False):
        """Fill the clock, attempts.md and the stopwatch. Returns {title: [(when to the second, accepted, whether nobody can know that second)]},
        from old to new. attempts.md only has the minute, so nobody can if it was paused, or if you had only just gone on."""
        lines, made = [], {title: [] for title in self.questions}
        state = {title: dict(seconds=0.0, accepted=False, bursts=[], off=0) for title in self.questions}
        for problem in self.questions.values():
            (problem.dir / "attempts.md").unlink(missing_ok=True)
        for file in (*(self.pages.path_of(day) for day in DAYS), self.pages.SEEN):
            file.unlink(missing_ok=True)
        self.pages.seen.cache_clear()

        def hand_in(title, what, result, at, unknown=False):
            its = state[title]
            left, parts = its["seconds"], []
            for start, end in reversed(its["bursts"]):  # as submit does it
                parts.append(min(left, end - start))
                left -= parts[-1]
            minutes = [found for part in reversed([*parts, left]) if (found := int(part + 30) // 60)]
            text = spent(int(its["seconds"])) if its["seconds"] >= 60 else f"{int(its['seconds'])}s"
            text += f" [{', '.join(f'{one}m' for one in minutes)}]" if len(minutes) > 1 else ""
            when = datetime.datetime.fromtimestamp(at)
            self.attempts_md.add(self.questions[title], [self.attempts_md.Attempt(f"{when:%Y-%m-%d %H:%M}", what, "Solution", result, "1/1", text)])
            made[title].append((at, result == "✓ Accepted", unknown))

        for day in DAYS:
            at = datetime.datetime.combine(day, datetime.time(8)).timestamp() + die.random() * 3600
            for _ in range(die.randint(1, 7)):
                at += die.choice((die.random() * 4, 5 + die.random() * 50, 60 + die.random() * 5000))
                length = die.choice((1 + die.random() * 40, 40 + die.random() * 500, 600 + die.random() * 2400))
                title, stamp, paused = die.choice(("Two Sum", "Two Sum", "Valid Palindrome", None)), f"{at:.3f}", 0
                at = float(stamp)
                end = float(f"{at + length:.3f}")
                if title:
                    its = state[title]
                    if its["accepted"] or starting_over and die.random() < 0.25:
                        its.update(seconds=0.0, accepted=False)
                    before = its["seconds"]
                    for offset in sorted(1 + die.random() * (length - 1) for _ in range(die.choice((0, 0, 1, 2)))):
                        its["seconds"], its["bursts"] = before + offset, [*its["bursts"], (at, at + offset)]
                        hand_in(title, die.choice(("run", "submit")), "✗ Wrong Answer", at + offset, offset < 3 + len(its["bursts"]))
                        its["bursts"] = its["bursts"][:-1]
                    its["seconds"], its["bursts"] = before + end - at, [*its["bursts"], (at, end)]
                    how = die.random()
                    if how < 0.4:
                        hand_in(title, "submit", "✓ Accepted", end)
                        its["accepted"] = True
                    elif how < 0.6:  # you had paused it
                        paused = die.random() * 40
                        hand_in(title, die.choice(("run", "submit")), "✗ Wrong Answer", end + paused, True)
                lines.append(f"{stamp}\t" + (f"solve\t{self.what(title)}" if title else "track\tcore-java\tL28") + f"\n{end:.3f}\tstop\t{stamp}\n")
                at = end + paused
        self.project.write(f"{FOLDER}/2026-11", "".join(lines))
        self.clocks = {title: self.stopwatch.file_of(self.questions[title].dir / "Solution.java") for title in self.questions}
        for title, file in self.clocks.items():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(f"{state[title]['seconds']:.1f} {'accepted' if state[title]['accepted'] else 'paused'}\n")
        for day in DAYS:
            self.pages.update(day, self.pages.on_clock(day, self.later))
        return made

    later = datetime.datetime.combine(DAY, datetime.time(23)).timestamp()

    # --- looking and changing ---

    def entries(self, title, day=None):
        """[(start, end)] in seconds, on that page or on all of them"""
        return [(entry.start.timestamp(), entry.end.timestamp()) for one in ([day] if day else DAYS) for entry in self.pages.entries_of(one) if entry.what == self.what(title)]

    def rows(self, title):
        problem = self.questions[title]
        return self.attempts_md.load(problem)[2] if (problem.dir / "attempts.md").exists() else []

    def seconds(self, text):
        """8m 27s [5m, 3m] -> 507, without the function that show has for it"""
        return sum(int(number) * {"h": 3600, "m": 60, "s": 1}[unit] for number, unit in re.findall(r"(\d+)([hms])", text.partition("[")[0]))

    def everything(self):
        files = [*(self.pages.path_of(day) for day in DAYS), *(problem.dir / "attempts.md" for problem in self.questions.values()), *self.clocks.values()]
        return {str(file): file.read_text() for file in files if file.exists()}

    def saved(self, before):
        """:w in nvim. `before`: {file: what it was}"""
        errors = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO(json.dumps({str(file): text for file, text in before.items()}))), contextlib.redirect_stderr(errors):
            self.show.saved(self.later)
        return errors.getvalue()

    def look(self, strict=True):
        """As show does it for one day after the other. If you change nothing, it has nothing to say."""
        errors = io.StringIO()
        self.pages.complain.cache_clear()  # it's another show every time
        for day in DAYS:
            with contextlib.redirect_stderr(errors), contextlib.redirect_stdout(io.StringIO()):
                self.show.catch_up(self.later)
                self.show.show_day(day, self.later)
        if strict:
            self.assertEqual(errors.getvalue(), "")
        return errors.getvalue()

    def state(self):
        """For when something goes wrong"""
        def at(seconds):
            return f"{datetime.datetime.fromtimestamp(seconds):%d %H:%M:%S}"
        return "\n".join(["", *(f"  {title}: {', '.join(f'{at(start)}-{at(end)[3:]}' for start, end in self.entries(title))} | "
                                f"{', '.join(f'{row.when[8:]} {row.result[0]} {row.time}' for row in self.rows(title))} | {self.clocks[title].read_text().strip()}" for title in self.questions)])

    def adds_up(self, made, slack, story):
        """Every attempt has the sum of your bursts since the last one that was accepted, until you handed it in. The page has no parts of a
        second, and of some attempts nobody can know more than the minute."""
        for title, its in made.items():
            rows, bursts, since, loose, stopwatch = self.rows(title), self.entries(title), 0, 0, None
            self.assertEqual(len(rows), len(its))
            for i, (row, (at, accepted, unknown)) in enumerate(zip(rows, its)):
                unknown = unknown or not any(start + (0 if accepted else 5) < at < end + 1 for start, end in bursts)
                its[i] = at, accepted, unknown  # and nobody finds it back
                minute, delta = at // 60 * 60, slack + loose + 66 * ((title, row.number) in self.near)

                def until(moment):
                    return sum(max(0, (end if accepted else min(end, moment)) - start) for start, end in bursts if since <= start < moment - 1)
                if row.time or (title, row.number) not in self.without:  # if you took it out, it stays that way
                    right = min(max(self.seconds(row.time), until(minute)), until(minute + 60)) if unknown else until(at)
                    self.assertAlmostEqual(self.seconds(row.time), right, delta=delta, msg=f"{title} {row.when}, {story}")
                    brackets = [int(one) for one in re.findall(r"(\d+)m", row.time.partition("[")[2])]
                    if brackets:  # whole minutes, and what's under half a minute isn't in there
                        self.assertAlmostEqual(sum(brackets), right / 60, delta=sum(since <= start < at for start, _ in bursts) / 2 + delta / 60, msg=f"{title} {row.when}, {story}")
                if accepted:
                    stopwatch = (sum(end - start for start, end in bursts if since <= start < at), delta) if row.time else None
                    since = max([minute, *(end for _, end in bursts if end < at + 1)]) if unknown else int(at)
                    loose = sum(max(0, min(end, minute + 60) - max(start, minute)) for start, end in bursts) if unknown else 0
            seconds, state = self.clocks[title].read_text().split()
            if state != "accepted":
                stopwatch = sum(end - start for start, end in bursts if since <= start), slack + loose
            if stopwatch:
                self.assertAlmostEqual(float(seconds), stopwatch[0], delta=stopwatch[1], msg=f"the stopwatch of {title}, {story}")
        for day in DAYS:
            self.reads_right(day, story)

    def reads_right(self, day, story):
        """What you see on a page is what its exact times say: the total, and the time and the [ ] of every question"""
        def spoken(minutes):
            return f"{minutes // 60}h {minutes % 60:02}m" if minutes > 59 else f"{minutes}m"
        if not self.pages.path_of(day).exists():
            return
        text, entries = self.pages.path_of(day).read_text(), self.pages.entries_of(day)
        its = [((entry.end - entry.start).seconds + 30) // 60 for entry in entries]
        handed_in = {self.what(title) for title in self.questions if any(row.when.startswith(str(day)) for row in self.rows(title))}
        there = sum(its) or any(entry.what in handed_in for entry in entries)  # a few seconds and no attempt aren't on there
        self.assertIn(f"\n**{spoken(sum(its))}** between " if there else "\n**no time** on the clock\n", text, story)
        for title in self.questions:
            bursts = [minutes for entry, minutes in zip(entries, its) if entry.what == self.what(title)]
            line = re.search(rf"(?<=### {title}\n)\w+ · [^·\n]* · ([^·\n]*)", text)
            if not line:  # it's on there if it has a minute, or an attempt
                self.assertFalse(sum(bursts) or self.what(title) in handed_in, f"{title} isn't on the page of {day}, {story}")
                continue
            parts = f" [{', '.join(f'{one}m' for one in filter(None, bursts))}]" if len([*filter(None, bursts)]) > 1 else ""
            self.assertEqual(line[1].strip(), f"{spoken(sum(bursts))} of 15m{parts}" if bursts else "no time", f"{title} on the page of {day}, {story}")

    def test_nothing_to_ask(self):
        """You changed nothing, so nothing differs, whatever you did on those days. Nobody asks you anything, and nothing is written."""
        for number in range(60):
            die = dice(number)
            with self.subTest(number):
                self.live(die, starting_over=True)
                before = self.everything()
                self.look()
                self.assertEqual(self.everything(), before)
                self.look()  # now it knows them
                self.assertEqual(self.everything(), before)

    def test_in_nvim(self):
        """You change a time on the page, exactly or where you read it, or in attempts.md. After :w all of them have it."""
        def save(die, files, side):
            said = self.saved({file: text for file, text in files.items() if text != self.everything().get(file)})
            return "no room" if "has no room" in said else self.assertEqual(said, "")
        self.elsewhere = False
        self.stories(range(1000, 1040), save)

    def test_in_another_editor(self):
        """The same, but show only hears of it later. If a time would get lost, it asks you, with your change on top."""
        answers = {"on the page": 0, "in attempts.md": 0, "Esc": 0}

        def save(die, files, side):
            typed = self.everything()
            self.first, self.asked, self.answer = side, [], die.choice((side, side, *answers))
            said = self.look(strict=False)
            if self.asked and self.answer == "Esc":  # later
                self.assertEqual({file: text for file, text in self.everything().items() if "attempts.md" in file}, {file: text for file, text in typed.items() if "attempts.md" in file})
                self.asked, answers["Esc"] = [], answers["Esc"] + 1
                self.assertIn("differs in attempts.md. To choose: show", said)
                self.answer = die.choice([*answers][:2])
                said = self.look(strict=False)
                self.assertNotEqual(self.asked, [])
            picked, asked, self.answer = self.answer, bool(self.asked), None
            if "has no room" in said:
                return "no room"
            self.assertEqual(said, "")
            if asked:
                answers[picked] += 1
            return "back" if asked and picked != side else None
        self.elsewhere = True
        self.stories(range(2000, 2040), save)
        self.assertGreater(min(answers.values()), 5, answers)

    def stories(self, numbers, save):
        done = {}
        for number in numbers:
            with self.subTest(number):  # the first one that goes wrong ends this story, because it would spoil the rest
                die, self.near = dice(number), set()
                made = self.live(die)
                self.look()
                for step in range(6):
                    kind, before, files = die.choice(("exact", "exact", "visible", "attempts", "attempts")), self.state(), self.everything()
                    self.without = {(title, row.number) for title in self.questions for row in self.rows(title) if not row.time}
                    if not (changed := getattr(self, f"change_{kind}")(die, made)):
                        continue
                    what, check = changed
                    story = f"step {step}: {what}\nbefore: {before}\nafter: "
                    how = save(die, files, "in attempts.md" if kind == "attempts" else "on the page")
                    if how == "no room" and kind == "attempts":  # it keeps what you typed, and here you take that back
                        typed, file = self.everything(), str(self.questions[what[1]].dir / "attempts.md")
                        self.assertIn({one for one, text in files.items() if text != typed[one]}, ({file}, {file, str(self.clocks[what[1]])}))
                        Path(file).write_text(files[file])
                        if self.elsewhere:
                            self.first = self.answer = "in attempts.md"
                            self.look()
                            self.answer = None
                        else:
                            self.saved({file: typed[file]})
                    if how:  # a burst of a few seconds isn't in the picture, so an older page could still have the order of when it was there
                        self.assertEqual(*({file: sorted(re.split(r"\n| · ", text)) for file, text in some.items()} for some in (self.everything(), files)), story + self.state())
                    else:
                        check()
                        done[kind] = done.get(kind, 0) + 1
                        self.adds_up(made, 3 * (step + 2), story + self.state())
                    files = self.everything()
                    self.look()  # and there's nothing left to do
                    self.assertEqual(self.everything(), files, story + self.state())
        self.assertGreater(min(done.values()), 9, done)

    def change_exact(self, die, made):
        """Another start or end of one burst, or you take it away"""
        title, day = die.choice([*self.questions]), die.choice(DAYS)
        entries = self.pages.entries_of(day)
        if not (mine := [entry for entry in entries if entry.what == self.what(title)]):
            return None
        entry = die.choice(mine)
        morning = datetime.datetime.combine(day, datetime.time(4))
        first = max([morning, *(one.end for one in entries if one.end <= entry.start)])
        last = min([morning + datetime.timedelta(days=1), *(one.start for one in entries if one.start >= entry.end)])
        for at, *_ in made[title]:  # you can't have begun it before the last one was accepted, or gone on after this one
            at = datetime.datetime.fromtimestamp(at)
            first, last = max(first, at + datetime.timedelta(seconds=61)) if at < entry.start else first, min(last, at) if at > entry.end + datetime.timedelta(seconds=1) else last
        start, end = entry.start, entry.end
        handed_in = min([datetime.datetime.fromtimestamp(at - 2) for at, accepted, _ in made[title] if accepted and start.timestamp() < at < end.timestamp() + 2], default=end)
        how = die.choice(("start", "end", "both", "gone"))
        if how == "gone" and self.elsewhere:
            return None  # the clock brings it back, because a page from git could be an older one
        if how in ("start", "both") and first < min(end, handed_in):  # it still began before you handed it in
            start = first + die.random() * (min(end, handed_in) - first)
        if how in ("end", "both") and start < last:
            end = start + die.random() * (last - start)
        if self.elsewhere and (min(end, entry.end) - max(start, entry.start)) * 2 <= min(end - start, entry.end - entry.start):
            start, end = entry.start, max(end, entry.start + datetime.timedelta(seconds=1))  # or else it's another burst, and this one comes back
        path = self.pages.path_of(day)
        text = path.read_text()
        old = f"{entry.start:%H:%M:%S}  {entry.end:%H:%M:%S}  solve  {entry.what}\n"
        self.assertIn(old, text)
        path.write_text(text.replace(old, "" if how == "gone" else f"{start:%H:%M:%S}  {end:%H:%M:%S}  solve  {entry.what}\n"))
        return (how, title, str(day)), lambda: None

    def change_visible(self, die, made):
        """Easy · ✓ 1 try · 23m of 15m [20m, 3m]"""
        title, day = die.choice([*self.questions]), die.choice(DAYS)
        path = self.pages.path_of(day)
        text = path.read_text() if path.exists() else ""
        line = re.search(rf"(?<=### {title}\n)(\w+ · [^·\n]* · )([\dhm ]+m)( of \d+m)?( \[.*?\])?", text)
        if not line:
            return None
        minutes = self.seconds(line[2]) // 60
        new = die.choice((die.randint(1, minutes) if minutes else 1, minutes + die.randint(1, 9)))
        path.write_text(text[:line.start()] + f"{line[1]}{new}m{line[3] or ''}{line[4] or ''}" + text[line.end():])

        def check():
            shown = re.search(rf"(?<=### {title}\n)\w+ · [^·\n]* · ([\dhm ]+m)", path.read_text())
            self.assertEqual(self.seconds(shown[1]) // 60, new, f"it was {minutes}")
        return ("visible", title, str(day), f"{minutes}m -> {new}m"), check

    def change_attempts(self, die, made):
        """Your time"""
        title = die.choice([*self.questions])
        problem = self.questions[title]
        rows = [row for row in self.rows(title) if row.time]
        if not rows:
            return None
        row = die.choice(rows)
        had = self.seconds(row.time)
        new = die.choice((die.randint(0, had), had + die.randint(1, 600)))
        typed = die.choice((spent(new), f"{new // 60}m"))
        new = self.seconds(typed)
        if 0 < abs(new - had) < 66:  # that's the same time, because attempts.md only has the minute of an attempt
            self.near.add((title, row.number))
        row.time = typed if new else ""
        self.attempts_md.change_times(problem, [(row, row.time)])
        return ("attempts", title, row.when, typed), lambda: self.assertEqual(self.seconds(self.rows(title)[row.number - 1].time), new)
