"""debug, the part you see: stepping, editing, endings. What it records: test_recorder.py."""

import os
import re
import signal

from harness import TestCase

REVERSE = "main/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"
REVISION = f"{REVERSE}/revise/2026_02_02_Revision.java"


class Debugger(TestCase):
    def debug(self, program, steps, limit=None, patience=3):
        """Open one of programs/. This many steps, or more to come: '1…'
        patience: seconds without a new step until it stops recording. It's 10 for you."""
        if limit:
            self.project.replace("tools/lib/debug/view.lua", "local limit = 5000", f"local limit = {limit}")
        self.project.replace("tools/lib/debug/Recorder.java", "10_000_000_000L", f"{patience}_000_000_000L")
        self.name = self.project.add_program(program)
        self.code = f"main/{self.name}/Solution.java"
        self.command(f"debug {self.name}")
        self.step(1, of=steps)

    def step(self, number, of):
        self.see(f"step {number} of {of} ")

    def line(self, code):
        """The line that is about to run"""
        self.see(rf"▶[ ●]+{re.escape(code)}")

    def find(self, text):
        self.type(f"/{text}")


class Stepping(Debugger):
    FIRST, LEFT, RIGHT, RETURN = ("if (node == null) return 0;", "int left = sum(node.left);",
                                  "int right = sum(node.right);", "return left + right + node.val;")

    def setUp(self):
        super().setUp()
        self.debug("trees/recursion", steps=50)
        self.line(self.FIRST)

    def test_over_a_call_and_back(self):
        self.press("n")
        self.line(self.LEFT)
        self.press("n")
        self.line(self.RIGHT)
        self.see("^.*│↩ sum returned 6")
        self.press("n")
        self.line(self.RETURN)
        self.see(r"left  = 6\s*\n.*right = 18")
        self.gone("← here")  # it never showed the calls in between
        self.press("p", "p")
        self.line(self.LEFT)
        self.press("p", "p", "p")
        self.step(1, of=50)
        self.line(self.FIRST)

    def test_into_a_call_and_out_of_it(self):
        self.press("s", "s")
        self.step(3, of=50)
        self.see(r"sum\(\(2\)\) +← here")
        self.press("o")
        self.line(self.LEFT)
        self.see("↩ sum returned 6")
        self.gone("← here")
        self.press("S", "S")
        self.see(r"sum\(\(2\)\) +← here")
        self.press("2", "s")  # two at once
        self.line(self.LEFT)

    def test_breakpoints(self):
        self.find("int right")
        self.press("b")
        self.see("● .*int right")
        self.press("c")
        self.line(self.RIGHT)
        self.see(r"sum\(\(1\)\) +← here")
        self.press("c")
        self.see(r"sum\(\(2\)\) +← here")
        self.press("C")
        self.see(r"sum\(\(1\)\) +← here")
        self.press("b")
        self.gone("●")
        self.find("class Solution")
        self.press("b")
        self.see(r"Line \d+ never runs in this test")

    def test_enter_goes_to_where_the_cursor_is(self):
        self.find("return left")
        self.press("Enter")
        self.line(self.RETURN)
        self.see(r"sum\(\(1\)\) +← here")
        self.press("c")
        self.press("Enter")
        self.see(r"Line \d+ doesn't run again after this step")

    def test_to_the_end(self):
        self.press("c")
        self.step("end", of=50)
        self.see("Finished")
        self.see("↩ sum returned 28")
        self.see(r"Output\s*\n.*│  28")
        self.press("n")
        self.see("That's the end. p goes back.")
        self.press("p")
        self.line(self.RETURN)

    def test_intellijs_keys_too(self):
        self.press("F8")
        self.line(self.LEFT)
        self.press("F7")
        self.see(r"sum\(\(2\)\) +← here")
        self.press("S-F8")
        self.see("↩ sum returned 6")
        self.press("Right")
        self.line(self.RIGHT)
        self.press("Left")
        self.line(self.LEFT)
        self.press("F9")
        self.step("end", of=50)

    def test_you_cannot_change_the_code_by_accident(self):
        before = self.project.files()
        self.press("i", "x", "d", "d", "D", "A", "Escape")
        self.press("C-w", "l")
        self.press("n")  # the keys work on the other side too
        self.line(self.LEFT)
        self.press("q")
        self.back()
        self.assertEqual(self.project.files(), before)

    def test_closing_either_side_closes_it(self):
        self.type(":q")
        self.back()
        self.command(f"debug {self.name}")
        self.step(1, of=50)
        self.press("C-w", "l")
        self.type(":q")
        self.back()


