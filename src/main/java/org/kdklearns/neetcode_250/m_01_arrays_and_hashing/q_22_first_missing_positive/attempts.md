# Attempts: First Missing Positive

| # | When             | What   | Code    | Result         | Cases   | Your time | Runtime         | Memory             |
|---|------------------|--------|---------|----------------|---------|-----------|-----------------|--------------------|
| 4 | 2026-11-05 10:24 | submit | website | ✓ Accepted     | 183/183 |           | 2 ms, beats 87% | 85.4 MB, beats 45% |
| 3 | 2026-11-05 10:23 | submit | website | ✗ Wrong Answer | 171/183 |           |                 |                    |
| 2 | 2026-11-05 10:15 | submit | website | ✗ Wrong Answer | 152/183 |           |                 |                    |
| 1 | 2026-11-05 10:13 | submit | website | ✗ Wrong Answer | 151/183 |           |                 |                    |

## 4: Accepted

[On LeetCode](https://leetcode.com/problems/first-missing-positive/submissions/2189807470/)

```text
Runtime: 2 ms, beats 87%

 █
 █
 █
 █
██▁▁▁▁▁▁▁  ▁▁  ▁▁▂▅▃▁▁▁▁▁▁▁▁▁▁▁
1 ms                       31 ms
 ▲ you
```

> So many blunders even after knowing the solution! Cyclic sort.

## 3: Wrong Answer

[On LeetCode](https://leetcode.com/problems/first-missing-positive/submissions/2189806562/)

```text
Input:    nums = [2,1]
Expected: 3
Got:      2
```

**What fixed it**

```diff
 class Solution {
     public int firstMissingPositive(int[] nums) {
         int n = nums.length;

         // edge case
         if (n == 1) {
             return nums[0] == 1 ? 2 : 1;
         }

         for (int i = 0; i < n; i++) {
             if (i > 0 && nums[i] - 1 == i) {
                 continue;
             }

             // swapping array elements to their correct indexes
             while (nums[i] - 1 != i && nums[i] >= 1 && (nums[i] < n + 1) && (nums[i] != nums[nums[i] - 1])) {
                 int num1 = nums[i];
                 int num2 = nums[num1 - 1];
                 // swapping indexes
                 nums[i] = num2;
                 nums[num1 - 1] = num1;
             }
         }

         // re-iterating array to return first missing positive
         for (int i = 0; i < n; i++) {
             if (nums[i] - 1 != i) {
                 return i + 1;
             }
         }

-        return n;
+        return n + 1;
     }
 }
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/first-missing-positive/submissions/2189802282/)

```text
Input:    nums = [100000,3,4000,2,15,1,99999]
Expected: 4
Got:      2
```

**What you changed next**

```diff
@@ 7 unchanged lines @@
         }

         for (int i = 0; i < n; i++) {
-            if (i > 0 && nums[i - 1] == i) {
+            if (i > 0 && nums[i] - 1 == i) {
                 continue;
             }

@@ 20 unchanged lines @@
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/first-missing-positive/submissions/2189800955/)

```text
Input:    nums = [1]
Expected: 2
Got:      1
```

**What you changed next**

```diff
 class Solution {
     public int firstMissingPositive(int[] nums) {
         int n = nums.length;
+        // edge case
+        if (n == 1) {
+            return nums[0] == 1 ? 2 : 1;
+        }
         for (int i = 0; i < n; i++) {
             if (i > 0 && nums[i - 1] == i) {
                 continue;
@@ 22 unchanged lines @@
```
