# Attempts: Minimum Window Substring

| # | When             | What   | Code    | Result         | Cases   | Your time | Runtime          | Memory             |
|---|------------------|--------|---------|----------------|---------|-----------|------------------|--------------------|
| 8 | 2026-11-13 22:52 | submit | website | ✓ Accepted     | 268/268 |           | 4 ms, beats 56%  | 45.1 MB, beats 68% |
| 7 | 2026-11-13 22:30 | submit | website | ✓ Accepted     | 268/268 |           | 23 ms, beats 24% | 47.2 MB, beats 23% |
| 6 | 2026-11-13 19:48 | submit | website | ✓ Accepted     | 268/268 |           | 171 ms, beats 6% | 47.3 MB, beats 19% |
| 5 | 2026-11-13 19:47 | submit | website | ✗ Wrong Answer | 257/268 |           |                  |                    |
| 4 | 2026-11-13 19:41 | submit | website | ✗ Wrong Answer | 237/268 |           |                  |                    |
| 3 | 2026-11-13 19:29 | submit | website | ✗ Wrong Answer | 135/268 |           |                  |                    |
| 2 | 2026-11-13 19:19 | submit | website | ✗ Wrong Answer | 128/268 |           |                  |                    |
| 1 | 2026-11-13 19:17 | submit | website | ✗ Wrong Answer | 84/268  |           |                  |                    |

## 8: Accepted

