"""What you write about a question: your note and the complexity. They're in attempts.md and on the page of that day, and whatever
you change in one of them, changes in the other. The question that submit asks is in test_leetcode.py."""

import contextlib
import importlib.util
import io
import itertools
import json
import os
import re
import shutil
import subprocess
import time
from importlib.machinery import SourceFileLoader
from unittest import mock

from harness import dice
from test_show import DAY, LOG, MODULES, PAGE, PALINDROME, REVERSE, TWO_SUM, Show
from test_track import QUESTION

ATTEMPTS = f"{TWO_SUM}/attempts.md"
FILES = {"page": PAGE, "attempts": ATTEMPTS}
OTHER = {"page": "attempts", "attempts": "page"}
HASHSET = f"{MODULES}/m_01_arrays_and_hashing/q_09_design_hashset"
SEEN = "home/.config/the-process/notes.json"
CHRISTMAS = f"{LOG}/2026/12/24th_DEC_2026.md"
LINK = "[On LeetCode](https://leetcode.com/problems/two-sum/submissions/1/)"


class Both(Show):
    """Two Sum was accepted that morning, and you wrote something about it."""

    MADE = (("09:10", "submit", "Solution", "✗ Wrong Answer"), ("09:29", "submit", "Solution", "✓ Accepted"),
            ("09:40", "run", "Solution", "✓ Passed"), ("2026-11-14 09:00", "submit", "Solution", "✓ Accepted"))

    def setUp(self):
        super().setUp()
        self.book(("09:00", "solve", QUESTION), ("09:30", "track", "core-java\tL28"), ("10:00", "stop", "09:30"))

    def both(self, note="", said="T.C. ?"):
        """The same in both, as show leaves it"""
        for file in (PAGE, SEEN):
            self.project.path(file).unlink(missing_ok=True)
        self.attempts(TWO_SUM, *self.MADE, notes={1: LINK.replace("/1/", "/0/"), 2: "\n\n".join([LINK, *[said] * (said != "T.C. ?"), *[note] * bool(note)])})
        attempts = self.project.load("leet.attempts")
        problem = next(problem for problem in self.project.load("neetcode.problems").load_problems() if problem.title == "Two Sum")
        attempts.save(problem, *attempts.load(problem))  # with the headings that it really has
        self.says("show today", code=0)
        self.project.replace(PAGE, 'work model: ""', 'work model: "home"')
        self.both_say(note, said)

    def open(self, command="show today", **more):
        if more:  # a page without anything on it yet
            return super().open(command, **more)
        self.command(command)
        self.cursor_in("13th_NOV_2026.md")

    def place(self, where, number=2):
        """(the lines of the file, where your note begins, where it ends)"""
        lines = self.project.read(FILES[where]).split("\n")
        start = lines.index("### Two Sum") if where == "page" else next(i for i, line in enumerate(lines) if line.startswith(f"## {number}: "))
        end = next((i for i in range(start + 1, len(lines)) if re.match(r"##+ |<!-- clock", lines[i])), len(lines))
        start = max(i for i in range(start, end) if i == start or lines[i].startswith(("Easy · ", "[On LeetCode]", "T.C. "))) + 1
        while end > start and not lines[end - 1]:
            end -= 1
        return lines, start, end

    def note(self, where, number=2):
        lines, start, end = self.place(where, number)
        return "\n".join(lines[start:end]).strip("\n")

    def said(self, where):
        """The complexity"""
        found = re.search(r"^Easy · .* · (T\.C\. .*)" if where == "page" else r"^(T\.C\. .*)", self.project.read(FILES[where]), re.M)
        return found[1] if found else "T.C. ?"

    def both_say(self, note, said="T.C. ?"):
        self.assertEqual({where: (self.note(where), self.said(where)) for where in FILES}, dict.fromkeys(FILES, (note, said)))

    def change(self, where, note=None, said=None, w=False, number=2):
        """What you make of it. With w you save it in nvim, so show hears of it. Without, that was in another editor."""
        before = self.project.read(FILES[where])
        if note is not None:
            lines, start, end = self.place(where, number)
            lines[start:end] = [*[""] * (where == "attempts"), *note.split("\n")] if note else []
            self.project.write(FILES[where], "\n".join(lines))
        if said is not None and where == "page":
            self.project.write(PAGE, re.sub(r"^(Easy · .*?m)(?: · (?!\d).*)?$", lambda found: f"{found[1]}{said and ' · '}{said}", self.page(), flags=re.M))
        elif said is not None:
            text = re.sub(r"^T\.C\. .*\n\n?", "", self.project.read(ATTEMPTS), flags=re.M)
            self.project.write(ATTEMPTS, text.replace(LINK, f"{LINK}\n\n{said}") if said else text)
        return self.saved(before, FILES[where]) if w else ""

    def files(self):
        return {where: self.project.read(file) for where, file in FILES.items()}

    def settled(self, today="today"):
        """Whatever you run now, there's nothing left to do. Not a file is written."""
        written = lambda: [*(self.project.path(file).stat().st_mtime_ns for file in FILES.values()), self.project.path(SEEN).stat().st_ino]
        before = written()
        for where in FILES:
            self.assertEqual(self.saved(file=FILES[where]), "")
        for command in (f"show {today}", "stats two sum"):
            self.assertNotIn("To choose", self.says(command, code=0))
        self.assertEqual(written(), before)


CHANGES = (("> stats", "> piece of cake, really"), ("> stats", ""), ("", "> a | b \\1 `c` 🙄"), ("> a\n> b", "> b\n> a"), ("> a\n> b", "> a\n>\n> b"),
           ("> a\n>\n> b", "> a\n> b"), ("> a\n> b\n> c", "> a\n> c"), ("> a\n> b\n> c", "> a\n> B\n> c\n> d"), ("> b", "> a\n> b\n> c"),
           ("> twice\n> twice", "> twice"), ("> twice", "> twice\n> twice"), ("> a\n> b\n> c", "> x"), ("> x", "> ```java\n> int a;\n>\n> ```\n>\n>   - in it"))


