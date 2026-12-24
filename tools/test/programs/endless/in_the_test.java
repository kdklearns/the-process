// stuck, 1 step
// The solution is done, and the test never is.
//
//   > return 1;
class Solution {
    int one() {
        return 1;
    }
}

class Test {
    public static void main(String[] args) throws Exception {
        new Solution().one();
        while (true) Thread.sleep(50);
    }
}