[On LeetCode](https://leetcode.com/problems/minimum-window-substring/submissions/2195453450/)

```text
Runtime: 4 ms, beats 56%

█
█
█
█ █▁
█▃██▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
3 ms                              235 ms
▲ you
```

> Finally, lmao. Are you happy now, LeetCode? Next up: full Unicode, apparently.

## 7: Accepted

[On LeetCode](https://leetcode.com/problems/minimum-window-substring/submissions/2195438056/)

```text
Runtime: 23 ms, beats 24%

█
█
█
█ █▁
█▃██▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
3 ms                              235 ms
   ▲ you
```

> There go the last few hairs. AI says swap the maps for fixed arrays. The nerve of this toaster.

## 6: Accepted

[On LeetCode](https://leetcode.com/problems/minimum-window-substring/submissions/2195332672/)

```text
Runtime: 171 ms, beats 6%

█
█
█
█ █▁
█▃██▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
3 ms                              235 ms
                            ▲ you
```

> This puppy cost me a few hairs. AI said to use a match counter and save indices. Easy for you to say, AI!

## 5: Wrong Answer

[On LeetCode](https://leetcode.com/problems/minimum-window-substring/submissions/2195332189/)

```text
Input:    s = "abc"
          t = "cba"
Expected: "abc"
Got:      "cba"
```

**What fixed it**

```diff
 class Solution {
     public String minWindow(String s, String t) {
         // edge case
         if (t.length() > s.length()) {
             return "";
         }

         // mark frequency of characters
         int[] freq = markCharacters(t, t.length());     // O(1)
         int[] window = markCharacters(s, t.length());   // O(1)

         // String s has t as the first substring itself
         if (substringMatches(freq, window)) {
-            return t;
+            return s.substring(0, t.length());
         }

         int left = 0;
         int right = t.length();
         StringBuilder substr = new StringBuilder();
         StringBuilder answer = null;
         build(s, substr, right);
         int minLength = Integer.MAX_VALUE;

         while (right < s.length()) {
             char ch = s.charAt(right);
             substr.append(ch);
             markWindow(window, ch);
             right++;

             while(left < right && substringMatches(freq, window)) {
                 // update length
                 if (right - left < minLength) {
                     minLength = right - left;
                     answer = new StringBuilder(substr);
                 }

                 // shrink from left
                 substr.deleteCharAt(0);
                 // adjusting window accordingly
                 char first = s.charAt(left);
                 if (first < 'a') {
                     window[first - 'A']--;
                 } else {
                     window[first - 'a' + 26]--;
                 }
                 left++;
             }
         }

         return answer != null ? answer.toString() : "";
     }

     private int[] markCharacters(String str, int length) {
         int[] window = new int[56];
         for (int i = 0; i < length; i++) {
             char ch = str.charAt(i);
             markWindow(window, ch);
         }
         return window;
     }

     private boolean substringMatches(int[] freq, int[] substr) {
         for (int i = 0; i < 52; i++) {
             if (freq[i] != 0 && substr[i] < freq[i]) {
                 return false;
             }
         }
         return true;
     }

     private void build(String s, StringBuilder sb, int length) {
         for (int i = 0; i < length; i++) {
             sb.append(s.charAt(i));
         }
     }

     private void markWindow(int[] window, char ch) {
         if (ch < 'a') {
             // uppercase
             window[ch - 'A']++;
         } else {
             // lowercase
             window[ch - 'a' + 26]++;
         }
     }
 }
```

## 4: Wrong Answer

[On LeetCode](https://leetcode.com/problems/minimum-window-substring/submissions/2195328546/)

```text
Input:    s = "abc"
          t = "ac"
Expected: "abc"
Got:      ""
```

**What you changed next**

```diff
@@ 28 unchanged lines @@

             while(left < right && substringMatches(freq, window)) {
                 // update length
-                if (right - left < substr.length()) {
-                    substr.deleteCharAt(0);
-                    if (substr.length() < minLength) {
-                        minLength = substr.length();
+                if (right - left < minLength) {
+                    minLength = right - left;
                         answer = new StringBuilder(substr);
-                    }
                 }

                 // shrink from left
+                substr.deleteCharAt(0);
+                // adjusting window accordingly
                 char first = s.charAt(left);
                 if (first < 'a') {
                     window[first - 'A']--;
@@ 44 unchanged lines @@
```

## 3: Wrong Answer

[On LeetCode](https://leetcode.com/problems/minimum-window-substring/submissions/2195321848/)

```text
Input:    s = "abc"
          t = "b"
Expected: "b"
Got:      "bc"
```

**What you changed next**

```diff
@@ 7 unchanged lines @@
         // mark frequency of characters
         int[] freq = markCharacters(t, t.length());     // O(1)
         int[] window = markCharacters(s, t.length());   // O(1)
-        // List<Character> window = new ArrayList<>();

         // String s has t as the first substring itself
         if (substringMatches(freq, window)) {
@@ 3 unchanged lines @@
         int left = 0;
         int right = t.length();
         StringBuilder substr = new StringBuilder();
+        StringBuilder answer = null;
         build(s, substr, right);
-        boolean matchFound = false;
+        int minLength = Integer.MAX_VALUE;

         while (right < s.length()) {
             char ch = s.charAt(right);
             substr.append(ch);
             markWindow(window, ch);
             right++;

             while(left < right && substringMatches(freq, window)) {
-                matchFound = true;
                 // update length
                 if (right - left < substr.length()) {
                     substr.deleteCharAt(0);
+                    if (substr.length() < minLength) {
+                        minLength = substr.length();
+                        answer = new StringBuilder(substr);
+                    }
                 }

                 // shrink from left
@@ 7 unchanged lines @@
             }
         }

-        return matchFound? substr.toString() : "";
+        return answer != null ? answer.toString() : "";
     }

     private int[] markCharacters(String str, int length) {
@@ 33 unchanged lines @@
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/minimum-window-substring/submissions/2195315567/)

```text
Input:    s = "ab"
          t = "b"
Expected: "b"
Got:      "ab"
```

**What you changed next**

```diff
@@ 24 unchanged lines @@
             char ch = s.charAt(right);
             substr.append(ch);
             markWindow(window, ch);
+            right++;

             while(left < right && substringMatches(freq, window)) {
                 matchFound = true;
                 // update length
-                if (right - left + 1 < substr.length()) {
+                if (right - left < substr.length()) {
                     substr.deleteCharAt(0);
                 }

@@ 6 unchanged lines @@
                 }
                 left++;
             }
-            right++;
         }

         return matchFound? substr.toString() : "";
@@ 36 unchanged lines @@
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/minimum-window-substring/submissions/2195314231/)

```text
Input:    s = "a"
          t = "b"
Expected: ""
Got:      "a"
```

**What you changed next**

```diff
@@ 18 unchanged lines @@
         int right = t.length();
         StringBuilder substr = new StringBuilder();
         build(s, substr, right);
+        boolean matchFound = false;

         while (right < s.length()) {
             char ch = s.charAt(right);
             substr.append(ch);
             markWindow(window, ch);

             while(left < right && substringMatches(freq, window)) {
+                matchFound = true;
                 // update length
                 if (right - left + 1 < substr.length()) {
                     substr.deleteCharAt(0);
@@ 11 unchanged lines @@
             right++;
         }

-        return substr.toString();
+        return matchFound? substr.toString() : "";
     }

     private int[] markCharacters(String str, int length) {
@@ 33 unchanged lines @@
```
