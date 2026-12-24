"""compile and run, on your own computer. For LeetCode's judge see test_leetcode.py."""

import time

from harness import TestCase

TWO_SUM = "main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution.java"
TWO_SUM_II = "main/neetcode_250/m_02_two_pointers/q_07_two_sum_ii_input_array_is_sorted/Solution.java"
TWO_SUM_II_TEST = TWO_SUM_II.replace("main/", "test/").replace("Solution", "Test")
PALINDROME = "main/neetcode_250/m_02_two_pointers/q_02_valid_palindrome"
REVERSE = "main/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"
REVISION = f"{REVERSE}/revise/2026_02_02_Revision.java"


class Compile(TestCase):
    def test_each_kind_of_file(self):
        for command, folder, file in (
            ("compile two sum", "/", "q_04_two_sum/Solution.java"),
            ("compile", f"{REVERSE}/stack", "stack/Solution.java"),  # uses ListNode from another folder
            ("compile -t two sum ii", "/", "q_07_two_sum_ii_input_array_is_sorted/Test.java"),
            ("compile", f"{REVERSE}/revise", "revise/2026_02_02_Revision.java"),
            ("compile Main.java", "main/", "Main.java"),
            (f"compile {self.project.path(TWO_SUM)}", "/", "q_04_two_sum/Solution.java"),
        ):
            with self.subTest(command):
                printed = self.says(command, "✓ compiles", folder=folder, code=0)
                self.assertTrue(printed.rstrip().endswith(file), printed)
        self.assertFalse(self.project.path("target").exists())  # nothing is left behind

    def test_an_error_says_where_and_what(self):
        self.project.replace(TWO_SUM, "seen.put", "sene.put")
        self.says("compile two sum", "✗ does not compile", "Solution.java:9: error: cannot find symbol",
                  "symbol:   variable sene", "1 error", code=1)
        self.command("compile two sum")
        self.see(r"^line 9  cannot find symbol\n +sene\.put\(.*\n +\^$")  # shorter, for you
        self.back()

    def test_only_as_many_errors_as_fit_on_the_screen(self):
        self.project.write(TWO_SUM, "class Solution {\n" + "".join(f"    int a{i} = b;\n" for i in range(40)) + "}\n")
        self.command("compile two sum")
        printed = self.back()
        self.assertRegex(printed, r"✗ does not compile[^\0]*\nline 4 [^\0]*\n40 errors, \d+ shown")
        self.assertEqual(self.says("compile two sum").count("error: cannot find symbol"), 40)  # an agent gets all

    def test_it_is_java_21(self):
        self.project.replace(TWO_SUM, "return nums;", 'IO.println("Java 25"); return nums;')
        self.says("compile two sum", "cannot find symbol", "variable IO", code=1)
        self.says("run two sum ii", "[3, 9]", code=0)

    def test_from_inside_nvim(self):
        self.project.replace(TWO_SUM, "seen.put", "sene.put")
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.type(":set makeprg=compile\\ %")
        self.type(":silent make")
        self.terminal.wait(lambda: self.nvim("line('.')") == "9", "wanted :make to go to line 9")
        for command, says in ((":!compile %", "✗ does not compile"), (":!solve trees", "23 to choose from"),
                              (":!run -l", "not signed in")):  # lists or stops, but never waits for an answer
            self.type(command)
            self.see(says)
            self.see("Press ENTER")
            self.press("Enter")
        self.type(":qa")
        self.back()


