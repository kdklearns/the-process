"""The stopwatch: Ctrl+T starts and pauses it, and the time is at the bottom right of your code."""

import os
import re
import signal
import time

from harness import TestCase

ARRAYS = "main/neetcode_250/m_01_arrays_and_hashing"
TWO_SUM = f"{ARRAYS}/q_04_two_sum"
SOLUTION = f"{TWO_SUM}/Solution.java"
REVERSE = "main/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"
TIMES = "home/.config/the-process/stopwatch"
TIME = f"{TIMES}/neetcode_250.m_01_arrays_and_hashing.q_04_two_sum.Solution"
LUA = "tools/lib/stopwatch.lua"
BLANK = "class Solution {\n    public int[] twoSum(int[] nums, int target) {\n        \n    }\n}\n"
START = "Ctrl+T: start the clock"


class Stopwatch(TestCase):
    def open(self, command="solve two sum", time=None):
        if time:
            self.project.write(TIME, time)
        self.command(command)
        self.cursor_in("Solution.java")

    def shows(self, text):
        """Wait until this is at the end of the status line of your code."""
        self.see(rf"(All|Top|Bot|\d\d%) +{re.escape(text)}$")

    def time(self):
        """The one on the screen, in seconds"""
        minutes, seconds = self.see(r"  (\d+):(\d\d)( paused)?$").group(1, 2)
        return int(minutes) * 60 + int(seconds)

    def later(self, seconds=2):
        """Wait until that much more is on the clock, so it has been redrawn a few times."""
        end = self.time() + seconds
        self.terminal.wait(lambda: self.time() >= end, "the time should go on")

    def saved(self, text):
        """Wait until the file with the time says this."""
        file = self.project.path(TIME)
        self.terminal.wait(lambda: file.exists() and re.fullmatch(text + "\n", file.read_text()),
                           f"wanted /{text}/ in the file")

    def quit(self):
        self.type(":qa!")
        self.back()


class TheKey(Stopwatch):
    def test_it_starts_pauses_and_goes_on(self):
        self.project.write(SOLUTION, BLANK)
        self.open()
        self.shows(START)
        self.press("C-t")
        self.shows("0:00")
        self.shows("0:02")
        self.press("C-t")
        self.shows("0:02 paused")
        self.terminal.wait_for(1.5)
        self.shows("0:02 paused")
        self.press("C-t")
        self.shows("0:03")
        self.assertRegex(self.terminal.screen(), r"problem\.md +1,1 +All Solution\.java")  # nothing at the statement
        self.quit()

    def test_it_never_starts_by_itself(self):
        self.project.write(SOLUTION, BLANK)
        self.open()
        self.type("jjo// typed", enter=False)
        self.press("Escape")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("compile")
        self.see("missing return statement")
        self.shows(START)
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.quit()
        self.assertFalse(self.project.path("home/.config").exists())

    def test_code_from_before_needs_no_reminder(self):
        self.open()
        self.see(r"All Solution\.java +\d+,\d+ +All$")
        self.see(r"^Ctrl\+/: terminal   Ctrl\+6: Test.java   Ctrl\+T: stopwatch")
        self.press("C-t")
        self.shows("0:01")
        self.quit()

    def test_your_own_packages_have_one_too(self):
        self.command("solve MyLinkedList")
        self.cursor_in("MyLinkedList.java")
        self.type(":Time 300")
        self.shows("5:00:01")
        self.assertNotIn("\x1b[48", self.terminal.screen(colours=True).split("5:00:01")[0][-30:])  # no limit
        self.quit()

    def test_your_own_status_line_stays(self):
        for line in ('"mine %f"', '"%!v:lua.mine()"'):
            self.project.write("home/.config/nvim/init.lua", f"function mine() return 'mine %f' end\nvim.o.statusline = {line}\n")
            self.open(time="600.0 paused\n")
            self.see(r"^mine problem\.md +mine Solution\.java  10:00 paused$")
            self.quit()

    def test_no_question_no_stopwatch(self):
        self.project.write(f"{TWO_SUM}/attempts.md", "# Attempts: Two Sum\n")
        self.command("stats two sum")
        self.cursor_in("attempts.md")
        self.press("C-t")
        self.see("The stopwatch needs a question. To open one: solve")
        self.type(":Time 10")
        self.see("The stopwatch needs a question. To open one: solve")
        self.quit()

    def test_a_narrow_window(self):
        self.columns = 90
        self.project.write(SOLUTION, BLANK)
        self.open()
        self.see(r"All Solution\.java +5,8 +All$")  # the file's name matters more
        self.press("C-t")
        self.see(r"All Solution\.java +5,8 +All +0:01$")
        self.quit()

    def test_a_very_narrow_one(self):
        self.columns = 50
        self.open()
        self.see(r"^Ctrl\+/: terminal   Ctrl\+6: Test.java")
        self.assertNotIn("Press ENTER", self.terminal.screen())
        self.quit()


