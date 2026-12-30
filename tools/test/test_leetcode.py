"""What goes to LeetCode and comes back: signing in, run -l, submit and stats.

fake_leetcode.py answers in its place. What ends up in attempts.md: test_attempts.py.
"""

import os
import re
from pathlib import Path

from fake_leetcode import STARTERS
from harness import TestCase

TWO_SUM = "main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum"
SOLUTION = f"{TWO_SUM}/Solution.java"
REVERSE = "main/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"
LOGIN = "home/.config/the-process/leetcode_session"
SYNCED = "home/.config/the-process/last_synced"


class SigningIn(TestCase):
    online = True

    def paste(self, command, login, note=False):
        self.command(command)
        self.see("Paste it here")
        self.type(login)
        if note:  # an accepted submit asks for one
            self.see("^A note for this one\\? Enter skips it:")
            self.press("Enter")
        printed = self.back()
        self.assertNotIn(login, printed)
        return printed

    def test_it_asks_when_it_needs_you_and_goes_on(self):
        printed = self.paste("run -l two sum", "a-login")
        for text in ("You're not signed in to LeetCode yet", "Signed in", "✓ Passed  2/2 cases"):
            self.assertIn(text, printed)
        self.assertEqual(self.project.read(LOGIN), "a-login")
        self.assertEqual(oct(self.project.path(LOGIN).stat().st_mode)[-3:], "600")

    def test_it_asks_again_when_the_login_has_expired(self):
        self.project.sign_in("an-old-login")
        printed = self.paste("submit two sum", "a-login", note=True)
        for text in ("Your LeetCode login has expired", "Signed in", "✓ Accepted"):
            self.assertIn(text, printed)
        self.assertEqual(len(self.leetcode.submitted), 1)

    def test_a_login_that_does_not_work_is_not_saved(self):
        self.project.sign_in("an-old-login")
        self.assertIn("LeetCode didn't accept it. Nothing was saved.", self.paste("submit two sum", "another-login"))
        self.assertIn("doesn't look like the cookie's value", self.paste("submit two sum", "not a login!"))
        self.assertNotIn("not a login!", [request.login for request in self.leetcode.requests])
        self.assertEqual(self.project.read(LOGIN), "an-old-login")
        self.assertEqual(self.leetcode.submitted, [])

    def test_a_browser_may_show_it_as_a_list_of_three(self):
        parts = "a" * 30, "b" * 40, "c" * 25
        self.leetcode.logins = {".".join(parts)}
        self.assertIn("✓ Passed", self.paste("run -l two sum", '["%s","%s","%s"]' % parts))
        self.assertEqual(self.project.read(LOGIN), ".".join(parts))

    def test_without_a_terminal_it_cannot_ask(self):
        self.says("submit two sum", "not signed in to LeetCode yet. Run this in a terminal", code=1)
        self.assertEqual(self.leetcode.requests, [])

    def test_the_login_only_goes_where_it_has_to(self):
        self.project.sign_in()
        self.says("flyto -n linked list cycle", code=0)  # anyone may read this one
        self.assertEqual({request.login for request in self.leetcode.requests}, {None})
        self.leetcode.trouble["/graphql"] = 302  # "ask over there"
        self.says("run -l two sum", "could not get an answer from LeetCode", code=1)
        self.assertNotIn("/another-site", [request.path for request in self.leetcode.requests])


