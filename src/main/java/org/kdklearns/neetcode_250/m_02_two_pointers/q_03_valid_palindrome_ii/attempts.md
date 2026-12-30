# Attempts: Valid Palindrome II

| # | When             | What   | Code    | Result         | Cases   | Your time | Runtime         | Memory             |
|---|------------------|--------|---------|----------------|---------|-----------|-----------------|--------------------|
| 4 | 2026-11-06 13:46 | submit | website | ✓ Accepted     | 477/477 |           | 5 ms, beats 40% | 46.7 MB, beats 97% |
| 3 | 2026-11-05 18:48 | submit | website | ✗ Wrong Answer | 203/477 |           |                 |                    |
| 2 | 2026-11-05 18:11 | submit | website | ✗ Wrong Answer | 382/477 |           |                 |                    |
| 1 | 2026-11-05 18:08 | submit | website | ✗ Wrong Answer | 191/477 |           |                 |                    |

## 4: Accepted

[On LeetCode](https://leetcode.com/problems/valid-palindrome-ii/submissions/2190581153/)

```text
Runtime: 5 ms, beats 40%

      ██
      ██
      ██ ▅▅
      ██ ██
▁▁ ▁▁ ██ ██ ▂▂ ▁▁
2  3  4  5  6  7 ms
         ▲ you
```

> After failed tries, saw the correct approach and built the algorithm.

## 3: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-palindrome-ii/submissions/2190075320/)

```text
Input:    s = "bebeb"
Expected: true
Got:      false
```

**The code that failed, before a rewrite**

```java
class Solution {
    public boolean validPalindrome(String s) {
        int[] frequency = mark(s);

        // if more than two characters have odd frequency, not a palindrome
        int countOdd = 0;
        for (int i = 0; i < 26; i++) {
            if (frequency[i] % 2 == 1) {
                countOdd++;
            }
        }

        if (countOdd == 1) {
            // this char must be placed in mid
            char c = '1';
            for (int i = 0; i < 26; i++) {
                if (frequency[i] == 1) {
                    c = (char) ('a' + i);
                    break;
                }
            }
            int index = s.indexOf(c);
            return index == s.length() / 2;
        } else if (countOdd == 2) {
            // no of chars to left of one should be equal to no of chars right of other
            char first = '1';
            char other = '1';
            for (int i = 0; i < 26; i++) {
                if (frequency[i] == 1) {
                    if (first == '1') {
                        first = (char) ('a' + i);
                    } else {
                        other = (char) ('a' + i);
                        break;
                    }
                }
            }
            int leftIndex = s.indexOf(first);
            int rightIndex = s.indexOf(other);
            int len = s.length();
            return (leftIndex + rightIndex == len - 1) && (leftIndex != 0 || leftIndex != len - 1) && (rightIndex != 0 && rightIndex != len - 1);
        } else return countOdd <= 2;
    }

    private int[] mark(String s) {
        int[] frequency = new int[26];

        for (int i = 0; i < s.length(); i++) {
            frequency[s.charAt(i) - 'a']++;
        }

        return frequency;
    }
}
```

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-palindrome-ii/submissions/2190055562/)

```text
Input:    s = "tebbem"
Expected: false
Got:      true
```

**The code that failed, before a rewrite**

```java
class Solution {
    public boolean validPalindrome(String s) {
        int[] frequency = mark(s);

        // if more than two characters have odd frequency, not a palindrome
        int countOdd = 0;
        for (int i = 0; i < 26; i++) {
            if (frequency[i] % 2 == 1) {
                countOdd++;
            }
            if (countOdd > 2) {
                return false;
            }
        }

        return true;
    }

    private int[] mark(String s) {
        int[] frequency = new int[26];

        for (int i = 0; i < s.length(); i++) {
            frequency[s.charAt(i) - 'a']++;
        }

        return frequency;
    }
}
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-palindrome-ii/submissions/2190054041/)

```text
Input:    s = "aba"
Expected: true
Got:      false
```

**What you changed next**

```diff
 class Solution {
     public boolean validPalindrome(String s) {
         int[] frequency = mark(s);
-        // if any character has odd frequency, not a palindrome
+        // if more than two characters have odd frequency, not a palindrome
+        int countOdd = 0;
         for (int i = 0; i < 26; i++) {
             if (frequency[i] % 2 == 1) {
+                countOdd++;
+            }
+            if (countOdd > 2) {
                 return false;
             }
         }
@@ 14 unchanged lines @@
```
