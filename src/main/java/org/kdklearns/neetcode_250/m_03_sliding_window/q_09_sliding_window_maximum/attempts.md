# Attempts: Sliding Window Maximum

| # | When             | What   | Code    | Result          | Cases | Your time | Runtime          | Memory              |
|---|------------------|--------|---------|-----------------|-------|-----------|------------------|---------------------|
| 8 | 2026-11-14 17:37 | submit | website | ✓ Accepted      | 53/53 |           | 41 ms, beats 15% | 142.9 MB, beats 78% |
| 7 | 2026-11-14 15:24 | submit | website | ✗ Wrong Answer  | 21/53 |           |                  |                     |
| 6 | 2026-11-14 11:52 | submit | website | ✓ Accepted      | 53/53 |           | 483 ms, beats 5% | 157.8 MB, beats 7%  |
| 5 | 2026-11-14 11:50 | submit | website | ✗ Wrong Answer  | 34/53 |           |                  |                     |
| 4 | 2026-11-14 11:26 | submit | website | ✗ Wrong Answer  | 44/53 |           |                  |                     |
| 3 | 2026-11-14 11:05 | submit | website | ✗ Wrong Answer  | 23/53 |           |                  |                     |
| 2 | 2026-11-14 11:00 | submit | website | ✗ Wrong Answer  | 23/53 |           |                  |                     |
| 1 | 2026-11-14 10:54 | submit | website | ✗ Runtime Error | 2/53  |           |                  |                     |

## 8: Accepted