class YourNote(TestCase):
    """The one line that an accepted submit asks for. On the page of the day it's the same one: test_show.py."""

    online = True

    def setUp(self):
        super().setUp()
        self.project.sign_in()

    @property
    def notes(self):
        """{number of the attempt: the lines with a > under it} for Two Sum"""
        return self.notes_of(TWO_SUM)

    def notes_of(self, question):
        parts = re.split(r"^## (\d+): .*\n", self.project.read(f"{question}/attempts.md"), flags=re.M)
        found = {int(number): re.findall(r"^>.*", text, re.M) for number, text in zip(parts[1::2], parts[2::2])}
        return {number: lines for number, lines in sorted(found.items()) if lines}

    def submit(self, typed, *keys, had="", what="two sum"):
        """Submit, wait for the question about the note, press these keys, and type the rest"""
        self.command(f"submit {what}")
        self.see(f"^Your note, Enter keeps it: {re.escape(had)}$" if had else r"^A note for this one\? Enter skips it:$")
        if keys:
            self.press(*keys)
        self.type(typed)
        self.assertIn("✓ Accepted", self.back())

    def test_a_note_while_it_is_fresh(self):
        attempts = self.project.path(f"{TWO_SUM}/attempts.md")
        for typed, noted in (("Came up with it myself 🙄", "Came up with it myself 🙄"), ("  a | b   `c`  ", "a | b `c`"), ("", None), ("   ", None)):
            attempts.unlink(missing_ok=True)
            self.command("submit two sum")
            self.see("^A note for this one\\? Enter skips it:")
            recorded = attempts.read_text()  # already there, so closing the window loses nothing
            self.assertIn("✓ Accepted", recorded)
            self.type(typed)
            self.back()
            self.assertEqual(attempts.read_text().replace(f"\n\n> {noted}", ""), recorded)
            self.assertEqual(f"\n\n> {noted}\n" in attempts.read_text(), noted is not None)
        for key in ("C-c", "C-d"):
            self.command("submit two sum; echo code $?")
            self.see("^A note for this one")
            self.type("half a no", enter=False)
            self.press("C-u" if key == "C-d" else "C-l", key)
            self.see("^code 0$")  # it was accepted, whatever you do here
            self.back()
        self.assertNotIn("half", attempts.read_text())

    def test_only_an_accepted_submit_asks_for_a_note(self):
        self.command("run -l two sum")
        self.assertNotIn("A note", self.back())
        self.leetcode.answers("Wrong Answer")
        self.command("submit two sum")
        self.assertNotIn("A note", self.back())
        self.leetcode.answers("Accepted")
        self.assertNotIn("A note", self.says("submit two sum", code=0))  # nobody's there to answer
        for command in ("submit two sum > /dev/null", "echo typed | submit two sum"):
            self.command(f"{command}; echo code $?")
            self.see("^code 0$")
            self.assertNotIn("A note", self.back())
        self.assertEqual(self.notes, {})

    def test_the_question_for_a_note_keeps_nothing_open(self):
        """Like a picker, it only waits for you."""
        for leave in (lambda: self.press("C-d"), lambda: self.press("C-_")):
            self.command("solve two sum")
            self.cursor_in("Solution.java")
            self.press("C-_")
            self.cursor_in("terminal")
            self.type("submit")
            self.see("^A note for this one")
            leave()
            self.cursor_in("Solution.java")
            self.terminal.wait_for(0.3)
            self.assertNotIn("Still running", self.terminal.screen())  # Ctrl+D really closed it
            self.type(":wqa")
            self.landed_in(TWO_SUM)
            self.command("cd - > /dev/null")
            self.back()

    def test_you_can_change_it(self):
        """One note for a solution, however often you hand it in. It stays with the last one."""
        self.submit("Cost me a few hairs")
        self.assertEqual(self.notes, {1: ["> Cost me a few hairs"]})
        self.submit(", never again 🙄", had="Cost me a few hairs")
        self.assertEqual(self.notes, {2: ["> Cost me a few hairs, never again 🙄"]})
        self.submit("", had="Cost me a few hairs, never again 🙄")  # Enter keeps it, and leaves it where it is
        self.assertEqual(self.notes, {2: ["> Cost me a few hairs, never again 🙄"]})
        self.submit("Two pointers.", "C-u", had="Cost me a few hairs, never again 🙄")
        self.assertEqual(self.notes, {4: ["> Two pointers."]})

    def test_nothing_but_your_words_can_change_it(self):
        self.submit("the gist")
        for keys in (["C-c"], ["C-u", "C-d"], ["C-u", "Enter"], ["Space", "Space", "Enter"]):
            self.command("submit two sum")
            self.see("^Your note, Enter keeps it: the gist$")
            self.press(*keys)
            self.back()
            self.assertEqual(self.notes, {1: ["> the gist"]}, keys)
        self.leetcode.answers("Wrong Answer")
        self.command("submit two sum")
        self.assertNotIn("the gist", self.back())
        self.assertEqual(self.notes, {1: ["> the gist"]})

    def test_skipping_it_is_no_answer(self):
        self.submit("")
        self.submit("")
        self.submit("now I know")
        self.assertEqual(self.notes, {3: ["> now I know"]})

    def test_one_that_you_wrote_by_hand(self):
        """With more lines than fit in the question, and spaces that nobody types there. Enter doesn't touch a thing."""
        self.submit("x")
        attempts = self.project.path(f"{TWO_SUM}/attempts.md")
        attempts.write_text(attempts.read_text().replace("> x", ">one  and   \tone\n>\n>   - two\u00a0three\n\nno quote"))
        before = attempts.read_text().partition("## 1:")[2]
        self.submit("", had="one and one - two three")
        self.assertEqual(attempts.read_text().partition("## 1:")[2], before)
        self.submit("!", had="one and one - two three")
        self.assertEqual(self.notes, {3: ["> one and one - two three!"]})
        self.assertIn("\n\nno quote\n", attempts.read_text())  # that's no part of it

    def test_every_solution_has_its_own(self):
        self.project.path(f"{REVERSE}/revise/2026_01_01_Revision.java").unlink()
        for what, note in (("reverse linked list/iterative", "a loop"), ("reverse linked list/stack", "a stack"), ("-r reverse linked list", "from memory")):
            self.submit(note, what=what)
        self.assertEqual(self.notes_of(REVERSE), {1: ["> a loop"], 2: ["> a stack"], 3: ["> from memory"]})
        self.submit("!", what="reverse linked list/iterative", had="a loop")
        self.assertEqual(self.notes_of(REVERSE), {2: ["> a stack"], 3: ["> from memory"], 4: ["> a loop!"]})

    def test_another_day_keeps_its_own(self):
        """That one is on the page of that day. It was handed in on the website, which doesn't say which solution it was."""
        for question, what, old in ((TWO_SUM, "two sum", "from long ago"), (REVERSE, "reverse linked list/stack", "")):
            self.project.write(f"{question}/attempts.md", "# Attempts\n\n| # | When | What | Code | Result | Cases | Your time | Runtime | Memory |\n"
                               "|---|---|---|---|---|---|---|---|---|\n| 1 | 2026-01-02 10:00 | submit | website | ✓ Accepted | 3/3 | | | |\n\n"
                               "## 1: Accepted\n\n> from long ago\n")
            self.submit("", what=what, had=old)
            self.assertEqual(self.notes_of(question), {1: ["> from long ago"]})
            self.submit("and now", *["C-u"] * bool(old), what=what, had=old)
            self.assertEqual(self.notes_of(question), {1: ["> from long ago"], 3: ["> and now"]})
            self.submit("!", what=what, had="and now")  # the latest one
            self.assertEqual(self.notes_of(question), {1: ["> from long ago"], 4: ["> and now!"]})

    def test_what_is_not_yours_to_see(self):
        """What you noted under a failed attempt isn't the gist. And stats can add one that LeetCode's clock puts after this."""
        self.project.write(f"{TWO_SUM}/attempts.md", "# Attempts\n\n| # | When | What | Code | Result | Cases | Your time | Runtime | Memory |\n"
                           "|---|---|---|---|---|---|---|---|---|\n| 3 | 2099-01-02 10:00 | submit | Solution | ✓ Accepted | 3/3 | | | |\n"
                           "| 2 | 2026-01-02 10:00 | submit | Solution | ✗ Wrong Answer | 1/3 | | | |\n"
                           "| 1 | 2026-01-02 09:00 | run | Solution | ✓ Passed | 3/3 | | | |\n\n"
                           "## 3: Accepted\n\n> the future\n\n## 2: Wrong Answer\n\n> forgot duplicates\n\n## 1: Passed\n\n> only a run\n")
        self.submit("the gist")
        self.assertEqual(self.notes, {1: ["> only a run"], 2: ["> forgot duplicates"], 3: ["> the gist"], 4: ["> the future"]})

    def test_what_you_typed_too_early_is_no_note(self):
        """While LeetCode is still judging, you could be typing the next command already."""
        self.submit("the gist")
        self.leetcode.judging = 40  # about 1.5 seconds, because the tests don't wait as long
        self.command("submit two sum")
        self.see("^submitting")
        self.type("git status")
        self.see("^Your note, Enter keeps it: the gist$")
        self.press("Enter")
        self.back()
        self.assertEqual(self.notes, {1: ["> the gist"]})

    def test_what_you_wrote_while_it_waits_stays(self):
        attempts = self.project.path(f"{TWO_SUM}/attempts.md")
        self.command("submit two sum")
        self.see("^A note for this one")
        attempts.write_text(attempts.read_text() + "\n> by hand\n")
        self.type("typed")
        self.back()
        self.assertEqual(self.notes, {1: ["> by hand", "> typed"]})
        self.command("submit two sum")
        self.see("^Your note, Enter keeps it: by hand typed")
        attempts.write_text(attempts.read_text().replace("> typed", "> changed"))
        self.type("!")
        self.back()
        self.assertEqual(self.notes, {1: ["> changed"], 2: ["> by hand typed!"]})  # what you hadn't seen stays where it is

    def test_on_a_mac(self):
        """Python uses libedit there. It can't fill in the old one, so you see that above the question."""
        libedit = next(iter(sorted(Path("/usr").glob("lib*/**/libedit.so.*"))), None)
        if not libedit:
            self.skipTest("libedit isn't installed")
        for typed, question, notes in (("the gist", r"^A note for this one\? Enter skips it:", {1: ["> the gist"]}),
                                       ("", "^Your note: the gist\nEnter keeps it, or type another one:", {1: ["> the gist"]}),
                                       ("another one", "^Your note: the gist\nEnter keeps it, or type another one:", {3: ["> another one"]})):
            self.command(f"LD_PRELOAD={libedit} submit two sum")
            self.see(question)
            self.type(typed)
            self.back()
            self.assertEqual(self.notes, notes)

    def on_the_page(self, text):
        """Today's page, with only this on it. Returns its path."""
        page = self.project.load("clockme.page").path_of(self.project.load("clockme.clock").today())
        for file in (f"{TWO_SUM}/attempts.md", "home/.config/the-process/notes.json"):
            self.project.path(file).unlink(missing_ok=True)
        return self.project.write(str(page.relative_to(self.project.root)), f"## the-process\n\n### Two Sum\n{text}")

    def test_one_that_is_only_on_the_page_yet(self):
        """You wrote it there before you had handed anything in. Now it has an attempt to go under."""
        facts = "Easy · not submitted · no time\n"
        for text, had, typed, after, noted in (
                (f"{facts}> try a map\n\nand more\n", "try a map", "", f"{facts}> try a map\n\nand more\n", ["> try a map", ">", "> and more"]),
                (f"{facts}> try a map\n\nand more\n", "try a map", "!", f"{facts}> try a map!\n\nand more\n", ["> try a map!", ">", "> and more"]),
                (f"{facts}\nno mark\n\n- a list\n\n## Notes\n", "no mark - a list", "!", f"{facts}\n> no mark - a list!\n\n## Notes\n", ["> no mark - a list!"]),
                (f"above\n{facts}below\n", "above below", "!", f"> above below!\n{facts}", ["> above below!"]),
                ("your own heading, because show wasn't here yet\n", "", "the gist", "your own heading, because show wasn't here yet\n", ["> the gist"])):
            with self.subTest(text=text, typed=typed):
                page = self.on_the_page(text)
                self.submit(typed, had=had)
                self.assertEqual(self.notes, {1: noted})
                self.assertEqual(page.read_text(), f"## the-process\n\n### Two Sum\n{after}")

    def test_the_page_changes_while_it_waits(self):
        """You can have the page open above the terminal, and save it."""
        facts = "Easy · not submitted · no time\n"
        page = self.on_the_page(f"{facts}> by hand\n")
        self.command("submit two sum")
        self.see("^Your note, Enter keeps it: by hand$")
        page.write_text(page.read_text().replace("> by hand", "> changed by hand"))
        self.type(", or typed")
        self.back()
        self.assertEqual(page.read_text(), f"## the-process\n\n### Two Sum\n{facts}> changed by hand\n> by hand, or typed\n")  # you wrote both
        self.assertEqual(self.notes, {1: ["> changed by hand", "> by hand, or typed"]})

    def test_it_was_accepted_whatever_is_wrong_here(self):
        """Nothing that show can't read or write turns it into a failure, and your note isn't lost."""
        today = self.project.load("clockme.clock").today()
        page = self.project.load("clockme.page").path_of(today)
        page.parent.mkdir(parents=True)
        self.addCleanup(page.parent.chmod, 0o700)  # also if it fails halfway, or the project can't be deleted
        other = self.project.path(f"{REVERSE}/attempts.md")
        facts = b"## the-process\n\n### Two Sum\nEasy \xc2\xb7 \xe2\x9c\x93 1 try \xc2\xb7 no time \xc2\xb7 T.C. ?\n"
        for what, wrong in (("a time that can't be right", "has a time I can't use"), ("a folder you may not write in", "Permission denied"),
                            ("a page you may not read", ""), ("a page that isn't text", ""), ("a page with a conflict from git", ""),
                            ("another question's attempts.md", "isn't text any more")):
            with self.subTest(what):
                page.unlink(missing_ok=True)
                page.write_bytes(facts)
                self.project.path(f"{TWO_SUM}/attempts.md").unlink(missing_ok=True)
                if what.startswith("a time"):
                    page.write_bytes(facts + b"\n<!-- clock\n10:00:00  09:00:00  solve  x\n-->\n")
                elif what.startswith("a folder"):
                    page.parent.chmod(0o500)
                elif what.endswith("not read"):
                    page.chmod(0)
                elif what.endswith("git"):
                    page.write_bytes(b"<<<<<<< HEAD\n" + facts + b"=======\n" + facts + b">>>>>>> a day\n")
                elif what.startswith("a page"):
                    page.write_bytes(b"\xff\xfe" + facts)
                else:
                    other.write_bytes(f"# Attempts\n\n| 1 | {today} 09:00 | submit | stack | ✓ Accepted | | | | |\n".encode() + b"\n\xff\xfe\n")
                before, was = len(self.leetcode.submitted), page.read_bytes() if os.access(page, os.R_OK) else b""
                self.command("submit two sum; echo code $?")
                self.see("^A note for this one")
                self.type("the gist")
                self.see("^code 0$")
                printed = self.back()
                page.parent.chmod(0o700)
                self.assertIn(wrong, printed)
                self.assertNotIn("Traceback", printed)
                self.assertEqual(self.notes, {1: ["> the gist"]})
                self.assertEqual(len(self.leetcode.submitted), before + 1)
                if "conflict" in what:
                    self.assertEqual(page.read_bytes(), was)


