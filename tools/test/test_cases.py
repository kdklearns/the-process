"""run -c: the judge on this computer, and the cases it uses.

Most tests here use cases of their own, for classes that don't solve anything. EveryQuestion is
about the real ones, see Replay.java.
"""

import json
import re
import shutil
import subprocess

from harness import HERE, TOOLS, TestCase

TWO_SUM = "main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum"
SOLUTION = f"{TWO_SUM}/Solution.java"
REVERSE = "main/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"
FOLDER = "tools/lib/neetcode/cases"
METHOD = "class Solution {\n    public %s {\n        \n    }\n}"
TWO_SUM_CODE = METHOD % "int[] twoSum(int[] nums, int target)"
EASY = "[2,7]\n9\n= [7,2]\n\n[3,3]\n6\n= [3,3]\n"  # for the Two Sum of example.py, which returns nums


def heading(starter, inputs="nums, target", answer="any order"):
    return "\n".join(["A question", *([f"input: {inputs}"] if inputs else []), *([f"answer: {answer}"] if answer else []),
                      "", starter, "", "cases:", ""])


class Cases(TestCase):
    """Nobody answers at LeetCode's address in all of these: online is False."""

    def use(self, cases, starter=TWO_SUM_CODE, slug="two-sum", **more):
        self.project.write(f"{FOLDER}/{slug}.txt", heading(starter, **more) + "\n" + cases)

    def solve(self, body):
        """A Two Sum that does this"""
        self.project.write(SOLUTION, "import java.util.*;\n\nclass Solution {\n    " + body.strip() + "\n}\n")

    def recorded(self, question=TWO_SUM):
        """The rows of its attempts.md, without the times"""
        file = self.project.path(f"{question}/attempts.md")
        rows = re.findall(r"^\| \d.*", file.read_text(), re.M) if file.exists() else []
        return [" | ".join(cell.strip() for cell in row.split("|")[3:7]) for row in rows]


