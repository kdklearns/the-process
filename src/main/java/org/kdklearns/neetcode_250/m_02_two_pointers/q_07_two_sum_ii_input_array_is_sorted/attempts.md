# Attempts: Two Sum II - Input Array Is Sorted

| # | When             | What   | Code    | Result         | Cases | Your time | Runtime         | Memory             |
|---|------------------|--------|---------|----------------|-------|-----------|-----------------|--------------------|
| 2 | 2026-11-06 23:13 | submit | website | ✓ Accepted     | 26/26 |           | 2 ms, beats 98% | 47.9 MB, beats 59% |
| 1 | 2026-11-06 23:06 | submit | website | ✗ Wrong Answer | 25/26 |           |                 |                    |

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/two-sum-ii-input-array-is-sorted/submissions/2190867517/)

```text
Runtime: 2 ms, beats 98%

      ██
      ██
      ██
      ██
▁▁ ▁▁ ██ ▅▅ ▁▁ ▁▁ ▁▁ ▁▁
0  1  2  3  4  5  6  7 ms
      ▲ you
```

> Simple as the sunflower; I was over-engineering it, should cut on coffee lol

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/two-sum-ii-input-array-is-sorted/submissions/2190862550/)

```text
Input:    numbers = [-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-… (90,020 characters)
Expected: [29999,30000]
Got:      [29999,29999]
```

**What fixed it**

```diff
 class Solution {
     public int[] twoSum(int[] numbers, int target) {
-        /*
-        * Approach
-        * We either move the left or the right pointer based on how much closer either move brings us to the actual target sum.
-        *
-        * For example, if we move the left pointer, we calculate `sum1 = numbers[right] - numbers[left + 1]`
-        *
-        * Similarly, we calculate the sum, if we had moved the right pointer, `sum2 = numbers[right - 1] - numbers[left]`
-        *
-        * The sum closer to the target dictates, which pointer to be moved
-        * */
         int left = 0;
         int right = numbers.length - 1;

         while (left < right) {
-            if (numbers[left] + numbers[right] == target) {
+            int sum = numbers[left] + numbers[right];
+            if (sum == target) {
                 break;
-            }
-            int sum1 = numbers[right] + numbers[left + 1];
-            int sum2 = numbers[right - 1] + numbers[left];
-            int distance1 = Math.abs(sum1 - target);
-            int distance2 = Math.abs(sum2 - target);
-            if (distance1 < distance2) {
-                // moving left pointer will bring us closer to target
+            } else if (sum < target) {
                 left++;
             } else {
-                // moving right pointer will bring us closer to target
                 right--;
             }
         }

         return new int[] { left + 1, right + 1 };
     }
 }
```
