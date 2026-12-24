// crashed, 7 steps
// With Java's code between the lambda and the method it's in
//
//   > return total + numbers.stream().map(x -> x / (x - 2)).reduce(0, Integer::sum);
//   ✗ ArithmeticException: / by zero
//   Calls
//     … 8 more
//     go([5, 2])
//     lambda in go(2)  ← here
//
//   x = 2
class Solution {
    int go(List<Integer> numbers) {
        int total = numbers.stream().map(x -> x + 1).reduce(0, Integer::sum);
        return total + numbers.stream().map(x -> x / (x - 2)).reduce(0, Integer::sum);
    }
}

class Test {
    public static void main(String[] args) {
        new Solution().go(List.of(5, 2));
    }
}
