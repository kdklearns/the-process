// finished, 8 steps
// The solution ends the program itself.
//
//   > if (x > 2) System.exit(3);
//   Calls
//     go(1)
//     go(2)
//     go(3)  ← here
//
//   x = 3
class Solution {
    void go(int x) {
        x++;
        if (x > 2) System.exit(3);
        go(x);
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().go(0);
    }
}