class RunC(Cases):
    def test_it_passes(self):
        self.use(EASY)
        before = self.project.files()
        self.says("run -c two sum", "m_01_arrays_and_hashing/q_04_two_sum  #1 Easy", "running Solution.java on 2 saved cases…",
                  "✓ Passed  2/2 cases", "attempt 1, to read them all: stats two sum", code=0)
        after = self.project.files()
        self.assertEqual({path for path in after if after[path] != before.get(path)}, {f"{TWO_SUM}/attempts.md"})
        self.assertEqual(self.recorded(), ["cases | Solution | ✓ Passed | 2/2"])

    def test_it_stops_at_the_first_wrong_answer(self):
        self.use(EASY + "\n[1,2,3]\n4\n= [0,2]\n\n[5]\n5\n= [1]\n")
        self.project.replace(SOLUTION, "return nums;", 'System.out.println("é " + target); return nums;')
        self.says("run -c two sum", """✗ Wrong Answer  2/4 cases
Input:    nums = [1,2,3]
          target = 4
Expected: [0,2]
Got:      [1,2,3]
Printed:  é 4
""", code=1)
        self.assertEqual(self.recorded(), ["cases | Solution | ✗ Wrong Answer | 2/4"])
        self.assertIn("**The code that failed**\n\n```java\nimport java.util.HashMap;", self.project.read(f"{TWO_SUM}/attempts.md"))

    def test_what_you_changed_is_kept(self):
        self.use("[1,2]\n3\n= [2,2]\n")
        self.says("run -c two sum", code=1)
        self.project.replace(SOLUTION, "return nums;", "nums[0] = 2; return nums;")
        self.says("run -c two sum", "✓ Passed  1/1 cases", code=0)
        self.assertRegex(self.project.read(f"{TWO_SUM}/attempts.md"),
                         r"\*\*What you changed next\*\*\n\n```diff\n[^`]*-        return nums;\n\+        nums\[0\] = 2; return nums;\n")
        self.assertEqual(len(self.recorded()), 2)

    def test_the_real_cases_of_a_real_question(self):
        self.says("run -c two sum", "✗ Wrong Answer  0/", "Input:    nums = [2,7,11,15]\n          target = 9\n",
                  "Expected: [0,1]", "Got:      [2,7,11,15]", code=1)
        self.says("run -c valid palindrome/constant_space", 's = "race a car"', "Expected: false", "Got:      true", code=1)
        self.says("run -c reverse linked list/stack", "head = [1,2,3,4,5]", "Expected: [5,4,3,2,1]", "Got:      [1,2,3,4,5]", code=1)

    def test_a_crash_shows_your_line(self):
        self.use(EASY)
        self.project.replace(SOLUTION, "nums.length);", "nums[target]);")
        self.says("run -c two sum", """✗ Runtime Error  0/2 cases
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 9 out of bounds for length 2
            at line 9, Solution.twoSum
Line 9:   seen.put(target, nums[target]);
Input:    nums = [2,7]
          target = 9
Expected: [7,2]
""", code=1)

    def test_variants_revisions_and_where_you_are(self):
        self.use("[1,2]\n= [1,2]\n", METHOD % "ListNode reverseList(ListNode head)", "reverse-linked-list", inputs="head", answer="")
        node = "/**\n * Definition for singly-linked list.\n * public class ListNode {\n *     int val;\n *     ListNode next;\n" \
               " *     ListNode(int val) { this.val = val; }\n * }\n */\n"
        self.use("[1,2]\n= [2]\n", node + METHOD % "ListNode reverseList(ListNode head)", "reverse-linked-list", inputs="head", answer="")
        self.says("run -c reverse linked list/stack", "running stack/Solution.java", "Got:      [1,2]", code=1)
        self.says("run -c", "running iterative/Solution.java", "✓ Passed", code=0,
                  folder="test/neetcode_250/m_05_linked_list/q_01_reverse_linked_list/iterative")
        self.says("run -c", "running revise/2026_02_02_Revision.java", "✓ Passed", folder=f"{REVERSE}/revise", code=0)
        self.says(f"run -c {self.project.path(REVERSE)}/revise/2026_01_01_Revision.java", "Got:      [1,2]", code=1)
        self.says("run -cr reverse linked list", "2 revisions, latest first", code=1)
        self.assertEqual([row.split(" | ")[1] for row in self.recorded(REVERSE)],
                         ["revise 2026-01-01", "revise 2026-02-02", "iterative", "stack"])

    def test_in_the_terminal_below_your_code(self):
        self.use(EASY)
        self.project.replace(SOLUTION, "return nums;", 'if (new java.util.Scanner(System.in).hasNext()) nums[0]++; return nums;')
        self.command("solve two sum")
        self.cursor_in("Solution.java")
        self.press("C-_")
        self.cursor_in("terminal")
        self.type("run -c")
        self.see("✓ Passed  2/2 cases")
        self.press("C-d")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.back()

    def test_several_at_once_the_first_time(self):
        """Then each of them wants to compile the judge."""
        self.use(EASY)
        self.says("for i in 1 2 3 4 5; do run -c two sum > $TMPDIR/$i 2>&1 & done; wait; cat $TMPDIR/*; rm $TMPDIR/*", code=0)
        self.assertNotIn("Error", self.says("run -c two sum", "✓ Passed  2/2 cases", code=0))
        left = [f.name for f in self.project.path("target/tools").iterdir() if not f.name.endswith(".class")]
        self.assertEqual(left, [])

    def test_a_folder_with_a_strange_name(self):
        self.use(EASY)
        strange = self.project.root / "my répo (1) & more"
        for folder in ("src", "tools"):
            shutil.copytree(self.project.root / folder, strange / folder)
        self.says(f"'{strange}/tools/bin/run' -c two sum", "✓ Passed  2/2 cases", "attempt 1", code=0)

    def test_a_computer_without_utf_8(self):
        self.use(EASY)
        self.project.replace(SOLUTION, "return nums;", 'System.out.println("é " + target); return new int[]{7, 3};')
        self.says("LC_ALL=C run -c two sum", "✗ Wrong Answer  0/2 cases", "Printed:  é 9", "attempt 1", code=1)
        self.assertIn("é 9", self.project.read(f"{TWO_SUM}/attempts.md"))

    def test_a_judge_that_java_cannot_compile(self):
        self.use(EASY)
        self.project.replace("tools/lib/leet/Cases.java", "public final class Cases {", "public final class Cases { oops")
        printed = self.says("run -c two sum", "Java couldn't compile Cases.java, see above", code=1)
        self.assertNotIn("Traceback", printed)
        self.assertEqual(self.recorded(), [])

    def test_what_leetcode_calls(self):
        parameters = self.project.load("leet.judge").parameters
        for given, names in (("", ""), ("int a", "a"), ("List<String> a, List<List<Integer>> b", "ab"),
                             ("Map<String, List<Integer>> a, int[] b", "ab"), ("int[] a, int b, char c", "abc")):
            self.assertEqual(parameters(given), list(names))

    def test_a_changed_judge_is_compiled_again(self):
        self.use(EASY)
        self.says("run -c two sum", code=0)
        self.use("[1]\n1\n= []\n")
        self.project.replace("tools/lib/leet/Cases.java", '"Wrong Answer"', '"Wrong Answer, says the new one"')
        self.says("run -c two sum", "✗ Wrong Answer, says the new one  0/1", code=1)

    def test_the_stopwatch_goes_on(self):
        """Passing here isn't being accepted. But your time is noted."""
        self.use(EASY)
        file = "home/.config/the-process/stopwatch/neetcode_250.m_01_arrays_and_hashing.q_04_two_sum.Solution"
        self.project.write(file, "750.0 paused\n")
        self.says("run -c two sum", "attempt 1 after 12m 30s", code=0)
        self.assertEqual(self.project.read(file), "750.0 paused\n")
        self.assertIn("| 12m 30s ", self.project.read(f"{TWO_SUM}/attempts.md"))

    def test_statistics_count_them_apart(self):
        self.use(EASY)
        self.says("run -c two sum", code=0)
        module = self.project.load("leet.attempts")
        problem = self.project.load("neetcode.problems").load_problems()[3]
        self.assertEqual(module.statistics([problem]), "No submissions recorded yet, only 1 run.")
        module.add(problem, [module.Attempt("2026-12-01 10:00", what, "Solution", "✓ Accepted") for what in ("run", "run", "submit")])
        self.assertIn("- 2 runs on the example cases, and 1 on the saved ones\n", module.statistics([problem]))


