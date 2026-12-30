# Attempts: Merge Sorted Array

| # | When             | What   | Code    | Result          | Cases | Your time | Runtime          | Memory             |
|---|------------------|--------|---------|-----------------|-------|-----------|------------------|--------------------|
| 3 | 2026-11-06 16:20 | submit | website | ✓ Accepted      | 63/63 |           | 0 ms, beats 100% | 42.8 MB, beats 95% |
| 2 | 2026-11-06 15:44 | submit | website | ✓ Accepted      | 63/63 |           | 1 ms, beats 23%  | 43.3 MB, beats 41% |
| 1 | 2026-11-06 15:40 | submit | website | ✗ Runtime Error | 4/63  |           |                  |                    |

## 3: Accepted

[On LeetCode](https://leetcode.com/problems/merge-sorted-array/submissions/2190645174/)

```text
Runtime: 0 ms, beats 100%

██
██
██
██
██ ▁▁ ▁▁ ▁▁ ▇▇
0  1  2  3  4 ms
▲ you
```

> In place, starting from the end and comparing larger values, was easier.

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/merge-sorted-array/submissions/2190630366/)

```text
Runtime: 1 ms, beats 23%

██
██
██
██
██ ▁▁ ▁▁ ▁▁ ▇▇
0  1  2  3  4 ms
   ▲ you
```

> Son of a biscuit, indexing gave me so much hell.

## 1: Runtime Error

[On LeetCode](https://leetcode.com/problems/merge-sorted-array/submissions/2190628630/)

```text
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 1 out of bounds for length 1
            at line 18, Solution.merge
Line 18:  if ((l < m && nums1[l] <= nums2[r]) || r >= n) {
Input:    nums1 = [2,0]
          m = 1
          nums2 = [1]
          n = 1
Expected: [1,2]
```

**What fixed it**

```diff
 class Solution {
     public void merge(int[] nums1, int m, int[] nums2, int n) {
         // edge cases
         if (m == 0) {
             for (int i = 0; i < n; i++) {
                 nums1[i] = nums2[i];
             }
             return;
-        } else if (n == 0) {
-            return;
         }

         List<Integer> merged = new ArrayList<>();
         int l = 0;
         int r = 0;

         while (l + r < m + n) {
-            if ((l < m && nums1[l] <= nums2[r]) || r >= n) {
+            if ((l < m && r < n && nums1[l] <= nums2[r]) || r >= n) {
                 merged.add(nums1[l]);
                 l++;
-            } else if ((nums2[r] < nums1[l]) || l >= m) {
+            } else if (l >= m || nums2[r] < nums1[l]) {
                 merged.add(nums2[r]);
                 r++;
             }
         }

         for (int i = 0; i < m + n; i++) {
             nums1[i] = merged.get(i);
         }
     }
 }
```
