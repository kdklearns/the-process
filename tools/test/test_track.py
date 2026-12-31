"""track, and the one clock that it shares with Ctrl+T. The clock's files themselves: test_clock.py."""

import datetime
import os
import re
import signal
import time

from harness import TestCase

FOLDER = "home/.config/the-process/clock"
PROJECTS = "journal/projects.tsv"
SOLUTION = "main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution.java"
QUESTION = "neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution"
STOPWATCH = f"home/.config/the-process/stopwatch/{QUESTION.replace('/', '.')}"


class Track(TestCase):
    def setUp(self):
        super().setUp()
        self.project.write(PROJECTS, "# comment\nthe-process\t#a6d189\ncore-java\t#e5c890\n")
        self.project.set_time("2026-11-13 14:00")

    def book(self, *lines, month="2026-11"):
        """[("13:00", "track", "core-java\tL28")] on 13 November, where a stop has the time of its start"""
        def at(text):
            return datetime.datetime.fromisoformat(text if "-" in text else f"2026-11-13 {text}").timestamp()
        self.project.write(f"{FOLDER}/{month}", "".join(
            f"{at(when):.3f}\t{kind}\t{at(text):.3f}\n" if kind in ("stop", "sure", "drop") else f"{at(when):.3f}\t{kind}\t{text}\n"
            for when, kind, text in lines))

    def bursts(self):
        """['13:00-13:45 core-java, L28', '14:00- the-process, notes']"""
        clock = self.project.load("clockme.clock")
        return [f"{clock.local(b.start):%H:%M}-{clock.local(b.end).strftime('%H:%M') if b.end else ''} " + b.what.replace("\t", ", ")
                for b in clock.read(clock.months())]

    @property
    def now(self):
        file = self.project.path(f"{FOLDER}/now")
        return file.read_text() if file.exists() else None


class StartAndStop(Track):
    def test_start_switch_and_stop(self):
        self.assertEqual(self.says("track core-java L28 wildcards", code=0), "● core-java · L28 wildcards\n")
        self.assertRegex(self.now, r"^\d+\.\d{3}\t229;200;144\tcore-java\n$")
        self.project.set_time("2026-11-13 14:45")
        self.assertEqual(self.says("track the-process drafting notes", code=0),
                         "■ core-java · L28 wildcards: 45m\n● the-process · drafting notes\n")
        self.project.set_time("2026-11-13 16:00")
        self.assertEqual(self.says("track", code=0), "■ the-process · drafting notes: 1h 15m\n")
        self.assertIsNone(self.now)
        self.assertEqual(self.bursts(), ["14:00-14:45 core-java, L28 wildcards", "14:45-16:00 the-process, drafting notes"])

    def test_the_name_of_a_project(self):
        self.project.write(PROJECTS, "core-java\t#e5c890\ncore\t#8caaee\nsystem design\t#f4b8e4\n")
        for typed, started in (("core java L28", "core-java · L28"), ("Core_Java L29", "core-java · L29"), ("core-java  l28", "core-java · L28"),
                               ("core", "core"), ("core stuff", "core · stuff"), ("the process notes", "the-process · notes"),
                               ("system-design caching", "system-design · caching"), ("SYSTEM design CACHING", "system-design · caching")):
            with self.subTest(typed):
                self.assertIn(f"● {started}\n", self.says(f"track {typed}", code=0))
                self.says("track", code=0)

    def test_what_is_already_running_goes_on(self):
        self.says("track core-java L28", code=0)
        self.project.set_time("2026-11-13 14:20")
        self.says("track core-java l28", "core-java · L28 is already running, since 14:00. To stop it: track", code=1)
        self.assertEqual(self.bursts(), ["14:00- core-java, L28"])

    def test_words_that_could_break_a_page(self):
        self.says("""track core-java $'a --> b\\t c\\n\\x0b d | e'""", "● core-java · a → b c d | e", code=0)
        self.assertEqual(self.bursts(), ["14:00- core-java, a → b c d | e"])
        self.says("track core-java 日本語 🙄 $(printf 'x%.0s' {1..5000})", "● core-java · 日本語 🙄 xxx", code=0)

    def test_nothing_to_stop(self):
        self.says("track", "nothing is running, and there is nothing to go on with yet. To start something: track core-java L28", code=1)
        self.says("track all", "nothing is running, and there is nothing to go on with yet", code=1)
        self.assertFalse(self.project.path(FOLDER).exists())


