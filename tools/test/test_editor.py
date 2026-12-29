"""nvim as next, solve and revise open it: the statement beside your code, and a terminal below them."""

import os
import pwd
import signal
from pathlib import Path

from harness import TestCase

TWO_SUM = "main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum"
SOLUTION = f"{TWO_SUM}/Solution.java"
TWO_SUM_TEST = "test/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Test.java"
REVERSE = "main/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"


class Layout(TestCase):
    def test_the_statement_is_beside_your_code(self):
        self.command("solve two sum")
        self.see(r"The statement of Two Sum\..*│")
        self.see(r"│.*public class Solution")
        self.see(r"Ctrl\+/: terminal   Ctrl\+6: Test.java")
        self.cursor_in("Solution.java")
        self.assertTrue(self.nvim("getcwd()").endswith("q_04_two_sum"))
        self.type(":qa")
        self.landed_in(TWO_SUM)
        self.command("cd - > /dev/null")
        self.landed_in("/")

    def test_a_new_test_is_only_saved_when_you_write_it(self):
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.press("C-^")
        self.cursor_in("Test.java")
        self.see("│.*Solution solution = new Solution")
        self.type(":wqa")
        self.back()
        self.assertFalse(self.project.path(TWO_SUM_TEST).exists())

        self.command("solve")  # without a name, because you're in its folder
        self.cursor_in("Solution.java")
        self.press("C-^")
        self.cursor_in("Test.java")
        self.type("O// mine", enter=False)
        self.press("Escape")
        self.type(":w")
        self.see("written")
        self.press("C-^")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.back()
        self.assertIn("// mine", self.project.read(TWO_SUM_TEST))

    def test_solve_t_shows_the_test(self):
        self.command("solve -t two sum ii")
        self.see("The statement of Two Sum II.*│.*")
        self.cursor_in("Test.java")
        self.press("C-^")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.landed_in("main/neetcode_250/m_02_two_pointers/q_07_two_sum_ii_input_array_is_sorted")

    def test_solve_r_shows_an_older_revision(self):
        self.command("solve -r reverse linked list")
        self.see("2 revisions, latest first")
        self.press("Down", "Enter")
        self.cursor_in("2026_01_01_Revision.java")
        self.see("The statement of Reverse Linked List.*│")
        self.press("C-^")  # the test that checks revisions, which is a variant's here
        self.cursor_in("Test.java")
        self.type(":qa")
        self.landed_in(f"{REVERSE}/revise")

    def test_your_own_packages_have_no_statement(self):
        self.command("solve MyLinkedList")
        self.cursor_in("MyLinkedList.java")
        self.assertNotIn("│", self.terminal.screen())
        self.type(":qa")
        self.landed_in("main/data_structures/linked_list/singly_linked_list")
        self.command("solve -t MyLinkedList")
        self.see("class MyLinkedList.*│")  # then the class takes the place of the statement
        self.cursor_in("Test.java")
        self.type(":qa")
        self.back()

    def test_a_missing_statement_does_not_keep_your_code_from_you(self):
        self.project.path(f"{TWO_SUM}/problem.md").unlink()
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.assertIn("could not get an answer from LeetCode", self.back())

    def test_an_unknown_name_opens_nothing(self):
        self.command("solve nonsense blah")
        self.assertIn("nothing matches 'nonsense blah'", self.back())
        self.landed_in("/")

    def test_it_works_with_your_own_nvim_settings(self):
        yours = Path(pwd.getpwuid(os.getuid()).pw_dir)
        if not (yours / ".config/nvim").is_dir():
            self.skipTest("there are none")
        for folder in (".config/nvim", ".local/share/nvim/site"):
            if (yours / folder).exists():
                (self.project.home / folder).parent.mkdir(parents=True, exist_ok=True)
                (self.project.home / folder).symlink_to(yours / folder)
        self.command("solve two sum")
        self.see(r"The statement of Two Sum\..*│")
        self.cursor_in("Solution.java")
        self.press("C-t")
        self.see(r" 0:01 *$")  # the stopwatch
        self.press("C-_")
        self.cursor_in("terminal")
        self.assertNotRegex(self.nvim("execute('messages')"), r"E\d+:|Error")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.back()


