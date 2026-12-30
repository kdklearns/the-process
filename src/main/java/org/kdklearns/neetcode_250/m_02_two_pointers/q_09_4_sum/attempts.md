# Attempts: 4Sum

| # | When             | What   | Code    | Result         | Cases   | Your time | Runtime          | Memory             |
|---|------------------|--------|---------|----------------|---------|-----------|------------------|--------------------|
| 3 | 2026-11-07 21:07 | submit | website | ✓ Accepted     | 295/295 |           | 23 ms, beats 17% | 45.4 MB, beats 30% |
| 2 | 2026-11-07 20:59 | submit | website | ✗ Wrong Answer | 292/295 |           |                  |                    |
| 1 | 2026-11-07 20:49 | submit | website | ✗ Wrong Answer | 208/295 |           |                  |                    |

## 3: Accepted

[On LeetCode](https://leetcode.com/problems/4sum/submissions/2191395113/)

```text
Runtime: 23 ms, beats 17%

    █
    █
    █
    █
▂▃▁▃██▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
1 ms                                 165 ms
     ▲ you
```

> Made me scratch my soul.

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/4sum/submissions/2191387526/)

```text
Input:    nums = [1000000000,1000000000,1000000000,1000000000]
          target = -294967296
Expected: []
Got:      [[1000000000,1000000000,1000000000,1000000000]]
```

**What fixed it**

```diff
 class Solution {
     public List<List<Integer>> fourSum(int[] nums, int target) {
         // fix one index, and treat the remaining as the 3Sum problem
         int n = nums.length;
         Arrays.sort(nums);
         List<List<Integer>> answer = new ArrayList<>();

         int i = 0;
         while (i < n) {
-            int num1 = nums[i];
+            long num1 = nums[i];
             int j = i + 1;
             while (j <= n - 3) {
-                int num2 = nums[j];
-                int sum = target - num1 - num2;
+                long num2 = nums[j];
+                long sum = target - num1 - num2;
                 int left = j + 1;
                 int right = n - 1;
                 while(left < right) {
-                    int num3 = nums[left];
-                    int num4 = nums[right];
+                    long num3 = nums[left];
+                    long num4 = nums[right];
                     if (num3 + num4 == sum) {
                         List<Integer> pair = new ArrayList<>();
-                        pair.add(num1);
-                        pair.add(num2);
-                        pair.add(num3);
-                        pair.add(num4);
+                        pair.add((int)num1);
+                        pair.add((int)num2);
+                        pair.add((int)num3);
+                        pair.add((int)num4);
                         answer.add(pair);
                         // update left and right pointer
                         left = moveLeftPointer(nums, left, right);
                         right = moveRightPointer(nums, left, right);
                     } else if (num3 + num4 < sum) {
                         // move left pointer to increase net sum
                         left = moveLeftPointer(nums, left, right);
                     } else {
                         // move right pointer to decrease net sum
                         right = moveRightPointer(nums, left, right);
                     }
                 }
                 // move j to the next unique value
                 j = moveLeftPointer(nums, j, n);
             }
             // move i to the next unique value son
             i = moveLeftPointer(nums, i, n);
         }

         return answer;
     }

     private int moveLeftPointer(int[] nums, int left, int right) {
         while (left + 1 < right && nums[left + 1] == nums[left]) {
             left++;
         }
         return left + 1;
     }

     private int moveRightPointer(int[] nums, int left, int right) {
         while (right - 1 > left && nums[right - 1] == nums[right]) {
             right--;
         }
         return right - 1;
     }
 }
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/4sum/submissions/2191377060/)

```text
Input:    nums = [0,0,0,0]
          target = 0
Expected: [[0,0,0,0]]
Got:      []
```

**What you changed next**

```diff
@@ 4 unchanged lines @@
         Arrays.sort(nums);
         List<List<Integer>> answer = new ArrayList<>();

-        for (int i = 0; i < n; i++) {
+        int i = 0;
+        while (i < n) {
             int num1 = nums[i];
             int j = i + 1;
-            while (j < n - 3) {
+            while (j <= n - 3) {
                 int num2 = nums[j];
                 int sum = target - num1 - num2;
                 int left = j + 1;
@@ 22 unchanged lines @@
                 // move j to the next unique value
                 j = moveLeftPointer(nums, j, n);
             }
+            // move i to the next unique value son
+            i = moveLeftPointer(nums, i, n);
         }

         return answer;
@@ 16 unchanged lines @@
```