class Since(Track):
    def test_you_forgot_to_start_it(self):
        self.assertEqual(self.says("track core-java L28 since 13:10", code=0), "● core-java · L28, since 13:10\n")
        self.assertEqual(self.bursts(), ["13:10- core-java, L28"])

    def test_you_forgot_to_switch(self):
        self.book(("12:00", "track", "the-process\tnotes"))
        self.says("track core-java L28 since 13:10", "■ the-process · notes: 1h 10m\n● core-java · L28, since 13:10", code=0)
        self.assertEqual(self.bursts(), ["12:00-13:10 the-process, notes", "13:10- core-java, L28"])

    def test_it_started_earlier_or_later_than_that(self):
        for time_ in ("12:40", "13:20"):
            self.book(("12:00", "track", "the-process\tnotes"), ("12:30", "stop", "12:00"), ("13:00", "track", "core-java\tL28"))
            self.says(f"track core-java L28 since {time_}", f"● core-java · L28, since {time_}", code=0)
            self.assertEqual(self.bursts(), ["12:00-12:30 the-process, notes", f"{time_}- core-java, L28"])

    def test_the_clock_was_on_something_else(self):
        self.book(("12:00", "track", "the-process\tnotes"), ("13:30", "stop", "12:00"))
        before = self.bursts()
        self.says("track core-java L28 since 13:10", "the-process · notes was on the clock until 13:30, so this can't have started before that", code=1)
        self.assertEqual(self.bursts(), before)
        self.says("track core-java L28 since 13:30", code=0)
        self.says("track the-process notes since 13:00", "core-java · L28 was on the clock from 13:30 on", code=1)
        self.book(("12:00", "track", "the-process\tnotes"), ("2026-11-13 13:30:40", "stop", "12:00"))
        self.says("track core-java L28 since 13:30", code=0)  # you type no seconds
        clock = self.project.load("clockme.clock")
        one, other = clock.read(clock.months())
        self.assertEqual(one.end, other.start)

    def test_around_midnight(self):
        self.project.set_time("2026-11-14 00:20")
        self.says("track core-java L28 since 23:50", code=0)
        clock = self.project.load("clockme.clock")
        self.assertEqual(str(clock.local(clock.read(clock.months())[0].start)), "2026-11-13 23:50:00")

    def test_times_that_cannot_be(self):
        for words, says in (("core-java L28 since 15:00", "it isn't 15:00 yet"), ("core-java L28 since 25:00", "since needs a time, like: track core-java"),
                            ("core-java L28 since lunch", "since needs a time"), ("core-java L28 since 9.30", "since needs a time"),
                            ("since 13:00", "since then what? Like: track core-java L28 wildcards since 13:00")):
            self.says(f"track {words}", says, code=1)
        self.assertFalse(self.project.path(FOLDER).exists())
        self.says("track core-java since we met", "● core-java · since we met", code=0)  # that's a description


class NewProjects(Track):
    def test_it_asks_for_a_colour(self):
        self.command("track gym legs")
        self.see("gym is new. Which colour\\?  Esc if it's a typo")
        self.assertNotRegex(self.terminal.screen(), "light green|soft yellow")  # those are taken
        self.see("➤ ██████  blue")
        self.assertRegex(self.terminal.screen(colours=True), r"38[;:]2[;:]+140[;:]170[;:]238m██████")
        self.pick("pink")
        self.see("^● gym · legs$")
        self.assertEqual(self.project.read(PROJECTS), "# comment\nthe-process\t#a6d189\ncore-java\t#e5c890\ngym\t#f4b8e4\n")
        self.press("Enter")
        self.see(r"^● gym \d+h \d\dm READY")  # the prompt has the real time

    def test_a_typo_creates_nothing(self):
        before = self.project.read(PROJECTS)
        self.command("track core-jva L28")
        self.see("core-jva is new. Which colour\\?  Esc if you meant core-java")
        self.press("Escape")
        self.back()
        self.says("track core-jva L28", "there's no project called core-jva yet. Did you mean core-java? To start a new one, run this in a terminal", code=1)
        self.says("track gym", "there's no project called gym yet. To start a new one", code=1)
        self.assertEqual(self.project.read(PROJECTS), before)
        self.assertFalse(self.project.path(FOLDER).exists())

    def test_names_that_cannot_be(self):
        for name, says in (("notes", "it is a heading on every page. For notes in this repo: track the-process notes"), ("Commits", "a heading on every page"),
                           ("'#x'", "doesn't work as the name of a project"), ("'!!'", "doesn't work"), ("x" * 31, "is too long for a project"),
                           ("$'a\\x07b'", "doesn't work")):
            self.says(f"track {name} something", says, code=1)
        self.assertFalse(self.project.path(FOLDER).exists())

    def test_the_very_first_one(self):
        """There's no journal yet, so there are no projects either, only this one."""
        self.project.path(PROJECTS).unlink()
        self.says("track the-process notes; track", "● the-process · notes\n■ the-process · notes", code=0)
        self.command("track gym")
        self.see("Which colour")
        self.press("Enter")
        self.see("^● gym$")
        self.assertRegex(self.project.read(PROJECTS), "^# Your projects.*\nthe-process\t#a6d189\ngym\t#e5c890\n$")

    def test_a_file_that_makes_no_sense(self):
        self.project.write(PROJECTS, "core-java\nthe-process\tgreen\n\t#123456\ncore-java\t#e5c890\textra\n\x00")
        self.says("track the-process notes; track", "● the-process · notes", code=0)
        self.command("track core-java L28")  # it has no colour, so it's new
        self.see("Which colour")
        self.press("Enter")
        self.see("^● core-java · L28")

    def test_when_every_shade_is_taken(self):
        projects = self.project.load("clockme.projects")
        self.project.write(PROJECTS, "".join(f"p{i}\t{colour}\n" for i, colour in enumerate(projects.SHADES.values())))
        self.command("track gym")
        self.see("Which colour")
        self.see("light green")
        self.press("Enter")
        self.see("^● gym$")


