// limit, 300 steps of at most 300
// It never reaches another line.
//
//   > while (true);
//
//   > while (true);
class Solution {
    void go() {
        while (true);
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().go();
    }
}
