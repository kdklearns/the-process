// crashed, 2 steps
// The test itself goes wrong, after the solution was fine.
//
//   > return 1;
//   ...
//   > return 1;
class Solution {
    int one() {
        return 1;
    }
}

class Test {
    public static void main(String[] args) {
        int[] none = {};
        System.out.println(new Solution().one());
        none[new Solution().one()] = 2;
    }
}
