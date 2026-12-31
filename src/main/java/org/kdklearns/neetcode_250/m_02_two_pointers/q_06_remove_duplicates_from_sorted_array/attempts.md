# Attempts: Remove Duplicates from Sorted Array

| # | When             | What   | Code              | Result          | Cases   | Your time | Runtime         | Memory             |
|---|------------------|--------|-------------------|-----------------|---------|-----------|-----------------|--------------------|
| 6 | 2026-12-31 18:41 | submit | revise 2026-12-31 | ✓ Accepted      | 362/362 | 30m 17s   | 2 ms, beats 8%  | 46.4 MB, beats 10% |
| 5 | 2026-12-31 18:41 | run    | revise 2026-12-31 | ✓ Passed        | 2/2     | 30m 06s   |                 |                    |
| 4 | 2026-12-31 18:37 | run    | revise 2026-12-31 | ✗ Runtime Error | 0/2     | 26m 33s   |                 |                    |
| 3 | 2026-12-31 18:35 | run    | revise 2026-12-31 | ✗ Wrong Answer  | 0/2     | 23m 54s   |                 |                    |
| 2 | 2026-11-06 19:51 | submit | website           | ✓ Accepted      | 362/362 |           | 1 ms, beats 99% | 46 MB, beats 86%   |
| 1 | 2026-11-06 19:46 | submit | website           | ✗ Runtime Error | 2/362   |           |                 |                    |

## 6: Accepted

[On LeetCode](https://leetcode.com/problems/remove-duplicates-from-sorted-array/submissions/2228890042/)

```text
Runtime: 2 ms, beats 8%

   ██
   ██
   ██
   ██
▁▁ ██ ▁▁ ▁▁ ▁▁
0  1  2  3  4 ms
      ▲ you
```

> enjoyed this one, not much of a struggle

## 4: Runtime Error

```text
Error:    java.lang.ArrayIndexOutOfBoundsException: Index 3 out of bounds for length 3
            at line 23, Solution.removeDuplicates
Line 23:  nums[l] = nums[r];
Input:    nums = [1,1,2]
Expected: [1,2]
```

**What fixed it**

```diff
 class Solution {
     public int removeDuplicates(int[] nums) {
         // Approach
         // Iterate the array once and count the number of unique elements
         // Initialize two pointers, both initially at the 1st index
         // Slide the right pointer until a uniquer element is foung and supply that value to the left pointer
         // Slide the left pointer by one as each unique value fills until the window, which is from 0 till
         // count - 1

         int count = getCount(nums);
         int l = 0;
         int r = 0;

-        while (l < count && r < nums.length) {
+        while (l < count - 1 && r < nums.length) {
             while (r < nums.length && nums[r] == nums[l]) {
                 r++;
             }
             // okay so nums[r] points at the next unique element
             // move the left pointer by one, and copy the value
             l++;
             nums[l] = nums[r];
         }

         return count;
     }

     private int getCount(int[] nums) {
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

## 3: Wrong Answer

```text
Input:    nums = [1,1,2]
Expected: [1,2]
Got:      [1,1]
```

**What you changed next**

```diff
@@ 11 unchanged lines @@
         int r = 0;

         while (l < count && r < nums.length) {
-            while (r < nums.length && nums[r] != nums[l]) {
+            while (r < nums.length && nums[r] == nums[l]) {
                 r++;
             }
             // okay so nums[r] points at the next unique element
@@ 19 unchanged lines @@
```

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