class Pickers(Track):
    def setUp(self):
        super().setUp()
        self.book(("09:00", "track", "core-java\tL27 generics"), ("10:00", "stop", "09:00"), ("10:10", "track", "the-process\tnotes"),
                  ("10:40", "track", "core-java\tL28 wildcards"), ("11:00", "solve", QUESTION), ("11:30", "stop", "11:00"),
                  ("12:00", "track", "core-java\tL27 Generics"), ("12:20", "stop", "12:00"))

    def test_nothing_is_running_so_pick_one(self):
        self.command("track")
        self.see("nothing is running. Go on with\\?")
        self.see(r"➤ ██  core-java · L27 Generics +1h 20m +Fri 13 Nov 12:00")  # both bursts, whatever the capitals
        self.see(r"^[ ▌]+██  core-java · L28 wildcards +20m +Fri 13 Nov 10:40\n[ ▌]+██  the-process · notes +30m")
        self.assertNotIn("two sum", self.terminal.screen())  # that's for Ctrl+T
        self.press("Down", "Enter")
        self.see("^● core-java · L28 wildcards$")

    def test_from_one_project_or_from_everything(self):
        self.command("track core java")
        self.see("go on with\\?")
        self.assertNotIn("notes", self.terminal.screen())
        self.see(r"^[ ▌]+██  core-java +new$")
        self.pick("28")
        self.see("^● core-java · L28 wildcards$")
        self.command("track all")
        self.see("go on with\\?")
        self.see("the-process · notes")
        self.assertNotIn("L28 wildcards   ", self.terminal.screen())  # that's what's running
        self.pick("notes")
        self.see("^■ core-java · L28 wildcards: less than a minute\n● the-process · notes$")

    def test_esc_changes_nothing(self):
        before = self.project.read(f"{FOLDER}/2026-11")
        for command in ("track", "track all", "track core-java"):
            self.command(command)
            self.see("(Go|go) on with")
            self.press("Escape")
            self.back()
        self.assertEqual(self.project.read(f"{FOLDER}/2026-11"), before)

    def test_without_a_terminal_they_are_only_printed(self):
        printed = self.says("track", "track: nothing is running. Go on with?", "██  core-java · L27 Generics", code=1)
        self.assertNotIn("\x1b", printed)

    def test_tab(self):
        def complete(typed, completed, tabs=1):
            self.press("C-u", "C-l")
            self.see(r"\A.*READY \d+>$")
            self.type(typed, enter=False)
            self.press(*["Tab"] * tabs)
            self.see(completed)
        self.command("true")
        complete("track core-ja", "track core-java$")
        complete("track core-java L28", "track core-java L28 wildcards$")
        complete("track core-java l27", "track core-java L27 Generics$")
        complete("track the-process no", "track the-process notes$")
        complete("track al", "track all$")
        self.press("C-u")


class WhenYouForgot(Track):
    """After 3 hours it asks if you really were at it for so long."""

    def setUp(self):
        super().setUp()
        self.book(("10:02", "track", "core-java\tL28"))

    def asks(self, command, *answers):
        self.command(command)
        self.see("^core-java · L28 (has been|was) on the clock for [^,]*, since 10:02\\.$")
        for answer in answers:
            self.see(r"When did you really stop\? Like 11:00.*: $|When did you really stop\? Like 11:00.*:$")
            self.type(answer)
        return self.back()

    def test_not_yet(self):
        self.project.set_time("2026-11-13 13:01")
        self.assertEqual(self.says("track", code=0), "■ core-java · L28: 2h 59m\n")

    def test_you_stopped_earlier(self):
        self.assertIn("■ core-java · L28: 58m", self.asks("track", "11:00"))
        self.assertEqual(self.bursts(), ["10:02-11:00 core-java, L28"])
        self.assertIsNone(self.now)

    def test_all_of_it_counts(self):
        self.assertIn("or Enter if all of it counts", self.asks("track", ""))
        self.assertEqual(self.bursts(), ["10:02-14:00 core-java, L28"])

    def test_answers_that_cannot_be(self):
        said = self.asks("track", "lunch", "9:00", "14:30", "25:00", "11:30")
        self.assertEqual(said.count("that's no time between 10:02 and 14:00"), 4)
        self.assertEqual(self.bursts(), ["10:02-11:30 core-java, L28"])

    def test_starting_something_else(self):
        said = self.asks("track the-process notes", "11:00")
        self.assertIn("● the-process · notes", said)
        self.assertEqual(self.bursts(), ["10:02-11:00 core-java, L28", "14:00- the-process, notes"])

    def test_it_asks_once(self):
        self.asks("track the-process notes", "")
        self.assertEqual(self.bursts(), ["10:02-14:00 core-java, L28", "14:00- the-process, notes"])
        self.assertIn("■ the-process · notes: ", self.says("track", code=0))

    def test_a_question_came_in_between(self):
        """Ctrl+T doesn't ask, so the next command does."""
        self.book(("10:02", "track", "core-java\tL28"), ("13:30", "solve", QUESTION), ("13:50", "stop", "13:30"))
        self.asks("track the-process notes", "11:00")
        self.assertEqual(self.bursts(), ["10:02-11:00 core-java, L28", f"13:30-13:50 {QUESTION}", "14:00- the-process, notes"])

    def test_after_days(self):
        self.project.set_time("2026-11-16 09:00")
        self.command("track")
        self.see("core-java · L28 has been on the clock for 70h 58m, since 10:02")
        self.see("When did you really stop\\? Like 11:00:")  # that can't be all of it
        self.type("")
        self.see("that's no time between")
        self.type("9:30")  # the next morning
        self.assertIn("■ core-java · L28: 23h 28m", self.back())

    def test_ctrl_c_and_ctrl_d_change_nothing(self):
        before = self.project.read(f"{FOLDER}/2026-11")
        for key in ("C-c", "C-d"):
            self.command("track")
            self.see("When did you really stop")
            self.press(key)
            self.back()
        self.says("track", "Did you forget to stop it? Run this in a terminal, and it will ask.", code=1)
        self.assertEqual(self.project.read(f"{FOLDER}/2026-11"), before)


