# Attempts: Valid Anagram

| # | When             | What   | Code    | Result         | Cases | Runtime         | Memory           |
|---|------------------|--------|---------|----------------|-------|-----------------|------------------|
| 2 | 2026-11-03 18:47 | submit | website | ✓ Accepted     | 56/56 | 2 ms, beats 99% | 44 MB, beats 59% |
| 1 | 2026-11-03 18:47 | submit | website | ✗ Wrong Answer | 52/56 |                 |                  |

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/valid-anagram/submissions/2188605478/)

```text
Runtime: 2 ms, beats 99%

    █ ▄
    █ █
    █▇█
   ▁███
▁▁▇████▄▁▁▁▁▁▁▄▄▇▆▇▅▃▂▂▁▁▁
0 ms                  25 ms
  ▲ you
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-anagram/submissions/2188605085/)

```text
Input:    s = "ab"
          t = "a"
Expected: false
Got:      true
```

**What fixed it**

```diff
 class Solution {
     public boolean isAnagram(String s, String t) {
+        // edge case
+        if (s.length() != t.length()) {
+            return false;
+        }
         int[] frequency = new int[26];
         char[] letters = s.toCharArray();

         // marking
         for (int i = 0; i < letters.length; i++) {
             char letter = letters[i];
             frequency[letter - 'a']++;
         }

         // de-marking
         char[] anagram = t.toCharArray();
         for (int i = 0; i < anagram.length; i++) {
             char letter = anagram[i];
             if (frequency[letter - 'a'] == 0) {
                 return false;
             }
             frequency[letter - 'a']--;
         }

         return true;
     }
 }
```