class Editing(Debugger):
    def setUp(self):
        super().setUp()
        self.debug("crashes/null_pointer", steps=6)

    def test_from_a_crash_to_code_that_works(self):
        self.press("c")
        self.line("while (node.val < 5) {   ✗ NullPointerException")
        self.see("│✗ NullPointerException: Cannot read field")
        self.press("n")
        self.see("Crashed")
        self.see(r"Errors\s*\n.*Exception in thread")
        self.press("e")
        self.see("editing: save with :w to record it again")
        self.type(":%s/node.val < 5/nod.val < 5/")
        self.type(":w")
        self.see("This doesn't compile. Fix it and save")
        self.see("nod.val < 5.* cannot find symbol.*│")  # beside the line itself
        self.see("editing:")
        self.type(":%s/nod.val < 5/node.next != null/")
        self.type(":w")
        self.step(1, of=4)
        self.gone("cannot find symbol")
        self.press("c")
        self.see("Finished")
        self.see(r"Output\s*\n.*before\s*\n.*never")

    def test_unsaved_code_is_not_lost(self):
        self.press("e")
        self.see("editing:")
        self.type(":%s/node.val < 5/node.val < 6/")
        for side in "hlhllh":
            self.press("C-w", side)
            self.type(":q")
            self.see("Not saved yet. :w saves and records again")
            self.see("node.val < 6.*│")
            self.assertEqual(self.nvim("winnr('$')"), "2")
            self.type(":echo ''")
        self.type(":w")
        self.step(1, of=6)
        self.press("3", "n")
        self.step(4, of=6)
        self.press("e")
        self.type(":%s/node.val < 6/node.val < 7/")
        self.type(":qa!")
        self.back()
        self.assertIn("node.val < 6", self.project.read(self.code))

    def test_edited_in_another_terminal(self):
        self.project.replace(self.code, "node.val < 5", "node.next != null")
        self.type(":checktime")
        self.step(1, of=4)


class Endings(Debugger):
    def test_a_solution_that_is_never_called(self):
        self.name = self.project.add_program("java/never_called")
        self.command(f"debug {self.name}")
        self.see("Your solution never ran: Test.java doesn't call it")
        self.press(*"npsScCob", "Enter", "q")
        self.back()

    def test_an_endless_loop(self):
        self.debug("endless/circle", steps=300, limit=300)
        self.press("c")
        self.see("Stopped after 300 steps. An endless loop")
        self.press("m")
        self.step(301, of=1200)  # more of it, from where you were
        self.see("↺ back to")

    def test_recursion_without_an_end(self):
        self.debug("crashes/no_base_case", steps=102, limit=500)
        self.press("c")
        self.see("Stopped 100 calls deep. Is a base case missing")
        self.press("m")
        self.step(103, of=402)

    def test_when_nothing_happens_any_more(self):
        self.debug("endless/in_the_test", steps="1…", patience=6)
        self.press("n")
        self.see("Still recording, one moment…")
        self.step(1, of=1)
        self.press("n")
        self.see("Stopped: 10 seconds without a new line of your solution")

    def test_a_test_that_goes_wrong(self):
        self.debug("crashes/in_the_test", steps=2)
        self.press("c")
        self.see("Crashed")
        self.see("ArrayIndexOutOfBoundsException")


class NothingKeepsRunning(Debugger):
    """Whichever way you leave while the program goes on forever"""

    def start(self, patience=100):
        self.debug("endless/in_the_test", steps="1…", patience=patience)
        self.assertEqual(len(self.java()), 2)  # the recorder and the program

    def java(self):
        return [number for number, command in self.project.running().items() if command.startswith("java ")
                or "/bin/java " in command]

    def ends(self):
        self.terminal.wait(lambda: not self.java(), "java should have stopped")

    def test_after_q(self):
        self.start()
        self.press("q")
        self.back()
        self.ends()

    def test_after_editing(self):
        self.start()
        self.press("e")
        self.ends()
        self.type(":qa")
        self.back()

    def test_when_nvim_is_killed(self):
        self.start(patience=5)  # the recorder notices when it has something to say, at the latest that it gives up
        for number, command in self.project.running().items():
            if command.startswith("nvim "):
                os.kill(number, signal.SIGKILL)
        self.see("READY 2>")
        self.ends()

    def test_when_the_window_is_closed(self):
        self.start()  # that's how every test ends, and then the harness looks


class SmallWindow(Debugger):
    columns, rows = 60, 15

    def test_it_still_fits(self):
        self.debug("arrays/grid", steps=25)
        self.see("n next p back s into")
        self.press("4", "s")
        self.see(r"\[1\] 1  0")
        self.press("q")
        self.back()


class Commands(TestCase):
    def test_debug_r_walks_through_a_revision(self):
        before = self.project.read(f"{REVERSE}/iterative/Solution.java")
        self.command("debug -r reverse linked list")
        self.see("2 revisions, latest first")
        self.press("Enter")
        self.see("step 1 of 2 ")
        self.see("class _2026_02_02_Revision")
        self.see("▶ +ListNode second = head.next;")
        self.press("e")
        self.type(":%s/return second/return secnod/")
        self.type(":w")
        self.see(r"This doesn't compile")
        self.see("return secnod;.* cannot find symbol.*│")
        self.type(":%s/secnod/second/")
        self.type(":%s/class _2026_02_02_Revision/class Oops/")
        self.type(":w")
        self.see("should be called _2026_02_02_Revision")  # instead of walking through your solution
        self.type(":%s/Oops/_2026_02_02_Revision/")
        self.type(":w")
        self.see("step 1 of 2 ")
        self.press("q")
        self.back()
        self.assertEqual(self.project.read(f"{REVERSE}/iterative/Solution.java"), before)

    def test_debug_without_r_walks_through_your_solution(self):
        self.command("debug reverse linked list")
        self.see(r"step 1 of 1\d ")
        self.see("public class Solution")
        self.see(r"▶ +ListNode last = head;")
        self.see("1 → 2 → 3 → 4 → 5 → null")
        self.press("q")
        self.back()

    def test_what_cannot_be_debugged(self):
        self.says("debug two sum", "no Test.java for Two Sum yet. To write one: solve -t two sum", code=1)
        self.says("debug two sum ii", "this needs a terminal", code=1)
        self.says("debug -r two sum", "no revision of Two Sum yet", code=1)
        self.says("debug nonsense blah", "nothing matches 'nonsense blah'", code=1)