class WhatYouAreDoing(Stopwatch):
    """The time changes every second. Nothing else may."""

    def setUp(self):
        super().setUp()
        self.open(time="600.0 paused\n")
        self.shows("10:00 paused")

    def test_typing(self):
        self.type("O// one", enter=False)
        self.press("C-t")  # also while you type
        self.type(" two", enter=False)
        self.later()
        self.type(" three", enter=False)
        self.press("C-t")
        self.shows(f"{self.terminal.screen() and '10:02'} paused")
        self.type(" four", enter=False)
        self.press("Escape")
        self.type(":w")
        self.see("written")
        self.assertIn("// one two three four\n", self.project.read(SOLUTION))
        self.quit()

    def test_a_command_and_a_selection(self):
        self.press("C-t")
        self.type(":echo 'half", enter=False)
        self.later()
        self.see("^:echo 'half$")
        self.type("way'")
        self.see("^halfway")
        self.type("gg0wve", enter=False)
        self.press("C-t")
        self.see(r"10:0\d paused$")
        self.press("C-t")
        self.later()
        self.type("d:w")
        self.see("written")
        self.assertRegex(self.project.read(SOLUTION), r"^package \.kdklearns")
        self.quit()

    def test_the_completion_menu(self):
        self.press("C-t")
        self.type("On", enter=False)  # nums, new or neetcode_250
        self.press("C-n")
        self.terminal.wait(lambda: self.nvim("pumvisible()") == "1", "the menu should open")
        self.later()
        self.assertEqual(self.nvim("pumvisible()"), "1")
        self.press("C-y")
        self.press("Escape")
        self.assertRegex(self.nvim("getline(1)"), "^ne|^nums")
        self.quit()

    def test_a_message_that_waits_for_enter(self):
        self.press("C-t")
        self.type(':echo "one\\ntwo"')
        self.see("^Press ENTER")
        self.terminal.wait_for(2.5)
        self.see("^two$")
        self.press("Enter")
        self.gone("^two$")
        self.later(1)
        self.quit()

    def test_the_terminal_below(self):
        self.press("C-t")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("compile two pointers")
        self.see("solutions, latest first")
        self.type("palin", enter=False)
        self.later()
        self.see("palin")
        self.press("Enter")
        self.see("✓ compiles.*valid_palindrome")
        self.type("clear; cat -v")
        self.press("C-t")  # is for the programs in there
        self.press("Enter")
        self.see(r"^\^T$")
        self.later(1)
        self.press("C-c")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.quit()

    def test_help_has_its_own_ctrl_t(self):
        self.type(":help help.txt")
        self.see(r"help\.txt \[Help\]\S* +\d+,\d+ +Top *$")  # and no time there
        self.type(":only")
        self.type("/|bars|")
        self.type("l", enter=False)
        before = self.nvim("line('.')")
        self.press("C-]")
        self.terminal.wait(lambda: self.nvim("line('.')") != before, "it should follow the link")
        self.press("C-t")
        self.terminal.wait(lambda: self.nvim("line('.')") == before, "it should go back to the link")
        self.saved("600.0 paused")
        self.quit()


