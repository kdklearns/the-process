"""shell.bash and shell.zsh: the commands are there, Tab completes names, and flyto takes you places."""

import shutil
import unittest

from harness import TestCase

MAIN, TEST = "main/neetcode_250", "test/neetcode_250"
TWO_SUM = "m_01_arrays_and_hashing/q_04_two_sum"
TWO_SUM_II = "m_02_two_pointers/q_07_two_sum_ii_input_array_is_sorted"
REVERSE = "m_05_linked_list/q_01_reverse_linked_list"
COMMANDS = ("next", "solve", "revise", "compile", "run", "debug", "submit", "stats", "flyto", "download", "track", "show")


class Shell(TestCase):
    def test_all_commands_are_there_with_help(self):
        self.command(f"type -t {' '.join(COMMANDS)} | paste -sd ' '")
        self.see("^function function function file file file file file function file file file$")
        self.back()
        self.command('source ~/.bashrc; tr : "\\n" <<< "$PATH" | grep -c tools/bin')
        self.assertEqual(self.back().strip(), "1")  # loading it twice adds nothing
        manual = self.project.read("tools/README.md")
        for command in COMMANDS:
            with self.subTest(command):
                self.assertTrue(self.says(f"{command} -h", code=0).startswith(f"{command} - "))
                self.says(f"{command} -x two sum", f"{command}: there is no -x (try {command} -h)", code=1)
                self.assertIn(f"| `{command}` |", manual)

    def complete(self, typed, completed, tabs=1):
        with self.subTest(typed):
            self.press("C-u", "C-l")
            self.see(r"\A.*READY \d+>$")
            self.type(typed, enter=False)
            self.press(*["Tab"] * tabs)
            self.see(completed)

    def test_tab_completes_names(self):
        complete = self.complete
        complete("solve trap", "solve trapping rain water$")
        complete("solve Trapp", "solve trapping rain water$")
        complete("solve reorder-", "solve reorder-list$")
        complete("compile two_su", "compile two_sum$")
        complete("run two_sum_", "run two_sum_ii_input_array_is_sorted$")
        complete("solve -t two sum i", "solve -t two sum ii input array is sorted$")
        complete("run -r rev", "run -r reverse linked list$")
        complete("run -l trap", "run -l trapping rain water$")
        complete("solve reverse linked list/", "list/iterative +list/stack", tabs=2)
        complete("compile MyLinkedL", "compile MyLinkedList$")
        complete("flyto two p", "flyto two pointers$")
        complete("next tr", "trees +tries", tabs=2)
        complete("solve lru", "solve lru cache$")
        complete("run lru", "run lru$")  # run only offers questions with a test
        complete("run -c lru", "run -c lru$")  # and with -c those you've started
        complete("run -c trap", "run -c trapping rain water$")
        self.press("C-u")
        self.command(f"cd {self.project.path(MAIN)}/{TWO_SUM}")
        self.back()
        complete("compile Sol", "compile Solution.java$")


