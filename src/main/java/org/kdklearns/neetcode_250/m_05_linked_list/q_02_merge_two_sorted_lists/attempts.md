# Attempts: Merge Two Sorted Lists

| # | When             | What   | Code              | Result          | Cases   | Runtime          | Memory             |
|---|------------------|--------|-------------------|-----------------|---------|------------------|--------------------|
| 7 | 2026-12-24 09:53 | submit | revise 2026-12-23 | ✓ Accepted      | 208/208 | 0 ms, beats 100% | 43.8 MB, beats 52% |
| 6 | 2026-12-24 09:50 | run    | revise 2026-12-23 | ✓ Passed        | 3/3     |                  |                    |
| 5 | 2026-12-23 21:43 | submit | revise 2026-12-23 | ✓ Accepted      | 208/208 | 0 ms, beats 100% | 43.9 MB, beats 33% |
| 4 | 2026-12-23 21:41 | run    | revise 2026-12-23 | ✓ Passed        | 3/3     |                  |                    |
| 3 | 2026-12-23 21:07 | run    | revise 2026-12-23 | ✗ Runtime Error | 1/3     |                  |                    |
| 2 | 2026-12-23 20:50 | run    | revise 2026-12-23 | ✗ Runtime Error | 1/3     |                  |                    |
| 1 | 2026-12-05 14:49 | submit | website           | ✓ Accepted      | 208/208 | 0 ms, beats 100% | 43.7 MB, beats 52% |

## 7: Accepted

[On LeetCode](https://leetcode.com/problems/merge-two-sorted-lists/submissions/2223691306/)

```text
Runtime: 0 ms, beats 100%

██
██
██
██ ▂▂
██ ██ ▁▁ ▁▁ ▁▁
0  1  2  3  4 ms
▲ you
```

## 5: Accepted

[On LeetCode](https://leetcode.com/problems/merge-two-sorted-lists/submissions/2223431516/)

```text
Runtime: 0 ms, beats 100%

██
██
██
██ ▂▂
██ ██ ▁▁ ▁▁ ▁▁
0  1  2  3  4 ms
▲ you
```

## 3: Runtime Error

```text
Error:    java.lang.NullPointerException: Cannot read field "val" because "<parameter1>" is null
            at line 19, Solution.mergeTwoLists
Line 19:  if (list1.val <= list2.val) {
Input:    list1 = []
          list2 = []
Expected: []
```

**What fixed it**

```diff
 class Solution {
     public ListNode mergeTwoLists(ListNode list1, ListNode list2) {
+        // edge case
+        if (list1 == null) {
+            return list2;
+        } else if (list2 == null) {
+            return list1;
+        }
        // An extra meausre, to avoid the null head pointer check each time while looping
        ListNode head = null;
        if (list1.val <= list2.val) {
            head = list1;
            list1 = list1.next;
        } else {
            head = list2;
            list2 = list2.next;
        }

        // our dynamic mover node
        ListNode tail = head;

        while (list1 != null && list2 != null) {
            if (list1.val <= list2.val) {
                 tail.next = list1;
                 list1 = list1.next;
            } else {
                 tail.next = list2;
                 list2 = list2.next;
            }

            // moving the tail itself
            tail = tail.next;
        }

        tail.next = list1 != null ? list1 : (list2 != null ? list2 : null);

        return head;
     }
 }
```

## 2: Runtime Error

```text
Error:    java.lang.NullPointerException: Cannot read field "val" because "<parameter1>" is null
            at line 19, Solution.mergeTwoLists
Line 19:  if (list1.val <= list2.val) {
Input:    list1 = []
          list2 = []
Expected: []
```

*Same code as the next attempt.*

## 1: Accepted

[On LeetCode](https://leetcode.com/problems/merge-two-sorted-lists/submissions/2209877274/)

```text
Runtime: 0 ms, beats 100%

██
██
██
██ ▂▂
██ ██ ▁▁ ▁▁ ▁▁
0  1  2  3  4 ms
▲ you
```