class Refused(Cases):
    """Nothing is judged and nothing is recorded."""

    def refused(self, command, *texts, **options):
        printed = self.says(command, *texts, code=1, **options)
        self.assertNotIn("Traceback", printed)
        self.assertEqual(self.recorded(), [])
        return printed

    def test_without_something_to_judge(self):
        self.refused("run -c lru cache", "you haven't started LRU Cache yet. To start it: solve lru cache")
        self.refused("run -c MyLinkedList", "isn't in the NeetCode 250, so there is nothing to judge it with")
        self.refused("run -c two pointers", "5 solutions, latest first")
        self.refused("run -c -r two sum", "no revision of Two Sum yet")
        self.refused("run -lc two sum", "-l asks LeetCode and -c needs no internet, so one of them at a time")
        self.project.write(SOLUTION, TWO_SUM_CODE)
        self.refused("run -c two sum", "Solution.java is still blank. There's nothing to judge yet.")

    def test_code_that_does_not_compile(self):
        self.use(EASY)
        code = self.project.read(SOLUTION)
        self.project.replace(SOLUTION, "seen.put", "sene.put")
        printed = self.refused("run -c two sum", "this doesn't compile\n", "Solution.java:9: error: cannot find symbol", "1 error")
        self.assertNotIn("nothing was sent", printed)
        self.assertNotIn("Caller", printed)
        self.project.write(SOLUTION, code.replace("twoSum", "sumTwo"))
        self.refused("run -c two sum", "LeetCode calls a method named twoSum")

    def test_a_method_that_does_not_fit(self):
        """It compiles by itself, but LeetCode couldn't call it."""
        self.use(EASY)
        code = self.project.read(SOLUTION)
        wanted = "LeetCode calls int[] twoSum(int[] nums, int target), and yours doesn't fit that"
        for name, changed in (("returns something else", code.replace("public int[]", "public Object")),
                              ("wants something else", code.replace("int[] nums,", "List<Integer> nums,").replace("nums.length", "1")
                               .replace("return nums", "return null").replace("import java.util.Map;", "import java.util.*;")),
                              ("wants more", code.replace("int target", "int target, int more")),
                              ("is private", code.replace("public int[]", "private int[]"))):
            with self.subTest(name):
                self.project.write(SOLUTION, changed)
                self.refused("run -c two sum", wanted)
        for name, changed in (("not public", code.replace("public int[]", "int[]").replace("public class", "class")),
                              ("static", code.replace("public int[]", "public static int[]")),
                              ("throws", code.replace("int target)", "int target) throws Exception")),
                              ("takes a long", code.replace("int target", "long target").replace("seen.put(target, nums.length);", "")),
                              ("a helper with the same name", code.replace("    public int[]", "    private int[] twoSum(int[] a, long b)"
                                                                           " { return null; }\n    int twoSum(int a) { return a; }\n    public int[]"))):
            with self.subTest(name):
                self.project.write(SOLUTION, changed)
                self.says("run -c two sum", "✓ Passed", code=0)
        self.project.path(f"{TWO_SUM}/attempts.md").unlink()

    def test_a_missing_or_damaged_file_with_cases(self):
        file = self.project.path(f"{FOLDER}/two-sum.txt")
        good = heading(TWO_SUM_CODE) + "\n" + EASY
        for name, text in (("nothing", ""), ("no cases", good.replace("cases:\n", "")), ("no code", "Two Sum\n\ncases:\n" + EASY),
                           ("a merge conflict", good.replace("[3,3]\n", "<<<<<<< HEAD\n[3,3]\n=======\n[3]\n>>>>>>> main\n")),
                           ("half a list", good.replace("[3,3]\n6", "[3,3\n6")), ("half a text", good.replace("[3,3]\n6", '["3\n6')),
                           ("two values", good.replace("[3,3]\n6", "[3,3] 5\n6")), ("not a number", good.replace("\n6\n", "\nsix\n")),
                           ("no answer", good.replace("= [3,3]", "= "))):
            with self.subTest(name):
                file.write_text(text)
                self.refused("run -c two sum", "two-sum.txt in tools/lib/neetcode/cases is damaged, so nothing was judged.",
                             f"git restore {file}")
        file.unlink()
        self.refused("run -c two sum", "there are no saved cases for Two Sum. With internet, use: run -l two sum")

    def test_a_damaged_attempts_md_stops_it_first(self):
        self.use(EASY)
        self.says("run -c two sum", code=0)
        file = f"{TWO_SUM}/attempts.md"
        self.project.replace(file, "| cases ", "| cases | what ")
        damaged = self.project.read(file)
        self.assertNotIn("running", self.says("run -c two sum", "so I left the file alone", code=1))
        self.assertEqual(self.project.read(file), damaged)


class Offline(Cases):
    def test_the_commands_for_leetcode_point_to_it(self):
        self.project.sign_in()
        for command, hint in (("run -l two sum", "run -c two sum"), ("submit two sum", "run -c two sum"),
                              ("submit -r reverse linked list", None)):
            with self.subTest(command):
                if hint:
                    self.says(command, "could not get an answer from LeetCode", f"to check it without internet: {hint}\n", code=1)
        self.says("run -l", "to check it without internet: run -c -r reverse linked list\n", folder=f"{REVERSE}/revise", code=1)
        self.assertEqual(self.recorded(), [])


