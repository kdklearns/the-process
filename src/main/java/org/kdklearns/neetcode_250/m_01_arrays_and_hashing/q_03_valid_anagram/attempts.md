# Attempts: Valid Anagram

| # | When             | What   | Code              | Result         | Cases | Your time | Runtime         | Memory             |
|---|------------------|--------|-------------------|----------------|-------|-----------|-----------------|--------------------|
| 5 | 2026-12-29 22:35 | submit | revise 2026-12-29 | ✓ Accepted     | 56/56 | 7:30      | 4 ms, beats 90% | 43.6 MB, beats 87% |
| 4 | 2026-12-29 22:32 | submit | revise 2026-12-29 | ✗ Wrong Answer | 52/56 | 4:49      |                 |                    |
| 3 | 2026-12-29 22:32 | run    | revise 2026-12-29 | ✓ Passed       | 2/2   | 4:37      |                 |                    |
| 2 | 2026-11-03 18:47 | submit | website           | ✓ Accepted     | 56/56 |           | 2 ms, beats 99% | 44 MB, beats 59%   |
| 1 | 2026-11-03 18:47 | submit | website           | ✗ Wrong Answer | 52/56 |           |                 |                    |

## 5: Accepted

[On LeetCode](https://leetcode.com/problems/valid-anagram/submissions/2227591471/)

```text
Runtime: 4 ms, beats 90%

    █ ▃
    █ █
    █▇█
   ▁███
▁▁▇████▃▁▁▁▁▁▁▅▄▇▆▇▅▃▂▁▁▁▁
0 ms                  25 ms
    ▲ you
```

## 4: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-anagram/submissions/2227589367/)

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
         char[] freq = new char[26];

         for (int i = 0; i < s.length(); i++) {
             freq[s.charAt(i) - 'a']++;
         }

         for (int i = 0; i < t.length(); i++) {
             char ch = t.charAt(i);
             if (freq[ch - 'a'] > 0) {
                 freq[ch - 'a']--;
             } else {
                 return false;
             }
         }

         return true;
     }
 }
```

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