class WhatYouChange(Both):
    """The same change in the other file, and nothing else"""

    def in_nvim(self, where):
        for was, now in CHANGES:
            with self.subTest(was=was, now=now):
                self.both(was)
                first = self.files()
                self.assertEqual(self.change(where, now, w=True), "")
                self.both_say(now)
                self.settled()
                self.assertEqual(self.change(where, was, w=True), "")
                self.assertEqual(self.files(), first)

    def test_on_the_page(self):
        """:w is enough. attempts.md says the same, to the letter. If you change your mind, all is as it was."""
        self.in_nvim("page")

    def test_in_attempts_md(self):
        """And the page says the same."""
        self.in_nvim("attempts")

    def in_another_editor(self, command):
        for where, (was, now) in itertools.product(FILES, (("> stats", "> stats\n> and more"), ("", "> new"), ("> b", "> a\n> b\n> c"), ("> a\n> b", "> b\n> a"),
                                                           ("> a\n> b", "> a\n>\n> b"), ("> a\n>\n> b", "> a\n> b"))):
            with self.subTest(where=where, was=was, now=now):
                self.both(was)
                self.change(where, now)
                self.assertNotIn("To choose", self.says(command, code=0))
                self.both_say(now)
                self.settled()

    def test_in_another_editor(self):
        """On GitHub, or in an nvim that doesn't know about show. If nothing gets lost, it's in both as soon as show looks at it."""
        self.in_another_editor("show today")

    def test_in_another_editor_and_then_stats(self):
        self.in_another_editor("stats two sum")

    def test_on_an_older_day(self):
        for where, w in itertools.product(FILES, (True, False)):
            with self.subTest(where=where, w=w):
                self.project.set_time("2026-11-13 22:55")
                self.both("> stats", "T.C. O(N), S.C. O(N)")
                self.project.set_time("2026-12-24 20:00")
                self.says("show 13 nov", code=0)
                self.assertEqual(self.change(where, "> stats\n> long ago", "T.C. O(N), S.C. O(N) worst case", w), "")
                self.project.set_time("2026-12-25 20:00")
                self.assertNotIn("To choose", self.says("show 13 nov", code=0))
                self.both_say("> stats\n> long ago", "T.C. O(N), S.C. O(N) worst case")
                self.settled("13 nov")

    def test_the_rest_of_an_older_page(self):
        """It gets your note, and isn't painted again. Here you had given the other question a heading of your own, so then it would be on
        there twice."""
        self.attempts(HASHSET, ("09:45", "submit", "Solution", "✓ Accepted"))
        self.both("> stats", TheComplexity.SAID)
        self.project.replace(PAGE, "### Design HashSet\n", "### Buckets, at last\n")
        self.project.set_time("2026-12-24 20:00")
        page = self.page()
        self.assertEqual(self.change("attempts", "> stats\n> long ago", w=True), "")
        self.assertEqual(self.page(), page.replace("> stats\n", "> stats\n> long ago\n"))

    def test_something_new_in_each(self):
        """Then both get both."""
        for where, w in itertools.product(FILES, (True, False)):
            with self.subTest(where=where, w=w):
                self.both("> stats")
                self.change(OTHER[where], "> stats\n> on GitHub")
                self.change(where, "> stats\n> here", w=w)
                self.says("show today", code=0)
                self.assertEqual(sorted(self.note("page").split("\n")), ["> here", "> on GitHub", "> stats"])
                self.both_say(self.note("page"))
                self.settled()

    def test_in_both_at_once(self):
        """Both are open in nvim, and you save both. Then what you did in either of them is done in both."""
        for was, here, there, after in (("> stats", "> stats\n> here", "> stats\n> there", {"> stats", "> here", "> there"}), ("> stats", "> here", "> there", {"> here", "> there"}),
                                        ("> stats", "", "> stats\n> there", {"> there"}), ("> stats", "> stats\n> here", "", {"> here"}), ("> a\n> b\n> c", "> a\n> b", "> b\n> c", {"> b"}),
                                        ("> stats", "> cake", "> cake", {"> cake"}), ("> stats", "", "", set())):
            with self.subTest(was=was, here=here, there=there):
                self.both(was)
                before = {file: self.project.read(file) for file in FILES.values()}
                self.change("page", here)
                self.change("attempts", there, "T.C. O(1), S.C. O(1)")
                self.assertEqual(self.saved_both(before), "")
                self.assertEqual({*filter(None, self.note("page").split("\n"))}, after)
                self.both_say(self.note("page"), "T.C. O(1), S.C. O(1)")
                self.settled()

    def test_the_same_in_each(self):
        self.both("> stats")
        for where in FILES:
            self.change(where, "> cake")
        self.says("show today", code=0)
        self.both_say("> cake")
        self.settled()

    def test_you_did_not_see_the_other_one(self):
        """While you were writing here, something changed there. So it can't be what you wanted to get rid of, and it's still in both."""
        for where, w_other in itertools.product(FILES, ("> stats\n> by hand", "> by hand")):
            with self.subTest(where=where, other=w_other):
                self.both("> stats")
                self.change(OTHER[where], w_other)
                self.assertEqual(self.change(where, "> cake", w=True), "")
                self.assertEqual(sorted(self.note("page").split("\n")), ["> by hand", "> cake"])
                self.both_say(self.note("page"))
                self.settled()

    def test_only_the_question_that_you_changed(self):
        self.both("> stats")
        self.attempts(HASHSET, ("09:45", "submit", "MyHashSet", "✓ Accepted"), notes={1: "> buckets"})
        self.says("show today", "### Design HashSet\nEasy · ✓ 1 try · no time · T.C. ?\n> buckets\n", code=0)
        self.project.replace(f"{HASHSET}/attempts.md", "> buckets", "> an array")
        for where, note in (("page", "> cake"), ("attempts", "> pie")):
            before = self.project.read(f"{HASHSET}/attempts.md")
            said = self.change(where, note, w=True)
            self.assertEqual(said, "Design HashSet differs in attempts.md. To choose: show today\n")
            self.both_say(note)
            self.assertIn("> buckets\n", self.page())
            self.assertEqual(self.project.read(f"{HASHSET}/attempts.md"), before)

    def test_a_note_under_the_wrong_question(self):
        """You cut it there, and paste it where it belongs."""
        self.both("> buckets")
        self.attempts(HASHSET, ("09:45", "submit", "MyHashSet", "✓ Accepted"))
        self.says("show today", code=0)
        before = self.page()
        self.change("page", "")
        self.project.write(PAGE, re.sub(r"(### Design HashSet\n.*\n)", r"\1> buckets\n", self.page()))
        self.assertEqual(self.saved(before), "")
        self.both_say("")
        self.assertIn("\n\n> buckets\n", self.project.read(f"{HASHSET}/attempts.md"))

    def test_an_attempt_with_its_note(self):
        """You throw it out of attempts.md. The page has one try less, and no note about it any more."""
        self.both("> stats")
        self.change("attempts", "> forgot duplicates", w=True, number=1)
        self.assertEqual(self.note("page"), "> forgot duplicates\n> stats")
        before = self.project.read(ATTEMPTS)
        self.project.write(ATTEMPTS, re.sub(r"^\| 1 .*\n|^## 1: (.*\n)*", "", before, flags=re.M))
        self.assertEqual(self.saved(before, ATTEMPTS), "")
        self.assertIn("### Two Sum\nEasy · ✓ 1 try · 30m of 15m · T.C. ?\n> stats\n", self.page())

    def test_the_question_is_gone_from_the_page(self):
        """It comes back, because you did hand it in. So does its note, and attempts.md still has that."""
        self.both("> stats")
        before = self.page()
        self.project.write(PAGE, re.sub(r"### Two Sum\n(.*\n)*?\n", "", before, count=1))
        self.assertNotIn("Two Sum\n", self.page())
        self.saved(before)
        self.both_say("> stats")

    def test_it_waits_for_an_attempt(self):
        """You could write something before you've handed anything in. That's no note that you took out of attempts.md."""
        self.says("show today", code=0)
        self.project.replace(PAGE, "### Two Sum\nEasy · not submitted · 30m of 15m\n", "### Two Sum\nEasy · not submitted · 30m of 15m\n> try a map\n")
        self.says("show today", code=0)
        self.attempts(TWO_SUM, ("09:29", "submit", "Solution", "✓ Accepted"), notes={1: LINK})
        self.assertNotIn("To choose", self.says("show today", " · T.C. ?\n> try a map\n", code=0))
        self.assertEqual(self.note("attempts", 1), "> try a map")

    def test_the_first_time_on_this_computer(self):
        """notes.json isn't there yet. What's the same in both is known right away, on every page, and a note that only one of them has
        goes to the other."""
        for where, w, note in itertools.product(FILES, (True, False), ("> stats\n> and more", "> stats\n> stats")):
            with self.subTest(where=where, w=w, note=note):
                self.both("> stats")
                self.project.path(SEEN).unlink()
                self.change(where, note, w=w)
                self.assertNotIn("To choose", self.says("show today", code=0))
                self.both_say(note)
                self.settled()
        self.project.set_time("2026-12-24 20:00")
        self.project.path(SEEN).unlink()
        self.says("track core-java L29", code=0)
        self.project.set_time("2026-12-24 21:00")
        self.says("show today", code=0)  # another page
        self.change("attempts", "")
        self.says("show 13 nov", "> stats", "To choose: show 13 nov", code=0)  # so it knew that this note was there


class OnAnotherDay(Both):
    """You changed something about an older day in another editor, and you don't open that day. show and stats look at everything that
    was written since the last time."""

    def setUp(self):
        super().setUp()
        self.attempts(HASHSET, ("09:45", "submit", "Solution", "✓ Accepted"), notes={1: "> buckets"})

    def weeks_later(self):
        self.project.set_time("2026-11-13 22:55")
        self.both("> stats", "T.C. O(N), S.C. O(N)")
        self.project.set_time("2026-12-24 20:00")
        self.says("track core-java L29", code=0)
        self.project.set_time("2026-12-24 21:00")
        self.says("track", code=0)
        self.says("show today", code=0)

    def everything(self):
        return {file: file.read_bytes() for folder in ("journal", "src") for file in self.project.path(folder).rglob("*.md")}

    def test_whatever_you_run(self):
        """It follows, and no other file is touched."""
        for command, where in itertools.product(("show today", "show week", "show 25 dec", "stats design hashset"), FILES):
            with self.subTest(command=command, where=where):
                self.weeks_later()
                self.project.set_time("2026-12-25 12:00")  # there's nothing to show yet for that day
                self.change(where, "> stats\n> long ago", "T.C. O(N), S.C. O(N) worst case")
                before = self.everything()
                self.assertNotIn("To choose", self.says(command))
                self.both_say("> stats\n> long ago", "T.C. O(N), S.C. O(N) worst case")
                changed = [file for file, text in self.everything().items() if text != before.get(file)]
                self.assertEqual(changed, [self.project.path(FILES[OTHER[where]])])
                self.settled("13 nov")

    def test_what_nobody_touched_stays_closed(self):
        """Years from now there are hundreds of pages. It doesn't even read them."""
        self.weeks_later()
        page, notes = map(self.project.load, ("clockme.page", "clockme.notes"))
        opened = []
        for module, name in ((page, "lines_of"), (page.attempts, "load")):
            real = getattr(module, name)
            patched = mock.patch.object(module, name, lambda what, *more, real=real: opened.append(str(getattr(what, "title", what))) or real(what, *more))
            patched.start()
            self.addCleanup(patched.stop)
        notes.look_around()
        for changed, expected in ((None, set()), (PAGE, {"2026-11-13", "Two Sum", "Design HashSet"}), (f"{HASHSET}/attempts.md", {"2026-11-13", "Design HashSet"}), (None, set())):
            with self.subTest(changed=changed):
                if changed:
                    self.project.write(changed, self.project.read(changed))
                time.sleep(0.01)  # a file doesn't know the time any better than this. If it's in doubt, it looks once more
                opened.clear()
                self.assertEqual(notes.look_around(), "")
                self.assertEqual({*opened}, expected)

    def test_a_file_with_an_old_date(self):
        """From a backup, or from a program that puts the date back"""
        for where in FILES:
            with self.subTest(where=where):
                self.weeks_later()
                self.change(where, "> stats\n> from a backup")
                os.utime(self.project.path(FILES[where]), (1, 1))
                self.says("show today", code=0)
                self.both_say("> stats\n> from a backup", "T.C. O(N), S.C. O(N)")

    def test_the_clock_was_ahead(self):
        """By a year. Then everything you wrote after that would seem older than the last time it looked."""
        self.weeks_later()
        self.change("attempts", "> stats\n> and more")
        os.utime(self.project.path(SEEN), (time.time() + 365 * 86400,) * 2)
        self.says("show today", code=0)
        self.both_say("> stats\n> and more", "T.C. O(N), S.C. O(N)")
        self.assertLess(self.project.path(SEEN).stat().st_mtime, time.time() + 1)

    def test_what_you_open(self):
        """That's always looked at, also if it isn't new to show. Another copy of the repo on this computer uses the same notes.json."""
        for command, note in (("show 13 nov", "> stats\n> one"), ("stats two sum", "> stats\n> two")):
            with self.subTest(command=command):
                self.weeks_later()
                self.change("attempts", note)
                time.sleep(0.01)
                os.utime(self.project.path(SEEN))
                self.says("show today", code=0)
                self.assertEqual(self.note("page"), "> stats")
                self.says(command, code=0)
                self.assertEqual(self.note("page"), note)

    def test_you_saved_something_else_first(self):
        """In nvim, on today's page. That doesn't mean that it has seen the rest."""
        self.weeks_later()
        self.change("attempts", "> stats\n> and more")
        before = self.page(CHRISTMAS)
        self.project.write(CHRISTMAS, before.replace("## Notes\n", "## Notes\nmine\n"))
        self.assertEqual(self.saved(before, CHRISTMAS), "")
        self.says("show today", code=0)
        self.both_say("> stats\n> and more", "T.C. O(N), S.C. O(N)")

    def test_what_you_have_to_solve_yourself(self):
        """You hear it every time until you have, but only once. The rest follows meanwhile."""
        self.weeks_later()
        page, attempts = self.page(), self.project.read(ATTEMPTS)
        conflict = "<<<<<<< HEAD\n> a\n=======\n> b\n>>>>>>> theirs"
        for file, text, problem in ((PAGE, page.replace("09:00:00", "29:00:00"), "13th_NOV_2026.md has a time I can't use, so I left the page alone:\n  29:00:00  09:30:00"),
                                    (ATTEMPTS, attempts.replace("> stats", conflict), "git left a conflict in attempts.md of Two Sum. Solve that first"),
                                    (ATTEMPTS, attempts.replace("| 1 |", "| 1 | x |"), "attempts.md has a table row I can't read, so I left the file alone")):
            with self.subTest(problem=problem):
                self.project.write(file, text)
                for number, command in enumerate(("show today", "stats design hashset", "show today")):
                    self.project.write(f"{HASHSET}/attempts.md", self.project.read(f"{HASHSET}/attempts.md") + f"> more {number}\n")
                    printed = self.says(command, code=0)
                    self.assertEqual(printed.count(problem) - printed.count("so it isn't counted here"), 1, printed)
                    if file != PAGE:
                        self.assertIn(f"> more {number}\n", self.page())
                self.project.write(file, {PAGE: page, ATTEMPTS: attempts}[file])
                self.assertNotIn(problem, self.says("show today", code=0))

    def test_what_it_remembers_is_damaged(self):
        """Then it looks at every day again. So if you take out a note after that, it knows there was one."""
        for text, command in itertools.product(("", '{"2026-11-13": 1}'), ("show today", "stats design hashset")):
            with self.subTest(text=text, command=command):
                self.weeks_later()
                self.project.write(SEEN, text)
                self.says(command, code=0)
                self.change("attempts", "")
                self.assertIn("To choose: show 13 nov", self.says("show today", code=0))
                self.assertEqual(self.note("page"), "> stats")

    def test_a_wrong_time_yesterday(self):
        """The clock still knows that day, so show finds out in two ways. You hear it once."""
        self.both("> stats")
        self.project.replace(PAGE, "09:00:00", "29:00:00")
        self.project.set_time("2026-11-14 12:00")
        printed = self.says("show today", code=0)
        self.assertEqual(printed.count("has a time I can't use") - printed.count("so it isn't counted here"), 1, printed)

    def test_another_file_in_the_journal(self):
        """You can keep a list between your pages, and save it in nvim. Or an attempts.md that isn't about a question."""
        self.both("> stats")
        before = self.files()
        for file in (f"{LOG}/to-fix.md", f"{LOG}/2026/11/ideas.md", "main/attempts.md"):
            self.project.write(file, "> stats\n")
            self.assertEqual(self.saved("", file), "")
            self.assertEqual((self.project.read(file), self.files()), ("> stats\n", before))

    def test_no_pages_yet(self):
        """On the first day, or without a journal"""
        shutil.rmtree(self.project.path("journal/log"), ignore_errors=True)
        self.project.path(SEEN).unlink(missing_ok=True)
        self.assertNotIn("Traceback", self.says("stats design hashset", "> buckets", code=0))
        self.says("show today", "> buckets", code=0)