class Extremes(Cases):
    """What a solution can do to the judge"""

    def setUp(self):
        super().setUp()
        self.use(EASY)
        self.project.replace("tools/lib/leet/Cases.java", "SECONDS = 3;", "SECONDS = 1;")

    def judged(self, body, *texts, code=1):
        """If the judge can't stop it, says() gives up after a while."""
        self.solve(body)
        self.assertNotIn("Traceback", self.says("run -c two sum", *texts, code=code))

    def test_endless(self):
        head = "int[] twoSum(int[] nums, int target) "
        self.judged(head + "{\n        while (true) {\n            target++;\n        }\n    }", "✗ Time Limit Exceeded  0/2 cases",
                    "Error:    still running after 1 seconds", "at line 8, Solution.twoSum", "Input:    nums = [2,7]")
        self.judged(head + "{ return twoSum(nums, target); }", "✗ Runtime Error  0/2 cases", "Error:    java.lang.StackOverflowError",
                    "at line 6, Solution.twoSum", "…")
        self.judged(head + "{ while (true) System.out.println(target); }", "✗ Time Limit Exceeded", "Printed:  9\n", "characters)")

    def test_endless_in_other_ways(self):
        head = "int[] twoSum(int[] nums, int target) "
        self.judged(head + "{ List<int[]> all = new ArrayList<>(); while (true) all.add(new int[1_000_000]); }",
                    "✗ Memory Limit Exceeded", "java.lang.OutOfMemoryError")
        self.judged("static int a = b();\n    static int b() { while (true); }\n    " + head + "{ return nums; }", "✗ Time Limit Exceeded  0/2 cases")
        self.judged(head + "{ synchronized (System.out) { while (true) target++; } }", "✗ Time Limit Exceeded")
        self.judged(head + "{ try { Thread.sleep(100_000); } catch (InterruptedException e) { } return nums; }", "✗ Time Limit Exceeded")

    def test_memory_that_stays_full(self):
        self.judged("static List<int[]> all = new ArrayList<>();\n    int[] twoSum(int[] nums, int target) "
                    "{ while (true) all.add(new int[100_000]); }", "✗ Memory Limit Exceeded")

    def test_all_of_them_together_have_a_limit_too(self):
        self.project.replace("tools/lib/leet/Cases.java", "ALTOGETHER = 10;", "ALTOGETHER = 2;")
        self.use("".join(f"[{i}]\n1\n= [{i}]\n\n" for i in range(50)))
        self.judged("int[] twoSum(int[] nums, int target) { long end = System.nanoTime() + 300_000_000L;"
                    " while (System.nanoTime() < end); return nums; }", "✗ Time Limit Exceeded  ",
                    "all cases together took more than 2 seconds")

    def test_ending_the_program(self):
        head = "int[] twoSum(int[] nums, int target) "
        self.judged(head + "{ if (target == 6) System.exit(0); return target == 9 ? new int[]{7, 2} : nums; }", "✗ Runtime Error  1/2 cases",
                    "your code ended the program, with System.exit", "Input:    nums = [3,3]")
        self.judged(head + "{ Runtime.getRuntime().halt(3); return nums; }", "✗ Runtime Error", "Java stopped without a word")

    def test_errors_of_every_kind(self):
        head = "int[] twoSum(int[] nums, int target) "
        self.judged(head + '{ throw new IllegalStateException("one\\ntwo é"); }', "java.lang.IllegalStateException: one\n", "two é")
        self.judged(head + '{ throw new Error(); }', "✗ Runtime Error", "Error:    java.lang.Error\n")
        self.judged("static int[] a = {};\n    static int b = a[1];\n    " + head + "{ return nums; }", "✗ Runtime Error  0/2 cases",
                    "ArrayIndexOutOfBoundsException", "at line 7, Solution.<clinit>")
        self.judged(head + "{ return Optional.of(nums).map(n -> new int[]{n[5]}).get(); }", "at line 6, Solution.lambda$twoSum$0")
        self.judged(head + "{ return null; }", "✗ Wrong Answer", "Got:      null")

    def test_threads_input_and_much_output(self):
        head = "int[] twoSum(int[] nums, int target) "
        self.judged(head + "{ new Thread(() -> { while (true) Thread.onSpinWait(); }).start(); return nums; }", "✓ Passed", code=0)
        self.judged(head + '{ if (new Scanner(System.in).hasNext()) throw new Error("input"); return nums; }', "✓ Passed", code=0)
        self.judged(head + '{ for (int i = 0; i < 300_000; i++) System.out.println("much"); return nums; }', "✓ Passed", code=0)
        self.judged(head + '{ System.err.println("oops"); return nums; }', "✓ Passed", code=0)

    def test_what_is_static_stays_as_on_leetcode(self):
        self.judged("static int calls = 0;\n    int[] twoSum(int[] nums, int target) { return ++calls == 1 ? nums : null; }",
                    "✗ Wrong Answer  1/2 cases")

    def test_ctrl_c(self):
        self.project.replace("tools/lib/leet/Cases.java", "SECONDS = 1;", "SECONDS = 60;")
        self.solve("int[] twoSum(int[] nums, int target) { while (true) target++; }")
        self.command("run -c two sum")
        self.see("on 2 saved cases…")
        self.terminal.wait(lambda: any("Cases" in line for line in self.project.running().values()), "it should be running")
        self.press("C-c")
        self.back()
        self.assertEqual(self.recorded(), [])