class OtherWindows(Stopwatch):
    def setUp(self):
        super().setUp()
        self.open(time="600.0 paused\n")
        self.press("C-t")
        self.shows("10:01")

    def test_other_files_in_the_window(self):
        self.press("C-^")
        self.cursor_in("Test.java")
        self.later()
        self.type(":edit notes.txt")
        self.cursor_in("notes.txt")
        self.later()
        self.type(":edit .")  # the files in the folder
        self.terminal.wait_for(1.5)
        self.type(":edit Solution.java")
        self.cursor_in("Solution.java")
        self.later(1)
        self.quit()

    def test_closing_your_code_pauses_it(self):
        self.type(":split")
        self.type(":q")
        self.later()  # there's still one
        self.press("C-_")
        self.cursor_in("terminal")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.type(":q")
        self.saved(r"60\d\.\d paused")
        self.quit()

    def test_a_second_question(self):
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("solve reverse linked list/stack")
        self.see(r"The statement of Reverse Linked List\..*│")
        self.cursor_in("Solution.java")
        self.assertNotIn("10:0", self.terminal.screen())
        self.press("C-t")  # you can only solve one thing at a time
        self.shows("0:01")
        self.saved(r"60\d\.\d paused")
        self.type(":tabprevious")
        self.see(r"  10:0\d paused$")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.press("C-t")
        self.later(1)
        self.type(":tabnext")
        self.see(r"  0:0\d paused$")
        self.type(":tabprevious")
        self.later(1)
        self.type(":tabclose")
        self.saved(r"6\d\d\.\d paused")
        self.quit()

    def test_ctrl_t_next_to_the_statistics(self):
        self.project.write(f"{TWO_SUM}/attempts.md", "# Attempts: Two Sum\n")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("stats")
        self.cursor_in("attempts.md")
        self.terminal.wait_for(1.5)  # looking something up doesn't stop it
        self.assertRegex(self.project.read(TIME), "running")
        self.press("C-t")
        self.saved(r"60\d\.\d paused")
        self.quit()


class TheNextTime(Stopwatch):
    def test_closing_nvim_pauses_it(self):
        self.open()
        self.press("C-t")
        self.shows("0:02")
        self.type(":qa")
        self.back()
        self.assertRegex(self.project.read(TIME), r"^2\.\d paused\n$")
        self.open()
        self.shows("0:02 paused")
        self.press("C-t")
        self.shows("0:03")
        self.type("i// typed", enter=False)
        self.press("Escape")
        self.type(":wqa")
        self.back()
        self.assertEqual([f.name for f in self.project.path(TIMES).iterdir()], [self.project.path(TIME).name])

    def test_so_does_ctrl_z(self):
        self.open()
        self.press("C-t")
        self.shows("0:01")
        self.press("C-z")
        self.see("Stopped")
        self.saved(r"1\.\d paused")
        self.terminal.wait_for(2)
        self.command("fg")
        self.shows("0:01 paused")
        self.press("C-t")
        self.shows("0:02")
        self.type(":qa")
        self.see("READY")

    def test_closing_the_window(self):
        """Or the connection to the server breaks"""
        self.open()
        self.press("C-t")
        self.shows("0:02")
        self.terminal.tmux("respawn-pane", "-k", "bash")
        self.saved(r"[23]\.\d paused")

    def test_a_crash_costs_half_a_minute_at_most(self):
        self.project.replace(LUA, "SAVE = 30", "SAVE = 2")
        self.open()
        self.press("C-t")
        self.shows("0:03")
        for number, command in self.project.running().items():
            if command.startswith("nvim"):
                os.kill(number, signal.SIGKILL)
        self.see("READY 2>")
        self.assertRegex(self.project.read(TIME), r"^2\.\d running \d+\.\d\n$")
        self.project.write(TIME, f"800.0 running {time.time() - 3600:.1f}\n")  # an hour ago
        self.press("Enter")
        self.type("reset")
        self.type("clear; solve two sum")
        self.shows("13:20 paused")
        self.press("C-t")
        self.shows("13:21")
        self.type(":qa")
        self.see("READY")

    def test_every_solution_has_its_own(self):
        self.project.write(f"{TIMES}/neetcode_250.m_05_linked_list.q_01_reverse_linked_list.stack.Solution", "61.0 paused\n")
        self.open("solve reverse linked list/stack")
        self.shows("1:01 paused")
        self.quit()
        self.open("solve reverse linked list/iterative")
        self.see(r"All Solution\.java +\d+,\d+ +All$")
        self.quit()