class UnderTheAttempts(Both):
    """In attempts.md it's under one attempt or under a few, between what the tools write there."""

    def notes(self, folder=TWO_SUM):
        """{number: the lines with a > under that attempt}"""
        parts = re.split(r"^## (\d+): .*\n", self.project.read(f"{folder}/attempts.md"), flags=re.M)
        found = {int(number): re.findall(r"^>.*", text, re.M) for number, text in zip(parts[1::2], parts[2::2])}
        return {number: lines for number, lines in sorted(found.items()) if lines}

    def shown(self):
        """The page is as you wrote it, and the second time there's nothing left to do."""
        before = self.page()
        self.says("show today", code=0)
        self.assertEqual(self.page(), before)
        written = self.project.path(ATTEMPTS).stat().st_mtime_ns
        self.says("show today", code=0)
        self.assertEqual((self.page(), self.project.path(ATTEMPTS).stat().st_mtime_ns), (before, written))

    def test_whatever_you_write_on_the_page(self):
        """With or without > in front. It goes under the last accepted attempt of that day."""
        for text, noted in (("> The complement!", ["> The complement!"]), ("just some words\nand more", ["> just some words", "> and more"]),
                            (">no space\n>\n>   - a list", ["> no space", ">", ">   - a list"]),
                            ("> gist\n\n- a list\n  - in it\n\n```java\nint a;  \n    // > 1\n> b\n## no heading\n```",
                             ["> gist", ">", "> - a list", ">   - in it", ">", "> ```java", "> int a;", ">     // > 1", "> > b", "> ## no heading", "> ```"])):
            with self.subTest(text):
                self.both()
                self.change("page", text)
                self.shown()
                self.assertEqual(self.notes(), {2: noted})
        facts = "Easy · ✓ 2 tries · 30m of 15m · T.C. ?\n"
        self.project.replace(PAGE, facts, f"above the facts\n\n{facts}")
        self.says("show today", f"### Two Sum\n{facts}above the facts\n", code=0)
        self.shown()
        self.assertEqual(self.notes(), {2: ["> above the facts", ">", *noted]})

    def test_whatever_you_write_in_attempts_md(self):
        """Also without > in front, and a block of code. The page gets all of it, and attempts.md stays as you wrote it."""
        for text, noted in (("just some words\nand more", "> just some words\n> and more"), ("> a\n\n- b", "> a\n>\n> - b"),
                            ("before\n\n```java\nint a;\n> b\n```\n\nafter", "> before\n>\n> ```java\n> int a;\n> > b\n> ```\n>\n> after"),
                            ("```text\n[2, 7, 11, 15]\n ^      ^\n```", "> ```text\n> [2, 7, 11, 15]\n>  ^      ^\n> ```"), (">\n> below an empty one", "> below an empty one")):
            with self.subTest(text):
                self.both()
                self.assertEqual(self.change("attempts", text, w=True), "")
                self.assertEqual((self.note("attempts"), self.note("page")), (text, noted))
                self.settled()
                self.assertEqual(self.change("page", f"{noted}\n> and this", w=True), "")
                self.assertEqual((self.note("attempts"), self.note("page")), (f"{text}\n> and this", f"{noted}\n> and this"))

    def test_what_the_tools_write_is_no_note(self):
        """The link, the complexity, the chart and the code that failed never get to the page, wherever your words are in between."""
        text = f"""# Attempts: Two Sum

mine, about the question itself

| # | When             | What   | Code     | Result         | Cases | Your time | Runtime | Memory |
|---|------------------|--------|----------|----------------|-------|-----------|---------|--------|
| 3 | 2026-11-13 09:29 | submit | Solution | ✓ Accepted     | 63/63 | 29m       | 2 ms    | 44 MB  |
| 2 | 2026-11-13 09:20 | run    | Solution | ✗ Wrong Answer | 1/3   |           |         |        |
| 1 | 2026-11-13 09:10 | submit | Solution | ✗ Wrong Answer | 1/63  |           |         |        |

## 3: Accepted

{LINK}

> first

T.C. O(N), S.C. O(N)

```text
Runtime: 2 ms, beats 99%

1 ms ███ <- you
```

second

## 2: Wrong Answer

```text
Input:    nums = [3,2,4], target = 6
Expected: [1,2]
Got:      [0,0]
```

**What you changed next**

```diff
-        return new int[] {{0, 0}};
+        return null;
```

third

## 1: Wrong Answer

{LINK}

```text
Error: java.lang.NullPointerException
  at line 3, Solution.twoSum

Input: nums = [2,7,11,15], target = 9
```

> fourth

**The code that failed, before a rewrite**

````java
> not mine either
```
````

*Same code as the next attempt.*
"""
        self.both()
        self.project.path(PAGE).unlink()
        self.project.write(ATTEMPTS, text)
        self.says("show today", "\n> fourth\n> third\n> first\n> second\n", code=0)
        self.assertEqual(self.project.read(ATTEMPTS), text)
        self.assertEqual(self.change("page", "> 4\n> 3\n> 1\n> 2", w=True), "")
        for was, now in (("> first", "> 1"), ("second", "> 2"), ("third", "> 3"), ("> fourth", "> 4")):
            text = text.replace(f"\n{was}\n", f"\n{now}\n")
        self.assertEqual(self.project.read(ATTEMPTS), text)

    def test_every_attempt_keeps_its_own_line(self):
        """Also when you change more than one of them at once"""
        for here, after in (("> Duplicates\n> a hash map", {1: ["> Duplicates"], 2: ["> a hash map"]}), ("> a map", {2: ["> a map"]}), ("> duplicates", {1: ["> duplicates"]}), ("", {}),
                            ("> first\n> duplicates\n> a map", {1: ["> first", "> duplicates"], 2: ["> a map"]}),
                            ("> duplicates\n> again\n> a map\n> last", {1: ["> duplicates", "> again"], 2: ["> a map", "> last"]}),
                            ("> a map\n> duplicates", {1: ["> duplicates"], 2: ["> a map"]}), ("> something else", {1: ["> something else"]}),
                            ("> duplicates\n> duplicates\n> a map", {1: ["> duplicates", "> duplicates"], 2: ["> a map"]}),
                            ("> two\n> lines\n> a map", {1: ["> two", "> lines"], 2: ["> a map"]})):
            with self.subTest(here):
                self.both("> a map")
                self.change("attempts", "> duplicates", w=True, number=1)
                self.assertEqual(self.note("page"), "> duplicates\n> a map")
                self.assertEqual(self.change("page", here, w=True), "")
                self.assertEqual((self.note("page"), self.notes()), (here, after))
                self.settled()

    def test_the_page_keeps_its_own_order(self):
        """With notes under two attempts, yours is as good as that of attempts.md."""
        self.both("> a map")
        self.change("attempts", "> duplicates", w=True, number=1)
        self.change("page", "> a map\n\n> duplicates", w=True)
        self.settled()
        self.change("attempts", "> duplicates\n> sleep more", w=True, number=1)
        self.assertEqual(self.note("page"), "> a map\n\n> duplicates\n> sleep more")
        self.change("attempts", "> a hash map", w=True)
        self.assertEqual(self.note("page"), "> a hash map\n\n> duplicates\n> sleep more")
        self.assertEqual(self.notes(), {1: ["> duplicates", "> sleep more"], 2: ["> a hash map"]})
        self.settled()

    def test_only_what_is_under_the_question(self):
        """Not what's under a heading of your own with the same name, nor the exact times if the question comes last."""
        self.both()
        front, rest = self.page().split("## the-process\n")
        question, rest = rest.split("## core-java\n")
        java, rest = rest.split("## Notes\n")
        self.project.write(PAGE, f"{front}## Notes\n\n### Two Sum\na longer story\n\n## core-java\n{java}## the-process\n{question.rstrip()}\n> mine\n{rest}")
        self.shown()
        self.assertRegex(self.page(), r"T\.C\. \?\n> mine\n\n<!-- clock")
        self.assertEqual(self.notes(), {2: ["> mine"]})

    def test_nothing_accepted_that_day(self):
        self.attempts(TWO_SUM, ("09:10", "submit", "Solution", "✗ Wrong Answer"), ("09:29", "run", "Solution", "✗ Wrong Answer"), ("2026-11-12 09:00", "submit", "Solution", "✓ Accepted"))
        self.says("show today", code=0)
        self.project.replace(PAGE, " · 30m of 15m\n", " · 30m of 15m\n> what am I missing?\n")
        self.shown()
        self.assertEqual(self.notes(), {2: ["> what am I missing?"]})

    def test_every_solution_has_its_own(self):
        """Also when they came from the website, which doesn't say which one it was. Then the clock tells."""
        folder = f"main/{PALINDROME}"
        self.book(("09:00", "solve", f"{PALINDROME}/Solution"), ("09:30", "solve", f"{PALINDROME}/constant_space/Solution"), ("10:00", "stop", "09:30"))
        for codes in (("Solution", "constant_space"), ("website", "website")):
            for file in (PAGE, SEEN):
                self.project.path(file).unlink(missing_ok=True)
            self.attempts(folder, ("09:29", "submit", codes[0], "✓ Accepted"), ("09:59", "submit", codes[1], "✓ Accepted"))
            self.says("show today", code=0)
            for title, note in (("Valid Palindrome", "a new string"), ("Valid Palindrome / constant_space", "two pointers")):
                self.project.write(PAGE, re.sub(rf"(### {title}\n.*\n)", rf"\1> {note}\n", self.page()))
            self.says("show today", code=0)
            self.assertEqual(self.notes(folder), {1: ["> a new string"], 2: ["> two pointers"]})
            before = self.project.read(f"{folder}/attempts.md")
            self.project.write(f"{folder}/attempts.md", before.replace("> two pointers", "> from both ends"))
            self.assertEqual(self.saved(before, f"{folder}/attempts.md"), "")
            self.assertRegex(self.page(), r"### Valid Palindrome\n.*\n> a new string\n\n### Valid Palindrome / constant_space\n.*\n> from both ends\n")

    def test_a_solution_that_you_renamed(self):
        """attempts.md still has the old name. So its heading stays, and no other solution gets its attempts or its note."""
        folder, made = f"main/{PALINDROME}", (("09:29", "submit", "Solution", "✓ Accepted"), ("09:59", "submit", "constant_space", "✓ Accepted"))
        self.attempts(folder, *made, notes={2: "T.C. O(N), S.C. O(1)"})
        self.says("show today", "### Valid Palindrome / constant_space\nEasy · ✓ 1 try · no time · T.C. O(N), S.C. O(1)\n", code=0)
        for title, note in (("Valid Palindrome", "a new string"), ("Valid Palindrome / constant_space", "two pointers")):
            self.project.write(PAGE, re.sub(rf"(### {title}\n.*\n)", rf"\1> {note}\n", self.page()))
        self.project.path(f"{folder}/constant_space").rename(self.project.path(f"{folder}/in_place"))
        self.says("show today", code=0)
        self.assertEqual(self.notes(folder), {1: ["> a new string"], 2: ["> two pointers"]})

    def test_a_class_that_you_renamed(self):
        """The same, for a question where LeetCode wants a class of another name"""
        self.attempts(HASHSET, ("09:29", "submit", "MyHashSet", "✓ Accepted"))
        self.says("show today", "### Design HashSet\nEasy · ✓ 1 try · no time", code=0)
        self.project.write(PAGE, re.sub(r"(### Design HashSet\n.*\n)", r"\1> buckets\n", self.page()))
        self.project.path(f"{HASHSET}/MyHashSet.java").rename(self.project.path(f"{HASHSET}/WithLists.java"))
        self.says("show today", code=0)
        self.assertEqual(re.findall("^### Design.*", self.page(), re.M), ["### Design HashSet"])
        self.assertEqual(self.notes(HASHSET), {1: ["> buckets"]})

    def test_a_revision(self):
        folder = f"main/{REVERSE}"
        self.book(("09:00", "solve", f"{REVERSE}/revise/2026_02_02_Revision"), ("09:30", "stop", "09:00"))
        self.attempts(folder, ("09:29", "submit", "revise 2026-02-02", "✓ Accepted"))
        self.says("show today", code=0)
        self.project.write(PAGE, re.sub(r"(### Reverse Linked List / revision of 2026-02-02\n.*\n)", r"\1from memory!\n", self.page()))
        self.says("show today", code=0)
        self.assertEqual(self.notes(folder), {1: ["> from memory!"]})

    def test_a_heading_of_your_own(self):
        """If you made it before show did, what you wrote there is the note. Without a word, the one from attempts.md comes. If both have
        one, you choose."""
        for mine, there, page, notes in (("> mine\n", {}, "> mine\n", {1: ["> mine"]}), ("", {1: "> typed"}, "> typed\n", {1: ["> typed"]}),
                                         ("> mine\n", {1: "> typed"}, "> mine\n", {1: ["> typed"]})):
            self.project.path(SEEN).unlink(missing_ok=True)
            self.attempts(TWO_SUM, ("09:29", "submit", "Solution", "✓ Accepted"), notes=there)
            self.project.write(PAGE, f"# 13\n\n## the-process\n\n### Two Sum\n{mine}")
            said = self.says("show today", f"### Two Sum\nEasy · ✓ 1 try · 30m of 15m · T.C. ?\n{page}\n", code=0)
            self.assertEqual("To choose: show today" in said, bool(mine and there))
            self.assertEqual(self.notes(), notes)


