// finished
// A lambda that several threads run at the same time
//
//   > return IntStream.range(0, n).parallel().map(x -> {
//   n = 300
class Solution {
    int go(int n) {
        return IntStream.range(0, n).parallel().map(x -> {
            int y = x * 2;
            return y;
        }).sum();
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().go(300));
    }
}
