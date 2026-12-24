// finished, 25 steps
// Rows and columns, with brackets around the cell at [r][c]
//
//   > scores[r][c] = -100;
//   grid   =
//     [x] 1  0
//      0  1  1
//   scores =
//     [1] 2  3
//      4  5  6
//   marked = 0
//   r      = 0
//   c      = 0
//   ...
//   > marked++;
//   grid   =
//     [x] 1  0
//      0  1  1
//   scores =
//     [-100]    2     3
//         4     5     6
class Solution {
    int mark(char[][] grid, int[][] scores) {
        int marked = 0;
        for (int r = 0; r < grid.length; r++) {
            for (int c = 0; c < grid[0].length; c++) {
                if (r == c) {
                    grid[r][c] = 'x';
                    scores[r][c] = -100;
                    marked++;
                }
            }
        }
        return marked;
    }
}

class Test {
    public static void main(String[] args) {
        char[][] grid = {"110".toCharArray(), "011".toCharArray()};
        System.out.println(new Solution().mark(grid, new int[][]{{1, 2, 3}, {4, 5, 6}}));
    }
}
