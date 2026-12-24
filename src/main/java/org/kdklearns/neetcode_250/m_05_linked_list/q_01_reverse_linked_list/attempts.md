# Attempts: Reverse Linked List

| # | When             | What   | Code              | Result          | Cases | Runtime          | Memory             |
|---|------------------|--------|-------------------|-----------------|-------|------------------|--------------------|
| 5 | 2026-12-23 20:14 | submit | revise 2026-12-23 | ✓ Accepted      | 28/28 | 0 ms, beats 100% | 43.5 MB, beats 78% |
| 4 | 2026-12-23 20:14 | run    | revise 2026-12-23 | ✓ Passed        | 3/3   |                  |                    |
| 3 | 2026-12-05 10:12 | submit | website           | ✓ Accepted      | 28/28 | 0 ms, beats 100% | 43.8 MB, beats 44% |
| 2 | 2026-12-05 09:39 | submit | website           | ✓ Accepted      | 28/28 | 1 ms, beats 3%   | 44.3 MB, beats 5%  |
| 1 | 2026-12-05 09:08 | submit | website           | ✗ Compile Error |       |                  |                    |

## 5: Accepted

[On LeetCode](https://leetcode.com/problems/reverse-linked-list/submissions/2223371103/)

```text
Runtime: 0 ms, beats 100%

██
██
██
██
██ ▁▁ ▁▁ ▁▁ ▁▁
0  1  2  3  4 ms
▲ you
```

## 3: Accepted

[On LeetCode](https://leetcode.com/problems/reverse-linked-list/submissions/2209718375/)

```text
Runtime: 0 ms, beats 100%

██
██
██
██
██ ▁▁ ▁▁ ▁▁ ▁▁
0  1  2  3  4 ms
▲ you
```

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/reverse-linked-list/submissions/2209701551/)

```text
Runtime: 1 ms, beats 3%

██
██
██
██
██ ▁▁ ▁▁ ▁▁ ▁▁
0  1  2  3  4 ms
   ▲ you
```

## 1: Compile Error

[On LeetCode](https://leetcode.com/problems/reverse-linked-list/submissions/2209689172/)

```text
Error: Line 16: error: missing return statement
           }
           ^
```

**The code that failed, before a rewrite**

```java
class Solution {
    private int length = 0;

    public ListNode reverseList(ListNode head) {
        ListNode tail = getTail(head);
    }

    private ListNode getTail(ListNode head) {
        while (head.next != null) {
            head = head.next;
        }
        return head;
    }
}
```
