// finished, 3 steps
// An exception that the test expects is no crash.
//
//   > if (n == 0) throw new IllegalStateException("zero");
//   n = 0
//
//   > if (n == 0) throw new IllegalStateException("zero");
//   n = 2
class Solution {
    int check(int n) {
        if (n == 0) throw new IllegalStateException("zero");
        return n;
    }
}

class Test {
    public static void main(String[] args) {
        try {
            new Solution().check(0);
        } catch (IllegalStateException e) {
            System.out.println("caught " + e.getMessage());
        }
        System.out.println(new Solution().check(2));
    }
}
