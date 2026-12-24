"""The lists you choose from. ➤ is the row that Enter opens."""

import re

from harness import TestCase

REVERSE = "main/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"
ATTEMPTS = """# Attempts: Two Sum

| # | When             | What   | Code     | Result     | Cases | Runtime         | Memory            |
|---|------------------|--------|----------|------------|-------|-----------------|-------------------|
| 1 | 2026-12-01 10:00 | submit | Solution | ✓ Accepted | 66/66 | 2 ms, beats 99% | 47 MB, beats 50%  |
"""


class Pickers(TestCase):
    def test_every_command_has_them_and_esc_changes_nothing(self):
        self.project.write("main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/attempts.md", ATTEMPTS)
        before = self.project.files()
        for command, header, shown in (
            ("solve all", r"\d+ to choose from, ✓ = started", "✓ Merge Two Sorted Lists"),
            ("solve trees", "23 to choose from", "Invert Binary Tree"),
            ("solve reverse", "to choose from", "Reverse Integer"),
            ("solve reverse linked list", "2 solutions, latest first", "Reverse Linked List / stack"),
            ("solve -t all", "solutions to test, latest first", "Two Sum II"),
            ("solve -r reverse linked list", "2 revisions, latest first", "revise 2026-02-02"),
            ("compile", r"solutions, latest first +\(Tab marks several\)", "public class"),
            ("compile -t", "tests, latest first", "static void main"),
            ("compile -r", "2 revisions, latest first", "class _2026_02_02_Revision"),
            ("run", r"tests, latest first +\(Tab marks several\)", "static void main"),
            ("run two pointers", "3 tests, latest first", "Valid Palindrome / constant_space"),
            ("run -l hashing", "3 solutions, latest first", "Design HashSet"),
            ("run -r", "2 revisions, latest first", "revise 2026-02-02"),
            ("debug", "tests, latest first", "static void main"),
            ("debug -r", "2 revisions, latest first", "revise 2026-02-02"),
            ("submit", "solutions, latest first", "Merge Two Sorted Lists"),
            ("submit -r reverse linked list", "2 revisions, latest first", "revise 2026-01-01"),
            ("revise", "started, by when you last revised them", "never +Two Sum"),
            ("revise two pointers", "3 started, by when", "Trapping Rain Water"),
            ("next dynamic", "2 modules", "1 d dynamic programming"),
            ("stats all", "latest first. Enter opens one", "all 1 together"),
            ("flyto", "places, latest first", "Merge Two Sorted Lists"),
            ("flyto two", "4 places", r"two pointers +\(module\)"),
        ):
            self.command(command)
            self.see(header)
            self.see(shown)
            self.press("Escape")
            self.back()
            self.assertEqual(self.project.files(), before, command)

    def test_typing_selects_the_best_match(self):
        for command, header, filters in (
            ("solve linked list", "to choose from", ("reverse linked list", "list", "easy")),
            ("solve all", "to choose from", ("two sum", "tree")),
            ("solve -r all", "revisions", ("linked", "01")),
            ("compile all", "solutions", ("two sum", "hash")),
            ("revise all", "last revised", ("two", "list")),
            ("flyto all", "places", ("sum", "hash")),
        ):
            self.command(command)
            self.see(header)
            for text in filters:
                self.press("Down", "Down", "Down", "Down")
                self.type(text, enter=False)
                self.see(rf"^ *> {text}\b")  # typed, and the top row is the chosen one:
                self.see(rf"{header}.*\n *➤")
                self.press("C-u")
            self.press("Escape")
            self.back()

    def test_typing_before_the_list_is_there(self):
        for wait in (0, 0.05, 0.1, 0.15, 0.2, 0.3):
            self.command("solve linked list")
            self.terminal.wait_for(wait)
            self.type("reverse linked list", enter=False)
            self.see(r"> reverse linked list\b")
            self.see(r"to choose from.*\n *➤ .*Reverse Linked List")
            self.press("Escape")
            self.back()

    def test_the_list_starts_at_your_next_question(self):
        for command in ("solve all", "solve linked list"):
            self.command(command)
            self.see("➤ +Linked List Cycle")
            self.press("Escape")
            self.back()

    def test_enter_opens_the_chosen_one(self):
        self.command("solve reverse linked list")
        self.see("2 solutions")
        self.type("iterative")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.landed_in(f"{REVERSE}/iterative")

    def test_tab_marks_several(self):
        self.command("compile all")
        self.see("solutions")
        for text in ("two sum", "valid palindrome"):  # with another filter for each
            self.type(text, enter=False)
            self.see(rf"> {text}")
            self.see(rf"(?i)➤ +{text}")
            self.press("Tab", "C-u")
        self.press("Enter")
        done = self.back()
        self.assertEqual(done.count("✓ compiles"), 2, done)
        self.assertRegex(done, "q_0._two_sum")
        self.assertRegex(done, "q_02_valid_palindrome")

    def test_without_a_terminal_they_are_only_printed(self):
        printed = self.says("solve trees", "solve: 23 to choose from", "Invert Binary Tree", code=1)
        self.assertEqual(len(re.findall("^  ", printed, re.M)), 23)