class TheComplexity(Both):
    """On the page it's behind the time, and in attempts.md it has its own line."""

    SAID = "T.C. O(N), S.C. O(N)"

    def test_in_nvim(self):
        self.wherever(w=True)

    def test_in_another_editor(self):
        """There's no doubt about that either: the other one still says what both said the last time."""
        self.wherever(w=False)

    def wherever(self, w):
        for where, (was, now) in itertools.product(FILES, ((self.SAID, "T.C. O(N), S.C. O(1)"), ("T.C. ?", self.SAID), (self.SAID, "T.C. O(N log N) \\1, S.C. O(N), if you sort 🙄"), ("T.C. O(N), S.C. ?", self.SAID),
                ("T.C. O(N), S.C. ?", "T.C. O(1), S.C. ?"))):
            with self.subTest(where=where, was=was, now=now):
                self.both("> stats", was)
                first = self.files()
                self.assertEqual(self.change(where, said=now, w=w), "")
                self.assertNotIn("To choose", self.says("show today", code=0))
                self.both_say("> stats", now)
                self.assertIn(f"{LINK}\n\n{now}\n\n> stats\n", self.project.read(ATTEMPTS))  # under what was accepted, and not under the run after it
                self.settled()
                if was != "T.C. ?" and "?" not in was:
                    self.change(where, said=was, w=w)
                    self.says("show today", code=0)
                    self.assertEqual(self.files(), first)

    def test_only_the_letters_that_matter(self):
        """On the page you can leave out the T.C."""
        for typed, said in (("O(N)", "T.C. O(N)"), ("O(N), O(1) if you sort", "T.C. O(N), O(1) if you sort"), ("TC: O(N) SC: O(1)", "T.C. O(N), S.C. O(1)")):
            with self.subTest(typed):
                self.both()
                self.assertEqual(self.change("page", said=typed, w=True), "")
                self.both_say("", said)
                self.settled()

    def test_taking_it_out(self):
        """In nvim it's gone from both. In another editor it could be a mistake, so there you choose. On the page it comes back, because
        there a ? is what's still to be filled in."""
        for where in FILES:
            self.both("> stats", self.SAID)
            self.assertEqual(self.change(where, said="", w=True), "")
            self.both_say("> stats")
            self.assertNotIn("T.C.", self.project.read(ATTEMPTS))
            self.settled()
        self.both("> stats", self.SAID)
        self.change("page", said="")
        self.says("show today", code=0)
        self.both_say("> stats", self.SAID)
        self.change("attempts", said="")
        for command in ("show today", "show today", "stats two sum"):
            self.assertIn("Two Sum differs in attempts.md. To choose: show today", self.says(command, code=0))
        self.assertEqual((self.said("page"), self.said("attempts")), (self.SAID, "T.C. ?"))

    def test_the_one_in_your_code(self):
        """It's on the page as long as attempts.md has none. It's no change of yours there, so attempts.md doesn't get it: submit does that."""
        code = self.project.read(f"{TWO_SUM}/Solution.java")
        self.both("> stats")
        self.project.write(f"{TWO_SUM}/Solution.java", code.replace("    public int[] twoSum", "    // T.C. O(N^2), S.C. O(1)\n    public int[] twoSum", 1))
        for command in ("show today", "stats two sum", "show today"):  # stats does it on every page about this question
            self.says(command, code=0)
            self.assertEqual((self.said("page"), self.said("attempts")), ("T.C. O(N^2), S.C. O(1)", "T.C. ?"))
        self.assertEqual(self.change("page", said=self.SAID, w=True), "")
        self.both_say("> stats", self.SAID)
        self.settled()
        self.assertEqual(self.change("attempts", said="", w=True), "")  # now it's the one from your code again
        self.assertEqual((self.said("page"), self.said("attempts")), ("T.C. O(N^2), S.C. O(1)", "T.C. ?"))
        self.settled()

    def test_the_one_in_your_code_weeks_later(self):
        """The page gets it as soon as you open that day again. That's no change of yours either."""
        self.both("> stats")
        code = self.project.read(f"{TWO_SUM}/Solution.java")
        self.project.write(f"{TWO_SUM}/Solution.java", code.replace("    public int[] twoSum", "    // T.C. O(N^2), S.C. O(1)\n    public int[] twoSum", 1))
        self.project.set_time("2026-12-24 20:00")
        for command in ("show 13 nov", "stats two sum", "show 13 nov"):
            self.says(command, code=0)
            self.assertEqual((self.said("page"), self.said("attempts")), ("T.C. O(N^2), S.C. O(1)", "T.C. ?"))
        self.settled("13 nov")

    def test_you_changed_both(self):
        """:w says which one you want. Without that, show asks."""
        self.both("> stats", self.SAID)
        for where, now in (("page", "T.C. O(1), S.C. O(1)"), ("attempts", "T.C. O(2), S.C. O(2)")):
            self.change("page", said="T.C. O(N^2), S.C. O(1)")
            self.change("attempts", said="T.C. O(N^3), S.C. O(1)")
            for command in ("show today", "stats two sum"):
                self.assertIn("Two Sum differs in attempts.md. To choose: show today", self.says(command, code=0))
            self.assertEqual((self.said("page"), self.said("attempts")), ("T.C. O(N^2), S.C. O(1)", "T.C. O(N^3), S.C. O(1)"))
            self.assertEqual(self.change(where, said=now, w=True), "")
            self.both_say("> stats", now)
            self.settled()

    def test_under_a_failed_attempt(self):
        """That's about something that didn't work. The page says what's true for the solution."""
        self.both("> stats")
        before = self.project.read(ATTEMPTS)
        self.project.replace(ATTEMPTS, LINK.replace("/1/", "/0/"), LINK.replace("/1/", "/0/") + "\n\nT.C. O(N^2), S.C. O(1)")
        self.assertEqual(self.saved(before, ATTEMPTS), "")
        self.says("show today", code=0)
        self.assertEqual(self.said("page"), "T.C. ?")

    def test_one_fills_in_the_other(self):
        """You changed both, but there's nothing to choose: one of them only knows more."""
        for page, attempts in ((self.SAID, "T.C. O(N), S.C. ?"), ("T.C. O(N), S.C. ?", self.SAID)):
            with self.subTest(page=page, attempts=attempts):
                self.both("> stats")
                self.change("page", said=page)
                self.change("attempts", said=attempts)
                self.assertNotIn("To choose", self.says("show today", code=0))
                self.both_say("> stats", self.SAID)
                self.settled()

    def test_the_first_time_on_this_computer(self):
        """Nobody knows which one is newer. Then it's the one in attempts.md, as it always was. But :w says it."""
        for where, w, after in (("page", False, self.SAID), ("attempts", False, "T.C. O(1), S.C. O(1)"), ("page", True, "T.C. O(1), S.C. O(1)"), ("attempts", True, "T.C. O(1), S.C. O(1)")):
            with self.subTest(where=where, w=w):
                self.both("> stats", self.SAID)
                self.project.path(SEEN).unlink()
                self.change(where, said="T.C. O(1), S.C. O(1)", w=w)
                self.says("show today", code=0)
                self.both_say("> stats", after)


