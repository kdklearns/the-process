// limit, 400 steps of at most 400
// Java calls the lambda more than a million times.
//
//   > Arrays.sort(numbers, (a, b) -> Integer.compare(a, b));
//   Calls
//     … 4 more
//     smallest([-1155869325, 431529176…)
//     lambda in smallest(431529176, -1155869325)  ← here
class Solution {
    int smallest(Integer[] numbers) {
        Arrays.sort(numbers, (a, b) -> Integer.compare(a, b));
        return numbers[0];
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().smallest(new Random(1).ints(100_000).boxed().toArray(Integer[]::new)));
    }
}
