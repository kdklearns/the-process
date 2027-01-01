# Attempts: Contains Duplicate II

| #  | When             | What   | Code              | Result                | Cases | Your time                      | Runtime          | Memory              |
|----|------------------|--------|-------------------|-----------------------|-------|--------------------------------|------------------|---------------------|
| 18 | 2027-01-01 19:39 | submit | revise 2027-01-01 | ✓ Accepted            | 72/72 | 46m 10s [26m, 5m, 11m, 3m, 1m] | 33 ms, beats 36% | 105.3 MB, beats 68% |
| 17 | 2027-01-01 19:39 | run    | revise 2027-01-01 | ✓ Passed              | 3/3   | 46m 00s [26m, 5m, 11m, 3m, 1m] |                  |                     |
| 16 | 2027-01-01 19:35 | submit | revise 2027-01-01 | ✗ Runtime Error       | 3/72  | 44m 49s [26m, 5m, 11m, 3m]     |                  |                     |
| 15 | 2027-01-01 19:35 | run    | revise 2027-01-01 | ✓ Passed              | 3/3   | 44m 43s [26m, 5m, 11m, 2m]     |                  |                     |
| 14 | 2027-01-01 19:34 | submit | revise 2027-01-01 | ✗ Runtime Error       | 3/72  | 43m 30s [26m, 5m, 11m, 1m]     |                  |                     |
| 13 | 2027-01-01 19:34 | run    | revise 2027-01-01 | ✓ Passed              | 3/3   | 43m 24s [26m, 5m, 11m, 1m]     |                  |                     |
| 12 | 2027-01-01 17:51 | submit | revise 2027-01-01 | ✗ Time Limit Exceeded | 69/72 | 15m 57s                        |                  |                     |
| 11 | 2027-01-01 17:51 | run    | revise 2027-01-01 | ✓ Passed              | 3/3   | 15m 42s                        |                  |                     |
| 10 | 2027-01-01 17:45 | run    | revise 2027-01-01 | ✗ Runtime Error       | 2/3   | 10m 12s                        |                  |                     |
| 9  | 2027-01-01 17:43 | submit | revise 2027-01-01 | ✗ Wrong Answer        | 46/72 | 8m 12s                         |                  |                     |
| 8  | 2027-01-01 17:39 | submit | revise 2027-01-01 | ✗ Wrong Answer        | 56/72 | 3m 45s                         |                  |                     |
| 7  | 2027-01-01 17:39 | run    | revise 2027-01-01 | ✓ Passed              | 3/3   | 2m 28s                         |                  |                     |
| 6  | 2026-11-10 17:56 | submit | website           | ✓ Accepted            | 72/72 |                                | 33 ms, beats 38% | 104.6 MB, beats 75% |
| 5  | 2026-11-10 14:32 | submit | website           | ✗ Time Limit Exceeded | 69/72 |                                |                  |                     |
| 4  | 2026-11-10 14:30 | submit | website           | ✗ Wrong Answer        | 64/72 |                                |                  |                     |
| 3  | 2026-11-10 14:29 | submit | website           | ✗ Wrong Answer        | 62/72 |                                |                  |                     |
| 2  | 2026-11-10 13:45 | submit | website           | ✗ Wrong Answer        | 64/72 |                                |                  |                     |
| 1  | 2026-11-10 13:37 | submit | website           | ✗ Wrong Answer        | 56/72 |                                |                  |                     |

## 18: Accepted

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2229516637/)

```text
Runtime: 33 ms, beats 36%

                               █
                               █ ▁
                              ▂█▇█
                             ▂████▅
▁▁   ▁▁  ▁▁     ▁▁ ▁▁▁▁▁▁▃▇▆▃██████▆▄▄▃
0 ms                               38 ms
                                 ▲ you
```

> blunder after blunder, edge cases kept on getting the better of me!

## 16: Runtime Error

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2229513804/)

```text
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 1 out of bounds for length 1
            at line 10, Solution.containsNearbyDuplicate
Line 10:  if (window.contains(nums[i])) {
Input:    nums = [1]
          k = 1
Expected: false
```

**What fixed it**

```diff
 import java.util.Set;
 import java.util.HashSet;

 class Solution {
     public boolean containsNearbyDuplicate(int[] nums, int k) {
         Set<Integer> window = new HashSet<>();
-        for (int i = 0; i <= Math.min(k, nums.length); i++) {
+        for (int i = 0; i <= k && i < nums.length ; i++) {
             if (window.contains(nums[i])) {
                 return true;
             }
             window.add(nums[i]);
         }

         // num to be flushed
         int l = 0;
         // num to be inserted
         int r = k + 1;

         while (r < nums.length) {
             // remove first
             window.remove(nums[l]);
             if (window.contains(nums[r])) {
                 return true;
             }
             window.add(nums[r]);

             // move pointers
             l++;
             r++;
         }

         return false;
     }

 }
```

## 14: Runtime Error

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2229512793/)

```text
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 1 out of bounds for length 1
            at line 10, Solution.containsNearbyDuplicate
Line 10:  if (window.contains(nums[i])) {
Input:    nums = [1]
          k = 1
Expected: false
```

**What you changed next**

```diff
 import java.util.Set;
 import java.util.HashSet;

 class Solution {
     public boolean containsNearbyDuplicate(int[] nums, int k) {
         Set<Integer> window = new HashSet<>();
-        for (int i = 0; i <= k; i++) {
+        for (int i = 0; i <= Math.min(k, nums.length); i++) {
             if (window.contains(nums[i])) {
                 return true;
             }
             window.add(nums[i]);
         }

         // num to be flushed
         int l = 0;
         // num to be inserted
         int r = k + 1;

         while (r < nums.length) {
             // remove first
             window.remove(nums[l]);
             if (window.contains(nums[r])) {
                 return true;
             }
             window.add(nums[r]);

             // move pointers
             l++;
             r++;
         }

         return false;
     }

 }
```