class FlyTo(TestCase):
    """(the folder you're in, what you type, where you end up or what it says)"""

    def fly(self, *flights):
        for start, words, end in flights:
            with self.subTest(f"flyto {words}, from {start}"):
                printed, _ = self.project.run(f"source {self.project.root}/tools/shell.bash; flyto {words}; echo; pwd", start)
                *said, folder = printed.rstrip("\n").split("\n")
                if end.startswith(("main/", "test/")):
                    self.assertEqual(folder, str(self.project.path(end)), "\n".join(said))
                else:
                    self.assertIn(end, "\n".join(said))
                    self.assertEqual(folder, str(self.project.path(start)))

    def test_from_anywhere(self):
        self.fly(
            ("/", "two sum", f"{MAIN}/{TWO_SUM}"),
            ("/", "42", f"{MAIN}/m_02_two_pointers/q_13_trapping_rain_water"),
            ("/", "https://leetcode.com/problems/two-sum/", f"{MAIN}/{TWO_SUM}"),
            ("/", "reverse linked list", f"{MAIN}/{REVERSE}"),
            ("/", "reverse linked list/stack", f"{MAIN}/{REVERSE}/stack"),
            ("/", "MyHashSet", f"{MAIN}/m_01_arrays_and_hashing/q_09_design_hashset"),
            ("/", "MyLinkedList", "main/data_structures/linked_list/singly_linked_list"),
            ("/", "two pointers", f"{MAIN}/m_02_two_pointers"),
            ("/", "m_02_two_pointers", f"{MAIN}/m_02_two_pointers"),
            ("/", "-t two sum ii", f"{TEST}/{TWO_SUM_II}"),
            ("/", "-t two pointers", f"{TEST}/m_02_two_pointers"),
            ("/", "-r reverse linked list", f"{MAIN}/{REVERSE}/revise"),
            ("/", "", "places, latest first"),
            ("/", "all", "places, latest first"),
            ("/", "sum", "2 places"),
            (f"{MAIN}/{TWO_SUM}", "two pointers", f"{MAIN}/m_02_two_pointers"),
        )

    def test_between_a_question_its_tests_and_its_revisions(self):
        self.fly(
            (f"{MAIN}/{TWO_SUM_II}", "-t", f"{TEST}/{TWO_SUM_II}"),
            (f"{TEST}/{TWO_SUM_II}", "", f"{MAIN}/{TWO_SUM_II}"),
            (f"{MAIN}/{REVERSE}", "-r", f"{MAIN}/{REVERSE}/revise"),
            (f"{MAIN}/{REVERSE}/revise", "", f"{MAIN}/{REVERSE}"),
            (f"{MAIN}/{REVERSE}/revise", "-t", f"{TEST}/{REVERSE}"),
            (f"{TEST}/{REVERSE}/iterative", "", f"{MAIN}/{REVERSE}/iterative"),
            (f"{MAIN}/m_02_two_pointers", "-t", f"{TEST}/m_02_two_pointers"),
            (f"{TEST}/m_02_two_pointers", "", f"{MAIN}/m_02_two_pointers"),
            (f"{MAIN}/{TWO_SUM}", "", "places, latest first"),  # you're there already, so choose
        )

    def test_it_says_what_is_missing_and_creates_nothing(self):
        before = self.project.files()
        self.fly(
            ("/", "-t two sum", "Two Sum has no tests yet. To start one and go there: flyto -t -n two sum"),
            (f"{MAIN}/{TWO_SUM}", "-t", "has no tests yet"),
            ("/", "-r two sum", "Two Sum has no revisions yet. To start one: revise two sum"),
            ("/", "lru cache", "you haven't started LRU Cache yet. To start it and go there: flyto -n lru cache"),
            ("/", "binary search", "there's nothing in binary search yet. To start its first question: next binary search"),
            ("/", "trappin watr", "did you mean: trapping rain water?"),
            ("/", "-n zzzz qqq", "nothing matches 'zzzz qqq'"),
            ("/", "-n trees", "-n starts a question, not a module. Try: next trees"),
            ("/", "-n -r two sum", "-r goes alone. To start a revision: revise two sum"),
        )
        self.assertEqual(self.project.files(), before)

    def test_without_shell_bash_it_prints_the_folder(self):
        self.assertEqual(self.says("flyto two sum", code=0).strip(), str(self.project.path(f"{MAIN}/{TWO_SUM}")))


