"""The real LeetCode, only with check --live. To see if it still answers the way fake_leetcode.py does.

It uses your login for a few Runs of Two Sum, which don't show on your profile. It can't submit.
"""

import os
import pwd
import time
import unittest
from pathlib import Path

from harness import TestCase

LOGIN = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".config/the-process/leetcode_session"
SOLUTION = "main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution.java"


@unittest.skipUnless(os.environ.get("DSA_TEST_LIVE"), "only with --live")
class RealLeetCode(TestCase):
    def setUp(self):
        super().setUp()
        self.project.connect_to("https://leetcode.com")
        self.project.replace("tools/lib/neetcode/leetcode.py", '    headers = {\n',
                             '    assert "/submit/" not in url, "the tests never submit"\n    headers = {\n')

    def test_a_statement_and_its_starter_code(self):
        self.says("flyto -n linked list cycle", code=0)
        folder = "main/neetcode_250/m_05_linked_list/q_03_linked_list_cycle"
        statement = self.project.read(f"{folder}/problem.md")
        for text in ("# Linked List Cycle\n\n[LeetCode 141](https://leetcode.com/problems/linked-list-cycle/) · Easy\n",
                     "\n## Example 1\n\n![Linked List Cycle](https://assets.leetcode.com/",
                     ".png)\n\n```text\nInput: head = [3,2,0,-4], pos = 1\nOutput: true\n```\n\nExplanation: ",
                     "\n## Constraints\n\n- "):
            self.assertIn(text, statement)
        self.assertNotRegex(statement, r"</?\w+>|&\w+;")
        self.assertIn("    public boolean hasCycle(ListNode head) {\n", self.project.read(f"{folder}/Solution.java"))

    def test_a_login_that_is_not_valid(self):
        self.project.sign_in("not-a-login")
        self.says("stats two sum", "your login has probably expired", code=1)
        self.says("run -l two sum", "your LeetCode login has expired", code=1)

    @unittest.skipUnless(LOGIN.exists(), "you're not signed in")
    def test_runs_with_your_login(self):
        self.project.sign_in("")
        mine = self.project.path("home/.config/the-process/leetcode_session")
        mine.unlink()
        mine.symlink_to(LOGIN)
        self.says("run -l two sum", "✗ Wrong Answer  0/3 cases", "Input:    nums = [2,7,11,15]\n          target = 9",
                  "Expected: [0,1]", "Got:      [2,7,11,15]", code=1)
        time.sleep(8)  # LeetCode refuses Runs that come too fast
        self.project.replace(SOLUTION, "seen.put(target, nums.length);", "seen.put(target, nums[99]);")
        self.says("run -l two sum", "✗ Runtime Error", "java.lang.ArrayIndexOutOfBoundsException", "at line 9, Solution.twoSum",
                  "Line 9:   seen.put(target, nums[99]);", code=1)
        self.says("submit two sum", "the tests never submit", code=1)
        self.says("stats two sum", "# Attempts: Two Sum", "| run ", code=0)
