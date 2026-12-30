# Attempts: Find K Closest Elements

| # | When             | What   | Code    | Result          | Cases | Your time | Runtime          | Memory             |
|---|------------------|--------|---------|-----------------|-------|-----------|------------------|--------------------|
| 2 | 2026-11-13 15:00 | submit | website | ✓ Accepted      | 70/70 |           | 13 ms, beats 37% | 46.4 MB, beats 99% |
| 1 | 2026-11-13 14:58 | submit | website | ✗ Runtime Error | 5/70  |           |                  |                    |

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/find-k-closest-elements/submissions/2195187463/)

```text
Runtime: 13 ms, beats 37%

  █
  █
  █
  █
▁▁█▃▁▁▃▂▁▁▁▁▁▁▁▁▁▁▁▂▁▁▁▂▁▁▁▁▁▁▁▁▁
0 ms                         65 ms
      ▲ you
```

> The intuition came without much struggle. Feeling blessed. Next: binary search for the best window start.

## 1: Runtime Error

[On LeetCode](https://leetcode.com/problems/find-k-closest-elements/submissions/2195186427/)

```text
Error:    java.lang.IndexOutOfBoundsException: Index 2 out of bounds for length 1
            at line 100, java.base/jdk.internal.util.Preconditions.outOfBounds
            at line 106, java.base/jdk.internal.util.Preconditions.outOfBoundsCheckIndex
            at line 302, java.base/jdk.internal.util.Preconditions.checkIndex
            at line 36… (436 characters)
Line 25:  window.remove(left);
Input:    arr = [1,1,1,10,10,10]
          k = 1
          x = 9
Expected: [10]
```

**What fixed it**

```diff
 class Solution {
     public List<Integer> findClosestElements(int[] arr, int k, int x) {
         List<Integer> window = new ArrayList<>();
         int[] absolute = new int[arr.length];
         // creating array to store absolute difference with x
         for (int i = 0; i < arr.length; i++) {
             absolute[i] = Math.abs(arr[i] - x);
         }

         // create a first window
         int currentSum = 0;
         for (int i = 0; i < k; i++) {
             currentSum += absolute[i];
             window.add(arr[i]);
         }

         // two pointers helping to slide window
         int left = 0;
         int right = k;
         int minSum = currentSum;
         while (right < arr.length) {
             currentSum += absolute[right] - absolute[left];
             if  (currentSum < minSum) {
                 minSum = currentSum;
-                window.remove(left);
+                window.removeFirst();
                 window.add(arr[right]);
             }
             left++;
             right++;
         }

         return window;
     }
 }
```