class WithTheStopwatch(Track):
    """One clock: Ctrl+T stops what track started, and the other way round. Here with the real time, because nvim has that."""

    def setUp(self):
        super().setUp()
        self.project.path("python/ahead").unlink()
        self.command("solve two sum")
        self.cursor_in("Solution.java")

    def shows(self, text):
        self.see(rf"(All|Top|Bot|\d\d%) +{text}$")

    def quit(self):
        self.type(":qa!")
        self.back()

    def whats(self):
        """What was on the clock, and whether it still is: ['core-java, L28', 'two sum …']"""
        clock = self.project.load("clockme.clock")
        return [b.label.replace(" · ", ", ") + (" …" if b.end is None else "") for b in clock.read(clock.months())]

    def test_ctrl_t_writes_every_burst_down(self):
        self.press("C-t")
        self.shows("0:01")
        self.assertEqual(self.whats(), ["two sum …"])
        self.assertRegex(self.now, rf"^\d+\.\d{{3}}\t166;209;137\ttwo sum\t{re.escape(str(self.project.path(STOPWATCH)))}\n$")
        self.press("C-t")
        self.shows("0:01 paused")
        self.assertEqual(self.whats(), ["two sum"])
        self.assertIsNone(self.now)
        self.press("C-t")
        self.shows("0:03")
        self.quit()
        self.assertEqual(self.whats(), ["two sum", "two sum"])
        clock = self.project.load("clockme.clock")
        total = sum(b.end - b.start for b in clock.read(clock.months()))
        self.assertAlmostEqual(total, float(self.project.read(STOPWATCH).split()[0]), delta=0.2)
        self.assertIsNone(self.now)

    def test_track_pauses_the_question(self):
        self.press("C-t")
        self.shows("0:01")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("track core-java L28")
        self.see(r"^■ two sum: less than a minute  \(Ctrl\+T goes on with it\)\n● core-java · L28$")
        self.shows(r"0:0\d paused")
        self.assertEqual(self.whats(), ["two sum", "core-java, L28 …"])
        self.assertRegex(self.project.read(STOPWATCH), r"^\d\.\d paused\n$")
        self.assertIn("core-java", self.now)
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.press("C-t")
        self.see("^Stopped: core-java, L28")
        self.shows(r"0:0\d")
        self.assertEqual(self.whats(), ["two sum", "core-java, L28", "two sum …"])
        self.assertIn("two sum", self.now)
        self.quit()

    def test_track_without_a_name_pauses_it_too(self):
        self.press("C-t")
        self.shows("0:01")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("track")
        self.see("^■ two sum")
        self.shows(r"0:0\d paused")
        self.assertEqual(self.whats(), ["two sum"])
        self.assertIsNone(self.now)
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.quit()

    def test_since_takes_time_off_the_question(self):
        self.type(":Time 50")
        self.shows("50:01")
        ago = datetime.datetime.now() - datetime.timedelta(minutes=20)
        printed = self.says(f"track core-java L28 since {ago:%H:%M}", code=0)
        self.assertRegex(printed, r"■ two sum: (29|30|31)m")
        self.see(r"  (29|30):\d\d paused$")
        self.quit()

    def test_time_adds_to_the_day(self):
        """You forgot to start it, so :Time says when you did."""
        clock = self.project.load("clockme.clock")

        def lengths():
            return [round((b.end or time.time()) - b.start) // 60 for b in clock.read(clock.months())]
        self.type(":Time 10")
        self.shows("10:01")
        self.assertEqual(lengths(), [10])
        self.type(":Time 25")  # no, it was longer
        self.shows("25:01")
        self.assertEqual(lengths(), [25])
        self.type(":Time 5")  # no, you weren't at it all that time
        self.shows("5:01")
        self.assertEqual(lengths(), [5, 0])
        self.type(":Time 12")  # a bit more than that
        self.shows("12:01")
        self.assertEqual(lengths(), [5, 7])
        self.quit()

    def test_time_never_takes_from_what_came_before(self):
        clock = self.project.load("clockme.clock")
        now = time.time()
        clock.add((now - 600, "track", "core-java\tL28"), (now - 300, "stop", f"{now - 600:.3f}"))
        self.type(":Time 30")
        self.shows("30:01")
        one, two = clock.read(clock.months())
        self.assertAlmostEqual(two.start, now - 300, delta=0.1)  # not 30 minutes ago
        self.assertAlmostEqual(one.end, now - 300, delta=0.1)
        self.quit()

    def test_a_second_question(self):
        self.press("C-t")
        self.shows("0:01")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("solve reverse linked list/stack")
        self.see("The statement of Reverse Linked List")
        self.cursor_in("Solution.java")
        self.press("C-t")
        self.shows("0:01")
        self.assertEqual(self.whats(), ["two sum", "reverse linked list/stack …"])
        self.quit()
        self.assertEqual(self.whats(), ["two sum", "reverse linked list/stack"])

    def test_nvim_is_killed(self):
        self.press("C-t")
        self.shows("0:02")
        for number, command in self.project.running().items():
            if command.startswith("nvim"):
                os.kill(number, signal.SIGKILL)
        self.see("^READY|READY \\d+>")
        self.press("Enter")
        self.type("reset")
        self.assertEqual(self.whats(), ["two sum …"])
        file = self.project.path(STOPWATCH)
        seconds, _, seen = file.read_text().split()
        clock = self.project.load("clockme.clock")
        (burst,) = clock.read(clock.months())
        long_ago = time.time() - 9000  # as if all of that was two and a half hours ago
        self.project.path(f"{FOLDER}/{datetime.date.today():%Y-%m}").write_text(f"{long_ago:.3f}\tsolve\t{QUESTION}\n")
        file.write_text(f"{seconds} running {long_ago + 120:.1f}\n")
        self.says("track core-java L28", "● core-java · L28", code=0)
        one, two = clock.read(clock.months())
        self.assertAlmostEqual(one.end - one.start, 120, delta=0.2)  # not until now
        self.assertGreater(two.start, one.end + 8000)

    def test_ctrl_t_after_nvim_was_killed(self):
        self.quit()
        long_ago = time.time() - 9000
        for what in (QUESTION, "neetcode_250/m_05_linked_list/q_01_reverse_linked_list/stack/Solution"):  # this one, or another
            with self.subTest(what):
                self.project.path(FOLDER).mkdir(parents=True, exist_ok=True)
                self.project.path(f"{FOLDER}/{datetime.date.today():%Y-%m}").write_text(f"{long_ago:.3f}\tsolve\t{what}\n")
                self.project.write(f"home/.config/the-process/stopwatch/{what.replace('/', '.')}", f"120.0 running {long_ago + 120:.1f}\n")
                self.command("solve two sum")
                self.cursor_in("Solution.java")
                self.press("C-t")
                self.shows(r"\d:\d\d")
                clock = self.project.load("clockme.clock")
                self.terminal.wait(lambda: len(clock.read(clock.months())) == 2, "both should be on the clock")
                one, two = clock.read(clock.months())
                self.assertAlmostEqual(one.end - one.start, 120, delta=0.2)
                self.quit()

    def test_a_clock_that_cannot_be_written(self):
        """The stopwatch itself goes on."""
        self.project.write(FOLDER, "a file where the folder should be")
        self.press("C-t")
        self.see("^The clock can't save this: ")
        self.type(":echo ''")
        self.shows("0:03")
        self.press("C-t")
        self.shows(r"0:0\d paused")
        self.quit()

    def test_a_clock_that_disappears(self):
        self.press("C-t")
        self.shows("0:01")
        self.project.path(f"{FOLDER}/{datetime.date.today():%Y-%m}").unlink()
        self.shows("0:03")
        self.press("C-t")
        self.shows(r"0:0\d paused")
        self.quit()


class HowLongItReallyWas(Track):
    """You forgot to pause it. :Time 5 says that you were at it for 5 minutes, so your day has to say that too."""

    shows, quit = WithTheStopwatch.shows, WithTheStopwatch.quit

    def setUp(self):
        super().setUp()
        self.project.path("python/ahead").unlink()
        hour = (datetime.datetime.now().hour - 12) % 24  # today began half a day ago, whenever you run this
        self.project.replace("tools/lib/clockme/clock.py", "NIGHT = 4 ", f"NIGHT = {hour} ")
        self.command("solve two sum")
        self.cursor_in("Solution.java")

    def was_at_it(self, *bursts, state="paused", more=0):
        """[(60, 50), (30, 10, "core-java")]: from an hour ago until 50 minutes ago, and later something else. The stopwatch can have more."""
        now, lines, total = time.time(), [], more
        for start, end, *what in bursts:
            stamp = f"{now - start * 60:.3f}"
            lines += [f"{stamp}\ttrack\t{what[0]}\tL28\n" if what else f"{stamp}\tsolve\t{QUESTION}\n", f"{now - end * 60:.3f}\tstop\t{stamp}\n"]
            total += 0 if what else start - end
        self.project.write(f"{FOLDER}/{datetime.date.today():%Y-%m}", "".join(lines))
        self.project.write(STOPWATCH, f"{total * 60:.1f} {state}\n")
        return now

    def day(self):
        """[10, "core-java 20", 0]: the minutes of every burst, and of what if it isn't the question. The last one has just begun."""
        clock = self.project.load("clockme.clock")
        return [f"{burst.project} {minutes}" if burst.kind == "track" else minutes for burst in clock.read(clock.months())
                for minutes in [clock.minutes((burst.end or time.time()) - burst.start)] if burst.end is None or burst.end - burst.start > 1]

    def becomes(self, *day):
        self.terminal.wait(lambda: self.day() == [*day], f"your day should have {day}, but it has {self.day()}")

    def pause(self):
        self.press("C-t")
        self.see(r"\d paused$")

    def test_you_forgot_to_pause_it(self):
        for bursts, typed, less, day in (
            ([(25, 5)], "5", "15m", [5, 0]),
            ([(60, 50), (45, 20)], "15", "20m", [10, 5, 0]),
            ([(60, 50), (45, 20)], "8", "27m", [8, 0]),  # none of the last burst counts, and not all of the first
            ([(60, 50), (50, 40, "core-java"), (40, 10)], "12", "28m", [10, "core-java 10", 2, 0]),
            ([(60, 50), (40, 10), (10, 2, "core-java")], "12", "28m", [10, 2, "core-java 8", 0]),
            ([(300, 100)], "1:40:00", "1h 40m", [100, 0]),
            ([(25, 5)], "20", None, [20, 0]),
            ([(25, 5)], "21", None, [20, 1]),
        ):
            with self.subTest(bursts, typed=typed):
                now = self.was_at_it(*bursts)
                self.type(":echo ''")
                self.gone("off your day too")
                self.type(f":Time {typed}")
                self.becomes(*day)
                self.shows(typed[:-1] + r"\d" if ":" in typed else rf"{typed}:0\d")
                if less:
                    self.see(f"^{less} off your day too( |$)")
                else:
                    self.assertNotIn("off your day", self.terminal.screen())
                clock = self.project.load("clockme.clock")
                first = clock.read(clock.months())[0]
                self.assertAlmostEqual(first.start, now - bursts[0][0] * 60, delta=0.01)  # the first minutes count, because you were at it then
                self.pause()
        self.quit()

    def test_while_it_runs(self):
        """You come back and it's still running. Later you think of another number."""
        self.was_at_it((90, 80))
        self.type(":Time 40")  # so it began half an hour ago
        self.becomes(10, 30)
        for typed, day in (("15", [10, 5, 0]), ("8", [8, 0]), ("20", [8, 12]), ("20", [8, 12]), ("9", [8, 1, 0])):
            self.type(f":Time {typed}")
            self.shows(rf"{typed}:0\d")
            self.becomes(*day)
            self.assertEqual(self.now.split("\t")[2], "two sum")  # for your prompt
        self.pause()
        self.assertIsNone(self.now)
        self.assertAlmostEqual(float(self.project.read(STOPWATCH).split()[0]), 540, delta=8)
        self.quit()

    def test_other_days_stay_as_they_are(self):
        yesterday = 30 * 60, 30 * 60 - 30
        for bursts, state, typed, day in (
            ([yesterday, (25, 5)], "paused", "35", [30, 5, 0]), ([yesterday, (25, 5)], "paused", "30", [30, 0]),
            ([yesterday, (25, 5)], "paused", "5", [30, 5, 0]),  # that can only be about today
            ([yesterday], "paused", "5", [30, 0]), ([yesterday], "paused", "40", [30, 10]),
            ([yesterday, (25, 5)], "accepted", "35", [30, 5, 0]),  # you only saw it after submit
            ([yesterday], "accepted", "10", [30, 10]), ([yesterday], "accepted", "40", [30, 40]),  # once more, and you forgot to start it
        ):
            with self.subTest(bursts, state=state, typed=typed):
                self.was_at_it(*bursts, state=state)
                self.type(f":Time {typed}")
                self.becomes(*day)
                self.shows(rf"{typed}:0\d")
                self.pause()
        self.quit()

    def test_all_through_the_night(self):
        """It's one burst, and it ended today."""
        clock = self.project.load("clockme.clock")
        began = clock.morning(clock.today()).timestamp()
        minutes = int(time.time() - began) // 60
        self.was_at_it((minutes + 10, minutes - 30))
        self.type(":Time 5")
        self.becomes(5, 0)
        self.quit()

    def test_what_the_stopwatch_does_not_count(self):
        """Another question, one you started over, a line you deleted on the page, and minutes for which the clock had no room."""
        other = "neetcode_250/m_05_linked_list/q_01_reverse_linked_list/stack/Solution"
        self.was_at_it((60, 40), (30, 10))
        file = self.project.path(f"{FOLDER}/{datetime.date.today():%Y-%m}")
        for change, seconds, typed, day in ((lambda text: text.replace(QUESTION, other, 1), 1200, "5", [20, 5, 0]),
                                            (lambda text: text, 1200.1, "5", [20, 5, 0]),  # it saves tenths of a second, and the clock more
                                            (lambda text: text + f"{time.time():.3f}\tdrop\t{text.split()[6]}\n", 2400, "25", [20, 5]),
                                            (lambda text: "".join(text.splitlines(True)[2:]), 2400, "5", [5, 0])):
            with self.subTest(typed, day=day):
                self.was_at_it((60, 40), (30, 10))
                file.write_text(change(file.read_text()))
                self.project.write(STOPWATCH, f"{seconds:.1f} paused\n")
                self.type(f":Time {typed}")
                self.becomes(*day)
                self.pause()
        self.quit()

    def test_nvim_was_killed(self):
        """It ended when it was last seen, and not even that long counts. Or it's in another nvim, where it still runs."""
        for ago, message in ((3000, "15m"), (5, "1h 05m")):
            with self.subTest(ago):
                began = time.time() - 4200
                self.project.write(f"{FOLDER}/{datetime.date.today():%Y-%m}", f"{began:.3f}\tsolve\t{QUESTION}\n")
                self.project.write(STOPWATCH, f"{4200 - ago:.1f} running {time.time() - ago:.1f}\n")
                self.type(":Time 5")
                self.becomes(5, 0)
                self.see(f"^{message} off your day too")
                self.pause()
        self.quit()

    def test_starting_over(self):
        """Did you work on it, and is this another go? Or weren't you at it at all? Only you know."""
        for runs in (False, True):
            for key, day in (("n", []), ("y", [20]), ("Escape", [20]), ("Enter", [20])):
                with self.subTest(key, runs=runs):
                    self.was_at_it((25, 5))
                    if runs:
                        self.press("C-t")
                        self.shows(r"20:0\d")
                    self.type(":Time 0")
                    self.see(r"^Your day has 20m of this\. Do they count\?")
                    self.press(key)
                    self.gone("Do they count")
                    self.see(r"  Ctrl\+T: start the clock$")
                    self.assertEqual([burst for burst in self.day() if burst], day)  # what ran for a second doesn't matter
                    self.assertEqual(self.project.read(STOPWATCH), "0.0 paused\n")
                    self.assertIsNone(self.now)
        self.quit()

    def test_starting_over_without_a_question(self):
        """There's nothing of today, or too little."""
        for bursts, state, day in (([(30 * 60, 30 * 60 - 30)], "paused", [30]), ([(30 * 60, 30 * 60 - 30)], "accepted", [30]), ([(5, 4.6)], "paused", [0]),
                                   ([(25, 5, "core-java")], "paused", ["core-java 20"])):
            with self.subTest(bursts, state=state):
                self.was_at_it(*bursts, state=state)
                self.type(":Time 0")
                self.type(":echo 'go on'")
                self.see("^go on$")
                self.assertEqual(self.day(), day)
                self.assertEqual(self.project.read(STOPWATCH), "0.0 paused\n")
        began = time.time() - 9000  # nvim was killed two hours ago, after 20 seconds
        self.project.write(f"{FOLDER}/{datetime.date.today():%Y-%m}", f"{began:.3f}\tsolve\t{QUESTION}\n")
        self.project.write(STOPWATCH, f"20.0 running {began + 20:.1f}\n")
        self.type(":Time 0")
        self.type(":echo 'and on'")
        self.see("^and on$")
        self.assertEqual(self.day(), [0])
        self.was_at_it((25, 5))
        self.project.write(STOPWATCH, "nonsense\n")  # then nobody knows what was on it
        self.type(":Time 0")
        self.type(":echo 'that too'")
        self.see("^that too$")
        self.assertEqual(self.day(), [20])
        self.quit()

    def test_it_stops_track_too(self):
        """Both in one line, so that nvim doesn't wait for Enter."""
        self.was_at_it((25, 5))
        now = time.time()
        with open(self.project.path(f"{FOLDER}/{datetime.date.today():%Y-%m}"), "a") as book:
            book.write(f"{now - 240:.3f}\ttrack\tcore-java\tL28\n")
        self.type(":Time 5")
        self.see(r"^Stopped: core-java, L28\. 15m off your day too( |$)")
        self.becomes(5, "core-java 4", 0)
        self.assertNotIn("Press ENTER", self.terminal.screen())
        self.quit()

    def test_a_clock_that_cannot_be_written(self):
        """The stopwatch itself goes on, and you hear that your day doesn't."""
        self.was_at_it((25, 5))
        file = self.project.path(f"{FOLDER}/{datetime.date.today():%Y-%m}")
        before = file.read_text()
        file.chmod(0o400)
        self.type(":Time 5")
        self.see("^The clock can't save this: ")
        self.assertNotIn("off your day", self.terminal.screen())
        self.assertEqual(file.read_text(), before)
        self.shows(r"5:0\d")
        self.type(":qa!")
        self.back()


class AfterABreak(Track):
    def test_a_break_that_does_not_count(self):
        """Then there are two bursts, with the break in between."""
        self.project.path("python/ahead").unlink()
        self.project.replace("tools/lib/stopwatch.lua", "AWAY = 20 * 60", "AWAY = 2")
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.press("C-t")
        self.terminal.wait_for(1)
        self.press("j")  # the last key before the first break
        for key in ("n", "y", "n"):
            self.see("Does that time count")
            self.terminal.wait_for(1.5)
            self.press(key)
            self.gone("Does that time count")
        self.type(":qa!")
        self.back()
        clock = self.project.load("clockme.clock")
        bursts = clock.read(clock.months())
        self.assertEqual(len(bursts), 3)
        for one, two in zip(bursts, bursts[1:]):
            self.assertGreater(two.start - one.end, 1.9)
        total = sum(b.end - b.start for b in bursts)
        self.assertAlmostEqual(total, float(self.project.read(STOPWATCH).split()[0]), delta=0.3)


class ThePrompt(Track):
    def setUp(self):
        super().setUp()
        self.project.path("python/ahead").unlink()

    def shows(self, before):
        self.press("Enter")
        self.see(rf"^{before}READY \d+>$")

    def test_what_is_running_comes_first(self):
        self.command("true")
        self.shows("")
        self.command("track core-java L28")
        self.see("^● core-java 0m READY 3>$")
        self.assertRegex(self.terminal.screen(colours=True), r"38[;:]2[;:]+229[;:]200[;:]144m●")
        self.command("false")
        self.type("echo code $?")
        self.see("^code 1$")  # the prompt doesn't change what the last command said
        self.command("track")
        self.shows("")

    def test_how_long(self):
        self.command("true")
        for minutes, shown in ((0, "0m"), (59, "59m"), (60, "1h 00m"), (125, "2h 05m"), (6000, "100h 00m")):
            self.project.write(f"{FOLDER}/now", f"{time.time() - minutes * 60 - 1:.3f}\t229;200;144\tcore-java\n")
            self.shows(f"● core-java {shown} ")

    def test_a_question_only_while_its_nvim_is_alive(self):
        self.command("true")
        self.project.write(f"{FOLDER}/now", f"{time.time() - 300:.3f}\t166;209;137\ttwo sum\t{self.project.path(STOPWATCH)}\n")
        self.shows("")  # its file isn't even there
        self.project.write(STOPWATCH, f"300.0 running {time.time() - 5:.1f}\n")
        self.shows("● two sum 5m ")
        for state in (f"300.0 running {time.time() - 100:.1f}\n", "300.0 paused\n", "300.0 accepted\n", "", "nonsense"):
            self.project.write(STOPWATCH, state)
            self.shows("")

    def test_a_damaged_file_is_never_run(self):
        self.command("true")
        for damage in ("", "\n", "nonsense", "a[$(touch hacked)]\t1;2;3\tx\n", "1$(touch hacked)\t$(touch hacked)\t`touch hacked` $(touch hacked)\n",
                       "\t\t\t\t", "12\n", "9" * 400 + "\t1;2;3\tx\n"):
            self.project.write(f"{FOLDER}/now", damage)
            self.press("Enter", "C-l")
            self.see(r"READY \d+>$")
        self.type("clear; ls /hacked ~/hacked")
        self.assertFalse([f for f in self.project.root.rglob("hacked")])
        self.see("No such file")

    def test_loading_it_twice(self):
        self.command("source ~/.bashrc; source ~/.bashrc")
        self.command("track core-java")
        self.see("^● core-java 0m READY 3>$")

    def test_with_a_prompt_command_of_your_own(self):
        """As a text, or as a list like on Fedora"""
        original = self.project.read("home/.bashrc")
        for own in ("PROMPT_COMMAND='mine=$((mine + 1));'\n", "PROMPT_COMMAND=('mine=$((mine + 1))' 'other=yes')\n"):
            self.project.write("home/.bashrc", own + original)
            self.command("exec bash")
            self.see("^READY 1>$")
            self.type("track core-java; echo $((mine > 0))")
            self.see("^1$")
            self.see("^● core-java 0m READY 2>$")
            self.type("track; clear")
            self.see("^READY 3>$")
            self.type("exec bash")
