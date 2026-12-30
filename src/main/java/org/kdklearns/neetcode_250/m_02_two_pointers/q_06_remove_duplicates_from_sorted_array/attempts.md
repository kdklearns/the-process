# Attempts: Remove Duplicates from Sorted Array

| # | When             | What   | Code    | Result          | Cases   | Your time | Runtime         | Memory           |
|---|------------------|--------|---------|-----------------|---------|-----------|-----------------|------------------|
| 2 | 2026-11-06 19:51 | submit | website | ✓ Accepted      | 362/362 |           | 1 ms, beats 99% | 46 MB, beats 86% |
| 1 | 2026-11-06 19:46 | submit | website | ✗ Runtime Error | 2/362   |           |                 |                  |

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/remove-duplicates-from-sorted-array/submissions/2190741592/)

```text
Runtime: 1 ms, beats 99%

   ██
   ██
   ██
   ██
▁▁ ██ ▁▁ ▁▁ ▁▁
0  1  2  3  4 ms
   ▲ you
```

> Good question.

## 1: Runtime Error

[On LeetCode](https://leetcode.com/problems/remove-duplicates-from-sorted-array/submissions/2190738928/)

```text
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 1 out of bounds for length 1
            at line 9, Solution.removeDuplicates
Line 9:   while (nums[right] ==  nums[left]) {
Input:    nums = [1]
Expected: [1]
```

**What fixed it**

```diff
 class Solution {
     public int removeDuplicates(int[] nums) {
         int k = findUnique(nums);
         int left = 0;
         int right = 0;
         while (left < k && right < nums.length) {

             // moving right forward until the next greater
-            while (nums[right] ==  nums[left]) {
+            while (right < nums.length && nums[right] ==  nums[left]) {
                 right++;
+            }
+            // we have reached the end of the array
+            if (right == nums.length) {
+                break;
             }

             // now right is at the index of the just greater element
             int temp = nums[left + 1];
             nums[left + 1] = nums[right];
             nums[right] = temp;

             left++;
             right++;
         }

         return k;
     }

     private int findUnique(int[] nums) {
         int count = 1;
         for (int i = 1; i < nums.length; i++) {
             if (nums[i] != nums[i - 1]) {
                 count++;
             }
         }
         return count;
     }
 }
```