class HandingIn(TestCase):
    online = True

    def setUp(self):
        super().setUp()
        self.project.sign_in()

    def attempts(self, question=TWO_SUM):
        """The rows of its attempts.md, without the times"""
        file = self.project.path(f"{question}/attempts.md")
        rows = re.findall(r"^\| \d.*", file.read_text(), re.M) if file.exists() else []
        return [" | ".join(cell.strip() for cell in row.split("|")[3:9] if cell != "           ") for row in rows]

    def test_run_l_tries_the_example_cases(self):
        self.says("run -l two sum", "✓ Passed  2/2 cases", "attempt 1, to read them all: stats two sum", code=0)
        self.assertEqual(self.attempts(), ["run | Solution | ✓ Passed | 2/2 | "])
        self.assertEqual(self.leetcode.submitted, [])
        code = self.project.read(SOLUTION)
        self.assertEqual(self.leetcode.tried, [code.partition("\n\n")[2]])  # without the package line

    def test_a_wrong_answer_shows_the_case(self):
        self.leetcode.answers("Wrong Answer", code_answer=["[0,1]", "[0,0]"], expected_code_answer=["[0,1]", "[0,1]"],
                              std_output_list=["", "seen: 3"])
        self.says("run -l two sum", """✗ Wrong Answer  1/2 cases
Input:    nums = [3,3]
          target = 6
Expected: [0,1]
Got:      [0,0]
Printed:  seen: 3
""", code=1)
        self.assertEqual(self.attempts(), ["run | Solution | ✗ Wrong Answer | 1/2 | "])

    def test_errors_have_your_own_line_numbers(self):
        """The file has a package line and LeetCode's copy doesn't, so its line 7 is line 9 here."""
        crash = "java.lang.Error: no\n  at line 7, Solution.twoSum\n  at line 52, __DriverSolution__.__helper__"
        shown = "at line 9, Solution.twoSum", "Line 9: seen.put(target, nums.length);"
        self.leetcode.answers("Runtime Error", full_runtime_error=crash, last_testcase="[3,3]\n6")
        self.assertNotIn("__Driver", self.says("run -l two sum", *shown, "target = 6", code=1))
        self.leetcode.answers("Runtime Error", runtimeError=crash, lastTestcase="[3,3]\n6")
        self.assertNotIn("__Driver", self.says("submit two sum", *shown, "target = 6", code=1))
        self.leetcode.answers("Compile Error", full_compile_error="Line 7: error: no")
        self.says("run -l two sum", "✗ Compile Error", "Line 9: error: no", code=1)
        self.leetcode.answers("Compile Error", compileError="Line 7: error: no")
        self.says("submit two sum", "✗ Compile Error", "Line 9: error: no", code=1)

    def test_submit(self):
        self.leetcode.breaks = 1  # the record isn't always there right away
        self.says("submit two sum", "✓ Accepted  66/66 cases", "Runtime: 2 ms, beats 99%", "▲ you",
                  "Memory:  46 MB, beats 20%", code=0)
        self.assertEqual(len(self.leetcode.submitted), 1)
        self.assertEqual(self.attempts(), ["submit | Solution | ✓ Accepted | 66/66 | 2 ms, beats 99%"])
        self.assertIn("[On LeetCode](https://leetcode.com/problems/two-sum/submissions/5000/)",
                      self.project.read(f"{TWO_SUM}/attempts.md"))

    def test_the_complexity_comes_from_your_comment(self):
        code = self.project.read(SOLUTION)
        self.says("submit two sum", code=0)
        self.assertNotIn("T.C.", self.project.read(f"{TWO_SUM}/attempts.md"))
        self.project.write(SOLUTION, code.replace("    public int[] twoSum", "    // T.C. O(N), S.C. O(1)\n    public int[] twoSum"))
        self.leetcode.answers("Wrong Answer")
        self.says("submit two sum", code=1)
        self.assertNotIn("\nT.C.", self.project.read(f"{TWO_SUM}/attempts.md"))
        self.leetcode.answers("Accepted")
        self.says("submit two sum", code=0)
        self.assertIn("/5002/)\n\nT.C. O(N), S.C. O(1)\n", self.project.read(f"{TWO_SUM}/attempts.md"))

    def test_closing_the_terminal_does_not_stop_it(self):
        self.leetcode.judging = float("inf")
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("submit")
        self.terminal.wait(lambda: self.leetcode.submitted, "it should be submitted")
        self.press("C-d")
        self.cursor_in("Solution.java")
        self.gone("^ terminal ")
        self.leetcode.judging = 0
        self.terminal.wait(self.attempts, "the verdict should be in attempts.md")
        self.press("C-_")
        self.see("✓ Accepted  66/66 cases")

    def test_other_verdicts(self):
        self.leetcode.answers("Accepted", runtimePercentile=None)  # nothing to compare it with
        self.says("submit two sum", "✓ Accepted", "Runtime: 2 ms\n", code=0)
        self.leetcode.answers("Time Limit Exceeded", lastTestcase="9" * 600_000)
        self.assertLess(len(self.says("submit two sum", "✗ Time Limit Exceeded  41/66 cases",
                                      "9… (600,000 characters)", code=1)), 1000)
        self.leetcode.answers("Something New")
        self.says("submit two sum", "✗ Status 99", code=1)

    def test_a_variant_or_a_revision(self):
        self.says("submit reverse linked list/stack", "submitting stack/Solution.java", code=0)
        self.says("submit", "submitting iterative/Solution.java", code=0,
                  folder="test/neetcode_250/m_05_linked_list/q_01_reverse_linked_list/iterative")
        self.says("submit", "submitting revise/2026_02_02_Revision.java", folder=f"{REVERSE}/revise", code=0)
        self.assertEqual([row.split(" | ")[1] for row in self.attempts(REVERSE)],
                         ["revise 2026-02-02", "iterative", "stack"])
        self.assertEqual(self.leetcode.submitted[-1], """class Solution {
    public ListNode reverseList(ListNode head) {
        ListNode second = head.next;
        return second;
    }
}
""")

    def test_leetcode_does_not_cooperate(self):
        may_have_arrived = "It may have arrived, so look before submitting again: stats 1"
        for trouble, text in ((429, "LeetCode wants a few seconds between attempts. Nothing was sent"),
                              (403, "probably its bot check. Nothing was sent"),
                              (502, may_have_arrived), ("hang up", may_have_arrived)):
            with self.subTest(trouble):
                self.leetcode.trouble = {"/submit/": trouble, "/interpret_solution/": trouble}
                printed = self.says("submit two sum", text, code=1)
                self.assertEqual("Nothing was sent" in printed, trouble in (429, 403))
                self.assertNotIn("may have arrived", self.says("run -l two sum", code=1))
        self.assertEqual(self.attempts(), [])

    def test_a_verdict_that_does_not_arrive_can_be_fetched_later(self):
        submitted = "it was submitted, but the verdict didn't arrive.\n  get it with: stats 1"
        self.leetcode.trouble["/check/"] = 500
        self.says("submit two sum", submitted, code=1)
        self.leetcode.trouble.clear()
        self.leetcode.judging = float("inf")
        self.says("submit two sum", submitted, code=1)
        self.command("submit two sum")
        self.see("submitting Solution.java on LeetCode…")
        self.terminal.wait(lambda: len(self.leetcode.submitted) == 3, "it should be submitted")
        self.press("C-c")
        self.assertIn("it was submitted, but", self.back())
        self.assertEqual(self.attempts(), [])
        self.leetcode.comparing = 0
        self.says("stats two sum", "Two Sum: 3 submissions from the website", code=0)
        self.assertEqual(self.attempts(), ["submit | website | ✓ Accepted | 66/66 | 2 ms, beats 99%"] * 3)