# (what counts as right, starter code, the inputs, the answer in the file, [(what's returned, is it right?)])
KINDS = [
    ("", "int[] f(int n)", "1", "[1,2]", [("new int[]{1, 2}", True), ("new int[]{2, 1}", False), ("new int[]{1, 2, 0}", False), ("null", False)]),
    ("any order", "int[] f(int n)", "1", "[1,2,2]", [("new int[]{2, 1, 2}", True), ("new int[]{1, 1, 2}", False), ("new int[]{1, 2}", False),
                                                     ("new int[]{}", False), ("null", False)]),
    ("any order", "List<List<Integer>> f(int n)", "1", "[[1,2],[3]]", [("List.of(List.of(3), List.of(1, 2))", True),
     ("List.of(List.of(3), List.of(2, 1))", False), ("Arrays.asList(null, List.of(3))", False), ("List.of()", False)]),
    ("any order, also inside", "List<List<Integer>> f(int n)", "1", "[[1,2],[3]]", [("List.of(List.of(3), List.of(2, 1))", True),
     ("List.of(List.of(3), List.of(2, 2))", False), ("Arrays.asList(null, null)", False)]),
    ("any order inside", "List<List<Integer>> f(int n)", "1", "[[1,2],[3]]", [("List.of(List.of(2, 1), List.of(3))", True),
     ("List.of(List.of(3), List.of(1, 2))", False)]),
    ("any palindrome of that length", "String f(String s)", '"babad"', '"aba"', [('"bab"', True), ('"aba"', True), ('"bad"', False),
     ('"b"', False), ('"dad"', False), ('""', False), ("null", False)]),
    ("any without equal neighbours", "String f(String s)", '"aabc"', '"abac"', [('"caba"', True), ('"baac"', False), ('"abab"', False),
     ('"abca"', True), ('""', False), ('"aba"', False)]),
    ("any without equal neighbours", "String f(String s)", '"aaab"', '""', [('""', True), ('"aaba"', False)]),
    ("any happy string of that length", "String f(int a, int b, int c)", "1\n1\n7", '"ccaccbcc"', [('"ccbccacc"', True), ('"cccaccbc"', False),
     ('"ccaccbca"', False), ('"ccacc"', False), ('"ccaccbcd"', False), ('"ccaccbccc"', False)]),
    ("any alphabet that fits", "String f(String[] words)", '["ab","ad","c"]', '"abdc"', [('"acbd"', True), ('"dbac"', False), ('"abd"', False),
     ('"abdcc"', False), ('""', False), ('"abdx"', False)]),
    ("any alphabet that fits", "String f(String[] words)", '["abc","ab"]', '""', [('"abc"', False), ('""', True)]),
    ("any order that works", "int[] f(int n, int[][] pairs)", "3\n[[1,0],[2,0]]", "[0,1,2]", [("new int[]{0, 2, 1}", True),
     ("new int[]{1, 0, 2}", False), ("new int[]{0, 1}", False), ("new int[]{0, 1, 1}", False), ("new int[0]", False), ("new int[]{0, 1, 2, 3}", False)]),
    ("any order that works", "int[] f(int n, int[][] pairs)", "2\n[[1,0],[0,1]]", "[]", [("new int[]{0, 1}", False), ("new int[0]", True)]),
    ("any matrix that fits", "int[][] f(int k, int[][] rows, int[][] columns)", "2\n[[1,2]]\n[[2,1]]", "[[0,1],[2,0]]",
     [("new int[][]{{0, 1}, {2, 0}}", True), ("new int[][]{{1, 0}, {0, 2}}", False), ("new int[][]{{0, 2}, {1, 0}}", False),
      ("new int[][]{{0, 1}, {0, 0}}", False), ("new int[][]{{0, 1}, {2, 2}}", False), ("new int[][]{{0, 1}}", False),
      ("new int[2][]", False), ("new int[][]{{0, 1, 0}, {2, 0, 0}}", False), ("new int[][]{{0, 1}, {2, -1}}", False), ("new int[0][0]", False)]),
    ("any matrix that fits", "int[][] f(int k, int[][] rows, int[][] columns)", "3\n[]\n[]", "[[1,0,0],[0,2,0],[0,0,3]]",
     [("new int[][]{{0, 0, 0}, {0, 0, 0}, {1, 2, 3}}", True), ("new int[][]{{1, 2, 3}}", False)]),
    ("", "double f(double x)", "2.00000", "0.33333", [("1 / 3.0", True), ("0.3334", False), ("Double.NaN", False), ("1 / 0.0", False), ("-1 / 3.0", False)]),
    ("", "double[] f(int n)", "1", "[1.00000,-1.00000]", [("new double[]{1, -1}", True), ("new double[]{1, 1}", False)]),
    ("", "long f(long n)", "1", "9007199254740993", [("9007199254740993L", True), ("9007199254740992L", False)]),
    ("", "String f(String s)", r'"a\"\\\n\t\u00e9\u0000"', r'"\ud83d\ude00\b"', [(r'"\ud83d\ude00\b"', True), ("s", False),
     (r's.equals("a\"\\\n\té\0") ? "\uD83D\uDE00\b" : s', True)]),
    ("", "List<Boolean> f(char[][] board)", '[["a","."],["1","\\""]]', "[true,false]", [("List.of(board[0][0] == 'a', board[1][1] != '\"')", True)]),
    ("", "List<String> f(List<List<String>> all)", '[["a"],[]]', '["a"]', [("all.get(0)", True), ("all.get(1)", False)]),
    ("nums afterwards", "void f(int[] nums, int k)", "[1,2]\n1", "[2,1]", [("nums[0] = 2; nums[1] = 1", True), ("nums = new int[]{2, 1}", False), ("k++", False)]),
    ("the first k of nums, any order", "int f(int[] nums, int val)", "[1,2,3,9]\n9", "[1,2,3]", [("3", True), ("4", False), ("2", False)]),
    ("the first k of nums", "int f(int[] nums, int val)", "[2,1,3]\n9", "[1,2]", [("2", False), ("0", False)]),
]


def replayed(project, packages):
    """{package: verdict} of Replay.java for {package: {file: text}}"""
    for package, files in packages.items():
        for name, text in files.items():
            project.write(f"classes/{package}/{name}", f"package {package}; {text}" if name.endswith(".java") else text)
    out = project.root / "out"
    out.mkdir()
    sources = TOOLS / "lib/leet/Cases.java", HERE / "Replay.java"
    subprocess.run(["javac", "--release", "21", "-d", out, *sources], check=True)
    done = subprocess.run(["java", "-Xmx512m", "-XX:TieredStopAtLevel=1", "-XX:+UseSerialGC", "-cp", out, "replay.Replay",
                           project.root / "classes", out], capture_output=True, text=True, timeout=120)
    found = dict(line.split("\t", 1) for line in done.stdout.splitlines())
    if list(found) != sorted(packages):
        raise AssertionError(done.stdout[-3000:] + done.stderr[-3000:])
    return found


