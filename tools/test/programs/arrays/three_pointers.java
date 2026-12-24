// finished, 25 steps
// Three index variables in one array, also when two of them meet. The answer is a list of lists.
//
//   > while (l < r) {
//   nums  = [-1, 0, 11, 2, -1]
//            ^i,l          ^r
//   pairs = []
//   ...
//   > pairs.add(List.of(nums[i], nums[l], nums[r]));
//   nums  = [-1, 0, 11, 2, -1]
//            ^i  ^l     ^r
//   pairs = [[-1, -1, -1]]
//   i     = 0
//   l     = 1
//   r     = 3
class Solution {
    List<List<Integer>> meet(int[] nums) {
        List<List<Integer>> pairs = new ArrayList<>();
        for (int i = 0; i < 2; i++) {
            int l = i, r = nums.length - 1;
            while (l < r) {
                pairs.add(List.of(nums[i], nums[l], nums[r]));
                l++;
                r--;
            }
        }
        return pairs;
    }
}

class Test {
    public static void main(String[] args) {
        System.out.println(new Solution().meet(new int[]{-1, 0, 11, 2, -1}));
    }
}
