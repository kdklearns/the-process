// deep, 102 steps of at most 500
// Recursion that never ends is stopped long before the stack is full.
//
//   > return down(n + 1) + 1;
//   Calls
//     … 96 more
//     down(96)
//     down(97)
//     down(98)
//     down(99)
//     down(100)
//     down(101)  ← here
//
//   n = 101
class Solution {
    int down(int n) {
        return down(n + 1) + 1;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().down(0);
    }
}