class Judge(Cases):
    """The judge by itself, on a small class for each line of the tables here"""

    def verdicts(self, classes):
        """[{verdict}] for [(files, arguments, cases)], all in one go"""
        found = replayed(self.project, {f"q{i:03}": {**files, "arguments": arguments, "cases": cases}
                                        for i, (files, arguments, cases) in enumerate(classes)})
        return [json.loads(line) for line in found.values()]

    def judge(self, starter, body, cases, answer="", files=None, name="Solution"):
        """The verdict on one class"""
        methods = re.findall(r"^    public [\w<>\[\], ]+? (\w+)\((.*?)\)", starter, re.M)
        arguments = " ".join([name, *(f"{method}/{len([v for v in given.split(',') if v.strip()])}" for method, given in methods)])
        code = body if "class " in body else starter.replace("        \n", f"        {body}\n")
        return {f"{name}.java": "import java.util.*; " + code, **(files or {})}, arguments, heading(starter, "", answer) + "\n" + cases + "\n"

    def test_which_answers_are_right(self):
        rows = [(kind, signature, given, wanted, code, right) for kind, signature, given, wanted, codes in KINDS for code, right in codes]
        found = self.verdicts([self.judge(METHOD % signature, (code if signature.startswith("void") else f"return {code}") + ";",
                                          f"{given}\n= {wanted}", kind) for kind, signature, given, wanted, code, _ in rows])
        for (kind, signature, given, wanted, code, right), verdict in zip(rows, found):
            with self.subTest(f"{kind or 'exactly'}: {code} for {wanted}"):
                self.assertEqual(verdict["result"], "Passed" if right else "Wrong Answer", verdict)

    def test_the_first_k(self):
        signature = METHOD % "int f(int[] nums, int val)"
        found = self.verdicts([self.judge(signature, f"return {k};", "[1,2]\n9\n= [1]", "the first k of nums") for k in (1, 3, -1)])
        self.assertEqual([v["result"] for v in found], ["Passed", "Runtime Error", "Runtime Error"])
        self.assertIn("you returned 3, but there are 2 numbers", found[1]["error"])
        self.assertIn("you returned -1, but there are 2 numbers", found[2]["error"])

    LIST = {"ListNode.java": "public class ListNode { int val; ListNode next; ListNode(int v) { val = v; } }"}
    TREE = {"TreeNode.java": "public class TreeNode { int val; TreeNode left, right; TreeNode(int v) { val = v; } }"}

    def test_lists(self):
        one, two = METHOD % "ListNode f(ListNode head)", METHOD % "ListNode f(ListNode[] all)"
        in_circles = "head.next.next = head; return head;"
        found = self.verdicts([self.judge(*row, files=self.LIST) for row in (
            (one, "return head;", "[1,2]\n= [1,2]"), (one, "return head;", "[]\n= []"), (one, "return null;", "[1]\n= []"),
            (one, "return head;", "[1,2]\n= []"), (one, "return null;", "[1]\n= [1]"), (one, in_circles, "[1,2]\n= [1,2]"),
            (two, "return all[1];", "[[],[4,5]]\n= [4,5]"), (two, "return all[0];", "[[],[4]]\n= []"))])
        self.assertEqual([v["result"] for v in found], ["Passed"] * 3 + ["Wrong Answer"] * 3 + ["Passed"] * 2)
        self.assertEqual(found[5]["got"], '[1,2,"and so on, in circles"]')

    def test_a_list_that_goes_back(self):
        starter = METHOD % "boolean f(ListNode head)"
        code = """int n = 0;
            for (ListNode node = head; node != null && n < 100; node = node.next) n++;
            return n == 100;"""  # enough for a list this short, and no solution
        found = self.verdicts([self.judge(starter, code, cases, files=self.LIST) for cases in (
            "[1,2,3]\n0\n= true", "[1,2,3]\n2\n= true", "[1,2,3]\n-1\n= false", "[]\n-1\n= false", "[1]\n0\n= true", "[1,2]\n-1\n= true")])
        self.assertEqual([v["result"] for v in found], ["Passed"] * 5 + ["Wrong Answer"])

    def test_trees(self):
        same, pick = METHOD % "TreeNode f(TreeNode root)", METHOD % "TreeNode f(TreeNode root, TreeNode p, TreeNode q)"
        row = "[5,1,7,null,null,6,8]"
        search = "any search tree with these values"
        chain = "TreeNode a = new TreeNode(1); a.right = new TreeNode(2); a.right.right = new TreeNode(3); return a;"
        found = self.verdicts([self.judge(*row, files=self.TREE) for row in (
            (same, "return root;", f"{row}\n= {row}"), (same, "return root;", "[]\n= []"), (same, "return root.right;", f"{row}\n= [7,6,8]"),
            (same, "root.left = root; return root;", "[1,2]\n= [1,2]"), (same, "return root.left;", "[1,null,2]\n= [2]"),
            (pick, "return p;", f"{row}\n6\n8\n= 6", "a node with this value"), (pick, "return q;", f"{row}\n6\n8\n= 6", "a node with this value"),
            (pick, "return null;", f"{row}\n6\n8\n= 6", "a node with this value"),
            (same, chain, "[2]\n= [2,1,3]", search), (same, chain, "[2]\n= [2,1]", search), (same, "return root;", "[2,3,1]\n= [2,1,3]", search),
            (same, "return root;", "[2,1,2]\n= [2,1]", search), (same, "return null;", "[1]\n= []", search), (same, "return null;", "[1]\n= [1]", search))])
        self.assertEqual([v["result"][0] for v in found], list("PPPWWPWWPWWWPW"))
        self.assertIn("and so on, in circles", found[3]["got"])
        self.assertEqual([found[i]["got"] for i in (6, 7, 10)], ["8", "null", '"this isn\'t a search tree"'])

    def test_copies(self):
        graph = {"Node.java": "import java.util.*; public class Node { int val; List<Node> neighbors = new ArrayList<>(); Node(int v) { val = v; } }"}
        chain = {"Node.java": "public class Node { int val; Node next, random; Node(int v) { val = v; } }"}
        starter = METHOD % "Node f(Node node)"
        pair = "Node a = new Node(1), b = new Node(2); a.neighbors.add(b); b.neighbors.add(a); "
        two = "Node a = new Node(7), b = new Node(8); a.next = b; "
        found = self.verdicts([self.judge(starter, body, cases, files=files) for files, body, cases in (
            (graph, pair + "return a;", "[[2],[1]]\n= [[2],[1]]"), (graph, "return node;", "[[2],[1]]\n= [[2],[1]]"),
            (graph, pair + "b.neighbors.set(0, node); return a;", "[[2],[1]]\n= [[2],[1]]"), (graph, pair + "b.neighbors.clear(); return a;", "[[2],[1]]\n= [[2],[1]]"),
            (graph, pair + "a.neighbors.set(0, new Node(1)); return a;", "[[2],[1]]\n= [[2],[1]]"), (graph, "return node;", "[]\n= []"),
            (graph, "return new Node(1);", "[[]]\n= [[]]"), (graph, "return null;", "[[]]\n= [[]]"),
            (chain, two + "b.random = a; return a;", "[[7,null],[8,0]]\n= [[7,null],[8,0]]"), (chain, "return node;", "[[7,null]]\n= [[7,null]]"),
            (chain, two + "return a;", "[[7,null],[8,0]]\n= [[7,null],[8,0]]"), (chain, two + "b.random = node; return a;", "[[7,null],[8,0]]\n= [[7,null],[8,0]]"),
            (chain, "return node;", "[]\n= []"))])
        self.assertEqual([v["result"][0] for v in found], list("PWWWWPPWPWWWP"))
        self.assertEqual([found[i]["got"] for i in (1, 2, 4, 9, 11)], [
            '"this has a node of the original graph"', '"this has a node of the original graph"', '"there are two nodes with 1"',
            '"this has a node of the original list"', '"a random pointer goes to a node that isn\'t in the new list"'])

    def test_a_quad_tree(self):
        node = {"Node.java": "public class Node { boolean val, isLeaf; Node topLeft, topRight, bottomLeft, bottomRight; "
                             "Node(boolean v, boolean l) { val = v; isLeaf = l; } }"}
        starter = METHOD % "Node f(int[][] grid)"
        four = "Node a = new Node(%s, false); a.topLeft = new Node(true, true); a.topRight = new Node(false, true); " \
               "a.bottomLeft = new Node(true, true); a.bottomRight = new Node(%s, true); return a;"
        wanted = "[[1,0],[1,1]]\n= [[0,1],[1,1],[1,0],[1,1],[1,1]]"
        found = self.verdicts([self.judge(starter, body, cases, files=node) for body, cases in (
            (four % ("true", "true"), wanted), (four % ("false", "true"), wanted), (four % ("true", "false"), wanted),
            ("return new Node(false, true);", "[[0]]\n= [[1,0]]"), ("return new Node(true, true);", "[[0]]\n= [[1,0]]"), ("return null;", "[[0]]\n= [[1,0]]"))])
        self.assertEqual([v["result"][0] for v in found], list("PPWPWW"))

    def test_a_codec(self):
        starter = "public class Codec {\n    public String there(List<String> all) {\n        \n    }\n    public List<String> back(String text) {\n        \n    }\n}"
        body = "public class Codec { %s; public String there(List<String> all) { %s } public List<String> back(String text) { %s } }"
        found = self.verdicts([self.judge(starter, body % parts, '["a","b"]\n= ["a","b"]', name="Codec") for parts in (
            ("int a", 'return String.join(",", all);', 'return List.of(text.split(","));'),
            ("List<String> kept", 'kept = all; return "";', "return kept;"),  # LeetCode uses another object for the way back
            ("static List<String> kept", 'kept = all; return "";', "return kept;"),
            ("int a", "return null;", "return List.of(text);"))])
        self.assertEqual([v["result"] for v in found], ["Passed", "Wrong Answer", "Passed", "Runtime Error"])

    def test_a_class_with_several_methods(self):
        starter = "class Box {\n    public Box(int size) {\n        \n    }\n    public void put(int value) {\n        \n    }\n    public int get(int i) {\n        \n    }\n}"
        body = "class Box { int size; List<Integer> all = new ArrayList<>(); %s { this.size = size; } " \
               "public void put(int value) { %s; } public int get(int i) { return all.get(i); } }"
        cases = '["Box","put","put","get","get"]\n[[2],[5],[6],[0],[1]]\n= [null,null,null,5,6]\n\n' \
                '["Box","put","get"]\n[[2],[7],[0]]\n= [null,null,8]'
        found = self.verdicts([self.judge(starter, body % parts, cases, name="Box") for parts in (
            ("Box(int size)", "all.add(value)"), ("Box(int size)", "if (all.isEmpty()) all.add(value)"),
            ("Box(int size)", "all.add(0, value)"), ("Box(int size)", "throw new IllegalStateException(\"full\")"))])
        self.assertEqual([v["result"] for v in found], ["Wrong Answer", "Runtime Error", "Wrong Answer", "Runtime Error"])
        self.assertEqual([v["passed"] for v in found], [1, 0, 0, 0])
        self.assertEqual([v["call"] for v in found], ["get(0), call 3 of 3: expected 8, got 7", "get(1), call 5 of 5",
                                                      "get(0), call 4 of 5: expected 5, got 6", "put(5), call 2 of 5"])

    def test_what_only_leetcode_has(self):
        judge = self.project.load("leet.judge")
        files = {f"{name}.java": text for name, text in judge.ONLY_THERE.items()}
        guess = "public class Solution extends GuessGame {\n    public int f(int n) {\n        \n    }\n}"
        climb = METHOD % "int f(int target, MountainArray mountain)"
        found = self.verdicts([self.judge(*row, files=files) for row in (
            (guess, "return 6 + guess(6) + guess(n) * 10;", "10\n6\n= -4"), (guess, "return 3 + guess(1);", "9\n5\n= 4"), (guess, "return n;", "9\n5\n= 5"),
            (climb, "return target * 100 + mountain.length() * 10 + mountain.get(1);", "[1,5,2]\n3\n= 335"),
            (climb, "for (int i = 0; i < 100; i++) mountain.get(0); return 1;", "[1,5,2]\n3\n= 1"),
            (climb, "for (int i = 0; i < 101; i++) mountain.get(0); return 1;", "[1,5,2]\n3\n= 1"), (climb, "return mountain.get(3);", "[1,5,2]\n3\n= 1"))])
        self.assertEqual([v["result"][0] for v in found], list("PPWPPRR"))
        self.assertIn("more than 100 calls to MountainArray.get", found[5]["error"])


