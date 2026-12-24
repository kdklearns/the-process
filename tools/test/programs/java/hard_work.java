// finished, 3 steps
// A lot of work inside Java's own code runs at full speed.
//
//   > return IntStream.range(0, n).asLongStream().sum();
//   n       = 1000000
//   numbers = [-2147482944, -2147472332, -2147466311, -2147466199, … +999996
class Solution {
    long go(int n) {
        int[] numbers = new Random(1).ints(n).toArray();
        Arrays.sort(numbers);
        return IntStream.range(0, n).asLongStream().sum();
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().go(1_000_000));
    }
}