@unittest.skipUnless(shutil.which("zsh"), "zsh isn't installed")
class Zsh(Shell):
    """The same with shell.zsh, for a Mac"""

    shell = "zsh"
    columns = 200  # all the commands have to fit on one line
    online = True

    def test_all_commands_are_there_with_help(self):
        self.command(f"whence -w {' '.join(COMMANDS)} | tr '\\n' ' '")
        self.see("^next: function solve: function revise: function compile: command run: command debug: command "
                 "submit: command stats: command flyto: function download: command track: command show: command")
        self.back()
        self.command('source ~/.zshrc; print -l $path | grep -c tools/bin')
        self.assertEqual(self.back().strip(), "1")  # loading it twice adds nothing

    def test_tab_completes_names(self):
        complete = self.complete
        complete("solve trap", "solve trapping rain water$")
        complete("solve Trapp", "solve trapping rain water$")
        complete("solve reorder-", "solve reorder-list$")
        complete("compile two_su", "compile two_sum$")
        complete("run two_sum_", "run two_sum_ii_input_array_is_sorted$")
        complete("solve -t two sum i", "solve -t two sum ii input array is sorted$")
        complete("run -r rev", "run -r reverse linked list$")
        complete("run -l trap", "run -l trapping rain water$")
        complete("run -c trap", "run -c trapping rain water$")
        complete("solve reverse linked list/", "list/iterative +list/stack", tabs=2)
        complete("compile MyLinkedL", "compile MyLinkedList$")
        complete("flyto two p", "flyto two pointers$")
        complete("next tr", "trees +tries", tabs=2)
        complete("solve lru", "solve lru cache$")
        complete("run lru", "run lru$")  # run only offers questions with a test
        self.press("C-u")
        self.command(f"cd {self.project.path(MAIN)}/{TWO_SUM}")
        self.back()
        complete("compile Sol", "compile Solution.java$")

    def test_landing_in_folders(self):
        self.command("flyto two sum")
        self.landed_in(f"{MAIN}/{TWO_SUM}")
        self.command("cd -; pwd")
        self.assertRegex(self.back(), r"/$")
        self.command("next")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.landed_in(f"{MAIN}/m_05_linked_list/q_03_linked_list_cycle")
        self.command("revise two sum")
        self.see("The statement of Two Sum")
        self.type(":qa")
        self.landed_in(f"{MAIN}/{TWO_SUM}/revise")

    def test_the_exit_code_and_a_name_that_is_wrong(self):
        self.command("flyto two smu; print exit $?")
        self.see("did you mean: two sum")
        self.see("^exit 1$")
        self.landed_in("/")
        self.command("flyto two sum; print exit $?")
        self.see("^exit 0$")

    def test_the_terminal_below_your_code_is_zsh_too(self):
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("print $ZSH_NAME ${PWD:t}; run -c")
        self.see("^zsh q_04_two_sum")
        self.see("✗ Wrong Answer  0/")
        self.type("solve reverse linked list/stack")
        self.see("The statement of Reverse Linked List")
        self.cursor_in("Solution.java")
        self.type(":qa!")
        self.back()

    def test_a_mac_shares_the_position_of_an_open_file(self):
        """There, writing to /dev/fd/9 is the same as writing to 9."""
        self.project.write("tools/bin/flyto", "#!/bin/bash\nprintf %s \"$1\" >&\"${DSA_LAND##*/}\"\n")
        self.command("flyto /usr/share")
        self.landed_in("/usr/share")

    def test_with_settings_of_your_own(self):
        settings = "setopt ksh_arrays sh_word_split no_clobber null_glob no_unset auto_pushd cd_silent no_short_loops\n" \
                   "alias rm='rm -i' mktemp='print no' cd='print no'\nautoload -Uz compinit && compinit -i\n"
        self.project.write("home/.zshrc", settings + self.project.read("home/.zshrc"))
        self.command("flyto two sum")
        self.landed_in(f"{MAIN}/{TWO_SUM}")
        self.complete("solve -t two sum i", "solve -t two sum ii input array is sorted$")
        self.complete("solve reverse linked list/", "list/iterative +list/stack", tabs=2)

    def test_download_is_the_same_command(self):
        self.command("download")
        self.see("✓ 249 of 250 questions open without internet now")
        self.back()

    def test_flyto_says_what_is_missing(self):
        self.command("command flyto two sum")
        self.see(f"To really go there, your ~/.zshrc needs: source {self.project.root}/tools/shell.zsh")
        self.back()
