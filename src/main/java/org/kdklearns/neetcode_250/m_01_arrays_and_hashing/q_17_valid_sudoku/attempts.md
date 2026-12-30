# Attempts: Valid Sudoku

| # | When             | What   | Code    | Result         | Cases   | Your time | Runtime         | Memory             |
|---|------------------|--------|---------|----------------|---------|-----------|-----------------|--------------------|
| 3 | 2026-11-04 20:24 | submit | website | ✓ Accepted     | 507/507 |           | 2 ms, beats 92% | 45.9 MB, beats 51% |
| 2 | 2026-11-04 20:18 | submit | website | ✗ Wrong Answer | 487/507 |           |                 |                    |
| 1 | 2026-11-04 19:42 | submit | website | ✗ Wrong Answer | 473/507 |           |                 |                    |

## 3: Accepted

[On LeetCode](https://leetcode.com/problems/valid-sudoku/submissions/2189420784/)

```text
Runtime: 2 ms, beats 92%

   ██
   ██
   ██ ▅▅
   ██ ██
██ ██ ██ ██ ▂▂ ▁▁ ▁▁ ▁▁ ▁▁ ▁▁ ▁▁ ▂▂ ▃▃ ▆▆
1  2  3  4  5  6  7  8  9  10 11 12 13 14 ms
   ▲ you
```

> Have to learn the bit manipulation implementation as well

## 2: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-sudoku/submissions/2189416915/)

```text
Input:    board = [[".",".",".",".",".",".","5",".","."],[".",".",".",".",".",".",".",".","."],[".",".",".",".",".",".",".",".","."],["9","3",".",".","2",".","4",".","."],[".",".","7",".",".",".","3",".","."],[".",".",".",".",".",".",".",".","."],[".",".",".","3","4",".",".",".","."],[".",".",".",".",".","3",… (351 characters)
Expected: false
Got:      true
```

**What fixed it**

```diff
 class Solution {
     public boolean isValidSudoku(char[][] board) {
         int m = board.length;
         int n = board[0].length;

         // 9x9 row check
         for (int i = 0; i < m; i++) {
             boolean[] freq = new boolean[10];
             for (int j = 0; j < n; j++) {
                 if (board[i][j] == '.') {
                     continue;
                 }

                 int num = board[i][j] - '0';
                 if(freq[num]) {
                     return false;
                 }
                 freq[num] = true;
             }
         }

         // 9x9 col check
         for (int j = 0; j < n; j++) {
             boolean[] freq = new boolean[10];
             for (int i = 0; i < m; i++) {
                 if (board[i][j] == '.') {
                     continue;
                 }

                 int num = board[i][j] - '0';
                 if (freq[num]) {
                     return false;
                 }
                 freq[num] = true;
             }
         }

         // inner 3x3 checks
-        int row = 0, col = 0;
+        int row = 0;
         while (row < 9) {
+            int col = 0;
             while (col < 9) {
                 if (!innerMatrixValid(board, row, col)) {
                     return false;
                 }
                 col += 3;
             }
             row += 3;
         }

         return true;
     }

     private boolean innerMatrixValid(char[][] board, int row, int col) {
         boolean[] freq = new boolean[10];
         for (int i = row; i < row + 3; i++) {
             for (int j = col; j < col + 3; j++) {
                 if (board[i][j] == '.') {
                     continue;
                 }
                 int num = board[i][j] - '0';
                 if (freq[num]) {
                     return false;
                 }
                 freq[num] = true;
             }
         }
         return true;
     }
 }
```

## 1: Wrong Answer

[On LeetCode](https://leetcode.com/problems/valid-sudoku/submissions/2189393814/)

```text
Input:    board = [[".",".",".",".","5",".",".","1","."],[".","4",".","3",".",".",".",".","."],[".",".",".",".",".","3",".",".","1"],["8",".",".",".",".",".",".","2","."],[".",".","2",".","7",".",".",".","."],[".","1","5",".",".",".",".",".","."],[".",".",".",".",".","2",".",".","."],[".","2",".","9",".",".",… (351 characters)
Expected: false
Got:      true
```

**What you changed next**

```diff
 class Solution {
     public boolean isValidSudoku(char[][] board) {
         int m = board.length;
         int n = board[0].length;

-        // row check
+        // 9x9 row check
         for (int i = 0; i < m; i++) {
             boolean[] freq = new boolean[10];
             for (int j = 0; j < n; j++) {
@@ 9 unchanged lines @@
             }
         }

-        // col check
+        // 9x9 col check
         for (int j = 0; j < n; j++) {
             boolean[] freq = new boolean[10];
             for (int i = 0; i < m; i++) {
@@ 9 unchanged lines @@
             }
         }

+        // inner 3x3 checks
+        int row = 0, col = 0;
+        while (row < 9) {
+            while (col < 9) {
+                if (!innerMatrixValid(board, row, col)) {
+                    return false;
+                }
+                col += 3;
+            }
+            row += 3;
+        }
+        return true;
+    }
+    private boolean innerMatrixValid(char[][] board, int row, int col) {
+        boolean[] freq = new boolean[10];
+        for (int i = row; i < row + 3; i++) {
+            for (int j = col; j < col + 3; j++) {
+                if (board[i][j] == '.') {
+                    continue;
+                }
+                int num = board[i][j] - '0';
+                if (freq[num]) {
+                    return false;
+                }
+                freq[num] = true;
+            }
+        }
         return true;
     }
 }
```
