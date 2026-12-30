# Attempts: Permutation in String

| # | When             | What   | Code    | Result          | Cases   | Your time | Runtime         | Memory             |
|---|------------------|--------|---------|-----------------|---------|-----------|-----------------|--------------------|
| 3 | 2026-11-12 15:57 | submit | website | ✓ Accepted      | 111/111 |           | 8 ms, beats 53% | 43.2 MB, beats 94% |
| 2 | 2026-11-12 15:53 | submit | website | ✗ Runtime Error | 17/111  |           |                 |                    |
| 1 | 2026-11-12 15:52 | submit | website | ✗ Wrong Answer  | 11/111  |           |                 |                    |

## 3: Accepted

[On LeetCode](https://leetcode.com/problems/permutation-in-string/submissions/2194533405/)

```text
Runtime: 8 ms, beats 53%

█
█
█
█
██▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
5 ms                                  765 ms
▲ you
```

> Follow-up: Can I check each window without comparing all 26 letter counts?

## 2: Runtime Error

[On LeetCode](https://leetcode.com/problems/permutation-in-string/submissions/2194531044/)

```text
Error:    java.lang.StringIndexOutOfBoundsException: Index 1 out of bounds for length 1
            at line 55, java.base/jdk.internal.util.Preconditions$1.apply
            at line 52, java.base/jdk.internal.util.Preconditions$1.apply
            at line 213, java.base/jdk.internal.util.Preconditions$4.apply
            at line 210, java.base/jdk.… (746 characters)
Line 10:  window[s2.charAt(i) - 'a']++;
Input:    s1 = "ab"
          s2 = "a"
Expected: false
```

**What fixed it**

```diff
 class Solution {
     public boolean checkInclusion(String s1, String s2) {
+        // edge case (S.O.A.B!)
+        if (s2.length() < s1.length()) {
+            return false;
+        }
         // using fixed array to store frequency of s1 chars
         int[] freq = markFrequency(s1);

         // window
         int[] window = new int[26];
         int k = s1.length();
         for (int i = 0; i < k; i++) {
             window[s2.charAt(i) - 'a']++;
         }

         // pre-slide check
         if (arraysAreEqual(freq, window)) {
             return true;
         }

         int left = 0;
         int right = k;
         while (right < s2.length()) {
             // decrease freq of leaving character (left)
             window[s2.charAt(left) - 'a']--;
             // increase freq of incoming character (right)
             window[s2.charAt(right) - 'a']++;

             // compare the two arrays, seeeyuhhhh
             if (arraysAreEqual(freq, window)) {
                 return true;
             }

             // slide the window
             left++;
             right++;
         }

         return false;
     }

     private int[] markFrequency(String s1) {
         int[] freq = new int[26];
         for (int i = 0; i < s1.length(); i++) {
             freq[s1.charAt(i) - 'a']++;
         }
         return freq;
     }

     private boolean arraysAreEqual(int[] freq, int[] window) {
         for (int i = 0; i < 26; i++) {
             if (freq[i] != window[i]) {
                 return false;
             }
         }
         return true;
     }
 }
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/permutation-in-string/submissions/2194530374/)

```text
Input:    s1 = "a"
          s2 = "ab"
Expected: true
Got:      false
```

**What you changed next**

```diff
@@ 7 unchanged lines @@
         int k = s1.length();
         for (int i = 0; i < k; i++) {
             window[s2.charAt(i) - 'a']++;
+        }
+        // pre-slide check
+        if (arraysAreEqual(freq, window)) {
+            return true;
         }

         int left = 0;
@@ 37 unchanged lines @@
```
