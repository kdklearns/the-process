"""Starting something new: next, solve, revise, solve -n and flyto -n."""

import datetime
import re

from harness import TestCase

MAIN = "main/neetcode_250"
TWO_SUM = f"{MAIN}/m_01_arrays_and_hashing/q_04_two_sum"
LISTS = f"{MAIN}/m_05_linked_list"
CYCLE = f"{LISTS}/q_03_linked_list_cycle"
STATEMENT = """
<p>Given an array <code>nums</code>&nbsp;of <strong>at most</strong> 10<sup>4</sup> numbers, return <em>the answer</em>.</p>

<p>It has a <a href="/problems/two-sum/">sister</a>.</p>
<p><img alt="" src="https://assets.example/one two.png" style="width: 100px" /></p>
<p><strong class="example">Example 1:</strong></p>
<pre>
<strong>Input:</strong> nums = [1,2]
<strong>Output:</strong> 3
<strong>Explanation:</strong> 1 + 2 is 3.
</pre>
<p><strong class="example">Example 2:</strong></p>
<div class="example-block">
<p><strong>Input:</strong> <span class="example-io">nums = [5]</span></p>
<p><strong>Output:</strong> <span class="example-io">5</span></p>
<p><strong>Explanation:</strong></p>
<p>One number.</p>
</div>
<p><strong>Constraints:</strong></p>
<ul>
	<li><code>1 &lt;= nums.length &lt;= 10<sup>4</sup></code></li>
	<li>All a<sub>i</sub> are <strong>unique</strong>.</li>
</ul>
<table><tr><th>Symbol</th><th>Value</th></tr><tr><td>I</td><td>1</td></tr></table>
<p><strong>Follow up:</strong> Can you do it in <code>O(n)</code>?</p>
"""
MARKDOWN = """# Reorder List

[LeetCode 143](https://leetcode.com/problems/reorder-list/) · Medium

Given an array `nums` of **at most** 10⁴ numbers, return *the answer*.

It has a [sister](https://leetcode.com/problems/two-sum/).

![Reorder List](https://assets.example/one%20two.png)

## Example 1

```text
Input: nums = [1,2]
Output: 3
```

Explanation: 1 + 2 is 3.

## Example 2

```text
Input: nums = [5]
Output: 5
```

Explanation: One number.

## Constraints

- `1 <= nums.length <= 10⁴`
- All aᵢ are **unique**.

| Symbol | Value |
|---|---|
| I | 1 |

## Follow-up

Can you do it in `O(n)`?
"""


class Next(TestCase):
    online = True

    def start_all(self, module=""):
        for p in self.project.load("neetcode.problems").load_problems():
            if module in p.module and not p.dir.exists():
                self.project.write(p.dir / "Solution.java", "class Solution {\n    int a = 1;\n}\n", day=0)

    def test_it_starts_the_one_after_the_last_and_stays_until_there_is_code(self):
        self.command("next")
        self.see("^# Linked List Cycle.*│")
        self.see("The statement of linked-list-cycle, from LeetCode")
        self.see("│.*public class Solution")
        self.cursor_in("Solution.java")
        self.assertEqual(self.nvim("trim(getline(line('.') - 1)) .. trim(getline('.'))"),  # inside the method
                         "public boolean hasCycle(ListNode head) {")
        self.type(":qa")
        self.landed_in(CYCLE)

        before = self.project.files()
        self.command("next")
        self.see("^# Linked List Cycle")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.back()
        self.assertEqual(self.project.files(), before)

        self.project.replace(f"{CYCLE}/Solution.java", "        \n", "        return head != null;\n")
        self.command("next")
        self.see("^# Reorder List")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.landed_in(f"{LISTS}/q_04_reorder_list")

    def test_within_a_module(self):
        self.command("next heap")
        self.cursor_in("KthLargest.java" if self.project.path("x").exists() else "Solution.java")
        self.type(":qa")
        self.landed_in(f"{MAIN}/m_10_heap_priority_queue/q_01_kth_largest_element_in_a_stream")
        self.says("next two sum", "that's a question, not a module. To open it: solve two sum", code=1)
        self.says("next zzz", "nothing matches 'zzz'", code=1)
        self.start_all("tries")
        self.says("next tries", "you've started all", "To choose one: solve tries", code=1)

    def test_after_all_250(self):
        self.start_all()
        self.says("next", "all 250 are started. Trust the process, it worked.", code=1)


