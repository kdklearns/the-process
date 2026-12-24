// crashed, 3 steps
// Java's own code throws it, and your line is shown.
//
//   > return none.get(0);
//   ✗ IndexOutOfBoundsException: Index 0 out of bounds for length 0
//   none = []
class Solution {
    int first() {
        List<Integer> none = new ArrayList<>();
        return none.get(0);
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().first();
    }
}