class TerminalBelow(TestCase):
    """Ctrl+/ goes down to it and back up. tmux calls that key C-_"""

    def setUp(self):
        super().setUp()
        self.command("solve two sum")
        self.cursor_in("Solution.java")

    def down(self):
        self.press("C-_")
        self.cursor_in("terminal")

    def up(self):
        self.press("C-_")
        self.cursor_in("Solution.java")

    def closed(self):
        """You're back in the code, and its bar is gone."""
        self.cursor_in("Solution.java")
        self.gone("^ terminal ")

    def test_ctrl_slash_goes_down_and_up_again(self):
        self.down()
        self.see(r"terminal +Ctrl\+/: back to your code   Ctrl\+D: close")
        self.see("^BELOW 1>$")
        self.type("compile")
        self.see("✓ compiles.*q_04_two_sum")  # no name needed
        self.see(r"The statement of Two Sum\..*│.*")
        self.up()
        self.see("✓ compiles")  # still there to read
        self.see(r"^ terminal +Ctrl\+/: go down to it *$")  # not Ctrl+D, which scrolls your code up here
        self.down()
        self.type("echo $((6 * 7))")
        self.see("^42$")

    def test_going_down_saves_your_code(self):
        self.type("O// typed", enter=False)
        self.down()  # from insert mode
        self.assertIn("// typed", self.project.read(SOLUTION))
        self.up()
        self.type(":%s/return nums/return nmus/")
        self.down()
        self.type("clear; compile")
        self.see("1 error")
        self.up()
        self.see("1 error")  # stays while you fix it
        self.type(":%s/nmus/nums/")
        self.down()
        self.type("clear; compile")
        self.see("✓ compiles")

    def test_pickers_work_in_it_and_wait_for_you(self):
        self.down()
        self.type("compile two pointers")
        self.see("solutions, latest first")
        self.up()
        self.see("solutions, latest first")
        self.down()
        self.press("Escape")
        self.see("^BELOW 2>$")
        self.type("echo $?")
        self.see("^1$")

    def test_ctrl_d_closes_it(self):
        for leave in (lambda: self.press("C-d"), lambda: self.type("exit")):
            self.down()
            self.see("^BELOW 1>$")  # a new one every time
            leave()
            self.closed()

    def test_ctrl_d_closes_it_whatever_it_shows(self):
        for typed, enter, shown in (
            ("compile tw", False, "^BELOW 1> compile tw$"),  # half a command
            ("echo 'one", True, "^> *$"),
            ("compile two pointers", True, "solutions, latest first"),  # a picker
            ("seq 300 | less", True, "^: *$"),
        ):
            for scrolled in (False, True):  # then the keys are nvim's, not the shell's
                self.down()
                self.see("^BELOW 1>$")
                self.type(typed, enter)
                self.see(shown)
                if scrolled:
                    self.press("C-\\", "C-n", "C-u")
                self.press("C-d")
                self.closed()

    def test_ctrl_d_closes_it_before_the_shell_is_ready(self):
        self.project.write("home/.bashrc", "sleep 1\n" + self.project.read("home/.bashrc"))
        self.down()
        self.press("C-d")
        self.closed()
        self.down()
        self.see("^BELOW 1>$")

    def test_ctrl_d_lets_what_still_runs_go_on(self):
        self.down()
        self.type("sleep 300")
        self.terminal.wait(lambda: "sleep 300" in self.project.running().values(), "sleep 300 should be running")
        self.press("C-d")
        self.closed()
        self.see(r"Still running in the terminal\. Ctrl\+/ shows it")
        self.assertIn("sleep 300", self.project.running().values())
        self.down()
        self.press("C-c")
        self.see("^BELOW 2>$")  # the same one
        self.press("C-d")
        self.closed()
        self.down()
        self.see("^BELOW 1>$")

    def test_ctrl_d_and_ctrl_slash_in_one_go(self):
        """Over a slow connection, keys can arrive together."""
        self.down()
        self.type("echo $((6 * 7))")
        self.see("^42$")
        self.press("C-d", "C-_")
        self.see("^BELOW 1>$")
        self.cursor_in("terminal")
        self.press("C-d", "C-_", "C-d")
        self.closed()

    def test_ctrl_d_keeps_your_history(self):
        self.down()
        self.type("echo $((6 * 7))")
        self.see("^42$")
        self.press("C-d")
        self.closed()
        self.down()
        self.see("^BELOW 1>$")
        self.press("Up", "Enter")
        self.see("^42$")

    def test_q_hides_it_and_ctrl_slash_brings_it_back(self):
        self.down()
        self.type("echo $((6 * 7))")
        self.see("^42$")
        self.press("C-\\", "C-n")
        self.type(":q")
        self.closed()
        self.down()
        self.see("^42$")
        self.see("^BELOW 2>$")

    def test_what_a_command_changes_shows_up_in_your_code(self):
        self.down()
        self.type("sed -i 's/public class Solution/public class Solution \\/\\/ changed/' Solution.java")
        self.see("^BELOW 2>$")
        self.up()
        self.see(r"│.*public class Solution // changed")