class YouChoose(Both):
    """Something would get lost, and only you know which one you want."""

    def chosen(self, command, *rows, pick="", key="Enter"):
        """Run show or stats, look at what you can choose, and pick one"""
        self.command(command)
        self.see(r"^ *Two Sum.*: which (note|complexity) do you keep, in both files\?  Esc: later")
        for row in rows:
            self.see(rf"^[ ➤▌]*{re.escape(row)}")
        if rows:  # and nothing else
            self.see(rf"^ *{len(rows)}/{len(rows)} ")
        if pick:
            self.pick(pick)
        else:
            self.press(key)
        self.cursor_in("13th_NOV_2026.md" if command.startswith("show") else "attempts.md")
        self.quit()

    def replaced(self, where, command):
        """The one that you changed last is on top, so Enter takes it. But you could want the other one, or both."""
        name, other = (("on the page", "in attempts.md") if where == "page" else ("in attempts.md", "on the page"))
        both = ("piece of cake", "stats")[::1 if where == "page" else -1]
        for pick, after in (("", "> piece of cake"), (other, "> stats"), ("both", "\n".join(f"> {line}" for line in both))):
            with self.subTest(pick=pick):
                self.both("> stats")
                self.change(where, "> piece of cake")
                self.chosen(command, f"{name:<16}piece of cake", f"{other:<16}stats", f"{'both':<16}{' / '.join(both)}", pick=pick)
                self.both_say(after)
                self.settled()

    def test_replaced_on_the_page(self):
        self.replaced("page", "show today")

    def test_replaced_in_attempts_md(self):
        self.replaced("attempts", "show today")

    def test_replaced_on_the_page_and_then_stats(self):
        self.replaced("page", "stats two sum")

    def test_replaced_in_attempts_md_and_then_stats(self):
        self.replaced("attempts", "stats two sum")

    def test_deleted(self):
        """Then there's no both, because that's the old one again."""
        for where, name, other in (("page", "on the page", "in attempts.md"), ("attempts", "in attempts.md", "on the page")):
            for pick, after in (("", ""), (other, "> stats")):
                with self.subTest(where=where, pick=pick):
                    self.both("> stats")
                    self.change(where, "")
                    self.chosen("show today", f"{name:<16}(nothing)", f"{other:<16}stats", pick=pick)
                    self.both_say(after)
                    self.settled()

    def test_later(self):
        """Esc changes nothing. You hear in nvim that they're different, and the next time it asks again."""
        self.both("> stats")
        self.change("page", "> piece of cake")
        before = self.files()
        for command, file in (("show today", "13th_NOV_2026.md"), ("stats two sum", "attempts.md")):
            self.command(command)
            self.see("^ *Two Sum: which note do you keep")
            self.press("Escape")
            self.cursor_in(file)
            self.see("^Two Sum differs in attempts.md. To choose: show today$")
            self.quit()
            self.assertEqual(self.files(), before)
        self.chosen("show today")
        self.both_say("> piece of cake")

    def test_you_changed_both(self):
        """On your other computer and here, or on GitHub"""
        for pick, after in (("", "> mine"), ("in attempts.md", "> theirs"), ("both", "> mine\n> theirs")):
            with self.subTest(pick=pick):
                self.both("> stats")
                self.change("page", "> mine")
                self.change("attempts", "> theirs")
                self.chosen("show today", f"{'on the page':<16}mine", f"{'in attempts.md':<16}theirs", f"{'both':<16}mine / theirs", pick=pick)
                self.both_say(after)
                self.settled()

    def test_the_first_time_on_this_computer(self):
        """Nobody knows which one is newer, and maybe you never saw one of them."""
        self.both("> stats")
        self.project.path(SEEN).unlink()
        self.change("page", "> mine")
        self.assertIn("To choose: show today", self.says("show today", code=0))
        self.chosen("show today", f"{'on the page':<16}mine", f"{'in attempts.md':<16}stats", f"{'both':<16}mine / stats", pick="in attempts.md")
        self.both_say("> stats")
        self.settled()

    def test_on_an_older_day(self):
        self.both("> stats", TheComplexity.SAID)
        self.project.set_time("2026-12-24 20:00")
        self.change("attempts", "> piece of cake", said="")
        self.assertIn("To choose: show 13 nov", self.says("show 13 nov", code=0))
        self.command("show 13 nov")
        self.see("^ *Two Sum, 13 November: which note do you keep, in both files\\?  Esc: later")
        self.press("Enter")
        self.see("^ *Two Sum, 13 November: which complexity do you keep, in both files\\?  Esc: later")
        self.see(rf"^[ ➤▌]*in attempts\.md  T\.C\. \?")
        self.pick("on the page")
        self.cursor_in("13th_NOV_2026.md")
        self.quit()
        self.both_say("> piece of cake", TheComplexity.SAID)
        self.settled("13 nov")

    def test_about_a_day_that_you_do_not_open(self):
        """It asks right away, and only once. After Esc the next one asks again, until you've chosen."""
        self.attempts(HASHSET, ("09:45", "submit", "Solution", "✓ Accepted"))
        self.both("> stats")
        self.project.set_time("2026-12-24 20:00")
        self.says("track core-java L29", code=0)
        self.project.set_time("2026-12-24 21:00")
        self.says("track", code=0)
        self.change("attempts", "> piece of cake")
        before = self.files()
        self.assertIn("To choose: show 13 nov", self.says("show today", code=0))
        self.project.replace(CHRISTMAS, 'work model: ""', 'work model: "home"')
        for command, file in (("show today", "24th_DEC_2026.md"), ("stats design hashset", "attempts.md")):
            self.command(command)
            self.see("^ *Two Sum, 13 November: which note do you keep, in both files")
            self.press("Escape")
            self.cursor_in(file)
            self.see("^Two Sum differs in attempts.md. To choose: show 13 nov$")
            self.quit()
            self.assertEqual(self.files(), before)
        self.command("show week")
        self.see("^ *Two Sum, 13 November: which note do you keep, in both files")
        self.press("Enter")
        self.see("on 1 day$")  # and then the week
        self.both_say("> piece of cake")
        self.settled("13 nov")

    def test_which_complexity(self):
        for page, attempts, pick, after in (("O(1)", "T.C. O(2)", "on the page", "T.C. O(1)"), ("O(1)", "T.C. O(2)", "in attempts.md", "T.C. O(2)"), (None, "", "in attempts.md", "T.C. ?")):
            with self.subTest(page=page, attempts=attempts, pick=pick):
                self.both("> stats", TheComplexity.SAID)
                self.change("page", said=page)
                self.change("attempts", said=attempts)
                self.chosen("show today", f"{'on the page':<16}T.C. {page or 'O(N), S.C. O(N)'}", f"{'in attempts.md':<16}{attempts or 'T.C. ?'}", pick=pick)
                self.both_say("> stats", after)
                self.settled()

    def test_a_long_note_in_a_narrow_window(self):
        """What doesn't fit in its row is below it."""
        self.columns, self.rows = 60, 24
        self.both("> stats")
        self.change("page", "> The complement of a number is in the map already, or it\n> will find you later on\n>\n> ```java\n> int need = target - n;\n> ```")
        self.command("show today")
        self.see(r"^[ ➤▌]*on the page     The complement of a number is in")
        self.see(r"^[ ➤▌]*in attempts\.md  stats")
        self.see(r"int need = target - n;")
        self.press("Enter")
        self.cursor_in("13th_NOV_2026.md")
        self.quit()
        self.both_say(self.note("page"))
        self.assertIn("\n> int need = target - n;\n", self.project.read(ATTEMPTS))

    def test_more_than_one_question(self):
        self.both("> stats")
        self.attempts(HASHSET, ("09:45", "submit", "MyHashSet", "✓ Accepted"), notes={1: "> buckets"})
        self.says("show today", code=0)
        self.change("page", "> piece of cake")
        self.project.replace(f"{HASHSET}/attempts.md", "> buckets", "> an array")
        self.assertIn("Two Sum and Design HashSet differ in attempts.md. To choose: show today", self.says("show today", code=0))
        self.command("show today")
        self.see("^ *Two Sum: which note do you keep")
        self.press("Enter")
        self.see("^ *Design HashSet: which note do you keep")
        self.press("Escape")
        self.cursor_in("13th_NOV_2026.md")
        self.see("^Design HashSet differs in attempts.md. To choose: show today$")
        self.quit()
        self.both_say("> piece of cake")
        self.assertIn("> buckets\n", self.page())


