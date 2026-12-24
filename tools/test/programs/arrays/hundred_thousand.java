// limit, 400 steps of at most 400
// Only the part around the index variable is shown.
//
//   > total += nums[i];
//   nums  = [… 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, … +99793
//                        ^i
//   total = 19503
//   i     = 198
class Solution {
    long sum(int[] nums) {
        long total = 0;
        for (int i = 0; i < nums.length; i++)
            total += nums[i];
        return total;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().sum(IntStream.range(0, 100_000).toArray()));
    }
}
