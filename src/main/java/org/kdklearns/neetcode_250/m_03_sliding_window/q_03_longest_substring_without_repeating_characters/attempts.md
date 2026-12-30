# Attempts: Longest Substring Without Repeating Characters

| # | When             | What   | Code    | Result         | Cases     | Your time | Runtime          | Memory             |
|---|------------------|--------|---------|----------------|-----------|-----------|------------------|--------------------|
| 9 | 2026-11-12 14:58 | submit | website | ✓ Accepted     | 1036/1036 |           | 46 ms, beats 73% | 47.5 MB, beats 41% |
| 8 | 2026-11-12 14:47 | submit | website | ✗ Wrong Answer | 848/1036  |           |                  |                    |
| 7 | 2026-11-12 13:33 | submit | website | ✗ Wrong Answer | 692/1036  |           |                  |                    |
| 6 | 2026-11-12 13:25 | submit | website | ✗ Wrong Answer | 613/1036  |           |                  |                    |
| 5 | 2026-11-12 13:21 | submit | website | ✗ Wrong Answer | 551/1036  |           |                  |                    |
| 4 | 2026-11-12 13:05 | submit | website | ✓ Accepted     | 1036/1036 |           | 39 ms, beats 81% | 47.3 MB, beats 73% |
| 3 | 2026-11-10 18:54 | submit | website | ✗ Wrong Answer | 560/1036  |           |                  |                    |
| 2 | 2026-11-10 18:49 | submit | website | ✗ Wrong Answer | 513/1036  |           |                  |                    |
| 1 | 2026-11-10 18:43 | submit | website | ✗ Wrong Answer | 508/1036  |           |                  |                    |

## 9: Accepted

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2194499706/)

```text
Runtime: 46 ms, beats 73%

  █
  █
  █
▄██▇
████▃▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
9 ms                                  858 ms
 ▲ you
```

> (jump past the previous occurrence) I am just a dot floating in the sky...

## 8: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2194492886/)

```text
Input:    s = "bccddadcb"
Expected: 4
Got:      2
```

**What fixed it**

```diff
 class Solution {
     public int lengthOfLongestSubstring(String s) {
-        // Further optimizing the sliding window
         Map<Character, Integer> map = new HashMap<>();
         int left = 0;
         int right = 0;
         int max = 0;

         while (right < s.length()) {
             char ch = s.charAt(right);
-            if (!map.containsKey(ch)) {
-                max = Math.max(max, right - left + 1);
-            } else if (map.get(ch) >= left) {
+            if (map.containsKey(ch) && map.get(ch) >= left) {
                 left = map.get(ch) + 1;
             }
-            // put or update index
             map.put(ch, right);
+            max = Math.max(max, right - left + 1);
             right++;
         }

         return max;
     }
 }
```

## 7: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2194451733/)

```text
Input:    s = "baaabca"
Expected: 3
Got:      2
```

**What you changed next**

```diff
@@ 8 unchanged lines @@
         while (right < s.length()) {
             char ch = s.charAt(right);
             if (!map.containsKey(ch)) {
-                map.put(ch, right);
                 max = Math.max(max, right - left + 1);
-                right++;
-                continue;
+            } else if (map.get(ch) >= left) {
+                left = map.get(ch) + 1;
             }
-            // Case I - char at 'left' and 'right' are equal
-            if (s.charAt(left) == ch) {
-                // move left pointer ahead
-                left++;
-            } else {
-                // jump the left pointer ahead of last seen index of repeated character
-                // here's a catch though!
-                int previous = map.get(ch);
-                // here's the sneaky one
-                if (previous < left) {
-                    left++;
-                } else {
-                    left = previous + 1;
-                }
-            }
-            // update index of repeated character
+            // put or update index
             map.put(ch, right);
             right++;
         }
@@ 4 unchanged lines @@
```

## 6: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2194447192/)

```text
Input:    s = "baaabca"
Expected: 3
Got:      5
```

**What you changed next**

```diff
@@ 20 unchanged lines @@
                 left++;
             } else {
                 // jump the left pointer ahead of last seen index of repeated character
-                left = map.get(ch) + 1;
+                // here's a catch though!
+                int previous = map.get(ch);
+                // here's the sneaky one
+                if (previous < left) {
+                    left++;
+                } else {
+                    left = previous + 1;
+                }
             }

             // update index of repeated character
@@ 7 unchanged lines @@
```

## 5: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2194445018/)

```text
Input:    s = "eea"
Expected: 2
Got:      1
```

**What you changed next**

```diff
@@ 16 unchanged lines @@

             // Case I - char at 'left' and 'right' are equal
             if (s.charAt(left) == ch) {
-                // move both pointers ahead
+                // move left pointer ahead
                 left++;
-                right++;
             } else {
                 // jump the left pointer ahead of last seen index of repeated character
                 left = map.get(ch) + 1;
@@ 10 unchanged lines @@
```

## 4: Accepted

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2194436264/)

```text
Runtime: 39 ms, beats 81%

  █
  █
  █
▄██▇
████▃▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
9 ms                                  858 ms
 ▲ you
```

> Made me question my life choices. What in the world, bro!

## 3: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2193186734/)

```text
Input:    s = "mjvhmi"
Expected: 5
Got:      4
```

**The code that failed, before a rewrite**

```java
class Solution {
    public int lengthOfLongestSubstring(String s) {
        Map<Character, Integer> map = new HashMap<>();
        int start = 0;
        int answer = 0;
        for (int i = 0; i < s.length(); i++) {
            if (map.containsKey(s.charAt(i))) {
                int index = map.get(s.charAt(i));
                start = index == i - 1 ? i : i - 1;
            }
            map.put(s.charAt(i), i);
            if (i - start + 1 > answer) {
                answer = i - start + 1;
            }
        }

        return answer;
    }
}
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2193183495/)

```text
Input:    s = "1R1T7"
Expected: 4
Got:      3
```

**What you changed next**

```diff
@@ 3 unchanged lines @@
         int start = 0;
         int answer = 0;
         for (int i = 0; i < s.length(); i++) {
-            int index = i;
             if (map.containsKey(s.charAt(i))) {
-                index = map.get(s.charAt(i));
-                start = i;
+                int index = map.get(s.charAt(i));
+                start = index == i - 1 ? i : i - 1;
             }
-            map.put(s.charAt(i), index);
+            map.put(s.charAt(i), i);
             if (i - start + 1 > answer) {
                 answer = i - start + 1;
             }
@@ 5 unchanged lines @@
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/longest-substring-without-repeating-characters/submissions/2193180012/)

```text
Input:    s = "ccbbcc"
Expected: 2
Got:      3
```

**What you changed next**

```diff
@@ 3 unchanged lines @@
         int start = 0;
         int answer = 0;
         for (int i = 0; i < s.length(); i++) {
+            int index = i;
             if (map.containsKey(s.charAt(i))) {
-                int previousIndex = map.get(s.charAt(i));
-                start = previousIndex + 1;
+                index = map.get(s.charAt(i));
+                start = i;
             }
-            map.put(s.charAt(i), i);
+            map.put(s.charAt(i), index);
             if (i - start + 1 > answer) {
                 answer = i - start + 1;
             }
@@ 5 unchanged lines @@
```