class SettingIt(Stopwatch):
    def test_time(self):
        self.project.write(SOLUTION, BLANK)
        self.open()
        for typed, shown in (("10", "10:01"), ("12:30", "12:31"), ("1:02:30", "1:02:31"), ("0:07", "0:08")):
            self.type(f":Time {typed}")
            self.shows(shown)
        for typed in ("", "ten", "-5", "10:60", "1000", "1:2", "10m"):
            self.type(f":Time {typed}")
            self.see(r"^:Time needs minutes, like :Time 10 or :Time 12:30\. To start over: :Time 0")
            self.type(":echo ''")
            self.gone("needs minutes")
        self.type(":Time 0")
        self.shows(START)
        self.saved(r"0\.0 paused")
        self.terminal.wait_for(1.2)
        self.shows(START)
        self.press("C-t")
        self.shows("0:01")
        self.press("C-t")
        self.shows("0:01 paused")
        self.type(":Time 0")
        self.shows(START)
        self.quit()

    def test_red_when_it_takes_too_long(self):
        """15 minutes for Easy, 25 for Medium, 40 for Hard"""
        def red(text):
            self.shows(text)
            before = self.terminal.screen(colours=True).split(text)[0]
            return re.findall(r"\x1b\[([\d;:]*)m", before)[-1].endswith(("41", "48:2::179:38:30", "48;2;179;38;30", "48;5;124", "48;5;1"))
        for question, limit in (("two sum", 15), ("trapping rain water/extra_space", 40)):
            self.open(f"solve {question}")
            self.type(f":Time {limit - 1}:58")
            self.assertFalse(red(f"{limit - 1}:59"))
            self.assertTrue(red(f"{limit}:00"))
            self.press("C-t")
            self.assertTrue(red(f"{limit}:00 paused"))
            self.quit()
        stopwatch = self.project.load("stopwatch")
        self.assertEqual(stopwatch.LIMITS, {"Easy": 15, "Medium": 25, "Hard": 40})


class WhenSomethingIsWrong(Stopwatch):
    def test_a_damaged_file(self):
        for damaged in ("", "nonsense\n", "12.0\n", "12.0 paused", "12.0 running\n", "12.0 stopped\n", "-1.0 paused\n", "12.0 paused 5.0\n"):
            with self.subTest(damaged):
                self.open(time=damaged or "\n")
                self.press("C-t")
                self.see(r"^The time of this solution is damaged\. To start over: :Time 0")
                self.assertEqual(self.project.read(TIME), damaged or "\n")
                self.type(":Time 0")
                self.saved(r"0\.0 paused")
                self.shows(START)
                self.press("C-t")
                self.shows("0:01")
                self.quit()

    def test_damaged_or_deleted_while_it_runs(self):
        self.open(time="600.0 paused\n")
        self.press("C-t")
        self.shows("10:01")
        self.project.write(TIME, "nonsense")
        self.saved(r"60\d\.\d running \d+\.\d")
        self.project.path(TIME).unlink()
        self.saved(r"60\d\.\d running \d+\.\d")
        self.later(1)
        self.quit()

    def test_a_folder_it_can_not_write_to(self):
        self.project.write("home/.config/the-process/stopwatch", "a file")
        self.open()
        self.press("C-t")
        self.see(r"^The stopwatch can't save your time: \w+")
        self.assertNotRegex(self.terminal.screen(), r"\d:\d\d")
        self.quit()

    def test_it_can_no_longer_be_saved(self):
        self.project.replace(LUA, "SAVE = 30", "SAVE = 3")
        self.open()
        self.press("C-t")
        self.shows("0:01")
        folder = self.project.path(TIMES)
        folder.chmod(0o500)
        self.addCleanup(folder.chmod, 0o700)
        self.see(r"^The stopwatch can't save your time: Permission denied")
        self.shows("0:03 paused")
        folder.chmod(0o700)
        self.press("C-t")
        self.later(1)
        self.quit()

    def test_another_nvim_has_it_now(self):
        self.open()
        self.press("C-t")
        self.shows("0:01")
        self.project.write(TIME, f"100.0 running {time.time() - 25:.1f}\n")
        self.shows("1:40 paused")
        self.press("C-t")  # so take it back, with the time since then
        self.later(1)
        self.assertGreaterEqual(self.time(), 126)
        self.quit()