class Quitting(TestCase):
    def open(self, below=None):
        """Two Sum, with the cursor in the terminal below it, maybe with something running"""
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.press("C-_")
        self.cursor_in("terminal")
        self.see("^BELOW 1>$")
        if below:
            self.type(below)
            self.terminal.wait(lambda: below in self.project.running().values(), f"{below} should be running")

    def normal(self, command):
        """Leave the terminal's typing mode and give nvim a command."""
        self.press("C-\\", "C-n")
        self.type(command)

    def test_an_idle_terminal_is_no_reason_to_stay(self):
        for command in (":qa", ":wqa"):
            self.open()
            self.normal(command)
            self.landed_in(TWO_SUM)

    def test_what_still_runs_is_ended_by_qa_but_not_by_wqa(self):
        self.open("sleep 300")
        self.normal(":wqa")
        self.see("E948: Job still running")
        self.normal(":qa")
        self.back()
        self.assertNotIn("sleep 300", self.project.running().values())

    def close_both_files(self, unsaved=False):
        self.press("C-_")
        self.cursor_in("Solution.java")
        if unsaved:
            self.type("o// not saved", enter=False)
            self.press("Escape")
        self.type(":q")
        self.cursor_in("problem.md")
        self.type(":q")

    def test_closing_both_files_closes_the_terminal_too(self):
        self.open()
        self.close_both_files()
        self.back()

    def test_ctrl_d_when_only_the_terminal_is_left(self):
        self.open("sleep 300")
        self.close_both_files()
        self.gone("The statement of Two Sum")
        self.press("C-d")
        self.see(r"Still running\. :qa stops it")  # Ctrl+D doesn't
        self.press("i")
        self.see("-- TERMINAL --")
        self.press("C-d")
        self.see(r"Still running\. :qa stops it")
        self.press("i", "C-c")
        self.see("^BELOW 2>$")
        self.press("C-d")
        self.landed_in(TWO_SUM)

    def test_unsaved_code_keeps_nvim_open(self):
        for below in (None, "sleep 300"):
            self.open(below)
            self.close_both_files(unsaved=True)
            if below:  # then the terminal is still there
                self.gone("The statement of Two Sum")
                os.kill(next(n for n, command in self.project.running().items() if command == below), signal.SIGTERM)
                self.see("^BELOW 2>$")
                self.press("C-d")
            self.see(r"E\d+: No write since")
            self.see("// not saved")
            self.assertNotIn("// not saved", self.project.read(SOLUTION))
            self.type(":qa!")
            self.back()
            self.assertNotIn("// not saved", self.project.read(SOLUTION))


class CommandsInTheTerminalBelow(TestCase):
    """They open in this nvim, in another tab. Never an nvim within an nvim."""

    def setUp(self):
        super().setUp()
        self.command("solve reverse linked list/iterative")
        self.cursor_in("Solution.java")
        self.press("C-_")
        self.cursor_in("terminal")

    def tab(self, number, of):
        self.terminal.wait(lambda: self.nvim("tabpagenr() .. ' ' .. tabpagenr('$')") == f"{number} {of}",
                           f"wanted to be in tab {number} of {of}")

    def ready_below(self):
        """Back in the terminal, and what you type arrives there"""
        self.cursor_in("terminal")
        self.type("clear; echo $((6 * 7))")
        self.see("^42$")

    def test_run_prints_there_and_debug_gets_the_whole_screen(self):
        self.type("run")
        self.see("^answer: 5")
        self.type("clear; debug")
        self.see("step 1 of")
        self.gone("^ terminal ")
        self.press("n")
        self.see("step 2 of")
        self.press("q")
        self.see(r"The statement of Reverse Linked List\..*│")
        self.ready_below()

    def test_solve_goes_to_the_open_code_or_opens_a_tab(self):
        self.type("solve")
        self.cursor_in("Solution.java")
        self.tab(1, of=1)
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("solve two sum")
        self.see(r"The statement of Two Sum\..*│")
        self.tab(2, of=2)
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("compile")
        self.see("✓ compiles.*q_04_two_sum")  # every tab has its own folder and terminal
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.landed_in(TWO_SUM)

    def test_closing_a_tab_brings_you_back(self):
        self.project.write(f"{REVERSE}/attempts.md", "# Attempts: Reverse Linked List\n")
        for command, file, close in (("stats", "attempts.md", ":q"), ("solve two sum", "Solution.java", ":tabclose")):
            self.type(command)
            self.cursor_in(file)
            self.tab(2, of=2)
            self.type(close)
            self.tab(1, of=1)
            self.ready_below()
        self.type("clear; stats | cat")  # into another program: printed, not opened
        self.see("^# Attempts: Reverse Linked List$")
        self.tab(1, of=1)
