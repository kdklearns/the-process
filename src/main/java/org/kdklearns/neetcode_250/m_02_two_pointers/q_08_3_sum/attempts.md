# Attempts: 3Sum

| # | When             | What   | Code    | Result         | Cases   | Your time | Runtime          | Memory            |
|---|------------------|--------|---------|----------------|---------|-----------|------------------|-------------------|
| 4 | 2026-11-07 20:10 | submit | website | ✓ Accepted     | 316/316 |           | 49 ms, beats 15% | 59.9 MB, beats 9% |
| 3 | 2026-11-07 16:54 | submit | website | ✗ Wrong Answer | 133/316 |           |                  |                   |
| 2 | 2026-11-07 16:50 | submit | website | ✗ Wrong Answer | 47/316  |           |                  |                   |
| 1 | 2026-11-07 16:41 | submit | website | ✗ Wrong Answer | 133/316 |           |                  |                   |

## 4: Accepted

[On LeetCode](https://leetcode.com/problems/3sum/submissions/2191327239/)

```text
Runtime: 49 ms, beats 15%

 █
 █
 █
 █
▂█▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
7 ms                                 1065 ms
 ▲ you
```

> Made me scratch my brain cells.

## 3: Wrong Answer

[On LeetCode](https://leetcode.com/problems/3sum/submissions/2191232758/)

```text
Input:    nums = [1,2,0,1,0,0,0,0]
Expected: [[0,0,0]]
Got:      [[0,0,0],[0,0,0]]
```

**What fixed it**

```diff
 class Solution {
     public List<List<Integer>> threeSum(int[] nums) {
         // Approach: fix one index, then solve for the other two indexes like two sum
         List<List<Integer>> answer = new ArrayList<>();
         Arrays.sort(nums);
+        // test print
+        System.out.println("sorted: " + Arrays.toString(nums));

         for (int i = 0; i < nums.length; i++) {
             if (i > 0 && nums[i] == nums[i - 1]) {
                 continue;
             }

             int num1 = nums[i];
             int l = i + 1;
             int r = nums.length - 1;
             while (l < r) {
                 int sum = num1 + nums[l] + nums[r];
                 if (sum == 0) {
                     List<Integer> pair = new ArrayList<>();
                     pair.add(num1);
                     pair.add(nums[l]);
                     pair.add(nums[r]);
                     answer.add(pair);
-                    l++;
-                    r--;
+                    l = moveLeftPointer(nums, l);
+                    r = moveRightPointer(nums, l, r);
                 } else if (sum < 0) {
-                    // move to next unique value
-                    while (l + 1 < nums.length && nums[l + 1] == nums[l]) {
-                        l++;
-                    }
-                    l++;
+                    l = moveLeftPointer(nums, l);
                 } else {
-                    // move to next unique value
-                    while (r - 1 > l && nums[r - 1] == nums[r]) {
-                        r--;
-                    }
-                    r--;
+                    r = moveRightPointer(nums, l, r);
                 }
             }
         }
         return answer;
     }
+    private int moveLeftPointer(int[] nums, int l) {
+        // move to next unique value
+        while (l + 1 < nums.length && nums[l + 1] == nums[l]) {
+            l++;
 }
+        return l + 1;
+    }
+    private int moveRightPointer(int[] nums, int l, int r) {
+        // move to next unique value
+        while (r - 1 > l && nums[r - 1] == nums[r]) {
+            r--;
+        }
+        return r - 1;
+    }
+}
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/3sum/submissions/2191231052/)

```text
Input:    nums = [-100,-70,-60,110,120,130,160]
Expected: [[-100,-60,160],[-70,-60,130]]
Got:      []
```

**What you changed next**

```diff
@@ 23 unchanged lines @@
                     r--;
                 } else if (sum < 0) {
                     // move to next unique value
-                    while (l + 1 < nums.length && nums[l + 1] != nums[l]) {
+                    while (l + 1 < nums.length && nums[l + 1] == nums[l]) {
                         l++;
                     }
                     l++;
                 } else {
                     // move to next unique value
-                    while (r - 1 > l && nums[r - 1] != nums[r]) {
+                    while (r - 1 > l && nums[r - 1] == nums[r]) {
                         r--;
                     }
                     r--;
@@ 6 unchanged lines @@
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/3sum/submissions/2191227488/)

```text
Input:    nums = [1,2,0,1,0,0,0,0]
Expected: [[0,0,0]]
Got:      [[0,0,0],[0,0,0]]
```

**What you changed next**

```diff
@@ 22 unchanged lines @@
                     l++;
                     r--;
                 } else if (sum < 0) {
+                    // move to next unique value
+                    while (l + 1 < nums.length && nums[l + 1] != nums[l]) {
+                        l++;
+                    }
                     l++;
                 } else {
+                    // move to next unique value
+                    while (r - 1 > l && nums[r - 1] != nums[r]) {
+                        r--;
+                    }
                     r--;
                 }
             }
@@ 4 unchanged lines @@
```