class Refused(TestCase):
    """What can't work is stopped before anything is sent."""

    online = True

    def setUp(self):
        super().setUp()
        self.project.sign_in()
        self.code = self.project.read(SOLUTION)

    def refused(self, command, *texts, **options):
        self.says(command, *texts, code=1, **options)
        self.assertEqual(self.leetcode.submitted + self.leetcode.tried, [])
        self.assertFalse(self.project.path(f"{TWO_SUM}/attempts.md").exists())

    def test_code_that_leetcode_would_not_take(self):
        your_node = "org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode"
        for name, code, text in (
            ("blank", STARTERS["two-sum"], "still blank. Nothing was sent"),
            ("a typo", self.code.replace("seen.put", "sene.put"), "Solution.java:9: error: cannot find symbol"),
            ("newer than Java 21", self.code.replace("return", 'IO.println("Java 25"); return'), "cannot find symbol"),
            ("another class", self.code.replace("class Solution", "class Other"), "expects a class called Solution"),
            ("another method", self.code.replace("twoSum", "sumTwo"), "calls a method named twoSum"),
            ("your own class", self.code.replace("java.util.Map;", f"java.util.Map;\nimport {your_node[:-8]}Utils;"),
             "uses your own Utils class, which LeetCode doesn't have"),
            ("your own class in full", self.code.replace("return", f"{your_node} node = null; return"),
             "this doesn't compile, so nothing was sent"),
        ):
            with self.subTest(name):
                self.project.write(SOLUTION, code)
                self.refused("submit two sum", text)
                self.refused("run -l two sum", text, folder="src/main/java")  # where Java would find your classes

    def test_what_leetcode_gives_you_is_fine(self):
        self.project.write(SOLUTION, self.code.replace("import java.util.HashMap;\nimport java.util.Map;\n", ""))
        self.says("submit two sum", "✓ Accepted", code=0)  # it imports java.util by itself
        self.says("submit merge two sorted lists", "✓ Accepted", code=0)  # and has a ListNode
        self.assertNotIn("kdklearns", self.leetcode.submitted[-1])

    def test_questions_that_cannot_be_submitted(self):
        self.refused("submit MyLinkedList", "isn't in the NeetCode 250, so there is nothing to judge it with")
        self.refused("submit lru cache", "you haven't started LRU Cache yet. To start it: solve lru cache")
        self.refused("submit two pointers", "5 solutions, latest first")  # which one?
        self.refused("submit -r two sum", "no revision of Two Sum yet")
        self.refused("submit two smu", "did you mean: two sum")

    def test_a_damaged_attempts_md_stops_it_before_not_after(self):
        self.says("run -l two sum", code=0)
        file = f"{TWO_SUM}/attempts.md"
        self.project.replace(file, "| run ", "| run | what ")
        damaged = self.project.read(file)
        self.says("submit two sum", "has a table row I can't read, so I left the file alone", code=1)
        self.assertEqual(self.leetcode.submitted, [])
        self.assertEqual(self.project.read(file), damaged)