class Run(TestCase):
    def test_it_runs_the_test_and_passes_on_how_it_went(self):
        self.says("run two sum ii", "[3, 9]", code=0)
        self.says("run", "constant space test: true", folder=f"{PALINDROME}/constant_space", code=0)
        self.project.replace(TWO_SUM_II, "int last = numbers.length;", "int last = numbers[3];")
        self.says("run two sum ii", "ArrayIndexOutOfBoundsException", "Solution.java:5", code=1)
        self.project.replace(TWO_SUM_II, "numbers[3]", "nubmers[3]")
        self.says("run two sum ii", "cannot find symbol", "Solution.java:5", code=1)
        self.says("run two sum", "no Test.java for Two Sum yet. To write one: solve -t two sum",
                  "or use LeetCode's example cases: run -l two sum", code=1)

    def test_an_endless_loop_cannot_fill_the_memory(self):
        self.project.replace(TWO_SUM_II, "int last = numbers.length;", """int last = 0;
        java.util.List<int[]> all = new java.util.ArrayList<>();
        for (int i = 0; i < 200; i++) all.add(new int[1_000_000]);""")  # 800 MB, if nothing stops it
        start = time.time()
        self.says("run two sum ii", "OutOfMemoryError", "Solution.java:7", code=1)
        self.assertLess(time.time() - start, 10)

    def test_java_prints_nothing_of_its_own(self):
        """Two Java programs that start together can get in each other's way, and then one prints a
        warning between your output. That's about a file that -XX:-UsePerfData leaves out."""
        self.project.replace(TWO_SUM_II_TEST, "System.out.println(", "System.out.println("
                             "java.lang.management.ManagementFactory.getRuntimeMXBean().getInputArguments() + ")
        self.says("run two sum ii", "-Xmx512m", "-XX:-UsePerfData")

    def test_several_in_a_row(self):
        self.project.replace(TWO_SUM_II, "return", "retrun")
        self.command("run two pointers; echo exit $?")
        self.see("3 tests")
        self.press("Tab", "Tab", "Tab", "Enter")
        printed = self.back()
        for text in ("own test: false", "constant space test: true", "not a statement", "exit 1"):
            self.assertIn(text, printed)


class RunRevision(TestCase):
    """run -r puts a revision in the place of your solution. The solution would print 5."""

    def run_revision(self, *texts, code=0):
        return self.says("run", *texts, folder=f"{REVERSE}/revise", code=code)  # the latest one

    def test_it_tests_the_revision_and_not_your_solution(self):
        before = self.project.files()
        self.run_revision("revise/2026_02_02_Revision.java, tested by iterative/Test.java", "answer: 2")
        self.says(f"run {self.project.path(REVERSE)}/revise/2026_01_01_Revision.java", "answer: 1", code=0)
        self.says("run reverse linked list", "answer: 5", code=0)
        self.assertEqual(self.project.files(), before)

    def test_errors_name_the_revision(self):
        self.project.replace(REVISION, "head.next", "head.next.next.next.next.next.next")
        self.run_revision("NullPointerException", "reverseList(2026_02_02_Revision.java:7)", code=1)
        self.project.replace(REVISION, "return second;", "return secnod;")
        self.run_revision("revise/2026_02_02_Revision.java:8: error: cannot find symbol", code=1)
        self.project.replace(REVISION, "secnod", "second")
        self.project.replace(REVISION, "reverseList", "reversed")
        self.run_revision("The test expects something this revision does not have", code=1)

    def test_a_renamed_class_is_refused_instead_of_testing_the_solution(self):
        self.project.replace(REVISION, "class _2026_02_02_Revision", "class Oops")
        self.run_revision("the class to test should be called _2026_02_02_Revision here", code=1)

    def test_code_pasted_from_leetcode_works(self):
        code = self.project.read(REVISION).replace("class _2026_02_02_Revision", "public class Solution")
        self.project.path(REVISION).write_text(code.partition("\n")[2])  # without the package line
        self.run_revision("answer: 2")

    def test_which_test_it_takes(self):
        self.project.write(f"{PALINDROME}/revise/2026_03_03_Revision.java",
                           "class _2026_03_03_Revision {\n    boolean isPalindrome(String s) { return s.length() == 3; }\n}\n")
        self.says("run -r valid palindrome", "own test: true", code=0)
        self.says("run -r valid palindrome/constant_space", "constant space test: true", code=0)
        self.project.path("test/neetcode_250/m_02_two_pointers/q_02_valid_palindrome/Test.java").unlink()
        self.says("run -r valid palindrome", "constant space test: true", code=0)

    def test_what_is_missing(self):
        self.says("run -r two sum", "no revision of Two Sum yet. To start one: revise two sum", code=1)
        self.project.write("main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/revise/2026_03_03_Revision.java",
                           "class _2026_03_03_Revision {\n    int a = 1;\n}\n")
        self.says("run -r two sum", "no Test.java for Two Sum yet", "solve -t two sum", "run -l -r two sum", code=1)
        self.says("run -r", "2 revisions, latest first, 1 more without a Test.java", code=1)