## 12: Time Limit Exceeded

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2229444279/)

```text
Input:    nums = [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79,80,81,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,10… (588,909 characters)
Expected: false
```

**The code that failed, before a rewrite**

```java
class Solution {
    public boolean containsNearbyDuplicate(int[] nums, int k) {
        int l = 0;
        int r = 1;

        while (r < nums.length) {
            while (r < nums.length && r - l <= k) {
                if (nums[l] == nums[r]) {
                    return true;
                }
                r++;
            }
            l++;
            r = l + 1;
        }

        return false;
    }
}
```

## 10: Runtime Error

```text
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 6 out of bounds for length 6
            at line 10, Solution.containsNearbyDuplicate
Line 10:  if (nums[l] == nums[r]) {
Input:    nums = [1,2,3,1,2,3]
          k = 2
Expected: false
```

**What you changed next**

```diff
 class Solution {
     public boolean containsNearbyDuplicate(int[] nums, int k) {
         int l = 0;
         int r = 1;

         while (r < nums.length) {
-            while (r - l <= k) {
+            while (r < nums.length && r - l <= k) {
                 if (nums[l] == nums[r]) {
                     return true;
                 }
                 r++;
             }
             l++;
             r = l + 1;
         }

         return false;
     }
 }
```

## 9: Wrong Answer

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2229440282/)

```text
Input:    nums = [1,2,3,1,2,3]
          k = 2
Expected: false
Got:      true
```

**What you changed next**

```diff
 class Solution {
     public boolean containsNearbyDuplicate(int[] nums, int k) {
         int l = 0;
-        int r = 0;
+        int r = 1;

         while (r < nums.length) {
             while (r - l <= k) {
@@ 3 unchanged lines @@
                 r++;
             }
             l++;
-            r = l;
+            r = l + 1;
         }

         return false;
     }
 }
```

## 8: Wrong Answer

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2229437861/)

```text
Input:    nums = [99,99]
          k = 2
Expected: true
Got:      false
```

**What you changed next**

```diff
 class Solution {
     public boolean containsNearbyDuplicate(int[] nums, int k) {
         int l = 0;
-        int r = k;
+        int r = 0;

         while (r < nums.length) {
+            while (r - l <= k) {
             if (nums[l] == nums[r]) {
                 return true;
             }
+                r++;
+            }
             l++;
-            r++;
+            r = l;
         }

         return false;
     }
 }
```

## 6: Accepted

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2193153184/)

```text
Runtime: 33 ms, beats 38%

                               █
                               █ ▁
                              ▁███
                             ▁████▆
▁▁   ▁    ▁     ▁▁ ▁▁▁▁▁▁▃▇▆▃██████▇▅▄▃▂
0 ms                                39 ms
                                 ▲ you
```

> Took me on a trip, this one!

## 5: Time Limit Exceeded

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2193049098/)

```text
Input:    nums = [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79,80,81,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,10… (588,909 characters)
Expected: false
```

**The code that failed, before a rewrite**

```java
class Solution {
    public boolean containsNearbyDuplicate(int[] nums, int k) {
        // edge case, k = 0
        if (k == 0) {
            return false;
        }

        int n = nums.length;
        int l = 0;
        while (l <= n - 2) {
            int r = l + 1;
            while (r < n && r <= l + k) {
                if (nums[l] == nums[r]) {
                    return true;
                }
                r++;
            }
            l++;
        }
        return false;
    }
}
```

## 4: Wrong Answer

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2193047973/)

```text
Input:    nums = [0,1,2,3,2,5]
          k = 3
Expected: true
Got:      false
```

**What you changed next**

```diff
@@ 6 unchanged lines @@

         int n = nums.length;
         int l = 0;
-        int r = 1;
         while (l <= n - 2) {
+            int r = l + 1;
             while (r < n && r <= l + k) {
                 if (nums[l] == nums[r]) {
                     return true;
@@ 8 unchanged lines @@
```

## 3: Wrong Answer

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2193047562/)

```text
Input:    nums = [1,2,1]
          k = 0
Expected: false
Got:      true
```

**What you changed next**

```diff
 class Solution {
     public boolean containsNearbyDuplicate(int[] nums, int k) {
+        // edge case, k = 0
+        if (k == 0) {
+            return false;
+        }
         int n = nums.length;
         int l = 0;
         int r = 1;
@@ 12 unchanged lines @@
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2193024318/)

```text
Input:    nums = [99,99]
          k = 2
Expected: true
Got:      false
```

**The code that failed, before a rewrite**

```java
class Solution {
    public boolean containsNearbyDuplicate(int[] nums, int k) {
        // brute force lol
        int n = nums.length;
        for (int i = 0; i <= n - k - 1; i++) {
            for (int j = i + 1; j <= i + k; j++) {
                if (nums[i] == nums[j]) {
                    return true;
                }
            }
        }

        return false;
    }
}
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/contains-duplicate-ii/submissions/2193020320/)

```text
Input:    nums = [99,99]
          k = 2
Expected: true
Got:      false
```

**The code that failed, before a rewrite**

```java
class Solution {
    public boolean containsNearbyDuplicate(int[] nums, int k) {
        // fixing the window to be of length 'k'
        int left = 0;
        int right = k;
        while (right < nums.length) {
            if (nums[left] == nums[right]) {
                return true;
            }
            left++;
            right++;
        }

        return false;
    }
}
```