class InNvim(Both):
    def setUp(self):
        super().setUp()
        self.both("> stats")

    def test_from_the_page(self):
        """While you're still writing it, and also when you come back for it later"""
        self.open()
        self.see("^> stats$")
        for typed, note in (("/^> stats", None), (":s/stats/polished/", "> polished"), ("o> and half a th", "> polished\n> and half a th"), ("Aought", "> polished\n> and half a thought"),
                            (":g/polished/d", "> and half a thought"), ("u", "> polished\n> and half a thought"), (":g/^> /d", ""), ("u", "> polished\n> and half a thought"),
                            ("ccplain words", "> polished\nplain words"), ("kdd", "plain words")):
            self.type(typed, enter=typed[0] in ":/")
            if note is not None:
                self.press("Escape")
                self.save()
                self.assertEqual((self.note("page"), self.note("attempts")), (note, "\n".join(f"> {line.removeprefix('> ')}" for line in note.split("\n")) if note else ""), typed)
        self.quit()
        self.command("show today")
        self.cursor_in("13th_NOV_2026.md")
        self.type(":%s/plain words/> another one/")
        self.type(":wq")  # and away, before you see what happened
        self.back()
        self.both_say("> another one")

    def test_from_attempts_md(self):
        self.command("stats two sum")
        self.cursor_in("attempts.md")
        for typed, note, said in (("/^> stats", None, None), (":s/stats/polished/", "> polished", "T.C. ?"), ("o> and more", "> polished\n> and more", "T.C. ?"),
                                  ("{OT.C. O(N), S.C. O(1)", "> polished\n> and more", "T.C. O(N), S.C. O(1)"), (":g/^> /d", "", "T.C. O(N), S.C. O(1)"),
                                  ("u", "> polished\n> and more", "T.C. O(N), S.C. O(1)")):
            self.type(typed, enter=typed[0] in ":/")
            if note is not None:
                self.press("Escape")
                self.save()
                self.assertEqual((self.note("page"), self.said("page")), (note, said), typed)
        self.quit()
        self.both_say(note, said)

    def test_both_open(self):
        """In two windows. The other one is always up to date, so you can go on in either of them."""
        self.open()
        self.type(f":vsplit {self.project.path(ATTEMPTS)}")
        self.cursor_in("attempts.md")
        for turn, (keys, file) in enumerate((("", "attempts.md"), ("C-w w", "13th_NOV_2026.md"), ("C-w w", "attempts.md"), ("C-w w", "13th_NOV_2026.md"))):
            if keys:
                self.press(*keys.split())
            self.cursor_in(file)
            self.type(f":%s/^> .*/> version {turn % 2}/")  # and back to what it was
            self.save()
            self.both_say(f"> version {turn % 2}")
        self.assertEqual(len(re.findall(r"> version 1", self.terminal.screen())), 2)
        self.quit()

    def test_both_open_and_not_saved(self):
        """You were typing in both. nvim would ask which file it should keep, but you want what you typed in both."""
        for save, screens in ((":w", 1), (":wa", 1), ("C-_", 2)):
            with self.subTest(save=save):
                self.both("> stats")
                self.open()
                self.type(f":vsplit {self.project.path(ATTEMPTS)}")
                self.cursor_in("attempts.md")
                self.type(":%s/^> stats/> stats\\r> from attempts.md/")
                self.press("C-w", "w")
                self.cursor_in("13th_NOV_2026.md")
                self.type(":%s/^> stats/> stats\\r> from the page/")
                if save == "C-_":
                    self.press(save)
                    self.cursor_in("terminal")
                    self.press(save)
                    self.cursor_in("13th_NOV_2026.md")
                else:
                    self.type(save)
                self.type(":echo 'nothing to answer'")
                self.see("^nothing to answer$")
                self.assertEqual(sorted(self.note("page").split("\n")), ["> from attempts.md", "> from the page", "> stats"])
                self.both_say(self.note("page"))
                self.assertEqual(len(re.findall(r"> from the page", self.terminal.screen())), 2)
                self.type(":qa")  # nothing left to save, so without an !
                self.back()

    def test_from_the_terminal_below(self):
        """Ctrl+/ saves what you wrote, so attempts.md has it before you can look. Showing the page again doesn't change that."""
        self.open()
        self.type("/^> stats")
        self.type("A, half a", enter=False)
        self.press("Escape")
        self.press("C-_")
        self.cursor_in("terminal")
        self.terminal.wait(lambda: self.note("attempts") == "> stats, half a", "attempts.md should have it")
        self.type("clear; show today")
        self.cursor_in("13th_NOV_2026.md")
        self.type(":%s/half a/half a sentence/")
        self.save()
        self.both_say("> stats, half a sentence")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("clear; stats two sum")
        self.cursor_in("attempts.md")
        self.type(":%s/, half a sentence//")
        self.press("C-_")  # and the other way around
        self.cursor_in("terminal")
        self.terminal.wait(lambda: self.note("page") == "> stats", "the page should have it")
        self.press("C-_")
        self.quit()

    def test_a_note_that_differs(self, said="^Two Sum differs in attempts.md. To choose: show today$"):
        """You changed it there yourself, in another editor, while the page is open. :w doesn't choose, it says so."""
        self.open()
        self.see(r"^Ctrl\+/: terminal")
        self.change("attempts", "> by hand")
        self.type(":w")
        self.see(said)
        self.assertNotIn("Press ENTER", self.terminal.screen())
        self.assertEqual((self.note("page"), self.note("attempts")), ("> stats", "> by hand"))
        self.type(":%s/^> stats/> by hand/")  # now they're the same, so there's nothing to say
        self.save()
        self.assertNotIn("differs", self.terminal.screen())
        self.both_say("> by hand")
        self.quit()

    def test_a_note_that_differs_in_a_narrow_window(self):
        """What doesn't fit is cut off. Otherwise nvim would wait for Enter, and swallow what you type next."""
        self.columns, self.rows = 60, 20
        self.test_a_note_that_differs(said="^Two Sum differs in attempts.md. To choose: show ?$")

    def test_a_note_that_could_not_be_copied(self):
        """You hear about that. And once it's possible, the next :w knows what you had changed."""
        folder = self.project.path(TWO_SUM)
        self.addCleanup(folder.chmod, 0o700)
        self.open()
        folder.chmod(0o500)
        self.type(":%s/^> stats/> piece of cake/")
        self.type(":w")
        self.see("Permission denied")
        self.assertEqual((self.note("page"), self.note("attempts")), ("> piece of cake", "> stats"))
        folder.chmod(0o700)
        self.press("Escape")
        self.type(":%s/cake/pie/")
        self.save()
        self.both_say("> piece of pie")
        self.quit()

    def test_a_note_that_began_under_a_failed_attempt(self):
        """You finish the sentence after it was accepted. It stays where it began, instead of half here and whole there."""
        failed, accepted = ("09:10", "submit", "Solution", "✗ Wrong Answer"), ("09:29", "submit", "Solution", "✓ Accepted")
        self.project.path(PAGE).unlink()
        self.attempts(TWO_SUM, failed)
        super().open("show today", work_model="home")
        self.type("/^Easy")
        self.type("o> What am I", enter=False)
        self.press("Escape")
        self.save()
        self.assertIn("## 1: Wrong Answer\n\n> What am I\n", self.project.read(ATTEMPTS))
        self.attempts(TWO_SUM, failed, accepted, notes={1: "> What am I"})
        self.type("/^> What")
        self.type("A missing?", enter=False)
        self.press("Escape")
        self.save()
        self.assertEqual(self.note("page"), "> What am I missing?")
        self.assertIn("## 1: Wrong Answer\n\n> What am I missing?\n", self.project.read(ATTEMPTS))
        self.quit()

    def test_closing_the_page_and_opening_it_again(self):
        """In the same nvim, next to your code"""
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.press("C-_")
        self.cursor_in("terminal")
        for was, now in (("stats", "piece of"), ("piece of", "piece of cake")):
            self.type("clear; show today")
            self.cursor_in("13th_NOV_2026.md")
            self.type(f":%s/^> {was}/> {now}/")
            self.save()
            self.both_say(f"> {now}")
            self.type(":q")
            self.cursor_in("terminal")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.quit()

    def test_only_your_own_two_files(self):
        """:w to another file is a copy, and your code has nothing to do with it. Neither starts show."""
        shown = self.project.path("show-ran")
        self.project.replace("tools/bin/show", "def saved(now):\n", f"def saved(now):\n    open({str(shown)!r}, 'a').write('x')\n")
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        for typed in (":w", f":e {self.project.path(PAGE)}", f":w {self.project.path('copy.md')}", f":w! {self.project.path('copy.md')}", ":%s/^> stats/> piece of cake/", ":w"):
            self.type(typed)
            self.type(f":echo 'done with {len(typed)}'")
            self.see(f"^done with {len(typed)}$")
        self.assertEqual(shown.read_text(), "x")
        self.both_say("> piece of cake")
        self.quit()
        self.project.path("copy.md").unlink()