class Stats(TestCase):
    """stats also records what you submitted on the website."""

    online = True

    def submissions(self, question):
        """The LeetCode numbers in its attempts.md, newest first"""
        file = self.project.path(f"{question}/attempts.md")
        return [int(n) for n in re.findall(r"/submissions/(\d+)/", file.read_text())] if file.exists() else []

    def test_not_signed_in_asks_nobody(self):
        self.says("stats two sum", "no attempts at Two Sum yet. To make one: run -l two sum, or submit two sum", code=1)
        self.says("stats all", "no attempts at any of these", code=1)
        self.assertEqual(self.leetcode.requests, [])

    def test_everything_new_since_the_last_time(self):
        self.project.sign_in()
        for i in range(45):
            self.leetcode.submission("two-sum" if i % 3 else "reverse-linked-list", code=f"class Solution {{ int a{i}; }}")
        self.leetcode.submission("not-in-the-250")
        self.leetcode.submission("lru-cache")  # not started, so there's no folder for it
        self.says("stats all", "1/2  Two Sum: 30 submissions from the website",
                  "2/2  Reverse Linked List: 15 submissions from the website", "- 45 submissions, 45 accepted (100%)", code=0)
        self.assertEqual(len(set(self.submissions(TWO_SUM))), 30)
        self.assertEqual(len(set(self.submissions(REVERSE))), 15)

        self.leetcode.requests.clear()
        before = self.project.files()
        self.says("stats all", code=0)
        self.assertEqual(len(self.leetcode.requests), 1)  # quick when there's nothing new
        self.assertEqual(self.project.files(), before)

        new = self.leetcode.submission("two-sum")
        self.says("stats reverse linked list", code=0)  # only that one, so the other still counts as new
        self.assertNotIn(new, self.submissions(TWO_SUM))
        self.says("stats all", "Two Sum: 1 submission from the website", code=0)
        self.assertEqual(self.submissions(TWO_SUM)[0], new)

    def test_nothing_is_recorded_twice(self):
        self.project.sign_in()
        self.says("submit two sum", code=0)
        self.says("stats two sum", code=0)
        self.says("stats all", code=0)
        self.assertEqual(self.submissions(TWO_SUM), [5000])

    def test_too_many_questions_at_once(self):
        """LeetCode silently leaves out submissions when it's asked for many."""
        self.project.sign_in()
        numbers = [self.leetcode.submission("two-sum") for _ in range(3)]
        self.leetcode.breaks = 2
        printed = self.says("stats two sum", code=0)
        self.assertEqual(printed.count("LeetCode wants a break, trying again in 15 seconds…"), 2)
        self.assertEqual(self.submissions(TWO_SUM), numbers[::-1])

        numbers.append(self.leetcode.submission("two-sum"))
        self.leetcode.breaks = 100
        self.says("stats all", "LeetCode didn't show all submissions for Two Sum", "showing what is recorded here",
                  "- 3 submissions", code=0)
        self.assertFalse(self.project.path(SYNCED).exists())  # so the next time it starts over
        self.leetcode.breaks = 0
        self.says("stats all", "- 4 submissions", code=0)
        self.assertEqual(self.submissions(TWO_SUM), numbers[::-1])

    def test_what_is_recorded_shows_without_leetcode_too(self):
        self.project.sign_in()
        self.says("submit two sum", code=0)
        self.leetcode.logins.clear()
        self.says("stats two sum", "your login has probably expired", "showing what is recorded here", "✓ Accepted", code=0)
        self.leetcode.trouble["/"] = "hang up"
        self.says("stats two sum", "could not get an answer from LeetCode", "✓ Accepted", code=0)

    def test_the_bursts_keep_their_brackets(self):
        """nvim would hide them, because in Markdown that could be a link. Then the table wouldn't line up either."""
        self.project.write(f"{TWO_SUM}/attempts.md", """# Attempts: Two Sum

| # | When             | What   | Code     | Result     | Cases | Your time               | Runtime | Memory |
|---|------------------|--------|----------|------------|-------|-------------------------|---------|--------|
| 1 | 2026-12-01 10:00 | submit | Solution | ✓ Accepted | 66/66 | 45m 21s [15m, 20m, 10m] | 2 ms    | 47 MB  |

## 1: Accepted

[On LeetCode](https://leetcode.com/problems/two-sum/submissions/1/)
""")
        self.command("stats two sum")
        self.see(r"^\| 1 .* \| 45m 21s \[15m, 20m, 10m\] \| 2 ms    \| 47 MB  \|$")
        self.see("^On LeetCode$")
        self.type(":qa")
        self.back()

    def test_the_picker_of_a_module(self):
        self.project.sign_in()
        self.leetcode.submission("two-sum", "Wrong Answer")
        self.leetcode.submission("reverse-linked-list")
        self.command("stats all")
        self.see("latest first. Enter opens one")
        self.see("➤ all 2 together")
        self.see("^.*# Statistics")  # beside it, before you choose
        self.press("Enter")
        self.assertIn("- 2 questions submitted, 1 accepted, 1 of them on the first try", self.back())
        self.command("stats all")
        self.see("➤ all 2 together")
        self.press("Down")
        self.see("# Attempts: (Two Sum|Reverse Linked List)")
        self.press("Enter")
        self.cursor_in("attempts.md")
        self.type(":q")
        self.back()

    def test_what_has_no_attempts(self):
        self.project.sign_in()
        self.says("stats lru cache", "you haven't started LRU Cache yet. To start it: solve lru cache", code=1)
        self.says("stats MyLinkedList", "isn't in the NeetCode 250, so LeetCode never judged it", code=1)
        self.says("stats binary search", "no attempts at any of these 14 questions yet", code=1)