class AfterABreak(Stopwatch):
    """It asks if the time without a key counts, here after 2 seconds instead of 20 minutes."""

    QUESTION = "You haven't typed for 0 minutes"

    def setUp(self):
        super().setUp()
        self.assertIn("AWAY = 20 * 60 ", self.project.read(LUA))
        self.project.replace(LUA, "AWAY = 20 * 60", "AWAY = 2")
        self.open(time="600.0 paused\n")
        self.press("C-t")

    def asked(self):
        """Wait for the question, and until it takes an answer. Returns the time on the clock."""
        self.see(self.QUESTION)
        self.see(r"Does that time count\?   y: yes   n: no")
        self.terminal.wait_for(1.5)
        return self.time()

    def test_it_counts(self):
        time = self.asked()
        self.press("y")
        self.gone(self.QUESTION)
        self.assertGreaterEqual(self.time(), time)
        self.assertGreaterEqual(self.asked(), time + 2)  # and the next break
        self.quit_from_question()

    def test_it_does_not_count(self):
        for key in ("n", "Escape"):
            time = self.asked()
            self.press(key)
            self.gone(self.QUESTION)
            self.assertLess(self.time(), time)
        self.quit_from_question()

    def quit_from_question(self):
        self.asked()
        self.press("n")
        self.gone(self.QUESTION)
        self.quit()

    def test_other_keys_do_nothing(self):
        before = self.project.read(SOLUTION)
        self.see(self.QUESTION)
        self.press("n")  # you were just about to type that
        self.terminal.wait_for(0.5)
        self.assertIn(self.QUESTION, self.terminal.screen())
        self.terminal.wait_for(0.7)
        self.type("ddOxyz:wq", enter=False)  # the y answers it, so what follows is yours again
        self.gone(self.QUESTION)
        self.press("Escape")
        self.assertEqual(self.nvim("getline(1, '$')->join(\"\\n\")") + "\n", before.replace("\t", "    "))
        self.quit()

    def test_while_you_type_and_in_the_terminal_below(self):
        self.type("O// one", enter=False)
        self.asked()
        self.press("n")
        self.gone(self.QUESTION)
        self.type(" two", enter=False)
        self.see("// one two")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("echo one", enter=False)
        self.asked()
        self.press("n")
        self.gone(self.QUESTION)
        self.type(" two")
        self.see("^one two$")
        for _ in range(6):
            self.terminal.wait_for(0.5)
            self.type("x", enter=False)  # that's typing too
        self.assertNotIn(self.QUESTION, self.terminal.screen())
        self.press("C-c")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.quit()

    def test_halfway_a_command_and_before_enter(self):
        self.type(":echo 'half", enter=False)
        self.asked()
        self.press("y")
        self.gone(self.QUESTION)
        self.type("way'")
        self.see("^halfway")
        time = self.time()
        self.type(':echo "one\\ntwo"')
        self.see("^Press ENTER")
        self.terminal.wait_for(6)
        self.see("^two$")  # nvim doesn't show anything else until you press it
        self.press("Enter")
        self.asked()
        self.press("n")
        self.gone(self.QUESTION)
        self.assertLess(self.time(), time + 5)
        self.quit()

    def test_you_always_see_the_question(self):
        """Until you answer it no key does anything else, so otherwise nvim would seem to hang."""
        self.asked()
        self.nvim("execute('tabnew')")  # as when debug ends, which has a tab of its own
        self.see(r"^ +2 .*Solution\.java")
        self.see(self.QUESTION)
        self.nvim("execute('tabclose')")
        self.asked()
        self.press("n")
        self.gone(self.QUESTION)
        self.type("q:", enter=False)  # nvim's list of earlier commands, which allows little else
        self.see("^\\[Command Line\\]")
        self.asked()
        self.press("n")
        self.gone(self.QUESTION)
        self.type(":q")
        self.gone("^\\[Command Line\\]")
        self.quit()

    def test_without_a_question_your_keys_just_work(self):
        self.quit()
        self.project.replace(LUA, "zindex = 200", "zindex = -1")  # so nvim refuses to show it
        self.open()
        self.press("C-t")
        self.later(4)
        self.type("O// typed", enter=False)
        self.press("Escape")
        self.type(":w")
        self.see("written")
        self.assertIn("// typed\n", self.project.read(SOLUTION))
        self.assertNotRegex(self.nvim("execute('messages')"), "Error|E\\d+:")
        self.quit()

    def test_ctrl_c_is_no_answer(self):
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("cat")
        self.asked()
        self.press("C-c")
        self.terminal.wait_for(0.5)
        self.see(self.QUESTION)
        self.press("n")
        self.gone(self.QUESTION)
        self.type("still there")
        self.see("^still there\\nstill there$")
        self.press("C-c")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.quit()

    def test_scrolling_is_no_break(self):
        for _ in range(6):
            self.terminal.wait_for(0.5)
            self.type("\x1b[<65;20;5M", enter=False)  # two fingers on the trackpad
        self.assertNotIn(self.QUESTION, self.terminal.screen())
        self.quit()

    def test_closing_nvim_instead_of_an_answer(self):
        self.asked()
        self.saved(r"60[0-1]\.\d running \d+\.\d")  # as it was at the last key
        self.terminal.tmux("respawn-pane", "-k", "bash")
        self.saved(r"60[0-1]\.\d paused")

    def test_closing_nvim_at_a_message(self):
        self.type(':echo "one\\ntwo"')
        self.see("^Press ENTER")
        self.terminal.wait_for(4)
        self.terminal.tmux("respawn-pane", "-k", "bash")
        self.saved(r"60[0-1]\.\d paused")