class AfterSubmit(Show):
    online = True

    def test_a_command_that_became_your_note(self):
        """Out of habit you typed stats, while submit asked for a note. You correct that on the page, and attempts.md follows."""
        self.project.path("python/ahead").unlink()
        self.project.path(f"main/{REVERSE}/revise/2026_01_01_Revision.java").unlink()  # one is enough
        self.project.sign_in()
        self.command("submit -r reverse linked list")
        self.see("^A note for this one")
        self.type("stats")
        self.back()
        attempts = self.project.path(f"main/{REVERSE}/attempts.md")
        self.assertEqual(re.findall(r"^>.*", attempts.read_text(), re.M), ["> stats"])
        self.command("show today")
        self.see("where did you work")
        self.press("Escape")
        page = max(self.project.path(LOG).rglob("*.md"), key=lambda path: path.stat().st_mtime)
        self.cursor_in(page.name)
        self.see(r"^### Reverse Linked List / revision of 2026-02-02\n.*\n> stats$")
        self.type("/^> stats")
        self.type("cc> piece of cake, really", enter=False)
        self.press("Escape")
        self.type(":wq")
        self.back()
        for file in (page, attempts):
            self.assertEqual(re.findall(r"^>.*", file.read_text(), re.M), ["> piece of cake, really"], file.name)

    def test_the_note_moves_to_the_new_one(self):
        """The page has one note about a solution. So handing it in again takes it along, with what you make of it."""
        self.project.path("python/ahead").unlink()
        self.project.sign_in()
        attempts, page = self.project.path(ATTEMPTS), self.project.load("clockme.page")
        attempts.unlink(missing_ok=True)
        path = page.path_of(self.project.load("clockme.clock").today())
        self.command("submit two sum")
        self.see("^A note for this one")
        self.type("a map")
        self.back()
        self.says("show today", "\n> a map\n", code=0)
        for edited, by_hand, typed, shown, note in (
                (None, "", "", "a map", "> a map"), (None, "", ", or not", "a map", "> a map, or not"), (path, "> sort it\n> two pointers", "!", "sort it two pointers", "> sort it two pointers!"),
                (attempts, "> three pointers", "", "three pointers", "> three pointers")):
            with self.subTest(edited=edited, typed=typed):
                if edited:  # in another editor, so submit first asks which one you keep
                    edited.write_text(re.sub(r"^> .*", by_hand, edited.read_text(), flags=re.M))
                self.command("submit two sum")
                if edited:
                    self.see("^ *Two Sum: which note do you keep, in both files")
                    self.press("Enter")
                self.see(f"^Your note, Enter keeps it: {shown}$")
                self.type(typed)
                self.back()
                self.assertEqual(re.findall(r"^>.*", path.read_text(), re.M), [note])
                self.assertEqual(re.findall(r"^>.*", attempts.read_text(), re.M), [note])
                before = path.read_text(), attempts.read_text()
                self.assertNotIn("To choose", self.says("show today", code=0))
                self.assertEqual((path.read_text(), attempts.read_text()), before)


class WhenSomethingIsWrong(Both):
    def test_attempts_that_nobody_can_read(self):
        """So nobody knows where the note should go. You hear about that, and the file stays as it is."""
        self.both("> stats")
        self.project.replace(ATTEMPTS, "| submit |", "| sub")
        broken = self.project.read(ATTEMPTS)
        self.assertIn("has a table row I can't read", self.change("page", "> piece of cake", w=True))
        self.assertEqual(self.project.read(ATTEMPTS), broken)
        self.assertIn("> piece of cake\n", self.page())
        self.project.write(ATTEMPTS, broken.replace("| sub ", "| submit | "))

    def test_attempts_that_you_repaired(self):
        """While it was broken, you wrote something on the page. That's still a change of yours once it's readable again."""
        self.both("> stats")
        whole = self.project.read(ATTEMPTS)
        self.project.write(ATTEMPTS, whole.replace("| submit |", "| sub", 1))
        broken = self.project.read(ATTEMPTS)
        self.change("page", "> stats\n> and more", w=True)
        self.project.write(ATTEMPTS, whole)
        self.assertEqual(self.saved(broken, ATTEMPTS), "")
        self.both_say("> stats\n> and more")
        self.settled()

    def test_a_conflict_from_git(self):
        """In one of the two files. Then it says two things at once, so nothing goes to the other one until you've solved it."""
        conflict = "<<<<<<< HEAD\n> mine\n=======\n> theirs\n>>>>>>> 1234567 (log)"
        for where in FILES:
            with self.subTest(where=where):
                self.both("> stats")
                whole = self.project.read(FILES[where])
                self.project.write(FILES[where], whole.replace("> stats", conflict))
                before = self.files()
                for command in ("show today", "stats two sum"):
                    printed, _ = self.project.run(command)
                    self.assertEqual("git left a conflict in" in printed, where == "attempts" or command.startswith("show"), printed)
                    self.assertEqual(self.files(), before)
                self.change(OTHER[where], "> stats\n> new", "T.C. O(1), S.C. O(1)", w=True)  # that stays there for now
                self.assertEqual(self.project.read(FILES[where]), before[where])
                self.change(OTHER[where], "> stats", "", w=True)
                self.project.write(FILES[where], whole.replace("> stats", "> mine"))
                self.assertEqual(self.saved(before[where], FILES[where]), "Two Sum differs in attempts.md. To choose: show today\n")
                self.assertEqual((self.note(where), self.note(OTHER[where])), ("> mine", "> stats"))
                self.change(OTHER[where], "> mine")  # most of the time you solve both
                self.assertNotIn("To choose", self.says("show today", code=0))
                self.settled()

    def test_a_conflict_about_the_complexity(self):
        """You save attempts.md while it's still in there. The page doesn't just take the first one."""
        self.both("> stats", TheComplexity.SAID)
        whole, page = self.project.read(ATTEMPTS), self.page()
        self.project.write(ATTEMPTS, whole.replace(TheComplexity.SAID, f"<<<<<<< HEAD\nT.C. O(1), S.C. O(1)\n=======\n{TheComplexity.SAID}\n>>>>>>> 1234567 (log)"))
        self.assertEqual(self.saved(whole, ATTEMPTS), "git left a conflict in attempts.md of Two Sum. Solve that first\n")
        self.assertEqual(self.page(), page)

    def test_you_can_read_a_page_that_you_may_not_write_down(self):
        self.both("> stats")
        self.change("page", "> stats\n> mine")
        folder = self.project.path(TWO_SUM)
        self.addCleanup(folder.chmod, 0o700)
        folder.chmod(0o500)
        self.says("show today", "Permission denied", "> mine\n", code=0)
        self.says("stats two sum", "Permission denied", "✓ Accepted", code=0)
        folder.chmod(0o700)
        self.says("show today", code=0)
        self.both_say("> stats\n> mine")

    def test_what_it_remembers_is_damaged(self):
        """Then it starts again: with what's the same in both, and asking about the rest"""
        for text in ("", "{", "[]", "null", '{"2026-11-13": 1}', '{"2026-11-13": {"Two Sum": [1]}}', b"\xff"):
            with self.subTest(text=text):
                self.both("> stats", TheComplexity.SAID)
                file = self.project.path(SEEN)
                file.write_bytes(text) if isinstance(text, bytes) else file.write_text(text)
                self.change("page", "> stats\n> mine")
                self.assertNotIn("Traceback", self.says("show today", code=0))
                self.both_say("> stats\n> mine", TheComplexity.SAID)
                self.change("attempts", "")
                self.assertIn("To choose: show today", self.says("show today", code=0))

    def test_another_show_remembers_something_too(self):
        """At the same time. Neither forgets what the other one has just written down."""
        page = self.project.load("clockme.page")
        page.remember(DAY, {"Two Sum": {"page": ["mine"]}})
        self.project.write(SEEN, self.project.read(SEEN).replace("{", '{"2026-11-12": {"Two Sum": {"page": ["theirs"]}}, ', 1))
        page.remember(DAY, {"Two Sum": {"attempts": ["mine"]}})
        self.assertEqual(json.loads(self.project.read(SEEN)), {"2026-11-12": {"Two Sum": {"page": ["theirs"]}}, "2026-11-13": {"Two Sum": {"page": ["mine"], "attempts": ["mine"]}}})

    def test_what_it_remembers_cannot_be_saved(self):
        """Your settings are on a disk that's full, or not yours. You hear about it, and :w does what it can."""
        self.both("> stats")
        self.project.path(SEEN).unlink()
        folder = self.project.path(SEEN).parent
        self.addCleanup(folder.chmod, 0o700)
        folder.chmod(0o500)
        for command in ("show today", "stats two sum"):
            printed = self.says(command, "Permission denied", code=0)
            self.assertNotIn("Traceback", printed)
        self.both_say("> stats")

    def test_the_page_is_gone(self):
        """You deleted it, and show makes it again with what attempts.md knows."""
        self.both("> stats", TheComplexity.SAID)
        self.project.path(PAGE).unlink()
        self.says("stats two sum", code=0)
        self.says("show today", code=0)
        self.both_say("> stats", TheComplexity.SAID)
        self.settled()

    def test_a_long_story(self):
        """You wrote pages about it. That should still be done before you notice."""
        story = [f"> line {number % 700}" for number in range(3000)]
        self.both("\n".join(story))
        for where, line in (("page", "> and this"), ("attempts", "> and that")):
            start = time.monotonic()
            self.change(where, "\n".join([*story[:1000], line, *story[1001:]]), w=True)
            self.assertLess(time.monotonic() - start, 5)
            self.both_say("\n".join([*story[:1000], line, *story[1001:]]))

    def test_two_at_the_same_time(self):
        """You save both within a moment, in two windows. Neither gets lost."""
        self.both("> stats")
        self.attempts(HASHSET, ("09:45", "submit", "MyHashSet", "✓ Accepted"), notes={1: "> buckets"})
        self.says("show today", code=0)
        for turn in range(4):
            before = {file: self.project.read(file) for file in (PAGE, ATTEMPTS, f"{HASHSET}/attempts.md")}
            self.project.write(PAGE, before[PAGE].replace("Notes\n", f"Notes\n\nturn {turn}\n"))
            self.change("attempts", f"> turn {turn}")
            self.project.write(f"{HASHSET}/attempts.md", re.sub("^> .*", f"> bucket {turn}", before[f"{HASHSET}/attempts.md"], flags=re.M))
            running = []
            for file, text in before.items():
                running.append(subprocess.Popen(["tools/bin/show", "--saved"], cwd=self.project.root, env=self.project.env, text=True,
                                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT))
                running[-1].stdin.write(json.dumps({str(self.project.path(file)): text}))
                running[-1].stdin.close()
            self.assertEqual([process.wait(30) for process in running], [0, 0, 0])
            for process in running:
                process.stdout.close()
            self.assertEqual((self.note("attempts"), re.findall("^> .*", self.project.read(f"{HASHSET}/attempts.md"), re.M)), (f"> turn {turn}", [f"> bucket {turn}"]))
            self.assertIn(f"\nturn {turn}\n", self.page())
            self.change("page", f"> turn {turn}")  # whichever of them was last, there's no doubt about what you wrote
            self.project.write(PAGE, re.sub(r"(### Design HashSet\n.*\n)>.*", rf"\1> bucket {turn}", self.page()))
            self.assertNotIn("To choose", self.says("show today", code=0))


