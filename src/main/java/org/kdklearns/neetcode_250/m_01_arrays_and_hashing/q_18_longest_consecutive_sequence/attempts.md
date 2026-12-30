# Attempts: Longest Consecutive Sequence

| # | When             | What   | Code    | Result         | Cases | Your time | Runtime          | Memory             |
|---|------------------|--------|---------|----------------|-------|-----------|------------------|--------------------|
| 5 | 2026-11-04 21:24 | submit | website | ✓ Accepted     | 85/85 |           | 33 ms, beats 33% | 94.9 MB, beats 72% |
| 4 | 2026-11-04 21:24 | submit | website | ✗ Wrong Answer | 84/85 |           |                  |                    |
| 3 | 2026-11-04 20:59 | submit | website | ✓ Accepted     | 85/85 |           | 85 ms, beats 5%  | 90.3 MB, beats 88% |
| 2 | 2026-11-04 20:58 | submit | website | ✗ Wrong Answer | 84/85 |           |                  |                    |
| 1 | 2026-11-04 20:52 | submit | website | ✗ Wrong Answer | 42/85 |           |                  |                    |

## 5: Accepted

[On LeetCode](https://leetcode.com/problems/longest-consecutive-sequence/submissions/2189460090/)

```text
Runtime: 33 ms, beats 33%

              █
              █
              █
             ▁█▂
▁▁▁▁▁▁ ▁▁▅▂▁▅███▄▄▃▁▁▁▁▁▁▁▁▁
3 ms                    58 ms
               ▲ you
```

> Finding the longest consecutive sequence in linear time without sorting felt new!
>
> It took longer than this: Clockify was off from 20:31 to 21:19.

## 4: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-consecutive-sequence/submissions/2189459784/)

```text
Input:    nums = []
Expected: 0
Got:      1
```

**What fixed it**

```diff
 class Solution {
     public int longestConsecutive(int[] nums) {
+        // edge case
+        if (nums.length == 0) {
+            return 0;
+        }
         Set<Integer> num_set = new HashSet<>();
         for (int num: nums) {
             num_set.add(num);
         }

         int longestSequence = 1;
         int currentSequence = 1;
         boolean iterate = false;
         for (int num: num_set) {
             if (!num_set.contains(num-1)) {
                 currentSequence = 1;
                 iterate = true;
             }

             while (iterate) {
                 if (num_set.contains(num + 1)) {
                     currentSequence++;
                 } else {
                     longestSequence = Math.max(longestSequence, currentSequence);
                     iterate = false;
                 }
                 num++;
             }
         }

         return longestSequence;
     }
 }
```

## 3: Accepted

[On LeetCode](https://leetcode.com/problems/longest-consecutive-sequence/submissions/2189442894/)

```text
Runtime: 85 ms, beats 5%

              █
              █
              █
             ▁█▂
▁▁▁▁▁▁ ▁▁▅▂▁▅███▄▄▃▁▁▁▁▁▁▁▁▁
3 ms                           71 ms
                                  ▲ you (off the chart)
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-consecutive-sequence/submissions/2189442283/)

```text
Input:    nums = []
Expected: 0
Got:      1
```

**What fixed it**

```diff
 class Solution {
     public int longestConsecutive(int[] nums) {
+        // edge case (seeeyuhhhhhhh 🫪)
+        if (nums.length == 0) {
+            return 0;
+        }
         Set<Integer> set = new TreeSet<>();
         for (int num: nums) {
             set.add(num);
         }

         int answer = 1;
         int sequence = 1;
         int prev = 0;
         boolean firstValue = true;
         for (int num: set) {
             if (firstValue) {
                 prev = num;
                 firstValue = false;
                 continue;
             }

             if (num == prev + 1) {
                 sequence++;
             } else {
                 answer = Math.max(answer, sequence);
                 sequence = 1;
             }
             prev = num;
         }

         return Math.max(answer, sequence);
     }
 }
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-consecutive-sequence/submissions/2189437896/)

```text
Input:    nums = [1,2,6,7,8]
Expected: 3
Got:      2
```

**What you changed next**

```diff
@@ 4 unchanged lines @@
             set.add(num);
         }

-        int sequence = 0;
+        int answer = 1;
+        int sequence = 1;
         int prev = 0;
         boolean firstValue = true;
         for (int num: set) {
             if (firstValue) {
                 prev = num;
                 firstValue = false;
-                sequence = 1;
                 continue;
             }
             if (num == prev + 1) {
                 sequence++;
+            } else {
+                answer = Math.max(answer, sequence);
+                sequence = 1;
+            }
                 prev = num;
-            } else {
-                break;
+        }
+        return Math.max(answer, sequence);
             }
         }
-        return sequence;
-    }
-}
```