class NewFiles(TestCase):
    """flyto -n makes the same files as solve and next, without opening them."""

    online = True

    def start(self, name, folder):
        before = self.project.files()
        self.says(f"flyto -n {name}", code=0)
        new = {path: text.decode() for path, text in self.project.files().items() if path not in before}
        self.assertEqual({path: text for path, text in self.project.files().items() if path in before}, before)
        for file in new:
            if file.endswith(".java"):  # it's Java, apart from the part that you have to write
                errors = re.findall("error: (.*)", self.project.run(f"compile {self.project.path(file)}")[0])
                self.assertLessEqual(set(errors), {"missing return statement"}, file)
        return {path.removeprefix(f"{MAIN}/{folder}/"): text for path, text in new.items()}

    def test_a_statement_becomes_markdown(self):
        self.leetcode.statements["reorder-list"] = STATEMENT
        new = self.start("reorder list", "m_05_linked_list/q_04_reorder_list")
        self.assertEqual(new["problem.md"], MARKDOWN)

    def test_a_list_question_uses_the_list_node_you_have(self):
        new = self.start("linked list cycle", "m_05_linked_list/q_03_linked_list_cycle")
        self.assertEqual(sorted(new), ["Solution.java", "problem.md"])
        self.assertIn("\nimport org.kdklearns.neetcode_250.m_05_linked_list.utils.ListNode;\n", new["Solution.java"])

    def test_a_tree_question_brings_its_tree_node(self):
        new = self.start("invert binary tree", "m_07_trees")
        self.assertEqual(sorted(new), ["q_04_invert_binary_tree/Solution.java", "q_04_invert_binary_tree/problem.md",
                                       "utils/TreeNode.java"])
        self.assertIn("public class TreeNode {\n    public int val;", new["utils/TreeNode.java"])

    def test_a_node_differs_per_question_so_it_stays_with_it(self):
        new = self.start("clone graph", "m_11_graphs/q_06_clone_graph")
        self.assertEqual(sorted(new), ["Node.java", "Solution.java", "problem.md"])
        self.assertIn("import java.util.List;", new["Node.java"])

    def test_the_file_is_called_like_leetcodes_class(self):
        new = self.start("lru cache", "m_05_linked_list/q_11_lru_cache")
        self.assertEqual(sorted(new), ["LRUCache.java", "problem.md"])

    def test_with_its_test(self):
        self.command("flyto -t -n lru cache")
        self.landed_in("test/neetcode_250/m_05_linked_list/q_11_lru_cache")
        self.assertIn("public class Test {", self.project.read("test/neetcode_250/m_05_linked_list/q_11_lru_cache/Test.java"))

    def test_nothing_is_created_when_leetcode_does_not_answer(self):
        before = self.project.files()
        self.leetcode.unknown.add("lru-cache")
        self.says("flyto -n lru cache", "LeetCode doesn't know 'lru-cache'. Nothing was created.", code=1)
        for trouble in (500, 429, "hang up"):
            self.leetcode.trouble["/graphql"] = trouble
            self.says("solve reorder list", "could not get an answer from LeetCode", "Nothing was changed", code=1)
        self.assertEqual(self.project.files(), before)

    def test_premium_needs_a_login(self):
        before = self.project.files()
        self.command("solve meeting rooms ii")
        self.see("You're not signed in to LeetCode yet")
        self.see("Paste it here")
        self.press("C-c")
        self.landed_in("/")
        self.assertEqual(self.project.files(), before)
        self.project.sign_in()
        self.command("solve meeting rooms ii")
        self.see("The statement of meeting-rooms-ii")
        self.type(":qa")
        self.landed_in(f"{MAIN}/m_16_intervals/q_05_meeting_rooms_ii")


class Revise(TestCase):
    online = True

    def setUp(self):
        super().setUp()
        self.today = f"{datetime.date.today():%Y_%m_%d}"
        self.revision = f"{TWO_SUM}/revise/{self.today}_Revision.java"

    def test_a_blank_file_for_today(self):
        before = self.project.files()
        self.command("revise two sum")
        self.see(rf"The statement of Two Sum\..*│.*")
        self.see(f"│.*class _{self.today}_Revision")
        self.cursor_in(f"{self.today}_Revision.java")
        self.type("Areturn nums;", enter=False)
        self.press("Escape")
        self.type(":wqa")
        self.landed_in(f"{TWO_SUM}/revise")
        self.assertIn("return nums;", self.project.read(self.revision))
        self.command("compile")  # there, the commands are about this revision
        self.assertRegex(self.back(), f"✓ compiles.*{self.today}_Revision.java")
        after = self.project.files()
        self.command("revise")  # and this opens it again
        self.see("│.*return nums;")
        self.type(":qa")
        self.back()
        self.assertEqual(self.project.files(), after)
        self.assertEqual({path for path in after if after[path] != before.get(path)}, {self.revision})

    def test_what_cannot_be_revised(self):
        before = self.project.files()
        self.says("revise lru cache", "you haven't solved LRU Cache yet", "start it with: solve lru cache", code=1)
        self.says("revise MyLinkedList", "isn't in the NeetCode 250", code=1)
        self.says("revise binary search", "you haven't started any of these 14 questions yet", code=1)
        self.says("revise two smu", "did you mean: two sum", code=1)
        self.assertEqual(self.project.files(), before)

    def test_the_most_neglected_comes_first(self):
        printed = self.says("revise all", "8 started, by when you last revised them", code=1)
        rows = printed.strip().split("\n")[1:]
        self.assertTrue(rows[0].startswith("  never "), printed)
        self.assertRegex(rows[-1], "2026-02-02 +Reverse Linked List")


class YourOwn(TestCase):
    """solve -n: a variant of a question, or a question of your own"""

    online = True

    def test_a_variant(self):
        self.command("solve -n two sum/two pointers")
        self.see(r"The statement of Two Sum\..*│")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.landed_in(f"{TWO_SUM}/two_pointers")
        self.assertTrue(self.project.read(f"{TWO_SUM}/two_pointers/Solution.java").startswith(
            "package org.kdklearns.neetcode_250.m_01_arrays_and_hashing.q_04_two_sum.two_pointers;\n"))
        self.says("compile two sum/two pointers", "missing return statement")

    def test_a_question_that_is_not_in_the_list(self):
        self.command("solve -n linked list/my own thing")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.landed_in(f"{LISTS}/q_15_my_own_thing")  # after the last one of the list
        self.says("compile my own thing", "✓ compiles", code=0)

    def test_names_that_cannot_be_a_package(self):
        before = self.project.files()
        for name in ("3d", "class", "???"):
            self.says(f"solve -n 'two sum/{name}'", "doesn't work as a Java package name", code=1)
        self.says("solve -n", "what should the new one be called?", code=1)
        self.says("solve -n sum/fast", "so give the whole name", code=1)
        self.assertEqual(self.project.files(), before)