[On LeetCode](https://leetcode.com/problems/sliding-window-maximum/submissions/2195907921/)

```text
Runtime: 41 ms, beats 15%

         █
         █
         █▃
         ██
▁▁▁▁▁▁▁▂███▂▃▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
1 ms                         98 ms
             ▲ you
```

> Watched a video to understand the algorithm and pseudocode. Follow-up: What if the window size changes while numbers stream in?

## 7: Wrong Answer

[On LeetCode](https://leetcode.com/problems/sliding-window-maximum/submissions/2195847255/)

```text
Input:    nums = [1,-1]
          k = 1
Expected: [1,-1]
Got:      [1,1]
```

**What fixed it**

```diff
 class Solution {
     public int[] maxSlidingWindow(int[] nums, int k) {
         Deque<Integer> window = buildWindow(nums, k);

         // allot an answer array, and it's index to store maximum's
         int[] answer = new int[nums.length - k + 1];
         int index = 0;

         // init pointers to slide window
         int left = 0;
         int right = k - 1;

         while (right < nums.length) {
+            // Step 1: remove expired elements, that don't belong to the window
+            while (!window.isEmpty() && window.peekFirst() < left) {
+                window.pollFirst();
+            }
             // incoming number for current window
             int incoming = nums[right];
-            // get ridda, like snoop said
-            removeSmaller(window, incoming);
-            // now add insert into the window
-            window.offerLast(incoming);
-            // update answer, with current maximum, seeeeyuhhhh 🗣️
-            answer[index] = window.peekFirst();
-            // update index, and slide window
+            // Step 2: get ridda, like snoop said
+            removeSmaller(window, nums, incoming);
+            // Step 3: now add insert into the window
+            window.offerLast(right);
+            // Step 4: update answer, with current maximum, seeeeyuhhhh 🗣️
+            answer[index] = nums[window.peekFirst()];
+            // update index, slide window
             index++;
             left++;
             right++;
         }

         return answer;
     }

     private Deque<Integer> buildWindow(int[] nums, int k) {
         /** Algorith to populate deque window
          * For each num, firstly poll all elements from the end, less than or equal to num
          * If num is smaller than the last queue element, simply add
          * In this manner, we are able to build a sorted queue with descending order
          */
         Deque<Integer> window = new ArrayDeque<>();
         for (int i = 0; i < k - 1; i++) {
             int num = nums[i];
             // first poll all smaller elements
-            removeSmaller(window, num);
-            // finally, offer num into the window
-            window.offerLast(num);
+            removeSmaller(window, nums, num);
+            // finally, offer index of num into the window
+            window.offerLast(i);
         }

         return window;
     }

-    private void removeSmaller(Deque<Integer> deque, int num) {
-        while (!deque.isEmpty() && deque.peekLast() <= num) {
+    private void removeSmaller(Deque<Integer> deque, int[] nums,  int num) {
+        while (!deque.isEmpty() && nums[deque.peekLast()] <= num) {
             deque.pollLast();
         }
     }
 }
```

## 6: Accepted

[On LeetCode](https://leetcode.com/problems/sliding-window-maximum/submissions/2195738979/)

```text
Runtime: 483 ms, beats 5%

         █
         █
         █▃
         ██
▁▁▁▁▁▁▁▂███▂▃▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
1 ms                                122 ms
                                        ▲ you (off the chart)
```

> Failed enough tests with `TreeSet` to rethink the approach. Switched to a `TreeMap` to track duplicates. LeetCode AI suggested a monotonic deque for linear time.

## 5: Wrong Answer

[On LeetCode](https://leetcode.com/problems/sliding-window-maximum/submissions/2195737759/)

```text
Input:    nums = [9,10,9,-7,-4,-8,2,-6]
          k = 5
Expected: [10,10,9,2]
Got:      [10,10,9,9]
```

**What fixed it**

```diff
 class Solution {
     public int[] maxSlidingWindow(int[] nums, int k) {
         /**
          * INTUITION
          * For the first window, create a sorted hashmap (TreeMap)
          * Each time the window, slides, update frequency of old, or add new elements
          * We can keep track of the current maximum for a window, using both the array and hashmap
          */

         TreeMap<Integer, Integer> window = buildWindow(nums, k);
         int current_max = window.lastKey();

         int[] answer = new int[nums.length - k + 1];
         answer[0] = current_max;

         int left = 0;
         int right = k;
         int i = 1;


         while (right < nums.length) {
             // decrement frequency of outgoing num
             int freq_l = window.get(nums[left]);
             if (freq_l > 1) {
                 freq_l--;
-                window.put(nums[i], freq_l);
+                window.put(nums[left], freq_l);
             } else {
                 window.remove(nums[left]);
             }

             // increment freq of incoming num
             window.putIfAbsent(nums[right], 0);
             window.put(nums[right], window.get(nums[right]) + 1);

             // store current window's max value in answer
             answer[i] = window.lastKey();

             // update index, slide window
             i++;
             left++;
             right++;
         }

         return answer;
     }

     private TreeMap<Integer, Integer> buildWindow(int[] nums, int k) {
         TreeMap<Integer, Integer> window = new TreeMap();
         for (int i = 0; i < k; i++) {
             window.putIfAbsent(nums[i], 0);
             window.put(nums[i], window.get(nums[i]) + 1);
         }
         return window;
     }
 }
```

## 4: Wrong Answer

[On LeetCode](https://leetcode.com/problems/sliding-window-maximum/submissions/2195723576/)

```text
Input:    nums = [-7,-8,7,5,7,1,6,0]
          k = 4
Expected: [7,7,7,7,7]
Got:      [7,7,7,6,7]
```

**The code that failed, before a rewrite**

```java
class Solution {
    public int[] maxSlidingWindow(int[] nums, int k) {
        /**
         * INTUITION
         * For the first window, create a sorted hashset (TreeSet)
         * Each time the window, slides, remove the outgoing and add the incoming element to the set
         * We can keep track of the current maximum for a window, using both the array and hashset
         */

        TreeSet<Integer> window = buildWindow(nums, k);
        int[] answer = new int[nums.length - k + 1];

        int left = 0;
        int right = k - 1;
        int i = 0;

        int current_max;

        while (right < nums.length) {
            // update window
            window.add(nums[left]);
            window.add(nums[right]);

            // find max for this window
            current_max = window.last();
            answer[i] = current_max;

            // remove left element
            window.remove(nums[left]);

            // update index, slide window
            i++;
            left++;
            right++;
        }

        return answer;
    }

    private TreeSet<Integer> buildWindow(int[] nums, int k) {
        TreeSet<Integer> window = new TreeSet<>();
        for (int i = 1; i < k - 1; i++) {
            window.add(nums[i]);
        }
        return window;
    }
}
```

## 3: Wrong Answer

[On LeetCode](https://leetcode.com/problems/sliding-window-maximum/submissions/2195712230/)

```text
Input:    nums = [1,3,1,2,0,5]
          k = 3
Expected: [3,3,2,5]
Got:      [3,3,1,5]
```

**What you changed next**

```diff
@@ 7 unchanged lines @@
          */

         TreeSet<Integer> window = buildWindow(nums, k);
-        int current_max = window.last();
         int[] answer = new int[nums.length - k + 1];
-        answer[0] = current_max;

         int left = 0;
-        int right = k;
-        int i = 1;
+        int right = k - 1;
+        int i = 0;
+        int current_max;

         while (right < nums.length) {
-            int outgoing = nums[left];
-            int incoming = nums[right];
+            // update window
+            window.add(nums[left]);
+            window.add(nums[right]);

-            // checking whether the outgoing element was the max
-            if (outgoing == current_max) {
-                window.pollLast();
-                // update current_max post removal
-                if (!window.isEmpty()) {
+            // find max for this window
                     current_max = window.last();
-                } else {
-                    current_max = Integer.MIN_VALUE;
-                }
-            }
-            // checking whether incoming element is greater than current_max
-            if (incoming > current_max) {
-                current_max = incoming;
-                window.add(incoming);
-            }
-            // safely add current_max for this iteration
             answer[i] = current_max;

-            // update index, move pointers and slide window
+            // remove left element
+            window.remove(nums[left]);
+            // update index, slide window
             i++;
             left++;
             right++;
@@ 4 unchanged lines @@

     private TreeSet<Integer> buildWindow(int[] nums, int k) {
         TreeSet<Integer> window = new TreeSet<>();
-        for (int i = 0; i < k; i++) {
+        for (int i = 1; i < k - 1; i++) {
             window.add(nums[i]);
         }
         return window;
     }
 }
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/sliding-window-maximum/submissions/2195710112/)

```text
Input:    nums = [7,2,4]
          k = 2
Expected: [7,4]
Got:      [7,7]
```

**What you changed next**

```diff
@@ 23 unchanged lines @@
             // checking whether the outgoing element was the max
             if (outgoing == current_max) {
                 window.pollLast();
+                // update current_max post removal
+                if (!window.isEmpty()) {
+                    current_max = window.last();
+                } else {
+                    current_max = Integer.MIN_VALUE;
             }
-            // if set got empty post removal
-            if (window.isEmpty()) {
-                current_max = Integer.MIN_VALUE;
             }

             // checking whether incoming element is greater than current_max
@@ 25 unchanged lines @@
```

## 1: Runtime Error

[On LeetCode](https://leetcode.com/problems/sliding-window-maximum/submissions/2195706502/)

```text
Error:    java.util.NoSuchElementException
            at line 1638, java.base/java.util.TreeMap.key
            at line 310, java.base/java.util.TreeMap.lastKey
            at line 404, java.base/java.util.TreeSet.last
            at line 27, Solution.maxSlidingWindow
Line 27:  current_max = window.last();
Input:    nums = [1,-1]
          k = 1
Expected: [1,-1]
```

**What you changed next**

```diff
@@ 23 unchanged lines @@
             // checking whether the outgoing element was the max
             if (outgoing == current_max) {
                 window.pollLast();
-                current_max = window.last();
+            }
+            // if set got empty post removal
+            if (window.isEmpty()) {
+                current_max = Integer.MIN_VALUE;
             }

             // checking whether incoming element is greater than current_max
@@ 25 unchanged lines @@
```