PARTS = 4  # they run at the same time


class EveryQuestion(TestCase):
    """The real cases of all 250, see Replay.java"""

    def files(self):
        return sorted((TOOLS / "lib/neetcode/cases").glob("*.txt"))

    def test_there_is_a_file_for_each_and_nothing_else(self):
        problems = self.project.load("neetcode.problems").load_problems()
        self.assertEqual({file.stem for file in self.files()}, {p.slug for p in problems})
        others = {file.name for file in (TOOLS / "lib/neetcode/cases").iterdir() if file.suffix != ".txt"}
        self.assertEqual(others, {"README.md", "LICENSE"})

    def test_they_are_what_they_should_be(self):
        module = self.project.load("leet.cases")
        kinds = set(re.findall(r'^            case (".*") ->', (TOOLS / "lib/leet/Cases.java").read_text(), re.M))
        known = {kind for line in kinds for kind in re.findall(r'"([^"]+)"', line)} | {"the first k of nums", "a node with this value"}
        for file in self.files():
            with self.subTest(file.stem):
                text = file.read_text()
                names, starter, total = module.read(file)
                blocks = text.partition("\ncases:\n")[2].strip("\n").split("\n\n")
                self.assertEqual(len(blocks), total)
                self.assertGreaterEqual(total, 7)
                self.assertEqual(len(set(blocks)), total, "a case is there twice")
                size = len(names) or 2
                for block in blocks:
                    *inputs, answer = block.split("\n")
                    self.assertEqual((len(inputs), answer[:2]), (size, "= "), block)
                    for value in [*inputs, answer[2:]]:
                        json.loads(value)
                answer = re.search(r"^answer: (.*)$", text.partition("\ncases:\n")[0], re.M)
                if answer and not answer[1].endswith(" afterwards"):
                    self.assertIn(answer[1], known)
                self.assertRegex(text, r"\A.+\n(input: |\n(public )?class )")

    def replay(self, part):
        """Everything passes if the answers come from the file, and one mistake is found."""
        judge, module = self.project.load("leet.judge"), self.project.load("leet.cases")
        leetcode, problems = self.project.load("neetcode.leetcode"), self.project.load("neetcode.problems")
        boxed = {"int": "Integer", "boolean": "Boolean", "double": "Double", "long": "Long"}
        packages, slugs = {}, {}
        for i, file in enumerate(self.files()[part::PARTS]):
            names, starter, _ = module.read(file)
            code = problems.without_comments(starter)
            name = re.search(r"^(?:public )?class (\w+)", code, re.M)[1]
            methods = iter(range(9))

            def body(m):
                returns, method, given = m[1], m[2], [value.split()[-1] for value in m[3].split(",") if value.strip()]
                plain, values = re.sub(r"<.*>", "", returns or "void"), "".join(f", (Object) {value}" for value in given)
                call = f"Replay.answer({plain}.class{values})" if names else f'Replay.call("{method}", {plain}.class{values})'
                if name == "Codec":
                    call = f"keep({given[0]})" if next(methods) == 0 else f"Replay.answer({plain}.class, kept)"
                result = "" if plain == "void" else f"return ({boxed.get(returns, returns)}) "
                return f"    public {returns + ' ' if returns else ''}{method}({m[3]}) throws Exception {{ {result}{call}; }}"

            code = re.sub(r"^    public (?:([\w<>\[\], ]+?) )?(\w+)\((.*?)\) \{\n\s*\}", body, code, flags=re.M)
            code = code.replace("class Codec {", 'class Codec { static Object kept; static String keep(Object all) { kept = all; return ""; }')
            given = dict([leetcode.commented_class(starter)]) if leetcode.commented_class(starter) else {}
            given |= {title: text for title, text in judge.ONLY_THERE.items() if title in code}
            files = {f"{title}.java": judge.IMPLIED + text for title, text in given.items()}
            files[f"{name}.java"] = f"{judge.IMPLIED}import replay.Replay; {code}"
            calls = re.findall(r"^    public [\w<>\[\], ]+? (\w+)\((.*?)\)", problems.without_comments(starter), re.M)
            arguments = " ".join([name, *(f"{method}/{len(judge.parameters(values))}" for method, values in calls)])
            packages[f"q{i:03}"] = {**files, "arguments": arguments, "cases": file.read_text(), "replay": ""}
            slugs[f"q{i:03}"] = file.stem
        self.assertEqual({slugs[package]: verdict[:600] for package, verdict in replayed(self.project, packages).items() if verdict}, {})


for number in range(PARTS):
    setattr(EveryQuestion, f"test_the_judge_gets_them_right_{number + 1}", lambda self, part=number: self.replay(part))
