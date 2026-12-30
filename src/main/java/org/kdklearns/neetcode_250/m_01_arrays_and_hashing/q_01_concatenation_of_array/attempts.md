# Attempts: Concatenation of Array

| # | When             | What   | Code              | Result          | Cases | Your time | Runtime         | Memory             |
|---|------------------|--------|-------------------|-----------------|-------|-----------|-----------------|--------------------|
| 6 | 2026-12-28 08:58 | submit | revise 2026-12-24 | ✓ Accepted      | 92/92 | 7m 06s    | 2 ms, beats 9%  | 46.7 MB, beats 33% |
| 5 | 2026-12-28 08:58 | run    | revise 2026-12-24 | ✓ Passed        | 2/2   | 7m 06s    |                 |                    |
| 4 | 2026-12-28 08:55 | run    | revise 2026-12-24 | ✗ Wrong Answer  | 1/2   | 7m 06s    |                 |                    |
| 3 | 2026-12-28 08:53 | run    | revise 2026-12-24 | ✗ Runtime Error | 0/2   | 7m 06s    |                 |                    |
| 2 | 2026-12-24 17:53 | run    | revise 2026-12-24 | ✗ Wrong Answer  | 1/2   |           |                 |                    |
| 1 | 2026-11-03 17:46 | submit | website           | ✓ Accepted      | 92/92 |           | 1 ms, beats 97% | 46.5 MB, beats 83% |

## 6: Accepted

[On LeetCode](https://leetcode.com/problems/concatenation-of-array/submissions/2226288306/)

```text
Runtime: 2 ms, beats 9%

   ██
   ██
   ██
   ██
▁▁ ██ ▄▄ ▁▁ ▁▁
0  1  2  3  4 ms
      ▲ you
```

## 4: Wrong Answer

```text
Input:    nums = [1,3,2,1]
Expected: [1,3,2,1,1,3,2,1]
Got:      [1,3,2,1,1,2,3,1]
```

**The code that failed, before a rewrite**

```java
class Solution {
    public int[] getConcatenation(int[] nums) {
        int n = nums.length * 2;
        int[] answer = new int[n];

        for (int i = 0; i < n; i++) {
            answer[i] = i < n / 2 ? nums[i] : nums[n - i - 1];
        }

        return answer;
    }
}
```

## 3: Runtime Error

```text
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 3 out of bounds for length 3
            at line 9, Solution.getConcatenation
Line 9:   answer[i] = i < n / 2 ? nums[i] : nums[n - i];
Input:    nums = [1,2,1]
Expected: [1,2,1,1,2,1]
```

**What you changed next**

```diff
@@ 3 unchanged lines @@
         int[] answer = new int[n];

         for (int i = 0; i < n; i++) {
-            answer[i] = i < n / 2 ? nums[i] : nums[n - i];
+            answer[i] = i < n / 2 ? nums[i] : nums[n - i - 1];
         }

         return answer;
     }
 }
```

## 2: Wrong Answer

```text
Input:    nums = [1,3,2,1]
Expected: [1,3,2,1,1,3,2,1]
Got:      [1,3,2,1,1,2,3,1]
```

**What you changed next**

```diff
@@ 3 unchanged lines @@
         int[] answer = new int[n];

         for (int i = 0; i < n; i++) {
-            answer[i] = i < n / 2 ? nums[i] : nums[n - i - 1];
+            answer[i] = i < n / 2 ? nums[i] : nums[n - i];
         }

         return answer;
     }
 }
```

## 1: Accepted

[On LeetCode](https://leetcode.com/problems/concatenation-of-array/submissions/2188565925/)

```text
Runtime: 1 ms, beats 97%

   ██
   ██
   ██
   ██
▁▁ ██ ▄▄ ▁▁ ▁▁
0  1  2  3  4 ms
   ▲ you
```
