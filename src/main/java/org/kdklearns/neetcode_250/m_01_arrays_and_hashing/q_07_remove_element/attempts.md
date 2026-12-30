# Attempts: Remove Element

| # | When             | What   | Code              | Result         | Cases   | Your time | Runtime          | Memory             |
|---|------------------|--------|-------------------|----------------|---------|-----------|------------------|--------------------|
| 4 | 2026-12-30 18:52 | submit | revise 2026-12-30 | ✓ Accepted     | 116/116 | 14m 07s   | 0 ms, beats 100% | 42.8 MB, beats 72% |
| 3 | 2026-12-30 18:52 | run    | revise 2026-12-30 | ✓ Passed       | 2/2     | 13m 57s   |                  |                    |
| 2 | 2026-12-30 18:49 | run    | revise 2026-12-30 | ✗ Wrong Answer | 0/2     | 11m 48s   |                  |                    |
| 1 | 2026-11-03 20:22 | submit | website           | ✓ Accepted     | 116/116 |           | 0 ms, beats 100% | 42.8 MB, beats 71% |

## 4: Accepted

[On LeetCode](https://leetcode.com/problems/remove-element/submissions/2228178827/)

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

> piece of cake, really

## 2: Wrong Answer

```text
Input:    nums = [3,2,2,3]
          val = 3
Expected: [2,2]
Got:      [3,2]
```

**What fixed it**

```diff
 class Solution {
     public int removeElement(int[] nums, int val) {
         int count = getCount(nums, val);

         int left = 0;
         int right = nums.length - 1;

-        while (right > nums.length - count && left < right) {
+        while (right >= nums.length - count && left < right) {
             if (nums[right] == val) {
                 // move right pointer
                 right--;
             } else if (nums[left] == val) {
                 nums[left] = nums[right];
                 nums[right] = val;
                 // move both pointers
                 left++;
                 right--;
             } else {
                 // just move the left pointer ahead
                 left++;
             }
         }

         return nums.length - count;
     }

     private int getCount(int[] nums, int val) {
         int count = 0;
         for (int num: nums) {
             if (num == val) {
                 count++;
             }
         }
         return count;
     }

 }
```

## 1: Accepted

[On LeetCode](https://leetcode.com/problems/remove-element/submissions/2188675926/)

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