class InAnyOrder(Both):
    """You write, change and take out lines and complexities in both files, in nvim and in other editors. You hand something in, and
    choose. After every step both files have exactly what they should, and what's not clear is still as you left it."""

    def test_hundreds_of_steps(self):
        self.steps(1)

    def test_hundreds_of_others(self):
        self.steps(2)

    def test_and_hundreds_more(self):
        self.steps(3)

    def steps(self, number):
        self.both()
        clock, page, notes, judge = map(self.project.load, ("clockme.clock", "clockme.page", "clockme.notes", "leet.judge"))
        loader = SourceFileLoader("show", str(self.project.path("tools/bin/show")))
        show = importlib.util.module_from_spec(importlib.util.spec_from_loader("show", loader))
        loader.exec_module(show)
        attempts, die, count, minutes = page.attempts, dice(number), itertools.count(), itertools.count()
        place = page.find.at(self.project.path(f"{TWO_SUM}/Solution.java"))[0][0].place
        for module, name, instead in ((clock, "today", lambda: DAY), (page, "git", lambda *arguments: subprocess.CompletedProcess(arguments, 128, "", "")), (show.report, "refresh", lambda: None)):
            patched = mock.patch.object(module, name, instead)
            patched.start()
            self.addCleanup(patched.stop)
        chosen, sure = [], False  # what you picked, and whether you'd ever press Esc

        def pick(header, rows, below):
            if not sure and die.random() < 0.3:
                chosen.append("later")
                raise SystemExit(1)
            number = die.randrange(len(rows))
            chosen.append(rows[number][0][:16].strip())
            return [number]

        notes.pick = pick

        def those_of(text):
            return [a for a in attempts.load(place.problem, text)[2] if a.when.startswith(str(DAY))]

        def said(where, text=None):
            """(the lines of your note, the complexity)"""
            text = self.project.read(FILES[where]) if text is None else text
            if where == "page":
                part = text.split("\n")[slice(*page.questions(text.split("\n"))["Two Sum"])]
                return {*filter(None, page.note_in(part))}, page.said_in(part)
            found = [match[0] for a in reversed(those_of(text)) if (match := attempts.COMPLEXITY.search(a.details))]
            return {line for a in those_of(text) for line in attempts.note_of(a) if line}, (found or ["T.C. ?"])[0]

        def edited(where, text):
            """The file after one change of yours"""
            what = die.choice(("add", "add", "change", "take out", "complexity"))
            line = die.choice(("> words {}.", "words {}.", "- item {}.", "> > nested {}.", "> `code` {}.", ">     deep {}.")).format(next(count))
            complexity = die.choice(("", *(f"T.C. O({next(count)}), S.C. O(1)" for _ in range(4))))
            if where == "page":
                lines = text.split("\n")
                begin, end = page.questions(lines)["Two Sum"]
                part, ours = lines[begin:end], page.our_line
                first = page.facts_in(part) + 1
                if what == "complexity":
                    part[first - 1] = re.sub(r" · T\.C\. .*", "", part[first - 1]) + (complexity and f" · {complexity}")
            else:
                one = die.choice(those_of(text))
                if what == "complexity":  # it's under the one that has it already, or else under the last one
                    one = next((a for a in reversed(those_of(text)) if attempts.COMPLEXITY.search(a.details)), those_of(text)[-1])
                part, ours = one.details.split("\n"), attempts.ours
                first = len(part)
                if what == "complexity":
                    part = [LINK, "", *[complexity, ""] * bool(complexity), *(line for line in part if not line.startswith(("[On", "T.C. ")))]
            yours = [i for i in attempts.yours(part, ours)[0] if part[i].strip("> ")]
            if what == "add" or what in ("change", "take out") and not yours:
                part.insert(die.choice([first, *(i + 1 for i in yours)]), line)
            elif what != "complexity":
                spot = die.choice(yours)
                part[spot:spot + 1] = [line] * (what == "change")
            if where == "page":
                return "\n".join([*lines[:begin], *part, *lines[end:]])
            above, below, made = attempts.load(place.problem, text)
            next(a for a in made if a.number == one.number).details = "\n".join(part).strip("\n")
            attempts.save(place.problem, above, below, made)
            return self.project.read(ATTEMPTS)

        def together(now, known, may_ask):
            """What both should say if show sees this, while they said what's `known` the last time: (the notes, the complexities)"""
            (here, painted), (there, written) = now["page"], now["attempts"]
            (was, before), answers = known, iter(chosen)
            if here != there:
                doubt = was & (here ^ there) or (was - here) & (was - there) and here - there and there - here
                answer = next(answers) if doubt and may_ask else "later" if doubt else "both"
                here, there = {"on the page": (here, here), "in attempts.md": (there, there), "both": (here | there, here | there), "later": (here, there)}[answer]
            if painted == "T.C. ?" or painted == before != written != "T.C. ?":
                painted = written  # show paints it on the page
            elif painted != written:
                doubt = written == "T.C. ?" if painted == before else written not in ("T.C. ?", before)
                answer = next(answers) if doubt and may_ask else "later" if doubt else "on the page"
                painted, written = {"on the page": (painted, painted), "in attempts.md": (written, written), "later": (painted, written)}[answer]
            self.assertEqual(list(answers), [], "it asked too much")
            return {"page": (here, painted), "attempts": (there, written)}

        def look(opened, ask=True):
            if opened == DAY:
                page.update(DAY, [])
            with contextlib.redirect_stderr(io.StringIO()):
                return notes.look_around(opened, ask)

        def saved(before):
            errors = io.StringIO()
            with mock.patch("sys.stdin", io.StringIO(json.dumps({str(self.project.path(FILES[each])): text for each, text in before.items()}))), contextlib.redirect_stderr(errors):
                show.saved(0)
            return errors.getvalue()

        done, stale = dict.fromkeys(("write", "nvim", "show", "stats", "submit"), 0), {}
        known = (set(), "T.C. ?")
        for step in range(400):
            if step % 40 == 0:  # another evening, or they would soon be as long as a book
                self.project.path(PAGE).write_text(re.sub(r"(### Two Sum\n.*T\.C\.) .*\n(?:.*\n)*?\n(?=## )", r"\1 ?\n\n", self.page()))
                self.attempts(TWO_SUM, *self.MADE, notes={2: LINK})
                self.project.path(SEEN).unlink(missing_ok=True)
                page.seen.cache_clear()
                look(DAY)
                known, stale = (set(), "T.C. ?"), {}
            action, where = die.choice(("write", "write", "nvim", "nvim", "show", "stats", "submit")), die.choice([*FILES])
            now, files = {each: said(each) for each in FILES}, self.files()
            chosen.clear()
            with self.subTest(step=step, action=action, where=where, known=known, now=now, files=files):
                done[action] += 1
                if action == "write":  # in another editor
                    self.project.write(FILES[where], edited(where, files[where]))
                    stale.setdefault(where, files[where])
                    continue
                if action == "nvim":
                    # Sometimes you opened it a while ago, and what happened to the file since then is lost by your :w. nvim warns you
                    before = {each: stale.pop(each) if each in stale and die.random() < 0.3 else files[each] for each in ([*FILES] if die.random() < 0.3 else [where])}
                    for each, text in before.items():
                        files[each] = edited(each, text)
                        self.project.write(FILES[each], files[each])
                    message, was, mine = saved(before), {each: said(each, text) for each, text in before.items()}, {each: said(each, files[each]) for each in FILES}
                    now = {**mine}
                    if any(mine[each][0] != was[each][0] for each in was):  # you changed the note, and the rest of the other one comes along
                        both = mine["page"][0] | mine["attempts"][0]
                        now = {each: (both.difference(*(was[one][0] - mine[one][0] for one in was)), now[each][1]) for each in FILES}
                    if changed := [mine[each][1] for each in FILES if each in was and mine[each][1] != was[each][1]]:
                        now = {each: (now[each][0], changed[0]) for each in FILES}
                    expected = together(now, known, may_ask=False)
                    self.assertEqual("To choose" in message, expected["page"] != expected["attempts"], message)
                else:
                    if action == "submit":
                        when = f"2026-11-13 {10 + next(minutes) // 60 % 12}:{next(minutes) % 60:02}"
                        number, typed, asked = attempts.add(place.problem, [attempts.Attempt(when, "submit", "Solution", "✓ Accepted")]), die.choice(("", f"typed {next(count)}.")), []
                        judge.ask, sure = (lambda note: asked.append(note) or typed), True
                        with mock.patch.multiple(judge.sys, stdin=mock.Mock(isatty=lambda: True), stdout=mock.Mock(isatty=lambda: True)):
                            judge.ask_for_a_note(place, self.project.path(f"{TWO_SUM}/Solution.java"), number)
                        sure = False
                    else:
                        message = look(die.choice((None, DAY if action == "show" else place.problem)))
                    expected = together(now, known, may_ask=True)
                    if action == "submit" and typed:  # instead of what you've just seen
                        both, complexity = expected["page"]
                        both = {line for line in both if " ".join(line.split()) not in asked[0]} | {typed}
                        expected = dict.fromkeys(FILES, (both, complexity))
                        self.assertIn(typed, attempts.note_of(attempts.load(place.problem)[2][number - 1]))
                    elif action != "submit":
                        self.assertEqual("To choose" in message, "later" in chosen, message)
                    done["asked"] = done.get("asked", 0) + len(chosen)
                self.assertEqual({each: said(each) for each in FILES}, expected)
                number_of = {line: a.number for a in those_of(files["attempts"]) for line in attempts.note_of(a) if line}
                for a in those_of(self.project.read(ATTEMPTS)):
                    for line in attempts.note_of(a):  # it's still under the same attempt
                        self.assertIn(number_of.get(line, a.number), (a.number, a.number - 1) if action == "submit" else (a.number,), line)
                known = tuple(one if one == other else before for one, other, before in zip(expected["page"], expected["attempts"], known))
                if expected["page"] == expected["attempts"]:
                    stale = {}
                    look(DAY, ask=False)  # not all of them paint the page
                    self.assertEqual({each: said(each) for each in FILES}, expected)
                    written = self.files(), self.project.read(SEEN)
                    self.assertEqual([look(DAY, ask=False), *(saved({each: written[0][each]}) for each in FILES), saved(written[0])], [""] * 4)
                    self.assertEqual((self.files(), self.project.read(SEEN)), written)
        self.assertGreater(min(done.values()), 5, done)
