# Attempts: Contains Duplicate II

| # | When             | What   | Code    | Result                | Cases | Your time | Runtime          | Memory              |
|---|------------------|--------|---------|-----------------------|-------|-----------|------------------|---------------------|
| 6 | 2026-11-10 17:56 | submit | website | ✓ Accepted            | 72/72 |           | 33 ms, beats 38% | 104.6 MB, beats 75% |
| 5 | 2026-11-10 14:32 | submit | website | ✗ Time Limit Exceeded | 69/72 |           |                  |                     |
| 4 | 2026-11-10 14:30 | submit | website | ✗ Wrong Answer        | 64/72 |           |                  |                     |
| 3 | 2026-11-10 14:29 | submit | website | ✗ Wrong Answer        | 62/72 |           |                  |                     |
| 2 | 2026-11-10 13:45 | submit | website | ✗ Wrong Answer        | 64/72 |           |                  |                     |
| 1 | 2026-11-10 13:37 | submit | website | ✗ Wrong Answer        | 56/72 |           |                  |                     |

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