class Submitting(Stopwatch):
    online = True

    def setUp(self):
        super().setUp()
        self.project.sign_in()

    def times(self, question=TWO_SUM):
        """The column Your time in its attempts.md, newest first"""
        rows = re.findall(r"^\| \d.*", self.project.read(f"{question}/attempts.md"), re.M)
        return [row.split("|")[7].strip() for row in rows]

    def no_note(self):
        """An accepted submit asks for one. Then the prompt is back."""
        self.see(r"^A note for this one\? Enter skips it:")
        self.press("Enter")
        self.see(r"^BELOW \d+>$")

    def test_accepted_stops_it(self):
        self.open(time="845.2 paused\n")
        self.press("C-t")
        self.shows("14:06")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("run -l")
        self.see(r"attempt 1 after 14m 0\ds, to read them all: stats two sum")
        self.leetcode.answers("Wrong Answer", total_correct=1)
        self.type("clear; submit")
        self.see(r"attempt 2 after 14m \d\ds, to read them all")
        self.later(1)
        self.leetcode.answers("Accepted")
        self.type("clear; submit")
        self.see(r"attempt 3 after 14m \d\ds, to read them all")
        seconds = self.see(r"  ✓ 14:(\d\d)$")[1]
        final = f"14m {seconds}s"
        self.assertEqual(self.times()[0], final)
        self.no_note()
        self.terminal.wait_for(1.2)
        self.see(f"  ✓ 14:{seconds}$")
        self.type("clear; submit")  # once more: that says nothing about how long you took
        self.see(r"attempt 4, to read them all")
        self.no_note()
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.press("C-t")  # but this does: you want it faster
        self.later(1)
        self.press("C-t")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("clear; submit")
        self.see(r"attempt 5 after 14m \d\ds, to read them all")
        self.no_note()
        times = self.times()
        self.assertEqual([times[1], times[2]], ["", final])
        self.assertRegex(" ".join([times[0], *times[3:]]), r"^14m \d\ds 14m \d\ds 14m 0\ds$")
        self.press("C-_")
        self.cursor_in("Solution.java")
        self.quit()

    def test_without_nvim(self):
        self.says("submit two sum", "attempt 1, to read them all", code=0)
        self.assertFalse(self.project.path(TIMES).exists())
        self.project.write(TIME, "3753.2 paused\n")
        self.says("run -l two sum", "attempt 2 after 1h 02m 33s, to read them all", code=0)
        self.assertEqual(self.project.read(TIME), "3753.2 paused\n")
        self.says("submit two sum", "attempt 3 after 1h 02m 33s, to read them all", code=0)
        self.assertEqual(self.project.read(TIME), "3753.2 accepted\n")
        self.says("submit two sum", "attempt 4, to read them all", code=0)
        self.assertEqual(self.times(), ["", "1h 02m 33s", "1h 02m 33s", ""])
        self.open()
        self.shows("✓ 1:02:33")
        self.quit()

    def test_accepted_takes_it_off_the_clock(self):
        """At the moment you handed it in, so waiting for LeetCode isn't your time."""
        question = "neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution"
        book = self.project.write(f"home/.config/the-process/clock/{time.strftime('%Y-%m')}", f"{time.time() - 600:.3f}\tsolve\t{question}\n")
        self.project.write(TIME, f"600.0 running {time.time():.1f}\n")
        self.leetcode.judging = 60  # about 2.5 seconds, because the tests don't wait as long
        asked = time.time()
        self.says("submit two sum", "attempt 1 after 10m 0", code=0)
        took, lines = time.time() - asked, book.read_text().splitlines()
        self.assertGreater(took, 2)
        self.assertEqual([line.split("\t")[1] for line in lines], ["solve", "stop"])
        self.assertLess(float(lines[1].split("\t")[0]) - asked, took - 1.5)
        self.assertRegex(self.times()[0], r"^10m 0\ds$")

    def test_a_new_revision_starts_from_zero(self):
        self.project.write(f"{TIMES}/neetcode_250.m_05_linked_list.q_01_reverse_linked_list.stack.Solution", "61.0 accepted\n")
        self.command("revise reverse linked list")
        self.see("The statement of Reverse Linked List")
        self.shows(START)
        self.press("C-t")
        self.shows("0:01")
        self.quit()
        (name,) = [f.name for f in self.project.path(TIMES).iterdir() if ".revise." in f.name]
        self.assertRegex(name, r"q_01_reverse_linked_list\.revise\.\w*\d{4}_\d\d_\d\d_Revision$")

    def test_a_revision_has_its_own_time(self):
        stopwatch = self.project.load("stopwatch")
        revision = self.project.path(f"{REVERSE}/revise/2026_02_02_Revision.java")
        file = stopwatch.file_of(revision)
        self.project.write(file, "750.0 paused\n")
        self.project.write(stopwatch.file_of(self.project.path(f"{REVERSE}/stack/Solution.java")), "2470.0 paused\n")
        self.says("submit reverse linked list/stack", "after 41m 10s", code=0)
        self.says("submit -r reverse linked list", code=1)  # which one?
        self.says("submit", "after 12m 30s", folder=f"{REVERSE}/revise", code=0)
        self.says("stats all", "| 41m 10s → 12m 30s |", code=0)

    def test_the_time_since_it_was_written(self):
        """While it runs, nvim writes it down every 30 seconds."""
        stopwatch = self.project.load("stopwatch")
        for ago, seconds in ((0, 100), (25, 125), (59, 159), (61, 100), (86400, 100)):
            self.project.write(TIME, f"100.0 running {time.time() - ago:.1f}\n")
            self.assertAlmostEqual(stopwatch.read(self.project.path(SOLUTION)), seconds, delta=0.5)

    def test_a_damaged_one_stops_it_before_not_after(self):
        for command in ("submit two sum", "run -l two sum"):
            self.project.write(TIME, "nonsense\n")
            self.says(command, "the time of this solution is damaged, so nothing was sent.\n  to start over, type :Time 0 in nvim,"
                               f" or delete {self.project.path(TIME)}", code=1)
        self.assertEqual(self.leetcode.submitted + self.leetcode.tried, [])
        self.assertFalse(self.project.path(f"{TWO_SUM}/attempts.md").exists())
