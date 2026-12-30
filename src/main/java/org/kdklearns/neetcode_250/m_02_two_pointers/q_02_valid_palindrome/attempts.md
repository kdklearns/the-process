# Attempts: Valid Palindrome

| # | When             | What   | Code              | Result         | Cases   | Your time | Runtime         | Memory             |
|---|------------------|--------|-------------------|----------------|---------|-----------|-----------------|--------------------|
| 7 | 2026-12-28 10:31 | submit | revise 2026-12-28 | ✓ Accepted     | 494/494 |           | 4 ms, beats 46% | 44.1 MB, beats 42% |
| 6 | 2026-12-28 10:31 | run    | revise 2026-12-28 | ✓ Passed       | 3/3     |           |                 |                    |
| 5 | 2026-11-05 17:58 | submit | website           | ✓ Accepted     | 492/492 |           | 2 ms, beats 99% | 43.9 MB, beats 52% |
| 4 | 2026-11-05 17:54 | submit | website           | ✗ Wrong Answer | 487/492 |           |                 |                    |
| 3 | 2026-11-05 17:47 | submit | website           | ✗ Wrong Answer | 487/492 |           |                 |                    |
| 2 | 2026-11-05 17:26 | submit | website           | ✓ Accepted     | 492/492 |           | 4 ms, beats 46% | 46 MB, beats 18%   |
| 1 | 2026-11-05 17:19 | submit | website           | ✗ Wrong Answer | 467/492 |           |                 |                    |

## 7: Accepted

[On LeetCode](https://leetcode.com/problems/valid-palindrome/submissions/2226334551/)

```text
Runtime: 4 ms, beats 46%

█
█
█
█   ▂
█▁▁▂█▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
1 ms                                   131 ms
 ▲ you
```

## 5: Accepted

[On LeetCode](https://leetcode.com/problems/valid-palindrome/submissions/2190049594/)

```text
Runtime: 2 ms, beats 99%

█
█
█
█   ▂
█▁▁▂█▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
1 ms                                   131 ms
▲ you
```

> Checking whether uppercase and lowercase characters match correctly was nice.

## 4: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-palindrome/submissions/2190047308/)

```text
Input:    s = "0P"
Expected: false
Got:      true
```

**What fixed it**

```diff
 class Solution {
     public boolean isPalindrome(String s) {
         int l = 0;
         int r = s.length() - 1;

         while (l < r) {
             char left = s.charAt(l);
             char right = s.charAt(r);

             boolean isLeftValid = false;
             boolean isRightValid = false;

             if (left - 'a' >= 0 && left - 'a' < 26) {
                 isLeftValid = true;
             } else if (left - 'A' >= 0 && left - 'A' < 26) {
+                left += 32;
                 isLeftValid = true;
             } else if (left - '0' >= 0 && left - '0' <= 9) {
                 isLeftValid = true;
             }

             if (!isLeftValid) {
                 l++;
                 continue;
             }

             if (right - 'a' >= 0 && right - 'a' < 26) {
                 isRightValid = true;
             } else if (right - 'A' >= 0 && right - 'A' < 26) {
+                right += 32;
                 isRightValid = true;
             } else if (right - '0' >= 0 && right - '0' <= 9) {
                 isRightValid = true;
             }

             if (!isRightValid) {
                 r--;
                 continue;
             }

             if (left == right) {
                 l++;
                 r--;
-            } else if (left > right && left - 32 == right) {
-                l++;
-                r--;
-            } else if (left < right && left + 32 == right) {
-                l++;
-                r--;
             } else {
                 return false;
             }
         }

         return true;
     }
 }
```

## 3: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-palindrome/submissions/2190044200/)

```text
Input:    s = "0P"
Expected: false
Got:      true
```

**What you changed next**

```diff
@@ 35 unchanged lines @@
                 continue;
             }

-            if (left == right || Math.abs(left - right) == 32) {
+            if (left == right) {
+                l++;
+                r--;
+            } else if (left > right && left - 32 == right) {
+                l++;
+                r--;
+            } else if (left < right && left + 32 == right) {
                 l++;
                 r--;
             } else {
@@ 7 unchanged lines @@
```

## 2: Accepted

[On LeetCode](https://leetcode.com/problems/valid-palindrome/submissions/2190034382/)

```text
Runtime: 4 ms, beats 46%

█
█
█
█   ▂
█▁▁▂█▂▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁
1 ms                                   131 ms
 ▲ you
```

> Used extra space; will try constant space next.

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-palindrome/submissions/2190031431/)

```text
Input:    s = "0P"
Expected: false
Got:      true
```

**What fixed it**

```diff
 class Solution {
     public boolean isPalindrome(String s) {
         // converting to lowercase
         s = s.toLowerCase();
         char[] letters = s.toCharArray();

         // adding only alphabets
         List<Character> valid = new ArrayList<>();
         for (int i = 0; i < letters.length; i++) {
             char c = letters[i];
             if (c - 'a' >= 0 && c - 'a' < 26) {
+                valid.add(c);
+            } else if (c - '0' >= 0 && c - '0' <= 9) { // just to make code read-able
                 valid.add(c);
             }
         }

         // checking whether they are validromes
         int r = valid.size() - 1;
         int l = 0;
         while (l < r) {
             if (!valid.get(l).equals(valid.get(r))) {
                 return false;
             }
             l++;
             r--;
         }

         return true;
     }
 }
```
