// stuck, 1 step
// It prints without end, and only the end of that is kept.
//
//   > return 1;
class Solution {
    int one() {
        return 1;
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().one();
        while (true) System.out.println("spam spam spam");
    }
}
